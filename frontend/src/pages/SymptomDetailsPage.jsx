import { useState } from "react";

const EMERGENCY_SEVERITY = 4;

const QUESTIONS = [
  {
    key: "duration",
    label: "How long have you had it?",
    options: [
      { value: "today", label: "Since today" },
      { value: "1_3_days", label: "1 to 3 days" },
      { value: "4_7_days", label: "4 to 7 days" },
      { value: "over_week", label: "Over a week" },
    ],
  },
  {
    key: "intensity",
    label: "How bad is it?",
    options: [
      { value: "mild", label: "Mild" },
      { value: "moderate", label: "Moderate" },
      { value: "severe", label: "Severe" },
    ],
  },
];

export default function SymptomDetailsPage({ symptoms, initialDetails, onBack, onContinue }) {
  const [details, setDetails] = useState(initialDetails);

  const choose = (id, key, value) =>
    setDetails((current) => ({ ...current, [id]: { ...current[id], [key]: value } }));

  const emergencySymptoms = symptoms.filter((s) => s.severity >= EMERGENCY_SEVERITY);

  return (
    <main className="page">
      <button type="button" className="link" onClick={() => onBack(details)}>
        Change symptoms
      </button>

      <header>
        <h1>Tell us more</h1>
        <p className="lead">Answer what you can. Skip anything you're unsure about.</p>
      </header>

      {emergencySymptoms.length > 0 && (
        <div className="alert" role="alert">
          <strong>
            {emergencySymptoms.map((s) => s.name).join(" and ")} can be a medical emergency.
          </strong>{" "}
          Call 112 or go to the nearest emergency room now. Don't wait for the results.
        </div>
      )}

      {symptoms.map((symptom) => (
        <section key={symptom.id} className="detail">
          <h2>{symptom.name}</h2>
          {QUESTIONS.map((question) => (
            <fieldset key={question.key}>
              <legend>{question.label}</legend>
              <div className="options">
                {question.options.map((option) => (
                  <label key={option.value} className="option">
                    <input
                      type="radio"
                      name={`${question.key}-${symptom.id}`}
                      checked={details[symptom.id]?.[question.key] === option.value}
                      onChange={() => choose(symptom.id, question.key, option.value)}
                    />
                    <span>{option.label}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
        </section>
      ))}

      <footer className="bar">
        <p className="note">
          DocPup suggests next steps. It doesn't diagnose, and a doctor should confirm.
        </p>
        <button type="button" className="primary" onClick={() => onContinue(details)}>
          Continue to questions
        </button>
      </footer>
    </main>
  );
}
