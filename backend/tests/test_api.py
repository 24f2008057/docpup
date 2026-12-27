from app.database import SessionLocal
from app.models import AssessmentResult, Symptom


def finish(client, state, reply="no"):
    asked = []
    while state["status"] == "asking":
        asked.append(state["question"]["symptom_id"])
        state = client.post(
            f"/api/assessments/{state['assessment_id']}/answers",
            json={"symptom_id": asked[-1], "answer": reply},
        ).json()
    return state["assessment_id"], asked


def assess(client, symptom_ids, reply="no", **body):
    res = client.post("/api/assessments", json={"symptom_ids": symptom_ids, **body})
    assert res.status_code == 201
    assessment_id, asked = finish(client, res.json(), reply)
    return client.get(f"/api/assessments/{assessment_id}/result").json(), asked


def test_search(client):
    names = [s["name"] for s in client.get("/api/symptoms", params={"q": "COUGH"}).json()]
    assert names == ["cough"]


def test_emergency_symptoms_are_asked_and_never_downgraded(client, ids):
    result, asked = assess(client, [ids["runny nose"]])
    assert {ids["chest pain"], ids["difficulty breathing"]} <= set(asked)
    assert len(asked) <= 12

    result, _ = assess(client, [ids["chest pain"]])
    assert result["urgency"] == "emergency"


def test_unsure_about_emergency_symptoms_is_same_day_or_higher(client, ids):
    result, _ = assess(client, [ids["runny nose"]], reply="unsure")
    assert result["urgency"] in ("same_day", "emergency")


def test_details_raise_urgency(client, ids):
    symptom = ids["runny nose"]
    plain, _ = assess(client, [symptom])
    severe, _ = assess(client, [symptom], details=[{"symptom_id": symptom, "intensity": "severe"}])
    assert (plain["urgency"], severe["urgency"]) == ("self_care", "same_day")


def test_seed_results_are_marked_unreviewed(client, ids):
    result, _ = assess(client, [ids["runny nose"]])
    assert result["reviewed"] is False


def test_bad_requests(client, ids):
    cough = ids["cough"]

    def create(body):
        return client.post("/api/assessments", json=body).status_code

    assert create({"symptom_ids": []}) == 422
    assert create({"symptom_ids": [9999]}) == 422
    assert create({"symptom_ids": [cough], "details": [{"symptom_id": 9999}]}) == 422
    assert create({"symptom_ids": [cough], "details": [{"symptom_id": cough}] * 2}) == 422

    state = client.post("/api/assessments", json={"symptom_ids": [cough]}).json()
    url = f"/api/assessments/{state['assessment_id']}"
    assert client.get(f"{url}/result").status_code == 409
    wrong = {"symptom_id": cough, "answer": "no"}
    assert client.post(f"{url}/answers", json=wrong).status_code == 409
    assert client.get("/api/assessments/9999/result").status_code == 404


def test_unexplained_symptoms_give_no_list(client, ids):
    picked = [ids["runny nose"], ids["skin rash"], ids["sensitivity to light"], ids["abdominal pain"], ids["pain behind the eyes"]]
    result, _ = assess(client, picked)
    assert result["likely"] == []
    assert result["urgency"] in ("same_day", "emergency")

def test_result_is_recorded_and_does_not_change(client, ids):
    state = client.post("/api/assessments", json={"symptom_ids": [ids["runny nose"]]}).json()
    assessment_id, _ = finish(client, state)
    with SessionLocal() as db:
        record = db.get(AssessmentResult, assessment_id)
        assert record.rules_version and record.basis["answers"]
        db.get(Symptom, ids["runny nose"]).severity = 4
        db.commit()
    result = client.get(f"/api/assessments/{assessment_id}/result").json()
    assert result["urgency"] == "self_care"
