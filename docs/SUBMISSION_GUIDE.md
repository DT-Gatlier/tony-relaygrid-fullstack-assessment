# Submission Guide

## Delivery

Create a feature branch and open a pull request into `main`.

The pull request should contain:

- the backend implementation;
- database migration files;
- the completed React and TypeScript interface;
- backend and frontend automated tests;
- `docs/frontend-handover.md`;
- any additional architecture notes that help explain the solution.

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

## Follow-up discussion

Be prepared to:

- walk through the solution;
- explain the transaction and idempotency design;
- identify where authorization is enforced;
- discuss frontend state and API error handling;
- modify a small backend or frontend behavior and update its tests.
