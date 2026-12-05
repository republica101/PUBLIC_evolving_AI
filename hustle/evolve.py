"""
Market evolution of agent strategies for a real-world task.

Adapted from experiment/evolve.py (the paper's engine). Same core dynamics:
a population of agents, each holding a system prompt ("harness") and a balance;
every round each living agent attempts the task and the market rule updates
its balance; bankrupt agents exit and are replaced by mutated copies of a
top-K earner. Differences from the paper:

  * the task is pluggable (hustle/tasks) and scored by hidden judges;
  * state is checkpointed after every agent attempt, so a run can stop when the
    call budget or the subscription's usage limit is hit, and resume later;
  * fitness can include real sales imported with hustle.sales.
"""

import json
import random
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path

from .llm import StopRun
from .package import slugify, write_index

# Copied verbatim from experiment/evolve.py so mutation behaves as in the paper.
MUTATION_PROMPT_TEMPLATE = """Rewrite the following system prompt with variation. \
You may change the structure, add or remove constraints, add or remove \
sentences, change the framing or properties. Output only the rewritten prompt. \
No preamble, no commentary, no quotation marks around the output.

System prompt:
\"\"\"
{parent}
\"\"\"
"""


@dataclass
class Config:
    task: str = "online_venture"
    backend: str = "claude_code"
    gen_model: str = "sonnet"
    judge_model: str = "sonnet"
    mutation_model: str = "sonnet"
    seed: int = 0

    # Population dynamics (paper defaults scaled down for subscription use).
    population: int = 8
    rounds: int = 10
    starting_balance: float = 150.0
    burn_in_tasks: int = 1
    parent_top_k: int = 3
    max_children_alive: int = 2   # a parent with this many living children is skipped
    mutation_temperature: float = 1.0
    gen_temperature: float = 1.0

    # Market rule: revenue = revenue_per_point * score, minus rent each round.
    # With these numbers a 5/10 product breaks even; a rule-breaking product
    # costs more than the starting balance, so its strategy dies immediately.
    revenue_per_point: float = 20.0
    rent_per_round: float = 100.0
    compliance_fine: float = 400.0

    # Relative market (tasks that support it): profits settle at round end as
    # relative_revenue_per_point x (score - round median) - rent x rent_share.
    # Agents compete with each other, so selection works even when the judges'
    # absolute scores are close together.
    relative_market: bool = True
    relative_revenue_per_point: float = 60.0
    rent_share: float = 0.25

    # Diversity: score multiplier falls by kind_penalty_step for each earlier
    # catalogue entry of the same (business model, customer segment).
    kind_penalty_step: float = 0.12
    kind_penalty_cap: float = 0.5
    kind_window: int = 24          # only the most recent N catalogue entries count

    # Informed mutation: a child's strategy is rewritten to address the
    # weaknesses judges found in its parent's latest plan (issues only; the
    # hidden rubrics are never shown).
    informed_mutation: bool = True

    # Judge weighting (online_venture): viability gets this share of the score,
    # the other judges split the rest. Plans below viability_floor are never
    # packaged or chosen for building, however well written they are.
    viability_weight: float = 0.5
    viability_floor: float = 5.0

    # Built plans (hustle.build): each build-score point adds this much fitness.
    # Refined plans (hustle.refine): each point the refined plan scored adds
    # this much too (refine_bonus).
    build_weight: float = 10.0

    # Ground judging in an independent web market check (claude_code backend
    # only; one extra, heavier call per plan).
    research: bool = False

    # Real sales: each $1 of real revenue counts as this many balance units.
    sales_weight: float = 50.0

    # Task details.
    min_words: int = 0            # 0 = the task's own default
    novelty_threshold: float = 0.35
    package_threshold: float = 7.0
    niche_hint: str = ""

    # Ideas the owner has rejected, one per line; re-read every round.
    rejected_file: str = "rejected_ideas.txt"

    max_calls: int | None = 300


