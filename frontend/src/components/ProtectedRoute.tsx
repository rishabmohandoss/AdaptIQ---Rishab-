import type { ReactNode } from "react";
import { useAdaptIQAuth } from "../auth/useAdaptIQAuth";

interface ProtectedRouteProps {
  children: ReactNode;
}

export function ProtectedRoute({
  children,
}: ProtectedRouteProps) {
  const { status, signIn } = useAdaptIQAuth();

  if (status === "loading") {
    return (
      <div role="status">
        <p>Checking your session...</p>
      </div>
    );
  }

  if (status === "signed-out") {
    return (
      <main>
        <h2>Sign in to continue</h2>

        <p>
          Please sign in to access your
          AdaptIQ account.
        </p>

        <button type="button" onClick={signIn}>
          Sign In
        </button>
      </main>
    );
  }

  return <>{children}</>;
}
