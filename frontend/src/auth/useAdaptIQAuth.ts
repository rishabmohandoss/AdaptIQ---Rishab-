import { useContext } from "react";

import { AuthContext } from "./AuthProvider";

export function useAdaptIQAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAdaptIQAuth must be used inside AuthProvider"
    );
  }

  return context;
}
