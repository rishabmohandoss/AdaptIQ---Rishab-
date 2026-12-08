type Permission =
  | "practice:view"
  | "practice:create"
  | "candidate:review"
  | "organization:manage";

interface NavigationItem {
  label: string;
  path: string;
  permission: Permission;
}

interface PermissionNavigationProps {
  permissions: readonly string[];
}

const navigationItems: NavigationItem[] = [
  {
    label: "My Practice",
    path: "/practice",
    permission: "practice:view",
  },
  {
    label: "Start Practice",
    path: "/practice/new",
    permission: "practice:create",
  },
  {
    label: "Candidate Reviews",
    path: "/candidates",
    permission: "candidate:review",
  },
  {
    label: "Organization Management",
    path: "/organization",
    permission: "organization:manage",
  },
];

export function PermissionNavigation({
  permissions,
}: PermissionNavigationProps) {
  const allowed = new Set(permissions);

  const visibleItems = navigationItems.filter(
    (item) => allowed.has(item.permission)
  );

  return (
    <nav aria-label="Account navigation">
      <ul>
        {visibleItems.map((item) => (
          <li key={item.path}>
            <a href={item.path}>
              {item.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
