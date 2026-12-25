import { useEffect, useState } from "react";

import { searchSymptoms } from "../api";

const EMERGENCY_SEVERITY = 4;

export default function SymptomSelectionPage({ onContinue }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    // Waiting briefly avoids one request per keystroke
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        setResults(await searchSymptoms(query, controller.signal));
        setError("");
        setLoading(false);
      } catch (err) {
        if (err.name === "AbortError") return;
        setError("We couldn't load symptoms. Check your connection and try again.");
        setLoading(false);
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  const isSelected = (id) => selected.some((s) => s.id === id);

  const toggle = (symptom) =>
    setSelected((current) =>
      isSelected(symptom.id)
        ? current.filter((s) => s.id !== symptom.id)
        : [...current, symptom]
    );

  const emergencySymptoms = selected.filter((s) => s.severity >= EMERGENCY_SEVERITY);

  return (
    <main className="page">
      <header>
        <h1>What symptoms do you have?</h1>
        <p className="lead">
          Search and select everything you're feeling. Next, you'll answer a few follow-up
          questions.
        </p>
      </header>

      {emergencySymptoms.length > 0 && (
        <div className="alert" role="alert">
          <strong>
            {emergencySymptoms.map((s) => s.name).join(" and ")} can be a medical emergency.
          </strong>{" "}
          Call 112 or go to the nearest emergency room now. Don't wait for the results.
        </div>
      )}

      {selected.length > 0 && (
        <ul className="chips" aria-label="Selected symptoms">
          {selected.map((s) => (
            <li key={s.id}>
              <button type="button" className="chip" onClick={() => toggle(s)}>
                {s.name}
                <span className="chip-x" aria-hidden="true">
                  ×
                </span>
                <span className="sr-only">Remove {s.name}</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      <label className="search">
        <span className="sr-only">Search symptoms</span>
        <input
          type="search"
          placeholder="Search symptoms, like cough or headache"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>

      {error && <p className="message error">{error}</p>}

      {!error && !loading && results.length === 0 && (
        <p className="message">
          No symptoms match "{query}". Try a simpler word, like pain or fever.
        </p>
      )}

      <ul className="symptom-list" aria-busy={loading}>
        {results.map((symptom) => (
          <li key={symptom.id}>
            <label className={isSelected(symptom.id) ? "row on" : "row"}>
              <input
                type="checkbox"
                checked={isSelected(symptom.id)}
                onChange={() => toggle(symptom)}
              />
              <span>{symptom.name}</span>
            </label>
          </li>
        ))}
      </ul>

      <footer className="bar">
        <p className="note">
          DocPup suggests next steps. It doesn't diagnose, and a doctor should confirm.
        </p>
        <button
          type="button"
          className="primary"
          disabled={selected.length === 0}
          onClick={() => onContinue(selected)}
        >
          {selected.length === 0
            ? "Select a symptom to continue"
            : `Continue with ${selected.length} ${selected.length === 1 ? "symptom" : "symptoms"}`}
        </button>
      </footer>
    </main>
  );
}