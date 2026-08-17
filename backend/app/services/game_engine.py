from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreResult:
    points_delta: int
    correct: bool
    double_used: bool


def normalize_answer(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def score_answer(*, answer: str, correct_answer: str, points: int, double_used: bool, trap_triggered: bool = False) -> ScoreResult:
    """Pure scoring rule: a wrong doubled answer loses the doubled value."""
    correct = normalize_answer(answer) == normalize_answer(correct_answer)
    multiplier = 2 if double_used else 1
    if trap_triggered:
        return ScoreResult(points_delta=-points, correct=False, double_used=double_used)
    return ScoreResult(points_delta=points * multiplier if correct else -(points * multiplier if double_used else 0), correct=correct, double_used=double_used)


def remaining_options(options: list[str] | None, correct_answer: str) -> list[str] | None:
    if not options or len(options) < 3:
        return options
    incorrect = [option for option in options if normalize_answer(option) != normalize_answer(correct_answer)]
    return [correct_answer, *incorrect[:1]]


def apply_trap(*, team_score: int, points: int, skip_turn: bool = False) -> tuple[int, bool]:
    return team_score - points, skip_turn
