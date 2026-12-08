# A&P-4: Roles and Organization Authorization

## Overview

AdaptIQ uses Clerk to authenticate users and PostgreSQL
to enforce role-based and organization-scoped permissions.

Authorization follows a deny-by-default policy.

## Roles

- candidate: Can access their own practice records.
- coach: Can review explicitly assigned candidates.
- organization_admin: Can manage authorized resources
  within their assigned organization.

## Permission Checks

The reusable authorization helpers are located in:

`backend/auth/permissions.py`

Available functions:

- `has_permission()`
- `require_permission()`
- `has_role()`
- `is_organization_member()`
- `is_record_owner()`
- `is_assigned_coach()`
- `can_access_candidate_record()`

## Protecting Flask Routes

Always authenticate the user before checking permissions.

Example:

```python
@app.get("/api/organizations/<uuid:organization_id>/reports")
@clerk_required
@require_permission("reports:view")
def reports(organization_id):
    return jsonify({"message": "Authorized"})
```

The organization ID must be checked against PostgreSQL
membership and permission records.

## Candidate Record Access

Before returning a candidate's record:

1. Retrieve the requested record from PostgreSQL.
2. Obtain the record owner and organization from the database.
3. Identify the requesting user using `g.user_id`.
4. Verify their role, membership, permission, and ownership
   or explicit coaching assignment.
5. Deny access when any required check fails.

Never trust a client-provided owner ID.

## Security

- Candidates cannot access other candidates' records.
- Coaches require explicit candidate assignments.
- Organization admins cannot cross organization boundaries.
- Changing a record ID or organization ID must not grant access.
- Missing permissions result in denied access.

## Testing

Run:

```bash
python -m pytest tests/ -q
```

Integration tests use `adaptiq_test` and roll back their
temporary records after each test.

## Integration Status

The authorization helpers and assignment model are implemented.
The current Flask application does not yet expose the candidate
record or coaching routes needed for production integration.

These routes must apply the authorization helpers before A&P-4
can be considered fully integrated.
