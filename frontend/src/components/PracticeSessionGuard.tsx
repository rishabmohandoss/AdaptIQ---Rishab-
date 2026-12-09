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
  const { status } = useAdaptIQAuth();

  const [interrupted, setInterrupted] = useState(false);

  useEffect(() => {
    if (status === "signed-out") {
      setInterrupted(true);
      onPause?.();
    }
  }, [status, onPause]);

  function handleResume() {
    if (status !== "signed-in") return;

    setInterrupted(false);
    onResume?.();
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
            <button
              type="button"
              onClick={handleResume}
            >
              Continue Practice
            </button>
          )}
        </div>
      )}
    </div>
  );
}
