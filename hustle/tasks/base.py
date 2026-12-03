"""Task interface: what agents are asked to do and how the market pays them."""

from dataclasses import dataclass, field


@dataclass
class Attempt:
    """One agent's output for one round, plus how it was scored and paid."""
    artifact: dict | None          # what the agent produced (None if unparseable)
    score: float                   # 0-10 quality score after penalties
    compliant: bool                # passed the hard compliance gate
    profit: float                  # balance change this round
    breakdown: dict = field(default_factory=dict)  # judges, penalties, issues


class Task:
    """A market. Subclasses define the ancestor strategy and the three steps."""

    name = "base"
    ancestor = ""
    supports_relative = False   # True: engine may settle profits vs the round median

    def generate(self, llm, harness, ctx) -> dict | None:
        raise NotImplementedError

    def score(self, llm, artifact, ctx) -> dict:
        """Return {"score": float, "compliant": bool, ...breakdown}."""
        raise NotImplementedError

    def profit(self, score, compliant) -> float:
        raise NotImplementedError

    # -- hooks the engine uses to catalogue and package accepted artifacts --
    def title(self, artifact) -> str:
        return str(artifact.get("title") or artifact.get("name") or "untitled")

    def price(self, artifact):
        return artifact.get("price_usd")

    def eligible(self, breakdown) -> bool:
        """Whether an accepted artifact may be packaged or built."""
        return True

    def fingerprint(self, artifact) -> set:
        raise NotImplementedError

    def package(self, out_dir, slug, artifact, attempt, agent_id, round_idx):
        raise NotImplementedError

    generate_tries = 2   # an unreadable reply is retried before it is fined

    def attempt(self, llm, harness, ctx) -> Attempt:
        artifact, raws = None, []
        for _ in range(self.generate_tries):
            self.last_raw = None
            artifact = self.generate(llm, harness, ctx)
            if artifact is not None:
                break
            raws.append(self.last_raw or "")
        if artifact is None:
            return Attempt(None, 0.0, False, self.profit(0.0, False), {
                "issues": [f"output was not valid JSON after {self.generate_tries} tries"],
                "raw_replies": [{"length": len(r), "start": r[:1500], "end": r[-1500:]}
                                for r in raws]})
        s = self.score(llm, artifact, ctx)
        return Attempt(artifact, s["score"], s["compliant"],
                       self.profit(s["score"], s["compliant"]), s)
