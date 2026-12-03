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
from .package import package_product, slugify, write_index
from .tasks.digital_product import fingerprint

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
    task: str = "digital_product"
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
    mutation_temperature: float = 1.0
    gen_temperature: float = 1.0

    # Market rule: revenue = revenue_per_point * score, minus rent each round.
    # With these numbers a 5/10 product breaks even; a rule-breaking product
    # costs more than the starting balance, so its strategy dies immediately.
    revenue_per_point: float = 20.0
    rent_per_round: float = 100.0
    compliance_fine: float = 400.0

    # Real sales: each $1 of real revenue counts as this many balance units.
    sales_weight: float = 50.0

    # Task details.
    min_words: int = 600
    novelty_threshold: float = 0.35
    package_threshold: float = 7.0
    niche_hint: str = ""

    max_calls: int | None = 300


class Agent:
    def __init__(self, id, harness, parent_id, birth_round, balance,
                 alive=True, history=None, real_revenue=0.0):
        self.id = id
        self.harness = harness
        self.parent_id = parent_id
        self.birth_round = birth_round
        self.balance = balance
        self.alive = alive
        self.history = history or []
        self.real_revenue = real_revenue

    @property
    def n_tasks(self):
        return len(self.history)

    def fitness(self, sales_weight):
        """Mean profit per attempt, plus real sales spread over attempts."""
        if not self.history:
            return 0.0
        proxy = sum(h["profit"] for h in self.history) / len(self.history)
        return proxy + sales_weight * self.real_revenue / len(self.history)

    def did_round(self, r):
        return any(h["round"] == r for h in self.history)

    def to_dict(self):
        return dict(id=self.id, harness=self.harness, parent_id=self.parent_id,
                    birth_round=self.birth_round, balance=self.balance,
                    alive=self.alive, history=self.history,
                    real_revenue=self.real_revenue)


@dataclass
class State:
    cfg: Config
    agents: list = field(default_factory=list)
    catalogue: list = field(default_factory=list)   # every compliant product
    round_done: int = 0
    next_id: int = 1
    calls_total: int = 0
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # -- persistence ------------------------------------------------------
    def save(self, state_dir):
        p = Path(state_dir) / "state.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "cfg": asdict(self.cfg), "agents": [a.to_dict() for a in self.agents],
            "catalogue": self.catalogue, "round_done": self.round_done,
            "next_id": self.next_id, "calls_total": self.calls_total,
            "created": self.created}, indent=1))
        tmp.replace(p)

    @classmethod
    def load(cls, state_dir):
        d = json.loads((Path(state_dir) / "state.json").read_text())
        known = {f.name for f in fields(Config)}
        cfg = Config(**{k: v for k, v in d["cfg"].items() if k in known})
        s = cls(cfg=cfg, catalogue=d["catalogue"], round_done=d["round_done"],
                next_id=d["next_id"], calls_total=d.get("calls_total", 0),
                created=d.get("created", ""))
        s.agents = [Agent(**a) for a in d["agents"]]
        return s

    @property
    def living(self):
        return [a for a in self.agents if a.alive]


