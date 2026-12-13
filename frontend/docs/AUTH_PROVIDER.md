# AdaptIQ React Authentication Provider

## Overview

A&P-6 provides a shared React/TypeScript authentication
provider using Clerk.

The provider manages authentication state, token retrieval,
session restoration, and sign-out.

## Files

- `src/auth/AuthProvider.tsx` — Shared authentication context
- `src/auth/useAdaptIQAuth.ts` — Hook for React components
- `src/auth/authTypes.ts` — Authentication types
- `src/auth/tokenManager.ts` — Coordinates token refreshes
- `src/auth/authApi.ts` — Backend logout integration

## Setup

Wrap the React application with ClerkProvider and AuthProvider.

```tsx
import { ClerkProvider } from "@clerk/react";
import { AuthProvider } from "./auth/AuthProvider";

<ClerkProvider publishableKey={publishableKey}>
  <AuthProvider>
    <App />
  </AuthProvider>
</ClerkProvider>
```

## Using Authentication in React

Import the shared hook:

```tsx
import { useAdaptIQAuth } from "../auth/useAdaptIQAuth";

function AccountButton() {
  const { status, signIn, signOut } = useAdaptIQAuth();

  if (status === "loading") {
    return <p>Checking authentication...</p>;
  }

  if (status === "signed-out") {
    return <button onClick={signIn}>Sign In</button>;
  }

  return (
    <button onClick={() => void signOut()}>
      Sign Out
    </button>
  );
}
```

## Available Authentication Functions

| Function or Property | Description |
|---|---|
| `status` | loading, signed-in, or signed-out |
| `userId` | Current authenticated Clerk user ID |
| `isAuthenticated` | Whether the user is authenticated |
| `isLoading` | Whether Clerk is restoring authentication |
| `error` | Last authentication error |
| `signIn()` | Opens Clerk sign-in |
| `signOut()` | Signs out through AdaptIQ backend and Clerk |
| `getAccessToken()` | Retrieves a Clerk access token |
| `getAccessToken(true)` | Forces a token refresh |

## Token Security

- Clerk manages session restoration and token renewal.
- Refresh tokens are not stored in localStorage by AdaptIQ.
- Access tokens are requested when needed.
- Simultaneous forced refresh requests share one promise.
- The Flask backend independently verifies authorization.

## Error Handling

Components should distinguish:

- Signed-out or expired sessions
- Revoked sessions
- Temporary network failures

A temporary network failure should not automatically be
treated as a successful logout.

## Backend Integration

Authenticated requests require:

Authorization: Bearer <access_token>

Current-session logout:

POST /api/auth/logout

Backend authentication uses Clerk and PostgreSQL session
validation.

## Testing

Run TypeScript checks:

```bash
npx tsc --noEmit
```

Run token-manager tests:

```bash
npx vitest run src/auth/tokenManager.test.ts
```

## Integration Notes for Tariq

Use `useAdaptIQAuth()` for shared authentication state.

Do not create a separate React authentication provider or
store Clerk tokens manually.

The existing legacy HTML pages remain separate from this
React implementation until the team completes integration.
