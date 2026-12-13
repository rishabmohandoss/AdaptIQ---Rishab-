export type AuthStatus =
  | "loading"
  | "signed-in"
  | "signed-out";

export type AuthErrorCode =
  | "SIGN_IN_REQUIRED"
  | "SESSION_EXPIRED"
  | "SESSION_REVOKED"
  | "NETWORK_ERROR";

export interface AuthState {
  status: AuthStatus;
  userId: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: AuthErrorCode | null;
}

export interface AuthActions {
  signIn: () => void;
  signOut: () => Promise<void>;
  getAccessToken: (
    forceRefresh?: boolean
  ) => Promise<string | null>;
}

export type AuthContextValue =
  AuthState & AuthActions;
