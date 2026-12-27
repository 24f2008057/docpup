import { useState } from "react";

import QuestionsPage from "./pages/QuestionsPage";
import ResultPage from "./pages/ResultPage";
import SymptomDetailsPage from "./pages/SymptomDetailsPage";
import SymptomSelectionPage from "./pages/SymptomSelectionPage";

export default function App() {
  const [step, setStep] = useState("symptoms");
  const [symptoms, setSymptoms] = useState([]);
  const [details, setDetails] = useState({});
  const [assessmentId, setAssessmentId] = useState(null);

  if (step === "details") {
    return (
      <SymptomDetailsPage
        symptoms={symptoms}
        initialDetails={details}
        onBack={(entered) => {
          setDetails(entered);
          setStep("symptoms");
        }}
        onContinue={(entered) => {
          setDetails(entered);
          setStep("questions");
        }}
      />
    );
  }

  if (step === "questions") {
    return (
      <QuestionsPage
        symptoms={symptoms}
        details={details}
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
          setDetails({});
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
        setStep("details");
      }}
    />
  );
}