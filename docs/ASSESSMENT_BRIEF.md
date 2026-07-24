# RelayGrid Full-Stack Engineering Assessment

RelayGrid is a fictional logistics coordination service. Distribution companies
use it to register parcels and record tracking events from warehouse systems.

This repository is intentionally small and incomplete. It was created solely
for a technical assessment and contains no production code, customer data,
credentials, infrastructure details, or material from another product.

## Time box

Spend no more than 10-12 hours. A smaller, correct implementation with clearly
documented tradeoffs is preferable to a large unfinished implementation.

## Before starting

1. Create a feature branch.
2. Copy `backend/.env.example` to `backend/.env`.
3. Create a Python 3.11+ virtual environment.
4. Install `backend/requirements.txt`.
5. Start PostgreSQL with `docker compose up -d`.
6. Run the backend tests from `backend`.
7. In `frontend`, copy `.env.example` to `.env`, install the Node.js
   dependencies, and start the Vite development server.

If a requirement needs clarification, create a GitHub Issue using the
**Assessment question** form. Use one issue per question, link it to the
relevant section of this brief, and include the assumption you would make if
the question remained unanswered.

You may add maintained dependencies when justified in the pull request.

## Scenario

RelayGrid serves multiple independent logistics organizations.

Each organization has:

- staff users;
- parcels identified by a tracking code;
- warehouse clients that submit parcel events using API keys.

Data belonging to one organization must never be visible to another.

## Backend work

### 1. Data model and migrations

Create SQLAlchemy models and Alembic migrations for:

- `organizations`;
- `users`;
- `parcels`;
- `warehouse_clients`;
- `event_submissions`;
- `parcel_events`.

Minimum requirements:

- UUID primary keys where appropriate;
- normalized organization ownership;
- UTC timestamps;
- useful foreign keys, uniqueness rules, and indexes;
- API keys stored as secure hashes, never plaintext;
- additive migration history.

Seed or fixture data must be entirely fictional.

### 2. Authentication and organization isolation

Implement a deliberately simple bearer-token authentication mechanism suitable
for this assessment. It does not need to be a complete identity product.

The authenticated principal must contain an authoritative organization identity
and one of these roles:

- `MEMBER`;
- `ORG_ADMIN`;
- `PLATFORM_ADMIN`.

Implement:

```http
GET  /api/parcels
POST /api/parcels
GET  /api/parcels/{tracking_code}
```

Rules:

- members can read parcels in their organization;
- organization admins can read and create parcels in their organization;
- a normal user cannot select an organization by adding an ID to the body;
- cross-organization requests must not reveal whether a parcel exists;
- platform-admin behavior must be explicit and covered by tests.

### 3. Concurrent-safe event ingestion

Implement:

```http
POST /ingest/parcels/{tracking_code}/events
X-Client-Key: <warehouse-client-key>
```

Example payload:

```json
{
  "event_id": "wh-2026-00001842",
  "event_type": "arrived_at_hub",
  "occurred_at": "2026-07-20T10:15:00Z",
  "location_code": "HUB-7",
  "metadata": {
    "bay": "B12"
  }
}
```

Requirements:

- derive the organization from the API-key record;
- ensure the parcel belongs to that organization;
- validate bounded string lengths and allowed event types;
- reject unreasonable timestamps;
- record an `event_submissions` row for every request outcome;
- make a repeated `event_id` idempotent within the correct organization and
  warehouse-client scope;
- do not create duplicate parcel events when identical requests arrive
  concurrently;
- commit the accepted submission and parcel event atomically;
- return a stable response for a legitimate retry;
- return safe structured errors.

Explain why the implementation remains correct when two application instances
receive the same event simultaneously.

### 4. Automated tests

At minimum, cover:

- authenticated parcel creation;
- member creation denial;
- organization isolation for list and detail requests;
- safe not-found behavior across organizations;
- invalid and revoked warehouse keys;
- warehouse client/parcel organization mismatch;
- malformed event payloads;
- first event acceptance;
- retry idempotency;
- concurrent duplicate delivery;
- transaction rollback without partial accepted data.

Tests should be deterministic and should not depend on external services.

## Frontend work

Build a React and TypeScript operations dashboard in the existing `frontend`
starter application.

You may choose a maintained component library or write the UI with ordinary
React and CSS. Briefly explain significant library choices.

### 5. Authentication experience

Create a fictional sign-in experience that connects to the backend
authentication implementation.

Requirements:

- validation and useful error messages;
- authenticated session restoration;
- safe sign-out behavior;
- role-aware navigation;
- no credentials or bearer tokens in URLs, logs, or analytics;
- a clear explanation of the chosen browser token-storage tradeoff.

### 6. Parcel dashboard

Implement:

