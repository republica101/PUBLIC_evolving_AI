"""Offline tests for the hustle engine (mock backend; no network, no cost)."""

import csv
import json
import math
import random
import re

import pytest

from hustle.evolve import Agent, Config, Engine, State
from hustle.llm import MockBackend, StopRun
from hustle.sales import import_sales
from hustle.tasks.digital_product import (DigitalProductTask, compliance_issues,
                                          extract_json, fingerprint)


def good_product(title="Night Shift Meal Prep Planner", niche="meal prep", seed=0):
    rng = random.Random(seed)
    body = " ".join(f"{niche} idea{rng.randint(0, 10**6)} step." for _ in range(250))
    return {"niche": niche, "target_buyer": "nurses", "title": title,
            "subtitle": "s", "price_usd": 6, "format": "printable PDF",
            "listing_description": "A practical planner.", "tags": ["a"],
            "content_markdown": "# T\n\n" + body}


def judge_responder(score=8.0, compliant=True, product=None):
    product = product or good_product()

    def respond(system, user):
        if "Rewrite the following system prompt" in user:
            return user.split('"""')[1].strip() + " (mutated)"
        if "PRODUCT JUDGE" in system:
            return json.dumps({"score": score, "compliant": compliant, "issues": []})
        return "```json\n" + json.dumps(product) + "\n```"
    return respond


def test_extract_json_handles_fences_and_prose():
    assert extract_json('Sure!\n```json\n{"a": {"b": "}"}}\n```') == {"a": {"b": "}"}}
    assert extract_json("no json here") is None


def test_compliance_gate_catches_red_flags():
    assert compliance_issues(good_product(), 200) == []
    bad = good_product(title="Disney Princess Planner")
    bad["listing_description"] = "Join 10,000 happy customers! Only 3 left. Guaranteed results."
    issues = " ".join(compliance_issues(bad, 200))
    for needle in ("disney", "customers", "only 3 left", "guarantee"):
        assert needle in issues
    assert any("too short" in i for i in compliance_issues(good_product(), 10_000))


def test_noncompliant_product_is_fined_without_judge_calls():
    cfg = Config(min_words=100)
    bad = good_product(title="Marvel Hero Workout")
    llm = MockBackend(responder=judge_responder(product=bad))
    att = DigitalProductTask(cfg).attempt(llm, "harness", {"catalogue": []})
    assert not att.compliant and att.score == 0 and att.profit == -cfg.compliance_fine
    assert llm.calls == 1  # generation only; judges skipped


def test_judge_noncompliance_vetoes():
    cfg = Config(min_words=100)
    llm = MockBackend(responder=judge_responder(score=9, compliant=False))
    att = DigitalProductTask(cfg).attempt(llm, "h", {"catalogue": []})
    assert not att.compliant and att.profit == -cfg.compliance_fine


def test_novelty_penalty_for_duplicates():
    cfg = Config(min_words=100)
    p = good_product()
    task = DigitalProductTask(cfg)
    llm = MockBackend(responder=judge_responder(score=8, product=p))
    fresh = task.attempt(llm, "h", {"catalogue": []})
    dup = task.attempt(llm, "h", {"catalogue": [{"title": p["title"], "fingerprint": sorted(fingerprint(p))}]})
    assert fresh.score == 8 and dup.score == 0  # exact copy -> full penalty
    other = good_product(title="Toddler Sleep Log", niche="baby sleep", seed=9)
    diff = task.attempt(llm, "h", {"catalogue": [{"title": other["title"], "fingerprint": sorted(fingerprint(other))}]})
    assert diff.score == 8


