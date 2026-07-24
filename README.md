# RelayGrid Full-Stack Assessment

RelayGrid is a fictional logistics application created for a full-stack
engineering assessment. The exercise asks the candidate to build a secure API,
an event-processing workflow, and a responsive React interface.

All organizations, users, parcels, API keys, and events used in this project
must be fictional.

## The assignment

The candidate will complete an end-to-end parcel operations application:

1. Model organizations, users, parcels, warehouse clients, submissions, and
   parcel events in PostgreSQL.
2. Implement authentication, role permissions, and strict organization
   isolation in FastAPI.
3. Build a retry-safe event-ingestion endpoint that remains correct when two
   identical requests arrive at the same time.
4. Build a React and TypeScript dashboard for signing in, finding parcels,
   creating parcels, and viewing their event timelines.
5. Cover important backend and frontend behavior with automated tests.
6. Document design decisions, limitations, deployment considerations, and the
   frontend/backend contract.

The expected time box is **10-12 hours**. We prefer a smaller, reliable solution
with clear tradeoffs over a large unfinished submission.

Read the complete [assessment brief](docs/ASSESSMENT_BRIEF.md) before starting.
Submission expectations are summarized in the
[submission guide](docs/SUBMISSION_GUIDE.md).

The final submission must be pushed to a feature branch and delivered through a
pull request. It must also include a short screen recording showing the exact
submitted version running locally.

## Questions and clarifications

If any requirement is unclear, open a
[GitHub Issue](https://github.com/DT-Gatlier/tony-relaygrid-fullstack-assessment/issues/new/choose)
using the **Assessment question** form.

Use one issue per question. Reference the relevant section of the brief,
explain what is unclear, and state the assumption you would otherwise make.
Do not include credentials, personal information, or material from another
project in an issue.

## Starter structure

```text
backend/
  app/                  FastAPI starter
  tests/                Backend test starter
  requirements.txt      Python dependencies
frontend/
  src/                  React and TypeScript starter
  package.json          Frontend dependencies and scripts
docs/
  ASSESSMENT_BRIEF.md   Complete requirements
  SUBMISSION_GUIDE.md   Delivery checklist
docker-compose.yml      Local PostgreSQL service
backend/.env.example    Local backend configuration example
```

The starter intentionally contains only a health endpoint and a minimal page.
The candidate is expected to choose and explain the remaining architecture.

## Local setup

### Database

```bash
docker compose up -d
```

### Backend

```bash
python -m venv .venv
```

Activate the environment, then run:

```bash
cp backend/.env.example backend/.env
pip install -r backend/requirements.txt
cd backend
pytest
uvicorn app.main:app --reload
```

### Frontend

From a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Before submitting, run the backend tests and the frontend test and build
commands described in the submission guide.

## Important boundaries

- Do not use real customer, employer, or personal data.
- Do not commit `.env` files, credentials, tokens, or API keys.
- Backend authorization must not depend on hidden frontend controls.
- Avoid destructive migration edits after they have been committed.
- Do not deploy this assessment or connect it to production services.
