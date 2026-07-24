# Submission Guide

## Delivery

Fork the repository if you do not have write access. Create a feature branch
from `main`, commit your work in logical steps, and push the branch to GitHub.
Open a pull request into this repository's `main` branch.

Do not push directly to `main`.

The pull request should contain:

- the backend implementation;
- database migration files;
- the completed React and TypeScript interface;
- backend and frontend automated tests;
- `docs/frontend-handover.md`;
- any additional architecture notes that help explain the solution.

Before requesting review, push every intended change and confirm that the pull
request shows the final commit you tested.

## Pull request description

Include:

- a concise summary of the solution;
- setup and verification commands;
- important architecture decisions;
- security and organization-isolation decisions;
- assumptions and known limitations;
- migration and rollback approach;
- expected performance bottlenecks;
- what you would improve before production use;
- any tools or external assistance used.
- the exact final commit SHA;
- a reviewer-accessible link to the required 10-15 minute local demonstration
  recording described in the assessment brief.

## Verification checklist

Run and report the results of:

```bash
cd backend
pytest
```

```bash
cd frontend
npm test
npm run build
```

Also verify:

- no secrets or real data are committed;
- organization boundaries cannot be bypassed by changing request input;
- duplicate concurrent event requests do not create duplicate parcel events;
- the interface is usable by keyboard;
- loading, empty, error, forbidden, and not-found states are visible and clear;
- the layout works at desktop and narrow mobile widths.
- `git status` is clean and the demonstrated commit is pushed to the pull
  request branch.

## Recording submission

Run the project and all verification commands on your own computer. Record the
required workflow listed in the assessment brief, then place the recording link
and demonstrated commit SHA in the pull request description.

Do not commit the video file to the repository. Do not expose credentials,
tokens, environment values, personal notifications, or unrelated private
material in the recording.

## Follow-up discussion

Be prepared to:

- walk through the solution;
- explain the transaction and idempotency design;
- identify where authorization is enforced;
- discuss frontend state and API error handling;
- modify a small backend or frontend behavior and update its tests.