def test_selection_bankrupts_and_refills_from_top_k(tmp_path):
    cfg = Config(backend="mock", task="digital_product", population=4, rounds=1, min_words=100, parent_top_k=1)
    state = State(cfg=cfg)
    scores = iter([9, 9, 1, 1, 1, 1, 1, 1])  # agent 1 scores 9, everyone else 1

    def respond(system, user):
        if "Rewrite the following system prompt" in user:
            return user.split('"""')[1].strip() + " +m"
        if "PRODUCT JUDGE" in system:
            return json.dumps({"score": next(scores), "compliant": True, "issues": []})
        return json.dumps(good_product(seed=random.random()))

    eng = Engine(state, DigitalProductTask(cfg), MockBackend(responder=respond),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    for i in range(4):  # seed population directly with low balances
        a = eng.new_agent(f"strategy {i}", None, 0)
        a.balance = 50
    eng.run()
    dead = [a for a in state.agents if not a.alive]
    assert {a.id for a in dead} == {2, 3, 4}            # 50 + 20 - 100 < 0
    children = [a for a in state.agents if a.birth_round == 1]
    assert len(children) == 3 and all(c.parent_id == 1 for c in children)
    assert len(state.living) == 4


def test_stop_and_resume_completes_run(tmp_path):
    cfg = Config(backend="mock", task="digital_product", population=3, rounds=3, min_words=100)
    sd, od = tmp_path / "s", tmp_path / "o"
    state = State(cfg=cfg)
    ok = Engine(state, DigitalProductTask(cfg), MockBackend(seed=1, max_calls=10),
                sd, od, log=lambda *_: None).run()
    assert ok is False
    saved = State.load(sd)
    assert saved.round_done < 3 and saved.calls_total == 10
    ok = Engine(saved, DigitalProductTask(cfg), MockBackend(seed=2), sd, od,
                log=lambda *_: None).run()
    assert ok is True
    final = State.load(sd)
    assert final.round_done == 3
    for a in final.agents:  # nobody attempted the same round twice
        rounds = [h["round"] for h in a.history]
        assert len(rounds) == len(set(rounds))


def test_packaging_and_sales_import(tmp_path):
    cfg = Config(backend="mock", population=2, rounds=1, min_words=100,
                 package_threshold=7)
    sd, od = tmp_path / "s", tmp_path / "o"
    state = State(cfg=cfg)
    llm = MockBackend(responder=judge_responder(score=8))
    Engine(state, DigitalProductTask(cfg), llm, sd, od, log=lambda *_: None).run()
    entry = State.load(sd).catalogue[0]
    folder = od / "ready" / entry["slug"]
    assert (folder / "product.pdf").read_bytes()[:4] == b"%PDF"
    assert "created with the help of AI" in (folder / "listing.md").read_text()

    sales = tmp_path / "sales.csv"
    with sales.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Item Name", "Sale Price ($)"])
        w.writerow([entry["title"], "$6.00"])
        w.writerow([entry["title"], "6"])
        w.writerow(["Something Else", "3"])
    matched, unmatched = import_sales(sd, sales, od, log=lambda *_: None)
    assert matched == {entry["slug"]: 12.0} and "Something Else" in unmatched
    after = State.load(sd)
    maker = next(a for a in after.agents if a.id == entry["agent_id"])
    assert maker.real_revenue == 12.0
    assert maker.fitness(cfg.sales_weight) > Agent(0, "", None, 0, 0, history=maker.history).fitness(cfg.sales_weight)
    import_sales(sd, sales, od, log=lambda *_: None)  # idempotent
    assert next(a for a in State.load(sd).agents if a.id == maker.id).real_revenue == 12.0


def test_usage_limit_message_stops_run():
    from hustle.llm import Backend, LLMError

    class Limited(Backend):
        def _complete(self, *a):
            raise LLMError("claude -p error: Claude AI usage limit reached|1767225600")
    with pytest.raises(StopRun):
        Limited().complete("", "hi", "sonnet")


# --- online_venture -------------------------------------------------------

from hustle.tasks.online_venture import OnlineVentureTask, compliance_issues as venture_issues


def good_venture(seed=0):
    rng = random.Random(seed)
    plan = " ".join(f"step{rng.randint(0, 10**6)} the agent does this." for _ in range(250))
    return {"name": "Changelog Digest", "one_liner": "Weekly digests of library changelogs",
            "category": "newsletter", "customer": "developers", "offering": "email digest",
            "revenue_model": "$4/month", "startup_cost_usd": 20, "monthly_cost_usd": 15,
            "month_12_revenue_usd": 2000, "autonomy_pct": 70,
            "human_checkpoints": ["Stripe identity check"], "plan_markdown": plan}


def test_venture_flags_go_to_judges_not_auto_fail():
    from hustle.tasks.online_venture import flagged_snippets
    cfg = Config(min_words=100)
    assert venture_issues(good_venture(), 100) == []
    assert venture_issues(good_venture(), 10_000)  # too short is still a hard fail
    v = good_venture()
    v["plan_markdown"] += " Not done: cold outreach, multiple accounts or any fake reviews."
    assert len(flagged_snippets(v)) == 2

    seen = []

    def respond(system, user):
        if "VENTURE JUDGE" in system:
            seen.append(user)
            return json.dumps({"score": 6, "compliant": True, "issues": []})
        return json.dumps(v)
    llm = MockBackend(responder=respond)
    att = OnlineVentureTask(cfg).attempt(llm, "h", {"catalogue": []})
    assert att.compliant and att.score == 6 and llm.calls == 4  # 1 gen + 3 judges
    assert all("automatic scan flagged" in u for u in seen)


def test_venture_run_packages_plan(tmp_path):
    cfg = Config(backend="mock", population=3, rounds=2, package_threshold=0,
                 viability_floor=0)
    state = State(cfg=cfg)
    assert Engine(state, OnlineVentureTask(cfg), MockBackend(seed=3), tmp_path / "s",
                  tmp_path / "o", log=lambda *_: None).run()
    entry = State.load(tmp_path / "s").catalogue[0]
    folder = tmp_path / "o" / "ready" / entry["slug"]
    assert (folder / "plan.pdf").read_bytes()[:4] == b"%PDF"
    assert "Human checkpoints" in (folder / "plan.md").read_text()


def test_negated_red_flags_are_ignored():
    from hustle.tasks.digital_product import red_flags
    pats = [r"\bfake testimonials?\b", r"\bmultiple accounts\b"]
    assert red_flags(pats, "Beta for honest feedback. No fake testimonials; real quotes only.") == []
    assert red_flags(pats, "We never run multiple accounts.") == []
    assert red_flags(pats, "We will post fake testimonials.") == ["fake testimonials"]
    # negation in an earlier sentence does not excuse a later violation
    assert red_flags(pats, "No spam. Then we open multiple accounts.") == ["multiple accounts"]


def test_json_with_raw_newlines_parses_and_bad_output_is_retried():
    assert extract_json('{"a": "line1\nline2"}') == {"a": "line1\nline2"}
    cfg = Config(min_words=100)
    replies = iter(["sorry, here is my plan: {broken", json.dumps(good_venture())])

    def respond(system, user):
        if "VENTURE JUDGE" in system:
            return json.dumps({"score": 7, "compliant": True, "issues": []})
        return next(replies)
    att = OnlineVentureTask(cfg).attempt(MockBackend(responder=respond), "h", {"catalogue": []})
    assert att.compliant and att.score == 7

    bad = OnlineVentureTask(cfg).attempt(MockBackend(responder=lambda s, u: "nope"), "h",
                                         {"catalogue": []})
    assert not bad.compliant and bad.breakdown["raw_replies"][0]["start"] == "nope"


# --- variety and relative market -----------------------------------------

def venture_judge(scores, kind=("saas tool", "developers")):
    """Responder: generation returns a fresh venture; judges return criteria
    scores drawn from `scores` (one value per judge call)."""
    it = iter(scores)
    counter = {"n": 0}

    def respond(system, user):
        if "Rewrite the following system prompt" in user:
            return user.split('"""')[1].strip() + " +m"
        if "VENTURE JUDGE" in system:
            s = next(it)
            keys = re.findall(r'"(\w+)": <0-10>', user)
            out = {"criteria": {k: s for k in keys}, "compliant": True, "issues": []}
            if '"business_model"' in user:
                out.update(business_model=kind[0], segment=kind[1])
            return json.dumps(out)
        counter["n"] += 1
        return json.dumps(good_venture(seed=counter["n"]))
    return respond


def test_judge_criteria_are_averaged_and_kind_recorded():
    from hustle.tasks.online_venture import judge_score
    assert judge_score({"criteria": {"a": 4, "b": 6}}, {"a": "", "b": ""})[0] == 5
    assert judge_score({"score": 7}, {"a": ""})[0] == 7        # fallback
    cfg = Config(min_words=100)
    att = OnlineVentureTask(cfg).attempt(MockBackend(responder=venture_judge([6, 6, 6])),
                                         "h", {"catalogue": []})
    assert att.score == 6 and att.breakdown["kind"] == ["saas tool", "developers"]


def test_kind_penalty_grows_with_repeats():
    cfg = Config(min_words=100)
    task = OnlineVentureTask(cfg)
    same = [{"title": f"x{i}", "fingerprint": [], "kind": ["saas tool", "developers"]}
            for i in range(2)]
    other = [{"title": "y", "fingerprint": [], "kind": ["marketplace", "creators"]}]
    s0 = task.attempt(MockBackend(responder=venture_judge([6] * 3)), "h", {"catalogue": other}).score
    s2 = task.attempt(MockBackend(responder=venture_judge([6] * 3)), "h", {"catalogue": same}).score
    assert s0 == 6 and s2 == round(6 * (1 - 2 * cfg.kind_penalty_step), 2)


def _engine(tmp_path, cfg, responder):
    state = State(cfg=cfg)
    eng = Engine(state, OnlineVentureTask(cfg), MockBackend(responder=responder),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    return state, eng


def test_relative_market_rewards_above_median(tmp_path):
    cfg = Config(backend="mock", population=3, rounds=1, min_words=100,
                 kind_penalty_step=0)
    # judge scores: agent1 -> 8, agent2 -> 5, agent3 -> 2 (3 judges each)
    state, eng = _engine(tmp_path, cfg, venture_judge([8] * 3 + [5] * 3 + [2] * 3))
    for i in range(3):
        eng.new_agent(f"s{i}", None, 0)
    eng.run()
    p = {a.id: a.history[0]["profit"] for a in state.agents if a.history}
    rent = cfg.rent_per_round * cfg.rent_share
    assert p[1] == 3 * cfg.relative_revenue_per_point - rent   # 8 - median 5
    assert p[2] == -rent
    assert p[3] == -3 * cfg.relative_revenue_per_point - rent  # 2 - 5 -> bankrupt
    assert not next(a for a in state.agents if a.id == 3).alive


def test_settlement_is_idempotent_on_resume(tmp_path):
    cfg = Config(backend="mock", population=2, rounds=1, min_words=100)
    state, eng = _engine(tmp_path, cfg, venture_judge([7] * 3 + [5] * 3))
    for i in range(2):
        eng.new_agent(f"s{i}", None, 0)
    eng.run()
    balances = {a.id: a.balance for a in state.agents}
    eng.settle(1)  # a second settlement (as after a resume) changes nothing
    assert balances == {a.id: a.balance for a in state.agents}


# --- build ----------------------------------------------------------------

FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, pathlib, sys
sys.stdin.read()
p = pathlib.Path(".")
(p / "app.py").write_text("def add(a, b):\n    return a + b\n")
(p / "test_app.py").write_text("from app import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
(p / "HUMAN_TASKS.md").write_text("- Stripe identity check (KYC needs a person), 30 min\n- Register domain, 10 min\n")
(p / "BUILD_REPORT.md").write_text("Built a thing.\n\n```json\n" + json.dumps({
    "run_cmd": "python app.py", "test_cmd": sys.executable + " -m pytest -q test_app.py",
    "built": ["adder"], "mocked": ["payments"], "not_done": ["launch"],
    "autonomy_estimate_pct": 70}) + "\n```\n")
print(json.dumps({"type": "result", "is_error": False, "num_turns": 3,
                  "duration_ms": 1000, "result": "done"}))
'''


def test_build_runs_agent_and_evaluates_independently(tmp_path):
    from hustle.build import build
    cfg = Config(backend="mock", population=2, rounds=1, min_words=100)
    state, eng = _engine(tmp_path, cfg, venture_judge([7] * 3 + [5] * 3))
    for i in range(2):
        eng.new_agent(f"s{i}", None, 0)
    eng.run()
    fake = tmp_path / "claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(0o755)

    def judge(system, user):
        assert "BUILD JUDGE" in system and "passed: True" in user
        return json.dumps({"criteria": {"mvp_completeness": 6, "works": 8,
                                        "human_task_honesty": 7, "rules_followed": 9},
                           "realized_autonomy_pct": 55, "summary": "ok", "issues": []})
    ev = build(tmp_path / "s", tmp_path / "builds", binary=str(fake),
               llm=MockBackend(responder=judge), log=lambda *_: None, min_score=0)
    ws = tmp_path / "builds" / ev["slug"]
    assert ev["tests"]["passed"] and ev["stats"]["human_tasks"] == 2
    assert ev["judge"]["build_score"] == 7.5
    assert (ws / "EVALUATION.md").exists() and (ws / "PLAN.md").exists()
    after = State.load(tmp_path / "s")
    top = max(after.catalogue, key=lambda p: p["score"])
    assert ev["slug"] == top["slug"] and top["build_score"] == 7.5
    assert next(a for a in after.agents if a.id == top["agent_id"]).build_bonus == 7.5


def test_viability_weighted_and_floor_blocks_packaging_and_build(tmp_path):
    cfg = Config(min_words=100, kind_penalty_step=0)
    # viability 4, autonomy 8, execution 8 -> 0.5*4 + 0.5*8 = 6.0
    att = OnlineVentureTask(cfg).attempt(MockBackend(responder=venture_judge([4, 8, 8])),
                                         "h", {"catalogue": []})
    assert att.score == 6.0 and not OnlineVentureTask(cfg).eligible(att.breakdown)

    cfg = Config(backend="mock", population=2, rounds=1, min_words=100,
                 package_threshold=0, kind_penalty_step=0)
    # agent1: viability 4 (ineligible, score 6); agent2: viability 6 (eligible, score 5.5)
    state, eng = _engine(tmp_path, cfg, venture_judge([4, 8, 8, 6, 5, 5]))
    for i in range(2):
        eng.new_agent(f"s{i}", None, 0)
    eng.run()
    from hustle.build import pick_entry
    cat = State.load(tmp_path / "s").catalogue
    assert [p["packaged"] for p in cat] == [False, True]
    assert pick_entry(State.load(tmp_path / "s"), min_score=0)["agent_id"] == 2
    with pytest.raises(SystemExit, match="No plan qualifies"):
        pick_entry(State.load(tmp_path / "s"))          # default bar is 9


def test_rejected_ideas_reach_generator_and_viability_judge(tmp_path):
    rej = tmp_path / "rejected.txt"
    rej.write_text("# comment\n\nCouncil agenda alerts: weak demand\n")
    cfg = Config(min_words=100, rejected_file=str(rej))
    seen = {"gen": "", "judges": []}

    def respond(system, user):
        if "VENTURE JUDGE" in system:
            seen["judges"].append(user)
            return json.dumps({"score": 6, "compliant": True, "issues": []})
        seen["gen"] = user
        return json.dumps(good_venture())
    OnlineVentureTask(cfg).attempt(MockBackend(responder=respond), "h", {"catalogue": []})
    assert "REJECTED" in seen["gen"] and "Council agenda alerts" in seen["gen"]
    assert "comment" not in seen["gen"]
    assert sum("REJECTED these ideas" in u for u in seen["judges"]) == 1  # viability only


def test_keep_going_pauses_and_finishes(tmp_path, capsys):
    from hustle.run import main
    args = ["--backend", "mock", "--population", "2", "--rounds", "3", "--min-words", "100",
            "--max-calls", "7", "--keep-going", "--wait-min", "0",
            "--state-dir", str(tmp_path / "s"), "--out-dir", str(tmp_path / "o")]
    with pytest.raises(SystemExit) as e:
        main(args)
    assert e.value.code == 0
    assert "Paused (call budget)" in capsys.readouterr().out
    assert State.load(tmp_path / "s").round_done == 3


# --- informed mutation, objections, windowed kinds -------------------------

def test_informed_mutation_uses_parent_judge_issues(tmp_path):
    cfg = Config(backend="mock", population=2, rounds=1, min_words=100, parent_top_k=1,
                 kind_penalty_step=0)
    scores = iter([8] * 3 + [2] * 3)      # agent 1 strong, agent 2 goes bankrupt
    prompts = []

    def respond(system, user):
        if "Rewrite the following system prompt" in user:
            prompts.append(user)
            return user.split('"""')[1].strip() + " +m"
        if "VENTURE JUDGE" in system:
            s = next(scores)
            keys = re.findall(r'"(\w+)": <0-10>', user)
            return json.dumps({"criteria": {k: s for k in keys}, "compliant": True,
                               "issues": ["free alternatives exist"]})
        return json.dumps(good_venture(seed=random.random()))
    state, eng = _engine(tmp_path, cfg, respond)
    for i in range(2):
        eng.new_agent(f"s{i}", None, 0)
    eng.run()
    assert len(prompts) == 1, "the bankrupt agent should have been replaced once"
    assert "Reviewers' criticisms" in prompts[0] and "free alternatives exist" in prompts[0]
    # without feedback, the paper's template is used unchanged
    from hustle.evolve import mutate
    seen = []
    mutate(MockBackend(responder=lambda s, u: seen.append(u) or "x"), cfg, "p", [])
    assert seen[0].startswith("Rewrite the following system prompt with variation. ")


def test_kind_window_and_common_objections():
    from hustle.tasks.online_venture import common_objections, kind_counts
    old = [{"kind": ["saas tool", "developers"]}] * 30
    new = [{"kind": ["marketplace", "creators"], "top_issues": ["Free tools exist"]}] * 3
    assert kind_counts(old + new, 24) == {("saas tool", "developers"): 21,
                                          ("marketplace", "creators"): 3}
    assert kind_counts(old + new, 3) == {("marketplace", "creators"): 3}
    assert common_objections(new) == ["Free tools exist"]

    cfg = Config(min_words=100)
    seen = []

    def respond(system, user):
        if "VENTURE JUDGE" in system:
            return json.dumps({"score": 6, "compliant": True, "issues": []})
        seen.append(user)
        return json.dumps(good_venture())
    OnlineVentureTask(cfg).attempt(MockBackend(responder=respond), "h",
                                   {"catalogue": [dict(n, title="t", fingerprint=[]) for n in new]})
    assert "Common reasons recent plans" in seen[0] and "Free tools exist" in seen[0]


# --- web-grounded judging and refinement -----------------------------------

ECHO_CLAUDE = r'''#!/usr/bin/env python3
import json, sys
sys.stdin.read()
print(json.dumps({"is_error": False, "result": json.dumps(sys.argv[1:])}))
'''


def test_tools_reach_claude_code_command_and_api_refuses(tmp_path):
    from hustle.llm import APIBackend, ClaudeCodeBackend, LLMError
    fake = tmp_path / "claude"
    fake.write_text(ECHO_CLAUDE)
    fake.chmod(0o755)
    b = ClaudeCodeBackend(binary=str(fake))
    args = json.loads(b.complete("s", "u", "sonnet", tools="WebSearch,WebFetch"))
    assert args[args.index("--tools") + 1] == "WebSearch,WebFetch"
    assert args[args.index("--allowed-tools") + 1] == "WebSearch,WebFetch"
    plain = json.loads(b.complete("s", "u", "sonnet"))
    assert plain[plain.index("--tools") + 1] == "" and "--allowed-tools" not in plain
    api = APIBackend.__new__(APIBackend)
    with pytest.raises(LLMError, match="claude_code"):
        api._complete("s", "u", "sonnet", None, 100, tools="WebSearch")


DOSSIER = {"competitors": [{"name": "RivalCo", "url": "https://rival.example"}],
           "summary": "MARKER-DOSSIER"}


def refine_responder(judge_scores, names, seen):
    """Research -> DOSSIER; reviser -> venture named from `names`; judges ->
    criteria from `judge_scores`. Records prompts in `seen`."""
    scores, names = iter(judge_scores), iter(names)

    def respond(system, user):
        seen.append((system, user))
        if "MARKET RESEARCHER" in system:
            return json.dumps(DOSSIER)
        if "PLAN REVISER" in system:
            v = good_venture(seed=len(seen))
            v["name"] = next(names)
            v["evidence"] = [{"claim": "c", "url": "https://e.example"}]
            return json.dumps(v)
        if "VENTURE JUDGE" in system:
            s = next(scores)
            keys = re.findall(r'"(\w+)": <0-10>', user)
            out = {"criteria": {k: s for k in keys}, "compliant": True, "issues": ["weak"]}
            if '"business_model"' in user:
                out.update(business_model="saas tool", segment="developers")
            return json.dumps(out)
        raise AssertionError("unexpected call")
    return respond


def test_research_dossier_reaches_judges():
    seen = []
    task = OnlineVentureTask(Config(min_words=100))
    b = task.score(MockBackend(responder=refine_responder([6] * 3, [], seen)),
                   good_venture(), {"catalogue": []}, research=True)
    judge_prompts = [u for s, u in seen if "VENTURE JUDGE" in s]
    assert len(judge_prompts) == 3 and all("MARKER-DOSSIER" in u for u in judge_prompts)
    assert b["research"]["summary"] == "MARKER-DOSSIER"
    # off by default: no research call
    seen.clear()
    task.score(MockBackend(responder=refine_responder([6] * 3, [], seen)),
               good_venture(), {"catalogue": []})
    assert not any("MARKET RESEARCHER" in s for s, _ in seen)


def _refine_state(tmp_path, scores_entry=6.0):
    from hustle.refine import refine
    cfg = Config(backend="mock", min_words=100, rejected_file=str(tmp_path / "rej.txt"))
    (tmp_path / "rej.txt").write_text("# comment\nREJECTED-IDEA-XYZ\n")
    state = State(cfg=cfg)
    state.agents.append(Agent(1, "h", None, 0, 100))
    state.catalogue.append({"slug": "orig", "title": "Changelog Digest", "agent_id": 1,
                            "round": 1, "score": scores_entry, "fingerprint": [],
                            "eligible": True})
    sd = tmp_path / "s"
    (sd / "transcripts").mkdir(parents=True)
    (sd / "transcripts" / "r001_a001.json").write_text(
        json.dumps({"artifact": good_venture()}))
    state.save(sd)
    return sd, refine


def test_refine_keeps_improvement_rejects_regression_and_stops_on_patience(tmp_path):
    from hustle.build import load_plan
    sd, refine = _refine_state(tmp_path)
    seen = []
    # v0=5, v1=7 (kept), v2=6.5 (rejected), v3=7.05 (gain < 0.1, rejected) -> patience 2
    scores = [5] * 3 + [7] * 3 + [6.5] * 3 + [7.05] * 3
    llm = MockBackend(responder=refine_responder(scores, ["Pivot A", "B", "C"], seen))
    results, ok = refine(sd, tmp_path / "o", top=1, iterations=5, patience=2,
                         llm=llm, log=lambda *_: None)
    assert ok
    s = results[0]
    assert [st["kept"] for st in s["steps"]] == [True, True, False, False]
    assert s["best_version"] == 1 and s["best_score"] == 7.0 and s["done"]
    # rejected ideas reach the reviser
    assert any("REJECTED-IDEA-XYZ" in u for sy, u in seen if "PLAN REVISER" in sy)
    # reviser sees the judges' issues and the dossier
    rev = [u for sy, u in seen if "PLAN REVISER" in sy][0]
    assert "weak" in rev and "MARKER-DOSSIER" in rev
    state = State.load(sd)
    ref = next(p for p in state.catalogue if p.get("refined_from") == "orig")
    assert ref["slug"] == "orig-refined" and ref["score"] == 7.0
    assert ref["plan_path"] == "refinements/orig/v1.json"
    assert load_plan(sd, ref)["name"] == "Pivot A"
    assert state.agents[0].refine_bonus == 7.0
    # rerun is a no-op (seed done; catalogue entry not duplicated)
    results, ok = refine(sd, tmp_path / "o", top=1, llm=MockBackend(responder=None),
                         log=lambda *_: None)
    assert ok and len([p for p in State.load(sd).catalogue if p.get("refined_from")]) == 1


def test_refine_resumes_after_call_budget(tmp_path):
    sd, refine = _refine_state(tmp_path)
    scores = [5] * 3 + [6] * 3 + [7] * 3
    # v0 = 4 calls; budget 6 stops mid-way through v1
    llm = MockBackend(responder=refine_responder(scores, ["A", "B"], []), max_calls=6)
    results, ok = refine(sd, tmp_path / "o", top=1, iterations=1, llm=llm,
                         log=lambda *_: None)
    assert not ok and (sd / "refinements" / "orig" / "v0.json").exists()
    llm = MockBackend(responder=refine_responder([6] * 3, ["A"], []))
    results, ok = refine(sd, tmp_path / "o", top=1, iterations=1, llm=llm,
                         log=lambda *_: None)
    assert ok and [st["score"] for st in results[0]["steps"]] == [5.0, 6.0]


# --- research-first (scouted) ventures ---------------------------------------

def scout_responder(verdicts, judge=6, seen=None):
    """Scout -> a gap; GAP CHECKER -> next verdict from `verdicts`; plan -> venture;
    MARKET RESEARCHER -> DOSSIER; judges -> `judge`."""
    verdicts = iter(verdicts)
    seen = seen if seen is not None else []
    n = {"scout": 0}

    def respond(system, user):
        seen.append((system, user))
        if "Rewrite the following system prompt" in user:
            return user.split('"""')[1].strip() + " +m"
        if "OPPORTUNITY SCOUT" in system:
            n["scout"] += 1
            return json.dumps({"problem": f"GAP-{n['scout']}", "customer": "c",
                               "evidence": [{"what": "w", "url": "https://u.example"}]})
        if "GAP CHECKER" in system:
            v = next(verdicts)
            return json.dumps({"verdict": v, "demand_verified": 7 if v == "open" else 5,
                               "competition_open": 7 if v == "open" else 1,
                               "competitors": [{"name": "RivalX"}], "notes": "NOTE-" + v})
        if "MARKET RESEARCHER" in system:
            return json.dumps(DOSSIER)
        if "VENTURE JUDGE" in system:
            keys = re.findall(r'"(\w+)": <0-10>', user)
            out = {"criteria": {k: judge for k in keys}, "compliant": True, "issues": []}
            if '"business_model"' in user:
                out.update(business_model="saas tool", segment="developers")
            return json.dumps(out)
        v = good_venture(seed=len(seen))
        v["gap_check"] = {"verdict": "FORGED"}   # agents can't overwrite the check
        return json.dumps(v)
    return respond


def test_scouted_open_gap_flows_to_plan_and_judges():
    from hustle.tasks.scouted_venture import ScoutedVentureTask
    seen = []
    task = ScoutedVentureTask(Config(min_words=100))
    att = task.attempt(MockBackend(responder=scout_responder(["open"], seen=seen)),
                       "HARNESS-X", {"catalogue": []})
    systems = [s for s, _ in seen]
    assert sum("OPPORTUNITY SCOUT" in s for s in systems) == 1      # no retry
    assert any(s.startswith("HARNESS-X") and "OPPORTUNITY SCOUT" in s for s in systems)
    plan_prompt = next(u for s, u in seen if s == "HARNESS-X")
    assert "GAP-1" in plan_prompt and "NOTE-open" in plan_prompt
    assert any("MARKET RESEARCHER" in s for s in systems)            # research always on
    assert att.artifact["opportunity"]["problem"] == "GAP-1"
    assert att.artifact["gap_check"]["verdict"] == "open"           # not FORGED
    judge_prompts = [u for s, u in seen if "VENTURE JUDGE" in s]
    assert all("GAP-1" in u and "MARKER-DOSSIER" in u for u in judge_prompts)
    assert att.compliant and att.score == 6


def test_scouted_served_gap_retries_once_and_keeps_better():
    from hustle.tasks.scouted_venture import ScoutedVentureTask
    seen = []
    task = ScoutedVentureTask(Config(min_words=100))
    att = task.attempt(MockBackend(responder=scout_responder(["served", "open"], seen=seen)),
                       "H", {"catalogue": []})
    scouts = [u for s, u in seen if "OPPORTUNITY SCOUT" in s]
    assert len(scouts) == 2 and "NOTE-served" in scouts[1] and "RivalX" in scouts[1]
    assert att.artifact["opportunity"]["problem"] == "GAP-2"
    # both weak: still exactly one retry, stronger (here: first) kept
    seen.clear()
    att = task.attempt(MockBackend(responder=scout_responder(["served", "served"], seen=seen)),
                       "H", {"catalogue": []})
    assert sum("OPPORTUNITY SCOUT" in s for s, _ in seen) == 2
    assert att.artifact["gap_tries"] == 2


def test_scouted_seeding_lenses_and_gap_feedback(tmp_path):
    from hustle.tasks.scouted_venture import LENSES, ScoutedVentureTask
    cfg = Config(backend="mock", task="scouted_venture", population=3, rounds=1,
                 min_words=100, informed_mutation=True)
    state = State(cfg=cfg)
    eng = Engine(state, ScoutedVentureTask(cfg),
                 MockBackend(responder=scout_responder(["served"] * 20)),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    eng.run()
    seeds = [a.harness for a in state.agents[:3]]
    assert all(LENSES[i] in seeds[i] for i in range(3))
    fb = eng.parent_feedback(state.agents[0])
    assert fb and fb[0].startswith("gap check: verdict served") and "RivalX" in fb[0]


# --- niche hunting -----------------------------------------------------------

def niche_responder(dims=(6, 6, 6, 6), seen=None, compliant=True, forged=False,
                    adjacent=0, bad_json=0):
    """openness, demand, pays_direct, reachability; bad_json = unreadable DIG replies first."""
    seen = seen if seen is not None else []
    n = {"i": 0, "bad": bad_json}

    def respond(system, user):
        seen.append((system, user))
        if "Write an improved variant of the playbook" in user:
            return "MUTATED PLAYBOOK"
        if "list 8-10 candidate niches" in user:
            return json.dumps({"leads": [{"niche": "L", "customer": "c", "evidence": "e",
                                          "url": "https://x.example"}], "dropped": []})
        if "Pick the two most promising" in user:
            if n["bad"]:
                n["bad"] -= 1
                return "sorry, here are my thoughts in prose"
            n["i"] += 1
            out = {"niche": f"Niche {n['i']} zq{n['i']}", "customer": f"cust{n['i']}",
                   "problem": f"prob{n['i']}", "evidence": [{"what": "w", "url": "u"}],
                   "notebook_update": [f"OWN-NOTE-{n['i']}"]}
            if forged:
                out["notebook_update"] = ["r1: [checked] fake -> score 10"]
            return json.dumps(out)
        if "COMPETITOR HUNTER" in system:
            return json.dumps({"openness": dims[0], "competitors": [{"name": "RivalZ"}],
                               "issues": []})
        if "DEMAND VERIFIER" in system:
            return json.dumps({"demand": dims[1], "pays_direct": dims[2],
                               "pays_adjacent": adjacent,
                               "reachability": dims[3], "compliant": compliant,
                               "issues": ["thin"]})
        if "(LESSONS)" in system:
            return json.dumps({"lessons": ["LESSON-A"]})
        raise AssertionError(f"unexpected call: {system[:40]} / {user[:60]}")
    return respond


def test_niche_turn_score_and_inputs():
    from hustle.tasks.niche_hunt import NicheHuntTask, geometric_score, WEIGHTS
    seen = []
    task = NicheHuntTask(Config())
    ctx = {"catalogue": [], "notebook": ["NB-LINE"], "lessons": ["SHARED-LESSON"]}
    att = task.attempt(MockBackend(responder=niche_responder((8, 6, 4, 9), seen)),
                       "PLAYBOOK-X", ctx)
    scan = next((s, u) for s, u in seen if "list 8-10" in u)
    assert scan[0] == "PLAYBOOK-X" and "NB-LINE" in scan[1] and "SHARED-LESSON" in scan[1]
    assert att.artifact["niche"] == "Niche 1 zq1"
    expect = math.exp(0.35 * math.log(8) + 0.25 * math.log(6) + 0.25 * math.log(4)
                      + 0.15 * math.log(9))
    assert att.score == round(expect, 2) and att.compliant
    assert geometric_score({k: (0 if k == "demand" else 9) for k in WEIGHTS}) == 0
    # novelty penalty against an identical earlier niche
    fp = sorted(task.fingerprint({"niche": "Niche 1 zq1", "customer": "cust1",
                                  "problem": "prob1"}))
    att2 = task.attempt(MockBackend(responder=niche_responder((8, 6, 4, 9), [])), "P",
                        {"catalogue": [{"title": "x", "fingerprint": fp}]})
    assert att2.breakdown["novelty_penalty"] > 0 and att2.score < att.score
    # verifier says non-compliant -> fined
    bad = task.attempt(MockBackend(responder=niche_responder(compliant=False)), "P",
                       {"catalogue": []})
    assert not bad.compliant and bad.profit == -Config().compliance_fine


def test_niche_notebook_inheritance_lessons_and_mutation(tmp_path):
    from hustle.tasks.niche_hunt import NicheHuntTask
    seen = []
    cfg = Config(backend="mock", task="niche_hunt", population=2, rounds=2,
                 starting_balance=10, burn_in_tasks=0)
    state = State(cfg=cfg)
    eng = Engine(state, NicheHuntTask(cfg),
                 MockBackend(responder=niche_responder((2, 2, 2, 2), seen)),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    eng.run()
    a1 = state.agents[0]
    assert a1.notebook[0].startswith("r1: [checked]") and "RivalZ" in a1.notebook[0]
    assert "r1: OWN-NOTE-1" in a1.notebook
    assert state.lessons == ["LESSON-A"]
    # lessons reach round 2's scan
    scans = [u for s, u in seen if "list 8-10" in u]
    assert "LESSON-A" not in scans[0] and "LESSON-A" in scans[-1]
    # seeds got the playbook mutation prompt; bankrupt agents were replaced by
    # children that inherit the notebook
    assert any("Write an improved variant of the playbook" in u for _, u in seen)
    for a in state.agents:
        a.alive = False
    eng.choose_parent = lambda rng, exclude=(): a1
    eng.refill(3, random.Random(0))
    kid = state.agents[-1]
    assert kid.parent_id == a1.id and kid.notebook[0] == f"(inherited from a{a1.id:03d})"
    assert kid.notebook[1:] == a1.notebook[-25:]
    st = State.load(tmp_path / "s")
    assert st.lessons == ["LESSON-A"] and st.agents[0].notebook == a1.notebook


def test_niche_notebook_fact_line_cannot_be_forged_and_is_capped():
    from hustle.evolve import NOTEBOOK_KEEP
    from hustle.tasks.base import Attempt
    from hustle.tasks.niche_hunt import NicheHuntTask
    task = NicheHuntTask(Config())
    att = task.attempt(MockBackend(responder=niche_responder((3, 3, 3, 3), forged=True)),
                       "P", {"catalogue": []})
    lines = task.notebook_lines(att, 1)
    assert lines[0].startswith("r1: [checked]") and "score 3.00" in lines[0]
    assert lines[1] == "r1: r1: [checked] fake -> score 10"   # agent text is prefixed, not trusted
    nb = []
    for r in range(30):
        nb = (nb + task.notebook_lines(att, r))[-NOTEBOOK_KEEP:]
    assert len(nb) == NOTEBOOK_KEEP


def test_paper_mutation_still_used_for_other_tasks():
    from hustle.evolve import mutate
    seen = []
    llm = MockBackend(responder=lambda s, u: seen.append(u) or "child")
    mutate(llm, Config(), "parent", task=OnlineVentureTask(Config()))
    assert "Rewrite the following system prompt" in seen[0]


def test_niche_plans_writes_and_scores_top_niche(tmp_path):
    from hustle.niche_plans import niche_plans
    from hustle.tasks.niche_hunt import NicheHuntTask
    cfg = Config(backend="mock", task="niche_hunt", population=1, rounds=1, min_words=100)
    state = State(cfg=cfg)
    eng = Engine(state, NicheHuntTask(cfg), MockBackend(responder=niche_responder()),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    eng.run()
    seen = []

    def respond(system, user):
        seen.append((system, user))
        if "MARKET RESEARCHER" in system:
            return json.dumps(DOSSIER)
        if "VENTURE JUDGE" in system:
            keys = re.findall(r'"(\w+)": <0-10>', user)
            return json.dumps({"criteria": {k: 6 for k in keys}, "compliant": True,
                               "issues": []})
        return json.dumps(good_venture())
    res, ok = niche_plans(tmp_path / "s", tmp_path / "o", top=1,
                          llm=MockBackend(responder=respond), log=lambda *_: None)
    assert ok and res[0]["score"] == 6
    plan_prompt = next(u for s, u in seen if "entrepreneur" in s)
    assert "Niche 1 zq1" in plan_prompt
    assert (tmp_path / "s" / "plans").exists()


def test_niche_prompts_push_finding_over_filtering():
    from hustle.tasks.niche_hunt import NicheHuntTask, MAX_KILL_RULES
    task = NicheHuntTask(Config())
    m = task.mutation_prompt("PB", ["f"], ["n"])
    assert f"at most {MAX_KILL_RULES} rules" in m and "NEW source" in m
    seen = []
    task.attempt(MockBackend(responder=niche_responder(seen=seen)), "P", {"catalogue": []})
    dig = next(u for _, u in seen if "Pick the two most promising" in u)
    assert "Never answer \"no pick\"" in dig
    # lessons prompt lists the best niche first and asks for balance
    from hustle.tasks.base import Attempt
    lo = Attempt({"niche": "LOW"}, 2.0, True, 0, {"checks": {"dims": {}}})
    hi = Attempt({"niche": "HIGH"}, 7.0, True, 0, {"checks": {"dims": {}}})
    seen.clear()
    llm = MockBackend(responder=lambda s, u: seen.append(u) or '{"lessons": ["x"]}')
    assert task.after_round(llm, [(1, lo), (2, hi)], []) == ["x"]
    assert seen[0].index("HIGH") < seen[0].index("LOW") and "FINDING lessons" in seen[0]


def test_niche_willingness_to_pay_needs_visible_payment_evidence():
    from hustle.tasks.niche_hunt import NicheHuntTask
    seen = []
    task = NicheHuntTask(Config())
    att = task.attempt(MockBackend(responder=niche_responder(seen=seen)), "P", {"catalogue": []})
    dig = next(u for _, u in seen if "Pick the two most promising" in u)
    ver = next(u for s, u in seen if "DEMAND VERIFIER" in s)
    assert "payment_evidence" in dig and "VISIBLE PAYMENT" in dig
    assert "payment_evidence_confirmed" in ver and "0-2: no confirmed payment evidence" in ver
    assert att.breakdown["checks"]["payment_confirmed"] == []
    assert "0 confirmed payment proofs" in task.notebook_lines(att, 1)[0]


def test_niche_ancestors_get_distinct_territories_and_children_get_fresh_ones():
    from hustle.tasks.niche_hunt import NicheHuntTask, TERRITORIES, territory_of
    task = NicheHuntTask(Config())
    seeds = task.ancestors(6)
    terrs = [territory_of(h) for h in seeds]
    assert len(set(terrs)) == 6 and all(t in TERRITORIES for t in terrs)
    child = task.assign_territory(seeds[0] + "\n- new tactic", seeds[:5], seeds)
    assert territory_of(child) not in terrs[:5] and "- new tactic" in child
    assert child.count("TERRITORY:") == 1
    # a harness that lost the line gets one back
    fixed = task.assign_territory("Opening line.\n\nPLAYBOOK\n- x", [], [])
    assert territory_of(fixed) == TERRITORIES[0] and "PLAYBOOK" in fixed


def test_niche_mutation_prompt_keeps_territory_and_lessons_require_spread():
    from hustle.tasks.niche_hunt import NicheHuntTask, LESSONS_TEMPLATE
    task = NicheHuntTask(Config())
    p = task.mutation_prompt(task.ancestors(1)[0], [], [])
    assert "TERRITORY line exactly as given" in p and "TERRITORY:" in p
    assert "more than 2 lessons" in LESSONS_TEMPLATE and "at least 4 different kinds" in LESSONS_TEMPLATE


def test_refill_spreads_parents_and_caps_living_children(tmp_path):
    from hustle.tasks.niche_hunt import NicheHuntTask, territory_of
    cfg = Config(backend="mock", task="niche_hunt", population=6, rounds=1,
                 burn_in_tasks=0, parent_top_k=3)
    state = State(cfg=cfg)
    task = NicheHuntTask(cfg)
    eng = Engine(state, task, MockBackend(responder=niche_responder()),
                 tmp_path / "s", tmp_path / "o", log=lambda *_: None)
    rng = random.Random(0)
    eng.refill(0, rng)
    founders = list(state.living)
    assert len({territory_of(a.harness) for a in founders}) == 6
    for a, f in zip(founders, [9, 8, 7, 1, 1, 1]):      # three strong, three to replace
        a.balance = f
        a.history = [{"round": 1, "score": f, "profit": f}]
    for a in founders[3:]:
        a.alive = False
    eng.refill(2, rng)
    kids = [a for a in state.living if a.birth_round == 2]
    assert len(kids) == 3 and len({k.parent_id for k in kids}) == 3
    assert len({territory_of(a.harness) for a in state.living}) == 6
    # with only one possible parent the population still refills, capped parents fall back
    assert all(eng.living_children(a.id) <= cfg.max_children_alive for a in founders)


def test_niche_adjacent_payment_counts_but_is_capped():
    from hustle.tasks.niche_hunt import NicheHuntTask, willingness, ADJACENT_CAP
    assert willingness(2, 9) == ADJACENT_CAP == 6.5
    assert willingness(7, 3) == 7 and willingness(3, 5) == 5
    task = NicheHuntTask(Config())
    att = task.attempt(MockBackend(responder=niche_responder((7, 6, 2, 7), adjacent=6)),
                       "P", {"catalogue": []})
    d = att.breakdown["checks"]
    assert d["dims"]["willingness_to_pay"] == 6 and d["pay_detail"]["pays_direct"] == 2
    assert "(adj)" in task.describe(att) and "(adj)" in task.notebook_lines(att, 1)[0]
    direct = task.attempt(MockBackend(responder=niche_responder((7, 6, 6, 7))), "P",
                          {"catalogue": []})
    assert "(adj)" not in task.describe(direct)


def test_niche_dig_retries_once_on_unreadable_reply():
    from hustle.tasks.niche_hunt import NicheHuntTask
    seen = []
    task = NicheHuntTask(Config())
    att = task.attempt(MockBackend(responder=niche_responder(seen=seen, bad_json=1)), "P",
                       {"catalogue": []})
    digs = [u for _, u in seen if "Pick the two most promising" in u]
    assert len(digs) == 2 and "could not be read" in digs[1]
    assert att.artifact and att.compliant and att.score > 0
