# SwasthAI 🩺

SwasthAI is a safety-first personal health and wellness tracker built for the **Track A** Healthcare Monitoring AI Agent project. It is designed for educational use and must not be used for diagnosis, treatment, or emergency care.

Deployment link : https://swasthai-healthcare-ai-iwauul54em7omdqnk8qwgp.streamlit.app/

## Features

- Medication schedules and daily adherence check-ins
- A small, transparent educational medication-interaction screen
- Manual fitness/wellness logging and CSV import (Google Fit/Fitbit-style exports)
- Trends, goal progress, downloadable wellness reports, and data export
- Trusted health-information search using the NIH MedlinePlus public search service
- Local SQLite storage and one-click data deletion

## Run locally

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Open the URL printed by Streamlit (normally `http://localhost:8501`). The app creates `data/swasthai.db` automatically. This file is excluded from Git.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository and upload all project files **except** `data/` and `.streamlit/secrets.toml`.
2. At [share.streamlit.io](https://share.streamlit.io), select **Create app**.
3. Select the GitHub repository, branch, and set the main file path to `app.py`.
4. Click **Deploy**.

Community Cloud storage is ephemeral: its SQLite database can reset when the app restarts or is redeployed. For persistent real-world data, replace SQLite with a secured managed database and add authentication.

## CSV format

Use a header row such as:

```csv
recorded_on,steps,sleep_hours,water_litres,weight_kg,mood,note
2026-07-22,6400,7.5,2.0,68.4,4,Evening walk
```

## Safety and privacy

- Do not enter real patient data in a public deployment.
- The interaction screen is deliberately limited and **cannot** establish medicine safety. Consult a pharmacist or clinician.
- MedlinePlus results are linked as sources; SwasthAI does not generate medical diagnoses or prescriptions.
- Production systems need authentication, encryption in transit/at rest, access controls, audit logging, consent/deletion workflows, data-retention rules, and applicable legal review (including Indian DPDP Act and healthcare requirements).

## Track A mapping

| Requirement | SwasthAI implementation |
| --- | --- |
| Medication tracker and reminders | Schedules, daily Taken/Skipped check-ins, adherence data |
| Fitness data | Manual entry and CSV import/export |
| Health analytics | Dashboard trends and goal progress |
| Reliable health information | Live MedlinePlus (NIH/NLM) search with source links |
| Patient database | Local SQLite database |
| Privacy | Local-first storage, export, deletion, public-demo warning |

## Suggested demonstration

Add two medications, record a check-in, save seven days of wellness data, create a goal, search MedlinePlus, then download a report. Explain the safety disclaimer and why a real app must not place sensitive records in public Streamlit storage.
