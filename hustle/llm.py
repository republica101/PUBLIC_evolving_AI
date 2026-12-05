"""
LLM backends for the hustle engine.

  claude_code : shells out to headless Claude Code (`claude -p`). Uses whatever
                Claude Code is logged in with — e.g. your Pro/Max subscription —
                so runs count against your plan's usage limits. Intended for
                running on your own machine for your own use.
  api         : the Anthropic SDK with an API key (ANTHROPIC_API_KEY, or
                experiment/api_key.txt as in the original code). Billed per token.
  mock        : canned offline responses, for tests and dry runs.

Every backend enforces a hard cap on the number of calls (max_calls). When the
cap is hit, or the subscription's usage limit is reached, a StopRun exception
is raised; the engine checkpoints and exits so the run can be resumed later.
"""

import json
import os
import random
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Aliases accepted everywhere; the api backend needs full model ids.
API_MODEL_IDS = {
    "opus": "claude-opus-5-5",
    "sonnet": "claude-sonnet-5-5",
    "haiku": "claude-haiku-5-5",
}


class LLMError(Exception):
    """A call failed in a way retrying will not fix."""


class StopRun(Exception):
    """Stop the run cleanly (budget cap or usage limit); resume later.
    kind is "budget" (max_calls reached) or "limit" (plan usage limit)."""

    def __init__(self, msg, kind="budget"):
        super().__init__(msg)
        self.kind = kind


_LIMIT_PATTERNS = re.compile(
    r"usage limit|limit reached|hit your limit|out of (extra )?usage|"
    r"credit balance is too low|quota", re.I)
_TRANSIENT_PATTERNS = re.compile(
    r"overloaded|rate.?limit|429|529|timed? ?out|temporarily|ECONNRESET|503|502", re.I)


class Backend:
    name = "base"

    def __init__(self, max_calls=None, retries=4, backoff=20.0):
        self.max_calls = max_calls
        self.calls = 0
        self.retries = retries
        self.backoff = backoff

    def complete(self, system, user, model, temperature=None, max_tokens=8000, tools=None):
        """tools: e.g. "WebSearch,WebFetch" (claude_code backend only)."""
        if self.max_calls is not None and self.calls >= self.max_calls:
            raise StopRun(f"call budget of {self.max_calls} reached")
        last = None
        for attempt in range(self.retries + 1):
            try:
                self.calls += 1
                if tools:
                    return self._complete(system, user, model, temperature, max_tokens,
                                          tools=tools)
                return self._complete(system, user, model, temperature, max_tokens)
            except StopRun:
                raise
            except LLMError as e:
                last = e
                msg = str(e)
                if _LIMIT_PATTERNS.search(msg):
                    raise StopRun(f"usage limit reached: {msg[:200]}", kind="limit") from e
                if not _TRANSIENT_PATTERNS.search(msg) or attempt == self.retries:
                    raise
                time.sleep(self.backoff * (2 ** attempt))
        raise last  # pragma: no cover

    def _complete(self, system, user, model, temperature, max_tokens):
        raise NotImplementedError


class ClaudeCodeBackend(Backend):
    """Headless Claude Code: `claude -p`, no tools, no MCP, no saved sessions."""

    name = "claude_code"

    def __init__(self, binary="claude", timeout=900, **kw):
        super().__init__(**kw)
        self.binary = shutil.which(binary) or binary
        self.timeout = timeout

    def _complete(self, system, user, model, temperature, max_tokens, tools=None):
        tool_args = ["--tools", tools, "--allowed-tools", tools] if tools else ["--tools", ""]
        cmd = [
            self.binary, "-p",
            "--output-format", "json",
            "--model", model,
            "--system-prompt", system or "You are a helpful assistant.",
            *tool_args,
            "--strict-mcp-config",
            "--no-session-persistence",
        ]
        try:
            proc = subprocess.run(cmd, input=user, capture_output=True, text=True,
                                  timeout=self.timeout)
        except FileNotFoundError as e:
            raise LLMError("Claude Code CLI not found. Install it and run `claude` "
                           "once to log in with your subscription.") from e
        except subprocess.TimeoutExpired as e:
            raise LLMError("claude -p timed out") from e
        out = (proc.stdout or "").strip()
        try:
            data = json.loads(out)
        except json.JSONDecodeError:
            raise LLMError(f"claude -p exit {proc.returncode}: "
                           f"{(proc.stderr or out)[:500]}")
        if data.get("is_error") or proc.returncode != 0:
            raise LLMError(f"claude -p error: {str(data.get('result') or data)[:500]}")
        return (data.get("result") or "").strip()


