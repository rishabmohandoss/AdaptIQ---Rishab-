import { SessionInterrupted } from "./SessionInterrupted";
import { useOrganizationPermissions } from
  "../auth/useOrganizationPermissions";

import { PermissionNavigation } from
  "./PermissionNavigation";

import { AccessDenied } from
  "./AccessDenied";

interface Props {
  organizationId: string | null;
}

export function OrganizationNavigation({
  organizationId,
}: Props) {
  const { status, permissions } =
    useOrganizationPermissions(organizationId);

  if (status === "loading") {
    return <p role="status">Loading navigation...</p>;
  }

if (status === "sign-in-required") {
  return <SessionInterrupted />;
}

  if (status === "access-denied") {
    return <AccessDenied />;
  }

  if (status === "error") {
    return (
      <p role="alert">
        Navigation is temporarily unavailable.
        Please try again.
      </p>
    );
  }

  return (
    <PermissionNavigation permissions={permissions} />
  );
}
