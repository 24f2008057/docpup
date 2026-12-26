import math

# Chance assumed for a symptom an illness doesn't list, so one odd answer doesn't rule it out
LEAK = 0.02
MAX_QUESTIONS = 12
RED_FLAG_QUESTIONS = 3
RED_FLAG_SEVERITY = 4
CONFIDENT = 0.85
MIN_GAIN = 0.001
# Illnesses below this share are skipped when choosing questions, to keep it fast
IGNORE_BELOW = 1e-4


def _p(links, illness_id, symptom_id):
    weight = links[illness_id].get(symptom_id, LEAK)
    return min(max(weight, LEAK), 1 - LEAK)


def posteriors(links, answers):
    """Share of belief for each illness, given yes/no answers. 'unsure' adds no evidence."""
    if not links:
        return {}
    scores = {}
    for illness_id in links:
        total = 0.0
        for symptom_id, answer in answers.items():
            if answer == "unsure":
                continue
            p = _p(links, illness_id, symptom_id)
            total += math.log(p if answer == "yes" else 1 - p)
        scores[illness_id] = total
    best = max(scores.values())
    weights = {i: math.exp(s - best) for i, s in scores.items()}
    norm = sum(weights.values())
    return {i: w / norm for i, w in weights.items()}


def _entropy(values):
    return -sum(v * math.log2(v) for v in values if v > 0)


def _information_gain(links, post, symptom_id):
    p_yes = sum(share * _p(links, i, symptom_id) for i, share in post.items())
    expected = 0.0
    for prob, says_yes in ((p_yes, True), (1 - p_yes, False)):
        if prob <= 0:
            continue
        after = []
        for i, share in post.items():
            p = _p(links, i, symptom_id)
            after.append(share * (p if says_yes else 1 - p) / prob)
        expected += prob * _entropy(after)
    return _entropy(post.values()) - expected


def next_symptom(links, severities, answers, asked_count):
    """Pick the next question, or None when the assessment should finish."""
    post = posteriors(links, answers)
    unasked = [s for s in severities if s not in answers]
    if asked_count >= MAX_QUESTIONS or not unasked or not post:
        return None

    red_flags_asked = sum(
        1 for s, a in answers.items() if severities[s] >= RED_FLAG_SEVERITY
    )
    # Red flags the patient picked themselves also count, so they aren't asked about again
    if red_flags_asked < RED_FLAG_QUESTIONS:
        flags = [s for s in unasked if severities[s] >= RED_FLAG_SEVERITY]
        if flags:
            relevance = lambda s: sum(share * links[i].get(s, 0) for i, share in post.items())
            return max(flags, key=lambda s: (relevance(s), -s))

    if max(post.values()) >= CONFIDENT:
        return None

    active = {i: p for i, p in post.items() if p >= IGNORE_BELOW}
    norm = sum(active.values())
    active = {i: p / norm for i, p in active.items()}

    best, best_gain = None, MIN_GAIN
    for symptom_id in unasked:
        gain = _information_gain(links, active, symptom_id)
        if gain > best_gain:
            best, best_gain = symptom_id, gain
    return best