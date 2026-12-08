# A&P-3: Session Refresh and Management

## Overview

AdaptIQ uses Clerk for authentication and session-token renewal, while Flask and PostgreSQL enforce application-specific session policies.

## Session Refresh

Clerk manages session-token generation and automatic renewal through its frontend SDK.

AdaptIQ does not currently issue independent refresh tokens through Flask. This design avoids maintaining two separate authentication token lifecycles.

The original requirement for a custom refresh endpoint, token rotation, and reuse detection requires team/sponsor confirmation that Clerk-managed session renewal is an acceptable replacement.

## Local Session Management

After Flask verifies a Clerk token, AdaptIQ checks the corresponding PostgreSQL session.

The current implementation includes:

- Eight-hour local session lifetime.
- Thirty-minute inactivity timeout.
- Session activity tracking.
- Rejection of expired and revoked sessions.
- Rejection of disabled users.
- Prevention of duplicate local sessions during concurrent creation.

Session lifetime settings are provisional and must be aligned with the team's approved Clerk configuration.

## Logout

Protected endpoint: `POST /api/auth/logout`

The endpoint:

1. Verifies the authenticated user and session.
2. Revokes the PostgreSQL session.
3. Requests revocation of the matching Clerk session.
4. Returns success only when both operations succeed.

If Clerk revocation fails, the local session remains revoked and the API returns an error.

A retry or administrative reconciliation mechanism is still needed for failures that occur after local revocation.

## Security

Clerk credentials must be stored in environment variables and never committed to Git.

Session IDs are obtained from verified Clerk authentication claims.

Revoked or expired local sessions cannot regain access through the same Clerk session ID.

## Testing

Run tests using:

`python -m pytest tests/ -q`

Tests cover local session validation, expiration, revocation, logout, and mocked Clerk failure handling.

## Pending Integration

- Confirm Clerk-managed renewal satisfies the original refresh-token requirements.
- Test login, session refresh, and logout with the frontend.
- Verify Clerk and PostgreSQL session lifetimes match approved policies.
- Implement reliable recovery when Clerk revocation fails.
- Verify concurrent refresh and revocation behavior.
- Confirm the final configuration with the Account & Sign-In teammate.