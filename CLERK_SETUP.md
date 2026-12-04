# AdaptIQ — Clerk Authentication Setup

## Overview

AdaptIQ uses Clerk as its authentication provider. This setup allows team members to use the same Clerk development application while working on separate GitHub branches.

## 1. Get the Clerk application credentials

1. Sign in to the Clerk Dashboard at https://dashboard.clerk.com/.
2. Select the AdaptIQ development application.
3. Navigate to API Keys.
4. Obtain the publishable key and secret key through approved team access.

Never commit the Clerk secret key to GitHub.

## 2. Configure your local environment

From the backend directory, create a local environment file:

```bash
cp .env.example .env
```

Update the local `.env` file with your PostgreSQL connection string and Clerk credentials:

```dotenv
DATABASE_URL=your_postgresql_connection_string
CLERK_PUBLISHABLE_KEY=your_publishable_key
CLERK_SECRET_KEY=your_secret_key
```

The `.env` file must remain excluded from Git.

The browser app also needs the Clerk **publishable** key. The local preview
server (`python -B local_server.py` from the repository root) reads it from
the process environment or the root `.env`. You can also copy
`config.example.js` to `config.js` in the repository root and set:

```js
window.ADAPTIQ_CONFIG = {
  claudeApiKey: "",
  clerkPublishableKey: "pk_test_your_publishable_key",
};
```

`config.js` is git-ignored. The publishable key is intended for browser use;
never put the Clerk secret key in this file. For deployment, provide `config.js`
to the static hosting output without committing it.

In the Clerk Dashboard, enable the account creation and sign-in methods the
team wants students and testers to use. Configure verified email addresses as
unique identifiers so the same verified email cannot create a second account.
Enable password recovery if passwords are enabled. Clerk's sign-in and sign-up
components display field validation, duplicate-identity, verification, and
recovery errors.

For backend account provisioning, configure a Clerk webhook for
`user.created` that points to `https://<backend-host>/api/webhooks/clerk`.
Copy the webhook signing secret into `CLERK_WEBHOOK_SIGNING_SECRET` in the
backend environment. The backend accepts only a verified primary email and
rejects an email already linked to another local account.

## 3. Install backend dependencies

From the `backend` directory:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 4. Start the Flask backend

```bash
python -m flask --app app:create_app run --debug --port 5000
```

The backend health endpoint is available at:

http://127.0.0.1:5000/api/health

## 5. Development responsibilities

- **Account & Sign-In:** Clerk registration, login, logout, and frontend integration.
- **A&P-2:** Clerk token verification, database identity validation, and protected Flask endpoints.
- **A&P-3:** Session refresh and expiration behavior, coordinated with Clerk's session management.


## Security

- Never commit Clerk secret keys or service credentials.
- Use only approved development credentials for local testing.
- Do not expose backend secret keys in frontend JavaScript.
- Use HTTPS for deployed authentication requests.
- Flask debug mode is for local development only.
