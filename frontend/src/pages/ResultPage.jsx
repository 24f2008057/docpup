import { useEffect, useState } from "react";

import { getResult } from "../api";

const URGENCY = {
  self_care: {
    title: "You can likely look after this at home",
    advice: "Rest and watch your symptoms. See a doctor if they get worse or don't go away.",
  },
  few_days: {
    title: "See a doctor in the next few days",
    advice: "Book a visit. Go sooner if your symptoms get worse.",
  },
  same_day: {
    title: "See a doctor today",
    advice: "Don't leave this until tomorrow. If you suddenly feel much worse, call 112.",
  },
  emergency: {
    title: "This may be an emergency",
    advice: "Call 112 or go to the nearest emergency room now.",
  },
};

export default function ResultPage({ assessmentId, symptoms, onBack, onRestart }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setError("");
    getResult(assessmentId, controller.signal)
      .then(setResult)
      .catch((err) => {
        if (err.name === "AbortError") return;
        setError("We couldn't load your result.");
      });
    return () => controller.abort();
  }, [assessmentId, attempt]);

  const level = result && (URGENCY[result.urgency] ? result.urgency : "same_day");

  return (
    <main className="page">
      <button type="button" className="link" onClick={onBack}>
        ← Change symptoms
      </button>
      <p className="recap">Your symptoms: {symptoms.map((s) => s.name).join(", ")}</p>

      {!result && !error && <p className="message">Preparing your result…</p>}

      {error && (
        <>
          <p className="message error">
            {error} If you feel very unwell, don't wait: call 112 or see a doctor.
          </p>
          <button type="button" className="primary" onClick={() => setAttempt((n) => n + 1)}>
            Try again
          </button>
        </>
      )}

      {result && (
        <>
          <section className={`urgency ${level}`} role={level === "emergency" ? "alert" : "status"}>
            <h1>{URGENCY[level].title}</h1>
            <p>{URGENCY[level].advice}</p>
          </section>

          {result.likely.length > 0 ? (
            <section>
              {!result.reviewed && (
                <p className="alert">
                  <strong>Test data.</strong> No doctor has reviewed this list. Don't rely on it.
                </p>
              )}
              <h2>Possible causes, most likely first</h2>
              <ol className="likely">
                {result.likely.map((illness) => (
                  <li key={illness.name}>Likely {illness.name}</li>
                ))}
              </ol>
            </section>
          ) : (
            <p>We can't tell what may be causing this. Please see a doctor.</p>
          )}

          <p className="note">This is not a diagnosis. Only a doctor can confirm the cause.</p>
          <button type="button" className="primary" onClick={onRestart}>
            Start again
          </button>
        </>
      )}
    </main>
  );
}