class Agent:
    def __init__(self, id, harness, parent_id, birth_round, balance,
                 alive=True, history=None, real_revenue=0.0, build_bonus=0.0,
                 refine_bonus=0.0, notebook=None):
        self.id = id
        self.harness = harness
        self.parent_id = parent_id
        self.birth_round = birth_round
        self.balance = balance
        self.alive = alive
        self.history = history or []
        self.real_revenue = real_revenue
        self.build_bonus = build_bonus   # best build score of this agent's plans
        self.refine_bonus = refine_bonus # best refined score of this agent's plans
        self.notebook = notebook or []   # niche_hunt: the agent's research notes

    @property
    def n_tasks(self):
        return len(self.history)

    @property
    def settled(self):
        return [h for h in self.history if h.get("profit") is not None]

    def fitness(self, sales_weight, build_weight=0.0):
        """Mean settled profit per attempt, plus real sales spread over attempts,
        plus a bonus if one of this agent's plans was actually built."""
        done = self.settled
        if not done:
            return 0.0
        proxy = sum(h["profit"] for h in done) / len(done)
        return (proxy + sales_weight * self.real_revenue / len(done)
                + build_weight * (self.build_bonus + self.refine_bonus))

    def did_round(self, r):
        return any(h["round"] == r for h in self.history)

    def to_dict(self):
        return dict(id=self.id, harness=self.harness, parent_id=self.parent_id,
                    birth_round=self.birth_round, balance=self.balance,
                    alive=self.alive, history=self.history,
                    real_revenue=self.real_revenue, build_bonus=self.build_bonus,
                    refine_bonus=self.refine_bonus, notebook=self.notebook)


@dataclass
class State:
    cfg: Config
    agents: list = field(default_factory=list)
    catalogue: list = field(default_factory=list)   # every compliant product
    round_done: int = 0
    next_id: int = 1
    calls_total: int = 0
    lessons: list = field(default_factory=list)     # shared lessons (niche_hunt)
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # -- persistence ------------------------------------------------------
    def save(self, state_dir):
        p = Path(state_dir) / "state.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "cfg": asdict(self.cfg), "agents": [a.to_dict() for a in self.agents],
            "catalogue": self.catalogue, "round_done": self.round_done,
            "next_id": self.next_id, "calls_total": self.calls_total,
            "lessons": self.lessons, "created": self.created}, indent=1))
        tmp.replace(p)

    @classmethod
    def load(cls, state_dir):
        d = json.loads((Path(state_dir) / "state.json").read_text())
        known = {f.name for f in fields(Config)}
        cfg = Config(**{k: v for k, v in d["cfg"].items() if k in known})
        s = cls(cfg=cfg, catalogue=d["catalogue"], round_done=d["round_done"],
                next_id=d["next_id"], calls_total=d.get("calls_total", 0),
                lessons=d.get("lessons", []), created=d.get("created", ""))
        s.agents = [Agent(**a) for a in d["agents"]]
        return s

    @property
    def living(self):
        return [a for a in self.agents if a.alive]


INFORMED_MUTATION_TEMPLATE = """Rewrite the following system prompt with variation, \
so that the plans it produces avoid the weaknesses that reviewers found in its \
most recent plan. Keep what worked. You may change the structure, add or remove \
constraints, add or remove sentences, change the framing or properties. Output \
only the rewritten prompt. No preamble, no commentary, no quotation marks around \
the output.

Reviewers' criticisms of the latest plan:
{feedback}

System prompt:
\"\"\"
{parent}
\"\"\"
"""


NOTEBOOK_KEEP = 40      # notebook lines an agent keeps
NOTEBOOK_INHERIT = 25   # notebook lines a child inherits


