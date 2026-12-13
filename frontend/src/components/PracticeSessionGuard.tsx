import { useEffect, useState, type ReactNode } from "react";
import { useAdaptIQAuth } from "../auth/useAdaptIQAuth";
import { SessionInterrupted } from "./SessionInterrupted";

interface PracticeSessionGuardProps {
  children: ReactNode;
  onPause?: () => void;
  onResume?: () => void;
}

export function PracticeSessionGuard({
  children,
  onPause,
  onResume,
}: PracticeSessionGuardProps) {
  const { status, getAccessToken } = useAdaptIQAuth();

  const [interrupted, setInterrupted] = useState(false);
const [checkingSession, setCheckingSession] = useState(false);
const [verificationError, setVerificationError] = useState(false);
  useEffect(() => {
    if (status === "signed-out") {
      setInterrupted(true);
      onPause?.();
    }
  }, [status, onPause]);


async function handleResume() {
  if (status !== "signed-in" || checkingSession) {
    return;
  }

  setCheckingSession(true);
  setVerificationError(false);

  try {
    const token = await getAccessToken(true);

    if (!token) {
      setVerificationError(true);
      return;
    }

    const apiBase =
      import.meta.env.VITE_API_BASE_URL ??
      "http://localhost:5000";

    const response = await fetch(
      `${apiBase}/api/auth/me`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      setVerificationError(true);
      return;
    }

    setInterrupted(false);
    onResume?.();
  } catch {
    setVerificationError(true);
  } finally {
    setCheckingSession(false);
  }
}


useEffect(() => {
  function handleSignInRequired() {
    setInterrupted(true);
    onPause?.();
  }

  window.addEventListener(
    "adaptiq:sign-in-required",
    handleSignInRequired
  );

  return () => {
    window.removeEventListener(
      "adaptiq:sign-in-required",
      handleSignInRequired
    );
  };
}, [onPause]);

  return (
    <div>
      {/* Keep practice mounted during interruptions. */}
      <div
        hidden={interrupted}
        aria-hidden={interrupted}
      >
        {children}
      </div>

      {interrupted && (
        <div>
          <SessionInterrupted />

          {status === "signed-in" && (

<>
  <button
    type="button"
    onClick={handleResume}
    disabled={checkingSession}
  >
    {checkingSession
      ? "Checking session..."
      : "Continue Practice"}
  </button>

  {verificationError && (
    <p role="alert">
      We couldn't verify your session.
      Please sign in again or retry.
    </p>
  )}
</>

          )}
        </div>
      )}
    </div>
  );
}