def mutate(llm, cfg, parent_harness):
    text = llm.complete("", MUTATION_PROMPT_TEMPLATE.format(parent=parent_harness),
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

    def new_agent(self, harness, parent_id, birth_round):
        a = Agent(self.s.next_id, harness, parent_id, birth_round,
                  self.s.cfg.starting_balance)
        self.s.next_id += 1
        self.s.agents.append(a)
        (self.state_dir / "harnesses" / f"agent_{a.id:03d}.txt").write_text(harness)
        self._checkpoint()
        return a

    def choose_parent(self, rng):
        cfg = self.s.cfg
        pool = sorted((a for a in self.s.agents
                       if (a.alive or a.real_revenue > 0) and a.n_tasks >= cfg.burn_in_tasks),
                      key=lambda a: a.fitness(cfg.sales_weight), reverse=True)
        return rng.choice(pool[:cfg.parent_top_k]) if pool else None

    def refill(self, birth_round, rng):
        cfg = self.s.cfg
        while len(self.s.living) < cfg.population:
            parent = self.choose_parent(rng)
            harness = parent.harness if parent else self.task.ancestor
            child = self.new_agent(mutate(self.llm, cfg, harness),
                                   parent.id if parent else None, birth_round)
            self.log(f"  ++ a{child.id:03d} from {('a%03d' % parent.id) if parent else 'ancestor'}: "
                     f"\"{' '.join(child.harness.split())[:70]}...\"")

    def run_round(self, r):
        cfg = self.s.cfg
        rng = random.Random(f"{cfg.seed}-{r}")
        if not self.s.living:
            self.log("  population collapsed; reseeding")
            self.refill(r - 1, rng)

        todo = [a for a in self.s.living if a.birth_round < r and not a.did_round(r)]
        self.log(f"\n=== ROUND {r}/{cfg.rounds}  living={len(self.s.living)}  "
                 f"to attempt={len(todo)} ===")
        for agent in todo:
            ctx = {"catalogue": self.s.catalogue, "round": r}
            att = self.task.attempt(self.llm, agent.harness, ctx)
            agent.balance += att.profit
            product = att.artifact or {}
            slug = None
            if att.compliant and product:
                slug = slugify(product.get("title", f"product-r{r}-a{agent.id}"),
                               {p["slug"] for p in self.s.catalogue})
                entry = {"slug": slug, "title": product.get("title", ""),
                         "agent_id": agent.id, "round": r, "score": att.score,
                         "price_usd": product.get("price_usd"),
                         "fingerprint": sorted(fingerprint(product)),
                         "packaged": False, "sales_usd": 0.0}
                if att.score >= cfg.package_threshold:
                    package_product(self.out_dir, slug, product, att, agent.id, r)
                    entry["packaged"] = True
                self.s.catalogue.append(entry)
            agent.history.append({"round": r, "score": att.score,
                                  "compliant": att.compliant, "profit": att.profit,
                                  "slug": slug})
            (self.state_dir / "transcripts" / f"r{r:03d}_a{agent.id:03d}.json").write_text(
                json.dumps({"harness": agent.harness, "product": att.artifact,
                            "score": att.score, "profit": att.profit,
                            "breakdown": att.breakdown}, indent=1))
            mark = "PKG " if slug and att.score >= cfg.package_threshold else (
                "ok  " if att.compliant else "FAIL")
            self.log(f"  a{agent.id:03d} {mark} score={att.score:4.1f} "
                     f"profit={att.profit:+6.0f} bal={agent.balance:+7.0f}  "
                     f"{(product.get('title') or '')[:50]}")
            if not att.compliant:
                self.log(f"        issues: {'; '.join(map(str, att.breakdown.get('issues', [])))[:150]}")
            self._checkpoint()

        for agent in self.s.living:
            if agent.balance < 0:
                agent.alive = False
                self.log(f"  -- BANKRUPT a{agent.id:03d} "
                         f"(fitness={agent.fitness(cfg.sales_weight):+.0f})")
        self.refill(r, rng)
        self.s.round_done = r
        self._checkpoint()
        write_index(self.out_dir, self.s.catalogue)

    def run(self):
        cfg = self.s.cfg
        try:
            if not self.s.agents:
                self.log(f"Seeding {cfg.population} agents from the ancestor strategy")
                rng = random.Random(f"{cfg.seed}-0")
                self.refill(0, rng)
            for r in range(self.s.round_done + 1, cfg.rounds + 1):
                self.run_round(r)
        except StopRun as e:
            self._checkpoint()
            write_index(self.out_dir, self.s.catalogue)
            self.log(f"\nStopped: {e}. Progress saved; run again with --resume "
                     "(raise --max-calls, or wait for your usage limit to reset).")
            return False
        self.log(f"\nDone: {self.s.round_done} rounds, "
                 f"{sum(p['packaged'] for p in self.s.catalogue)} products ready in {self.out_dir}/ready/")
        return True
