import json
from pathlib import Path


SEED_DIR = Path(__file__).parents[2] / "seed_data"
QUESTION_FILES = ("questions_batch_01.json", "questions_batch_02.json", "questions_batch_03_board_fill.json")
FORBIDDEN_PROMPT_PHRASES = ("بحسب المصدر", "وفق المصدر", "يذكر المصدر", "المصدر المذكور", "المعلومات الموثقة بالمصدر")
FORBIDDEN_ENGLISH_SOURCE_PHRASES = ("according to the cited", "cited source", "cited ruling")
DIFFICULTY_RULES = {
    100: ("easy", "7-10"),
    200: ("easy", "7-10"),
    300: ("medium", "11-14"),
    400: ("medium", "11-14"),
    500: ("hard", "15+"),
    600: ("hard", "15+"),
}


def test_review_questions_are_clear_multiple_choice_prompts():
    questions = []
    for filename in QUESTION_FILES:
        questions.extend(json.loads((SEED_DIR / filename).read_text(encoding="utf-8")))

    assert len(questions) == 38
    for question in questions:
        assert question["type"] == "multiple_choice"
        assert len(question["options"]) == 4
        assert len(set(question["options"])) == 4
        assert question["correct_answer"] in question["options"]
        assert question["source"].startswith(("Quran ", "Al-Islam.org", "Office of Sayyid"))
        assert not any(phrase in question["text_ar"] for phrase in FORBIDDEN_PROMPT_PHRASES)
        assert not any(phrase in question["text_en"].lower() for phrase in FORBIDDEN_ENGLISH_SOURCE_PHRASES)
        assert (question["difficulty"], question["age_group"]) == DIFFICULTY_RULES[question["points"]]


def test_each_category_can_fill_every_board_score():
    questions = []
    for filename in QUESTION_FILES:
        questions.extend(json.loads((SEED_DIR / filename).read_text(encoding="utf-8")))

    board_scores = {100, 200, 300, 400, 500, 600}
    categories = {question["category_name_ar"] for question in questions}
    for category in categories:
        category_scores = {question["points"] for question in questions if question["category_name_ar"] == category}
        assert board_scores <= category_scores