- parcel list;
- search by tracking code;
- status filter;
- pagination;
- parcel detail view;
- organization-admin parcel creation;
- member read-only behavior.

The UI must handle:

- initial loading;
- empty results;
- API failure;
- forbidden action;
- not found;
- slow request;
- cancelled or superseded search requests.

Do not hide unauthorized controls as the only authorization mechanism. The
backend remains authoritative.

### 7. Event timeline and warehouse simulator

On the parcel detail view:

- display its event history as an accessible timeline;
- show event type, occurrence time, location, and safe metadata;
- distinguish an empty event history from an API failure;
- format UTC timestamps for display without altering API values.

Add a development-only warehouse simulator screen that can submit fictional
events through the ingestion API. It must:

- validate fields before submission;
- prevent accidental double submission;
- display whether a request was newly accepted or treated as an idempotent
  retry;
- never embed an API key in committed source;
- make it visually obvious that this is a development tool.

### 8. Frontend engineering quality

Requirements:

- reusable typed API client;
- TypeScript request, response, and error types;
- abort obsolete search/list requests;
- predictable server-state handling;
- responsive layout for desktop and narrow mobile widths;
- keyboard-accessible controls and sensible focus behavior;
- semantic HTML and accessible form labels;
- no sensitive values written to browser logs;
- a small, coherent component structure rather than one oversized component.

Add frontend tests covering at least:

- successful parcel list rendering;
- loading and empty states;
- structured API error display;
- role-based creation controls;
- search request cancellation or stale-result protection;
- parcel form validation;
- event retry-result rendering.

At least one test should exercise a complete user flow across multiple
components. Mocking the network boundary is acceptable; explain the boundary.

### 9. Frontend handover

Create `docs/frontend-handover.md` containing:

- TypeScript types;
- endpoint examples;
- role behavior;
- structured error handling;
- loading, empty, forbidden, and not-found states;
- pagination assumptions;
- an example API-client function using `AbortController`;
- security considerations for token handling.

### 10. Product and operational reasoning

In the pull request description, explain:

- migration and rollback procedure;
- expected failure modes;
- logs and metrics you would add;
- how duplicate-processing defects could be detected;
- database indexes and their tradeoffs;
- the first bottleneck expected at 5,000 ingestion requests per second;
- what should change before a real production release.
- how frontend and backend contracts are kept synchronized;
- how the UI would be monitored for runtime errors and slow interactions;
- how the feature would be released safely to a small group first.

## Submission

Submit a pull request containing:

- implementation;
- migration files;
- backend and frontend automated tests;
- completed responsive React application;
- frontend handover;
- concise setup instructions;
- assumptions and known limitations;
- exact verification commands;
- a link to the required local demonstration recording;
- the exact commit SHA demonstrated in the recording;
- disclosure of any AI assistance.

Do not deploy the project or use real credentials or personal/customer data.
You must be able to explain and modify every submitted line during a follow-up
technical interview.

## Local demonstration recording

Provide a single 10-15 minute screen recording of the completed submission
running on your own computer.

The recording must show:

1. The repository branch and exact commit using `git status` and
   `git rev-parse HEAD`.
2. The local database and application services starting successfully.
3. The backend automated tests passing.
4. The frontend automated tests and production build passing.
5. The application opened in a browser from the local development environment.
6. Sign-in and session restoration.
7. Parcel list, search, filtering, pagination, and detail behavior.
8. Role differences between a member and an organization administrator.
9. Parcel creation by an authorized user.
10. Event timeline rendering and the development warehouse simulator.
11. A repeated event request being handled as an idempotent retry.
12. At least one validation, forbidden, empty, and API-error state.
13. Responsive behavior at a narrow mobile viewport.
14. A brief explanation of the project structure and the most important
    security and concurrency decisions.

The recording should demonstrate the same commit submitted in the pull request.
If changes are made after recording, push them and record the affected section
again.

Before recording:

- close unrelated applications and browser tabs;
- disable or hide personal notifications;
- use only fictional assessment data;
- ensure no passwords, API keys, bearer tokens, `.env` values, or personal
  information are visible;
- do not display material belonging to an employer, customer, or another
  private project.

Upload the recording to a service that reviewers can access and add the link to
the pull request description. Do not commit a large video file to Git.

## What we are evaluating

The goal is not to count how many features you can produce. We are looking for
sound engineering decisions and a coherent end-to-end result.

We will evaluate:

- correctness and clarity;
- security boundaries and organization isolation;
- database and API design;
- behavior under retries and concurrent requests;
- automated test quality;
- React and TypeScript structure;
- usability, responsive behavior, and accessibility;
- communication of assumptions and tradeoffs;
- ability to explain and modify the submission in a follow-up discussion.

Production deployment is not part of the exercise.