class APIBackend(Backend):
    name = "api"

    def __init__(self, **kw):
        super().__init__(**kw)
        from anthropic import Anthropic
        key = os.environ.get("ANTHROPIC_API_KEY")
        key_path = ROOT / "experiment" / "api_key.txt"
        if not key and key_path.exists():
            key = key_path.read_text().strip()
        if not key:
            raise SystemExit("No API key. Set ANTHROPIC_API_KEY, or use "
                             "--backend claude_code to run on your subscription.")
        self.client = Anthropic(api_key=key)

    def _complete(self, system, user, model, temperature, max_tokens, tools=None):
        if tools:
            raise LLMError("web research needs --backend claude_code")
        import anthropic
        kwargs = dict(model=API_MODEL_IDS.get(model, model), max_tokens=max_tokens,
                      messages=[{"role": "user", "content": user}])
        if system:
            kwargs["system"] = system
        if temperature is not None:
            kwargs["temperature"] = temperature
        try:
            resp = self.client.messages.create(**kwargs)
        except anthropic.APIStatusError as e:
            raise LLMError(f"{e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise LLMError(f"connection error (temporarily unavailable): {e}") from e
        return "".join(b.text for b in resp.content if b.type == "text").strip()


class MockBackend(Backend):
    """Offline backend. `responder(system, user) -> str` overrides the default."""

    name = "mock"

    def __init__(self, responder=None, seed=0, **kw):
        super().__init__(**kw)
        self.rng = random.Random(seed)
        self.responder = responder or self._default

    def _complete(self, system, user, model, temperature, max_tokens, tools=None):
        return self.responder(system, user)

    _TOPICS = ["meal prep", "garden", "budget", "wedding", "study", "fitness",
               "moving house", "pet care", "home cleaning", "travel packing",
               "small business bookkeeping", "baby sleep log", "reading tracker",
               "habit tracker", "chore chart", "recipe cards"]

    def _default(self, system, user):
        if "COMPETITOR HUNTER" in system:
            return json.dumps({"competitors": [{"name": "ExampleCo", "url": "https://example.com",
                                                "how_well_it_serves": "partly"}],
                               "openness": round(self.rng.uniform(2, 9), 1), "issues": []})
        if "DEMAND VERIFIER" in system:
            return json.dumps({k: round(self.rng.uniform(3, 9), 1) for k in
                               ("demand", "pays_direct", "pays_adjacent", "reachability")}
                              | {"compliant": True, "issues": ["mock issue"]})
        if "(LESSONS)" in system:
            return json.dumps({"lessons": [f"mock lesson {self.rng.randint(1, 99)}"]})
        if "rewrite_playbook" in user or "Write an improved variant of the playbook" in user:
            return user.split('"""')[1].strip() + f"\n- tactic #{self.rng.randint(1, 999)}"
        if "list 8-10 candidate niches" in user:
            t = self.rng.choice(self._TOPICS)
            return json.dumps({"leads": [{"niche": f"{t} lead", "customer": "c", "evidence": "e",
                                          "url": "https://example.org"}], "dropped": []})
        if "Pick the two most promising" in user:
            t = self.rng.choice(self._TOPICS)
            n = self.rng.randint(1, 10_000)
            return json.dumps({"niche": f"{t} niche {n}", "customer": f"{t} people {n}",
                               "problem": f"{t} problem w{n}",
                               "evidence": [{"what": "thread", "url": "https://example.org"}],
                               "competitors_found": [], "why_untapped": "none fit",
                               "payment_signal": "pay freelancers", "how_to_reach": "forum",
                               "how_agents_run_it": "service",
                               "notebook_update": [f"note {n}"]})
        if "GAP CHECKER" in system:
            return json.dumps({"verdict": "partly_served", "demand_verified": 6,
                               "competition_open": 5, "competitors": [
                                   {"name": "ExampleCo", "url": "https://example.com",
                                    "how_well_it_serves": "partly"}],
                               "notes": "Mock check."})
        if "OPPORTUNITY SCOUT" in system:
            t = self.rng.choice(self._TOPICS)
            return json.dumps({"problem": f"{t} admin is manual", "customer": "small firms",
                               "evidence": [{"what": "forum thread", "url": "https://example.org"}],
                               "existing_solutions": [], "why_now": "new rule",
                               "payment_signal": "people pay freelancers"})
        if "MARKET RESEARCHER" in system:
            return json.dumps({
                "competitors": [{"name": "ExampleCo", "url": "https://example.com",
                                 "price": "$10/mo", "overlap": "partial"}],
                "demand_signals": [{"what": "forum questions", "source_url": "https://example.org"}],
                "pricing_benchmarks": ["$5-$15/month"], "verified_claims": [],
                "unsupported_claims": [], "summary": "Mock market: some demand, one competitor."})
        if "PLAN REVISER" in system:
            # Return a fresh plan (same shape as a generated one).
            return self._default("", "online business")
        if "Rewrite the following system prompt" in user:
            parent = user.split('"""')[1].strip()
            return parent + f" Focus on niche #{self.rng.randint(1, 999)}."
        if "PRODUCT JUDGE" in system or "VENTURE JUDGE" in system:
            out = {"score": round(self.rng.uniform(3, 9.5), 1),
                   "compliant": True, "issues": []}
            if '"business_model"' in user:
                out["business_model"] = self.rng.choice(["saas tool", "marketplace", "consumer app"])
                out["segment"] = self.rng.choice(["developers", "creators"])
            return json.dumps(out)
        topic = self.rng.choice(self._TOPICS)
        if "online business" in user:
            vocab = [f"w{self.rng.randint(0, 50_000)}" for _ in range(500)]
            plan = "\n\n".join(
                f"## Part {i}\n\n" + " ".join(
                    f"{topic} {self.rng.choice(vocab)} {self.rng.choice(vocab)} agent step {j}."
                    for j in range(1, 45))
                for i in range(1, 6))
            n = self.rng.randint(1, 10_000)
            return json.dumps({
                "name": f"{topic.title()} Helper {n}", "one_liner": f"A {topic} web tool",
                "category": "web app", "customer": "busy people", "offering": "subscription",
                "revenue_model": "$5/month", "startup_cost_usd": 50, "monthly_cost_usd": 20,
                "month_12_revenue_usd": 1200, "autonomy_pct": 60,
                "human_checkpoints": ["Stripe account identity check"],
                "plan_markdown": plan})
        n = self.rng.randint(1, 10_000)
        vocab = [f"w{self.rng.randint(0, 50_000)}" for _ in range(400)]
        body = "\n\n".join(
            f"## Section {i}\n\n" + " ".join(
                f"{topic} {self.rng.choice(vocab)} {self.rng.choice(vocab)} step {j}."
                for j in range(1, 30))
            for i in range(1, 6))
        return json.dumps({
            "niche": topic, "target_buyer": f"busy people who need a {topic} system",
            "title": f"The {topic.title()} Planner Kit {n}",
            "subtitle": "A printable system you can start using today",
            "price_usd": 7, "format": "printable PDF",
            "listing_description": f"A practical {topic} planner. " * 5,
            "tags": [topic, "printable", "planner"],
            "content_markdown": f"# The {topic.title()} Planner Kit\n\n" + body,
        })


def make_backend(name, max_calls=None, **kw):
    if name == "claude_code":
        return ClaudeCodeBackend(max_calls=max_calls, **kw)
    if name == "api":
        return APIBackend(max_calls=max_calls, **kw)
    if name == "mock":
        return MockBackend(max_calls=max_calls, **kw)
    raise SystemExit(f"Unknown backend {name!r} (claude_code | api | mock)")
