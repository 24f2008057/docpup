# DocPup

A symptom checker. A patient picks symptoms, says how long and how bad they are, answers follow-up questions, and gets advice on how soon to see a doctor, with likely causes.

> **Do not use DocPup for real medical decisions.** No doctor has reviewed its data or its urgency rules. It is a development project, not a medical device. In an emergency in India, call 112.

## What it does

- Asks up to 12 follow-up questions, chosen to narrow down the illness, and checks for emergency symptoms.
- Gives one of four levels: self care, see a doctor in a few days, see a doctor today, or emergency.
- Lists up to three likely causes, or says it cannot tell.

The built-in data is a small test sample of 5 illnesses.

## Tech

React and Vite (frontend), FastAPI, SQLAlchemy and Alembic (backend), PostgreSQL (database).

## Setup

You need Python 3.12, Node.js 18 or later, and PostgreSQL. Commands are for Windows PowerShell.

Create an empty database named `docpup`, for example with pgAdmin.

Backend:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
```

Edit `.env` and put your PostgreSQL password in place of `PASSWORD`. URL-encode special characters. Then:

```powershell
alembic upgrade head
python -m app.load_seed
```

Frontend:

```powershell
cd frontend
npm install
```

## Run

Use two terminals.

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. API documentation is at http://localhost:8000/docs.

## Test

From `backend`, run `pytest`. Tests use a temporary SQLite database, not yours.

## Audit log

The `assessment_results` table keeps the advice given by each finished assessment, the answers and illness values behind it, and a version of the rules.

## Medical review

A doctor fills the yellow cells in `backend/data/review.xlsx`. Then, from `backend`:

```powershell
python -m app.review_sheet read
python -m app.import_drafts
```

If `review.xlsx` does not exist, create it with `python -m app.review_sheet make`.

Running `load_seed` again resets the severity of the sample symptoms, so run `import_drafts` after it.

## Data sources

- The sample illnesses in `seed_illnesses.json` are placeholders written for development.
- Draft symptom lists in `drafts.csv` come from Wikipedia, licensed CC BY-SA 4.0. Each row records its page and revision.
- DDXPlus, a dataset of synthetic patients, is used for the list of conditions and for evaluation. See its own licence before reuse.

## Limitations

- Urgency rules and follow-up thresholds are placeholders.
- Dangerous illnesses can be missed or given too low an urgency.
- Symptom location is not asked, and rare diseases are not covered.
- There are no user accounts or deployment setup. Anyone who can reach the API can read any result by its number.
