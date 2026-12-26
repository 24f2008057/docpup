import { useState } from "react";

import QuestionsPage from "./pages/QuestionsPage";
import ResultPage from "./pages/ResultPage";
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

  if (step === "result") {
    return (
      <ResultPage
        assessmentId={assessmentId}
        symptoms={symptoms}
        onBack={() => setStep("symptoms")}
        onRestart={() => {
          setSymptoms([]);
          setAssessmentId(null);
          setStep("symptoms");
        }}
      />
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