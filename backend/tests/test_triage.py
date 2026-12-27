import pytest

from app.triage import can_assess, detail_floors, likely_illnesses, urgency

SEVERITIES = {1: 1, 2: 2, 3: 4}


@pytest.mark.parametrize(
    "answers, expected",
    [
        ({1: "yes"}, "self_care"),
        ({2: "yes"}, "few_days"),
        ({3: "yes"}, "emergency"),
        ({1: "yes", 3: "unsure"}, "same_day"),
        ({1: "yes", 3: "no"}, "self_care"),
    ],
)
def test_urgency_from_answers(answers, expected):
    assert urgency(SEVERITIES, answers, True) == expected


def test_no_likely_illness_is_never_self_care():
    assert urgency(SEVERITIES, {1: "yes"}, False) == "same_day"


def test_floors_raise_but_never_lower():
    assert urgency(SEVERITIES, {1: "yes"}, True, [None, 4]) == "emergency"
    assert urgency(SEVERITIES, {3: "yes"}, True, [1]) == "emergency"


@pytest.mark.parametrize(
    "detail, expected",
    [
        ((None, None), "self_care"),
        (("today", "mild"), "self_care"),
        (("over_week", None), "few_days"),
        ((None, "severe"), "same_day"),
        (("over_week", "severe"), "same_day"),
    ],
)
def test_detail_rules(detail, expected):
    assert urgency(SEVERITIES, {1: "yes"}, True, detail_floors([detail])) == expected


def test_likely_illnesses_need_a_share_and_a_reported_symptom():
    links = {1: {1: 0.9}, 2: {2: 0.9}, 3: {1: 0.5}}
    post = {1: 0.5, 2: 0.45, 3: 0.05}
    assert likely_illnesses(links, post, {1: "yes"}) == [1]


def test_cannot_assess_when_most_symptoms_are_unexplained():
    links = {1: {1: 0.9}}
    assert can_assess(links, [1], {1: "yes", 2: "yes"})
    assert not can_assess(links, [1], {1: "yes", 2: "yes", 3: "yes"})
    assert not can_assess(links, [], {1: "yes"})