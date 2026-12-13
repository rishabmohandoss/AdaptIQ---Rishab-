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

### Implemented

- Protected React components for signed-in users.
- Permission-based navigation using Flask.
- Clear access-denied and sign-in-required messages.
- Organization-scoped permission lookup.
- Authentication interruption handling in app.html.
- Preservation of the current interview question.
- Pausing and resuming the interview timer.
- Session-duration calculation that excludes authentication pauses.
- Flask session revalidation through /api/auth/me.
- Continued support for guest interview practice.

### Verification

- TypeScript checks passed.
- Frontend unit tests passed.
- Vite build passed.
- Backend pytest suite passed.
- Browser interruption message displayed successfully.
- Flask /api/auth/me returned HTTP 200.
- Interview resumed after successful authentication revalidation.

### Remaining Limitations

- A full Clerk sign-in redirect may reset in-memory progress.
- Microphone and transcript collection are not fully paused
  during authentication interruptions.
- Full answer and recording recovery across page reloads
  is not implemented.
- Organization permissions must be revalidated before
  resuming organization-protected operations.
- Actual Flask practice-resource endpoints still need
  permission decorators when those resources are integrated.
