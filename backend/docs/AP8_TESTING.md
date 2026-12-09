# A&P-8: Permissions and Session Behavior Testing

## Overview

This ticket verifies AdaptIQ's role-based authorization,
organization boundaries, Clerk authentication, session
revocation, and frontend token-refresh behavior.

## Backend Test Coverage

### Roles and Permissions

Tests verify:
- Candidate, Coach, and Organization Admin permissions.
- Allowed and denied authorization decisions.
- Users with multiple roles.
- Organization-specific role restrictions.
- Coach-to-candidate access boundaries.
- Immediate permission removal after role revocation.

Relevant tests:
- test_authorization_integration.py
- test_permissions.py
- test_candidate_access.py
- test_organization_permissions_integration.py

### Authentication and Session Security

Tests cover:
- Missing tokens.
- Invalid issuer and rejected-token responses.
- Simulated expired-token rejection.
- Revoked sessions.
- Disabled accounts.
- Session ownership validation.
- Logout and logout-all behavior.
- Clerk session revocation.

Relevant tests:
- test_clerk_auth.py
- test_session_sync.py
- test_session_revoke.py
- test_logout.py
- test_logout_all.py
- test_account_disable.py

## Frontend Test Coverage

Tests verify:
- Normal token retrieval.
- Simultaneous refresh requests sharing one operation.
- Retry after a failed refresh.
- Successful forced token renewal.
- No interruption event during successful token renewal.

Relevant tests:
- tokenManager.test.ts
- practiceContinuity.test.ts

## Manual Browser Verification

Verified:
- Clerk restored the authenticated session after page reload.
- Flask /api/auth/me returned HTTP 200 after reload.
- Forced token renewal succeeded.
- Authentication recovery resumed an existing interview
  without resetting its current question or timer.

Manual browser checks are not automated regression tests.

## Running the Tests

### Backend

From the project root:

    cd backend
    source ../.venv/bin/activate
    python -m pytest tests/ -q

Database integration tests require the configured
PostgreSQL test database.

### Frontend

From the project root:

    cd frontend
    npx vitest run
    npx tsc --noEmit
    npm run build

## Remaining Issues and Limitations

- AdaptIQ uses Clerk-managed token renewal.
- Clerk's internal refresh-token rotation and reuse
  detection were not independently verified.
- Mocked invalid/expired-token tests verify Flask's
  rejection behavior, not cryptographic JWT validation.
- The practice-continuity unit test uses simulated
  question and timer state rather than the full UI.
- Full interview progress restoration after a page
  reload or Clerk redirect remains outside the
  verified scope.
- End-to-end permission checks on actual protected
  practice-resource endpoints remain to be verified
  when those endpoints are available.
