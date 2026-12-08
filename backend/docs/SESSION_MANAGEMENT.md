## A&P-3: Session Management and Renewal

### Authentication and Token Renewal
AdaptIQ uses Clerk for authentication and automatic session-token renewal. The frontend retrieves fresh Clerk tokens when necessary, allowing users to continue practice sessions without signing in repeatedly.

### Simultaneous Refresh Requests
The frontend uses a shared pending promise to coordinate overlapping forced-refresh requests. This prevents the application from initiating duplicate token requests through its API helper.

### Session Expiration and Inactivity
The Flask backend enforces the following provisional local session policies:
- Maximum session duration: 8 hours.
- Inactivity timeout: 30 minutes.
- Revoked and expired sessions are denied access.

These values should be confirmed with the team before production deployment.

### Logout
The Flask logout endpoint revokes the PostgreSQL session and requests revocation of the corresponding Clerk session.

### When Users Must Sign In Again
Users must authenticate again when:
- Their Clerk session expires or is revoked.
- Their PostgreSQL session reaches its absolute expiration.
- Their PostgreSQL session exceeds the inactivity timeout.
- Their account is disabled.
- Their session is revoked during logout.

### Testing
Successfully verified:
- Clerk sign-in and backend authentication.
- PostgreSQL user/session validation.
- Fresh Clerk token retrieval.
- Authenticated Flask requests returning HTTP 200.
- Concurrent frontend refresh requests.
- Automated authentication and logout tests.

### Acceptance Criteria Note
Clerk-managed token renewal replaces the proposed custom Flask refresh-token system. The original requirements for a Flask refresh endpoint, custom token rotation, and reuse detection remain subject to team or sponsor approval of this alternative design.