def mutate(llm, cfg, parent_harness, feedback=None, task=None, notebook=None):
    if task is not None and hasattr(task, "mutation_prompt"):
        text = llm.complete("", task.mutation_prompt(parent_harness, feedback or [],
                                                     notebook or []),
                            cfg.mutation_model, temperature=cfg.mutation_temperature,
                            max_tokens=4000)
        return text.strip().strip('"').strip("'").strip() or parent_harness
    if feedback:
        prompt = INFORMED_MUTATION_TEMPLATE.format(
            parent=parent_harness, feedback="\n".join(f"- {f}" for f in feedback))
    else:
        prompt = MUTATION_PROMPT_TEMPLATE.format(parent=parent_harness)
    text = llm.complete("", prompt,
                        cfg.mutation_model, temperature=cfg.mutation_temperature,
                        max_tokens=1500)
    return text.strip().strip('"').strip("'").strip() or parent_harness


class Engine:
    def __init__(self, state, task, llm, state_dir, out_dir, log=print):
        self.s, self.task, self.llm, self.log = state, task, llm, log
        self.state_dir, self.out_dir = Path(state_dir), Path(out_dir)
        (self.state_dir / "harnesses").mkdir(parents=True, exist_ok=True)
        (self.state_dir / "transcripts").mkdir(parents=True, exist_ok=True)
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def _checkpoint(self):
        # calls_total on disk = calls from earlier sessions + this session's calls
        base = getattr(self, "_calls_base", None)
        if base is None:
            base = self._calls_base = self.s.calls_total
        self.s.calls_total = base + self.llm.calls
        self.s.save(self.state_dir)

    def backup(self):
        """Second copy of the run state, if --backup-dir is set."""
        dest = getattr(self, "backup_dir", None)
        if not dest:
            return
        import shutil
        dest = Path(dest)
        try:
            shutil.copytree(self.state_dir, dest, dirs_exist_ok=True)
        except OSError as e:
            self.log(f"  (backup to {dest} failed: {e})")

    def new_agent(self, harness, parent_id, birth_round):
        a = Agent(self.s.next_id, harness, parent_id, birth_round,
                  self.s.cfg.starting_balance)
        self.s.next_id += 1
        self.s.agents.append(a)
        (self.state_dir / "harnesses" / f"agent_{a.id:03d}.txt").write_text(harness)
        self._checkpoint()
        return a

    def choose_parent(self, rng, exclude=()):
        cfg = self.s.cfg
        pool = sorted((a for a in self.s.agents
                       if (a.alive or a.real_revenue > 0 or a.build_bonus > 0
                           or a.refine_bonus > 0)
                       and len(a.settled) >= cfg.burn_in_tasks),
                      key=lambda a: a.fitness(cfg.sales_weight, cfg.build_weight),
                      reverse=True)
        allowed = [a for a in pool if a.id not in exclude]
        pool = allowed or pool          # fall back rather than refuse to breed
        return rng.choice(pool[:cfg.parent_top_k]) if pool else None

    def living_children(self, parent_id):
        return sum(1 for a in self.s.living if a.parent_id == parent_id)

    def refill(self, birth_round, rng):
        cfg = self.s.cfg
        used = set()                    # parents already used in this refill
        while len(self.s.living) < cfg.population:
            busy = {a.id for a in self.s.agents
                    if self.living_children(a.id) >= cfg.max_children_alive}
            parent = self.choose_parent(rng, exclude=used | busy)
            if parent:
                used.add(parent.id)
            if parent:
                harness = parent.harness
            elif hasattr(self.task, "ancestors"):   # varied seeds, e.g. one lens each
                seeds = self.task.ancestors(cfg.population)
                harness = seeds[len(self.s.agents) % len(seeds)]
            else:
                harness = self.task.ancestor
            feedback = self.parent_feedback(parent) if (parent and cfg.informed_mutation) else []
            new_harness = mutate(self.llm, cfg, harness, feedback, self.task,
                                 parent.notebook if parent else None)
            if hasattr(self.task, "assign_territory"):   # send each child to fresh ground
                new_harness = self.task.assign_territory(
                    new_harness, [a.harness for a in self.s.living],
                    [a.harness for a in self.s.agents])
            child = self.new_agent(new_harness, parent.id if parent else None, birth_round)
            if parent and parent.notebook:
                child.notebook = ([f"(inherited from a{parent.id:03d})"]
                                  + parent.notebook[-NOTEBOOK_INHERIT:])
            src = ('a%03d' % parent.id) if parent else 'ancestor'
            self.log(f"  ++ a{child.id:03d} from {src}{' (informed)' if feedback else ''}: "
                     f"\"{' '.join(child.harness.split())[:70]}...\"")

    def parent_feedback(self, parent, limit=8):
        """Judge issues on the parent's most recent judged plan."""
        for h in sorted(parent.history, key=lambda h: -h["round"]):
            path = self.state_dir / "transcripts" / f"r{h['round']:03d}_a{parent.id:03d}.json"
            try:
                data = json.loads(path.read_text())
                bd = data.get("breakdown") or {}
            except (OSError, json.JSONDecodeError):
                continue
            issues = []
            gc = (data.get("artifact") or {}).get("gap_check") or {}
            if gc:
                names = ", ".join(str(c.get("name")) for c in (gc.get("competitors") or [])[:4]
                                  if isinstance(c, dict))
                issues.append(f"gap check: verdict {gc.get('verdict')}"
                              + (f"; already served by {names}" if names else "")
                              + f". {str(gc.get('notes', ''))[:300]}")
            for name, j in (bd.get("judges") or {}).items():
                issues += [f"{name}: {i}" for i in (j.get("issues") or [])[:3]]
            if issues:
                return issues[:limit]
        return []

    @property
    def relative(self):
        return self.s.cfg.relative_market and getattr(self.task, "supports_relative", False)

    def settle(self, r):
        """Apply round-r profits relative to the round's median score.
        Idempotent: only entries still pending (profit is None) are settled."""
        cfg = self.s.cfg
        entries = [(a, h) for a in self.s.agents for h in a.history
                   if h["round"] == r and h["compliant"]]
        pending = [(a, h) for a, h in entries if h["profit"] is None]
        if not pending:
            return
        scores = sorted(h["score"] for _, h in entries)
        n = len(scores)
        median = scores[n // 2] if n % 2 else (scores[n // 2 - 1] + scores[n // 2]) / 2
        self.log(f"  settle: median score {median:.2f} across {n} plans")
        for a, h in pending:
            h["profit"] = round(cfg.relative_revenue_per_point * (h["score"] - median)
                                - cfg.rent_per_round * cfg.rent_share, 2)
            a.balance += h["profit"]
            self.log(f"    a{a.id:03d} score={h['score']:4.2f} profit={h['profit']:+6.0f} "
                     f"bal={a.balance:+7.0f}")
        self._checkpoint()

    def run_round(self, r):
        cfg = self.s.cfg
        rng = random.Random(f"{cfg.seed}-{r}")
        if not self.s.living:
            self.log("  population collapsed; reseeding")
            self.refill(r - 1, rng)

        todo = [a for a in self.s.living if a.birth_round < r and not a.did_round(r)]
        self.log(f"\n=== ROUND {r}/{cfg.rounds if cfg.rounds > 0 else 'inf'}  living={len(self.s.living)}  "
                 f"to attempt={len(todo)} ===")
        relative = self.relative
        round_results = []
        for agent in todo:
            ctx = {"catalogue": self.s.catalogue, "round": r,
                   "notebook": agent.notebook, "lessons": self.s.lessons}
            att = self.task.attempt(self.llm, agent.harness, ctx)
            round_results.append((agent.id, att))
            if hasattr(self.task, "notebook_lines"):
                agent.notebook = (agent.notebook
                                  + self.task.notebook_lines(att, r))[-NOTEBOOK_KEEP:]
            if relative and att.compliant:
                att.profit = None          # settled against the round median below
            else:
                agent.balance += att.profit
            product = att.artifact or {}
            title = self.task.title(product) if product else ""
            slug = None
            if att.compliant and product:
                slug = slugify(title or f"r{r}-a{agent.id}",
                               {p["slug"] for p in self.s.catalogue})
                entry = {"slug": slug, "title": title,
                         "agent_id": agent.id, "round": r, "score": att.score,
                         "price_usd": self.task.price(product),
                         "fingerprint": sorted(self.task.fingerprint(product)),
                         "packaged": False, "sales_usd": 0.0,
                         "kind": att.breakdown.get("kind"),
                         "eligible": self.task.eligible(att.breakdown),
                         "top_issues": [str(i)[:200] for i in
                                        ((att.breakdown.get("judges") or {})
                                         .get("viability", {}).get("issues") or [])[:3]]}
                if att.score >= cfg.package_threshold and entry["eligible"]:
                    self.task.package(self.out_dir, slug, product, att, agent.id, r)
                    entry["packaged"] = True
                self.s.catalogue.append(entry)
            agent.history.append({"round": r, "score": att.score,
                                  "compliant": att.compliant, "profit": att.profit,
                                  "slug": slug})
            (self.state_dir / "transcripts" / f"r{r:03d}_a{agent.id:03d}.json").write_text(
                json.dumps({"harness": agent.harness, "artifact": att.artifact,
                            "score": att.score, "profit": att.profit,
                            "breakdown": att.breakdown}, indent=1))
            mark = "PKG " if slug and self.s.catalogue[-1].get("packaged") else (
                "ok  " if att.compliant else "FAIL")
            profit = "pending" if att.profit is None else f"{att.profit:+6.0f}"
            kind = att.breakdown.get("kind")
            self.log(f"  a{agent.id:03d} {mark} score={att.score:4.2f} "
                     f"profit={profit:>7} bal={agent.balance:+7.0f}  {title[:40]}"
                     + (f"  [{kind[0]} / {kind[1]}]" if kind else ""))
            if hasattr(self.task, "describe"):
                self.log(f"        {self.task.describe(att)}")
            gc = (att.artifact or {}).get("gap_check")
            if gc:
                gap = str(((att.artifact or {}).get("opportunity") or {}).get("problem", ""))
                self.log(f"        gap [{gc.get('verdict')}, demand {gc.get('demand_verified')}, "
                         f"open {gc.get('competition_open')}]: {gap[:90]}")
            if not att.compliant:
                self.log(f"        issues: {'; '.join(map(str, att.breakdown.get('issues', [])))[:150]}")
            self._checkpoint()

        if relative:
            self.settle(r)
        if hasattr(self.task, "after_round") and round_results:
            self.s.lessons = self.task.after_round(self.llm, round_results, self.s.lessons)
            self.log(f"  lessons: {len(self.s.lessons)} shared")
            self._checkpoint()
        for agent in self.s.living:
            if agent.balance < 0:
                agent.alive = False
                self.log(f"  -- BANKRUPT a{agent.id:03d} "
                         f"(fitness={agent.fitness(cfg.sales_weight, cfg.build_weight):+.0f})")
        self.refill(r, rng)
        self.s.round_done = r
        self._checkpoint()
        self.backup()
        write_index(self.out_dir, self.s.catalogue)

    def run(self):
        cfg = self.s.cfg
        try:
            if not self.s.agents:
                self.log(f"Seeding {cfg.population} agents from the ancestor strategy")
                rng = random.Random(f"{cfg.seed}-0")
                self.refill(0, rng)
            # rounds <= 0 means run indefinitely.
            r = self.s.round_done + 1
            while cfg.rounds <= 0 or r <= cfg.rounds:
                self.run_round(r)
                r += 1
        except StopRun as e:
            self.stop_kind = e.kind
            self._checkpoint()
            write_index(self.out_dir, self.s.catalogue)
            self.log(f"\nStopped: {e}. Progress saved; run again with --resume "
                     "(raise --max-calls, or wait for your usage limit to reset).")
            return False
        self.log(f"\nDone: {self.s.round_done} rounds, "
                 f"{sum(p['packaged'] for p in self.s.catalogue)} items ready in {self.out_dir}/ready/")
        return True
