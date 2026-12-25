import { useState } from "react";

import QuestionsPage from "./pages/QuestionsPage";
import SymptomSelectionPage from "./pages/SymptomSelectionPage";

export default function App() {
  const [step, setStep] = useState("symptoms");
  const [symptoms, setSymptoms] = useState([]);
  const [assessmentId, setAssessmentId] = useState(null);

  if (step === "questions") {
    return (
      <QuestionsPage
        symptoms={symptoms}
        onBack={() => setStep("symptoms")}
        onFinish={(id) => {
          setAssessmentId(id);
          setStep("result");
        }}
      />
    );
  }

  // Temporary until the result page exists
  if (step === "result") {
    return (
      <main className="page">
        <h1>Result page comes next</h1>
        <p>Assessment {assessmentId} is complete.</p>
      </main>
    );
  }

  return (
    <SymptomSelectionPage
      initialSelected={symptoms}
      onContinue={(selected) => {
        setSymptoms(selected);
        setStep("questions");
      }}
    />
  );
}