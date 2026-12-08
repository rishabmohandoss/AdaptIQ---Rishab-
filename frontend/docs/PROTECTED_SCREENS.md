# A&P-7: Protected Screens and Session Interruptions

## Overview

AdaptIQ uses Clerk authentication and Flask authorization
to protect account-specific functionality.

The React components support permission-based navigation
and session interruptions during interview practice.

## Components

- ProtectedRoute.tsx: Requires authentication.
- AccessDenied.tsx: Displays permission-denied messages.
- PermissionNavigation.tsx: Displays permitted navigation.
- OrganizationNavigation.tsx: Loads permissions from Flask.
- SessionInterrupted.tsx: Requests reauthentication.
- PracticeSessionGuard.tsx: Handles practice interruptions.

## Authentication

Authentication state comes from the A&P-6
useAdaptIQAuth() hook.

Protected React screens remain hidden while
authentication is loading.

## Authorization

Organization permissions are obtained from:

GET /api/organizations/{organization_id}/permissions

Flask checks the authenticated user's organization
membership and returns effective permissions.

Frontend navigation visibility is not authorization.
Protected Flask resources must independently validate
permissions, ownership, and organization membership.

## Session Interruptions

A successful background token refresh must not reset
the interview.

When reauthentication is required:
- Pause protected operations.
- Show a calm sign-in-required message.
- Do not immediately discard practice progress.
- Revalidate authentication and permissions before resuming.
- Never restore another user's private practice data.

## Practice Progress

The interview developer must confirm how to preserve:
- Current question and question index
- Completed answers
- Interview timer
- Practice-session identifiers
- Any recordings or telemetry

Do not store authentication tokens in practice snapshots.

The React guard does not automatically preserve the state
of the existing non-React app.html interview application.

## Testing

Frontend:
- npx tsc --noEmit
- npx vitest run
- npm run build

Backend:
- python -m pytest tests/ -q

## Integration Status

Reusable authentication and permission UI components
are implemented.

Integration into the active interview interface,
practice-state preservation, and endpoint-level
authorization must be verified before production release.
