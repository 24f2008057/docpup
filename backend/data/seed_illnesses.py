{
  "symptoms": [
    {"name": "fever", "severity": 2},
    {"name": "cough", "severity": 1},
    {"name": "sore throat", "severity": 1},
    {"name": "runny nose", "severity": 1},
    {"name": "body ache", "severity": 1},
    {"name": "headache", "severity": 1},
    {"name": "fatigue", "severity": 1},
    {"name": "nausea", "severity": 1},
    {"name": "vomiting", "severity": 2},
    {"name": "diarrhea", "severity": 2},
    {"name": "abdominal pain", "severity": 2},
    {"name": "skin rash", "severity": 2},
    {"name": "pain behind the eyes", "severity": 2},
    {"name": "sensitivity to light", "severity": 1},
    {"name": "chest pain", "severity": 4},
    {"name": "difficulty breathing", "severity": 4}
  ],
  "illnesses": [
    {
      "name": "Common cold",
      "description": "Mild viral infection of the nose and throat.",
      "symptoms": {"runny nose": 0.9, "sore throat": 0.7, "cough": 0.6, "headache": 0.3, "fever": 0.2, "fatigue": 0.4}
    },
    {
      "name": "Influenza",
      "description": "Viral infection with sudden fever and body aches.",
      "symptoms": {"fever": 0.85, "body ache": 0.8, "cough": 0.8, "fatigue": 0.8, "headache": 0.6, "sore throat": 0.5, "runny nose": 0.4}
    },
    {
      "name": "Dengue fever",
      "description": "Mosquito-borne viral infection.",
      "symptoms": {"fever": 0.95, "headache": 0.7, "pain behind the eyes": 0.6, "body ache": 0.8, "skin rash": 0.4, "nausea": 0.5, "vomiting": 0.4, "fatigue": 0.7}
    },
    {
      "name": "Gastroenteritis",
      "description": "Infection of the stomach and intestines.",
      "symptoms": {"diarrhea": 0.9, "vomiting": 0.7, "nausea": 0.8, "abdominal pain": 0.7, "fever": 0.4, "fatigue": 0.5}
    },
    {
      "name": "Migraine",
      "description": "Recurrent severe headache, often one-sided.",
      "symptoms": {"headache": 0.98, "nausea": 0.6, "vomiting": 0.3, "sensitivity to light": 0.7, "fatigue": 0.3}
    }
  ]
}