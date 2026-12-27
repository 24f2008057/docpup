import pytest

from app.scoring import MAX_QUESTIONS, next_symptom, posteriors

LINKS = {1: {1: 0.9, 2: 0.1}, 2: {1: 0.1, 2: 0.9}}
SEVERITIES = {1: 1, 2: 1, 3: 4}


def test_shares_follow_the_answers_and_add_to_one():
    post = posteriors(LINKS, {1: "yes"})
    assert post[1] > post[2]
    assert sum(post.values()) == pytest.approx(1)


def test_unsure_adds_no_evidence():
    assert posteriors(LINKS, {1: "unsure"}) == pytest.approx({1: 0.5, 2: 0.5})


def test_red_flags_are_asked_first():
    assert next_symptom(LINKS, SEVERITIES, {1: "yes"}, 0) == 3


def test_red_flags_are_asked_even_when_already_confident():
    assert next_symptom(LINKS, SEVERITIES, {1: "yes", 2: "no"}, 1) == 3


def test_stops_at_the_question_limit():
    assert next_symptom(LINKS, SEVERITIES, {1: "yes"}, MAX_QUESTIONS) is None
