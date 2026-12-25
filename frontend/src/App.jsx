import { useState } from "react";

import SymptomSelectionPage from "./pages/SymptomSelectionPage";

export default function App() {
  const [symptoms, setSymptoms] = useState(null);

  // Temporary view until the questions page exists
  if (symptoms) {
    return (
      <main className="page">
        <h1>Questions page comes next</h1>
        <p>You selected: {symptoms.map((s) => s.name).join(", ")}.</p>
      </main>
    );
  }

  return <SymptomSelectionPage onContinue={setSymptoms} />;
}