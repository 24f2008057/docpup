export async function searchSymptoms(query, signal) {
  const params = new URLSearchParams({ q: query });
  const res = await fetch(`/api/symptoms?${params}`, { signal });
  if (!res.ok) throw new Error(`Request failed with status ${res.status}`);
  return res.json();
}

async function post(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed with status ${res.status}`);
  return res.json();
}

export const startAssessment = (symptomIds) =>
  post("/api/assessments", { symptom_ids: symptomIds });

export const answerQuestion = (assessmentId, symptomId, answer) =>
  post(`/api/assessments/${assessmentId}/answers`, { symptom_id: symptomId, answer });