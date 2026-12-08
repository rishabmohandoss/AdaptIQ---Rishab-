import React from "react";
import ReactDOM from "react-dom/client";
import { ClerkProvider } from "@clerk/react";

import { AuthProvider } from "./auth/AuthProvider";
import { useAdaptIQAuth } from "./auth/useAdaptIQAuth";

const publishableKey =
  import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;

function AuthDemo() {
  const {
    status,
    userId,
    signIn,
    signOut,
  } = useAdaptIQAuth();

  if (status === "loading") {
    return <p>Checking authentication...</p>;
  }

  return (
    <main>
      <h1>AdaptIQ Authentication Test</h1>

      <p>Authentication status: {status}</p>

      {status === "signed-in" ? (
        <>
          <p>User ID: {userId}</p>
          <button onClick={() => void signOut()}>
            Sign Out
          </button>
        </>
      ) : (
        <button onClick={signIn}>
          Sign In
        </button>
      )}
    </main>
  );
}

if (!publishableKey) {
  throw new Error(
    "Missing VITE_CLERK_PUBLISHABLE_KEY"
  );
}

ReactDOM.createRoot(
  document.getElementById("root")!
).render(
  <React.StrictMode>
    <ClerkProvider publishableKey={publishableKey}>
      <AuthProvider>
        <AuthDemo />
      </AuthProvider>
    </ClerkProvider>
  </React.StrictMode>
);
