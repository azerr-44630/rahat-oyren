"""Expected-utility decisions with an explicit abstention option."""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class ActionOption:
    action: str
    probability_of_success: float
    reward_if_success: float
    cost_if_failure: float

    def __post_init__(self) -> None:
        if not self.action.strip():
            raise ValueError("action boş ola bilməz")
        if not math.isfinite(self.probability_of_success) or not 0 <= self.probability_of_success <= 1:
            raise ValueError("probability_of_success 0–1 aralığında olmalıdır")
        if not math.isfinite(self.reward_if_success) or self.reward_if_success < 0:
            raise ValueError("reward_if_success mənfi ola bilməz")
        if not math.isfinite(self.cost_if_failure) or self.cost_if_failure < 0:
            raise ValueError("cost_if_failure mənfi ola bilməz")

    @property
    def expected_utility(self) -> float:
        p = self.probability_of_success
        return p * self.reward_if_success - (1 - p) * self.cost_if_failure


@dataclass(frozen=True, slots=True)
class DecisionResult:
    action: str | None
    expected_utility: float
    abstained: bool


def choose_action(
    options: list[ActionOption] | tuple[ActionOption, ...],
    abstain_utility: float = 0.0,
) -> DecisionResult:
    """Choose the highest expected-utility action, or abstain when safer."""
    if not math.isfinite(abstain_utility):
        raise ValueError("abstain_utility sonlu olmalıdır")
    ranked = sorted(options, key=lambda item: (-item.expected_utility, item.action))
    if not ranked or ranked[0].expected_utility <= abstain_utility:
        return DecisionResult(None, abstain_utility, True)
    best = ranked[0]
    return DecisionResult(best.action, best.expected_utility, False)
