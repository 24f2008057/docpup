import { useEffect, useRef, useState } from "react";

import { answerQuestion, startAssessment } from "../api";

const ANSWERS = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "unsure", label: "Not sure" },
];

export default function QuestionsPage({ symptoms, details, onBack, onFinish }) {
  const [state, setState] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const startedRef = useRef(false);

  const run = async (request) => {
    setBusy(true);
    setError("");
    try {
      const next = await request();
      if (next.status === "done") {
        onFinish(next.assessment_id);
        return;
      }
      setState(next);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const start = () =>
    run(() =>
      startAssessment(
        symptoms.map((s) => s.id),
        symptoms.filter((s) => details[s.id]).map((s) => ({ symptom_id: s.id, ...details[s.id] }))
      )
    );

  const answer = (value) =>
    run(() => answerQuestion(state.assessment_id, state.question.symptom_id, value));

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    start();
  }, []);

  return (
    <main className="page">
      <button type="button" className="link" onClick={onBack}>
        ← Change symptoms
      </button>
      <p className="recap">Your symptoms: {symptoms.map((s) => s.name).join(", ")}</p>

      {state?.emergency && (
        <div className="alert" role="alert">
          <strong>Your answers suggest a possible emergency.</strong> Call 112 or go to the
          nearest emergency room now. Don't wait for the results.
        </div>
      )}

      {!state && busy && <p className="message">Preparing your questions…</p>}

      {!state && !busy && error && (
        <>
          <p className="message error">{error}</p>
          <button type="button" className="primary" onClick={start}>
            Try again
          </button>
        </>
      )}

      {state && (
        <section aria-live="polite">
          <div
            className="progress"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={state.progress.max}
            aria-valuenow={state.progress.answered}
          >
            <div style={{ width: `${(state.progress.answered / state.progress.max) * 100}%` }} />
          </div>
          <p className="step">
            Question {state.progress.answered + 1} of up to {state.progress.max}
          </p>
          <h1 className="question">{state.question.text}</h1>

          <div className="answers">
            {ANSWERS.map((a) => (
              <button
                key={a.value}
                type="button"
                className="answer"
                disabled={busy}
                onClick={() => answer(a.value)}
              >
                {a.label}
              </button>
            ))}
          </div>

          {error && <p className="message error">{error}</p>}
        </section>
      )}
    </main>
  );
}