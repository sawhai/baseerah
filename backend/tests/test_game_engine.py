from app.services.game_engine import apply_trap, remaining_options, score_answer


def test_correct_answer_awards_points():
    assert score_answer(answer="A", correct_answer="a", points=200, double_used=False).points_delta == 200


def test_wrong_double_answer_loses_double_points():
    result = score_answer(answer="wrong", correct_answer="right", points=300, double_used=True)
    assert result.points_delta == -600
    assert result.correct is False


def test_fifty_fifty_keeps_correct_and_one_incorrect_option():
    assert remaining_options(["A", "B", "C", "D"], "C") == ["C", "A"]


def test_trap_deducts_points_and_can_skip_turn():
    assert apply_trap(team_score=500, points=200, skip_turn=True) == (300, True)
