from .scoring import RED_FLAG_SEVERITY

LEVELS = ("self_care", "few_days", "same_day", "emergency")
MAX_LIKELY = 3
MIN_SHARE = 0.1
MIN_COVERED = 0.5
# Placeholder rules until a doctor approves them
SEVERE_FLOOR = LEVELS.index("same_day") + 1
LONG_FLOOR = LEVELS.index("few_days") + 1


def detail_floors(details):
    floors = []
    for duration, intensity in details:
        if intensity == "severe":
            floors.append(SEVERE_FLOOR)
        if duration == "over_week":
            floors.append(LONG_FLOOR)
    return floors


def urgency(severities, answers, has_likely, floors=()):
    level = max((severities[s] for s, a in answers.items() if a == "yes"), default=1)
    unsure_red_flag = any(
        a == "unsure" and severities[s] >= RED_FLAG_SEVERITY for s, a in answers.items()
    )
    if unsure_red_flag or not has_likely:
        level = max(level, LEVELS.index("same_day") + 1)
    level = max([level, *(f for f in floors if f)])
    return LEVELS[level - 1]


def can_assess(links, likely, answers):
    present = {s for s, a in answers.items() if a == "yes"}
    covered = {s for i in likely for s in present & links[i].keys()}
    return bool(likely) and len(covered) >= MIN_COVERED * len(present)


def likely_illnesses(links, post, answers):
    present = {s for s, a in answers.items() if a == "yes"}
    ranked = sorted(post, key=lambda i: (-post[i], i))
    return [i for i in ranked if post[i] >= MIN_SHARE and present & links[i].keys()][:MAX_LIKELY]