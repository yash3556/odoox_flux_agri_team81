# Contributing

This repository is a project scaffold. The conventions below are the proposed defaults until the maintainers adopt and automate them.

## Branch names

Use a short, descriptive branch name with a type prefix:

- `feat/<short-description>` for user-visible functionality
- `fix/<short-description>` for bug fixes
- `docs/<short-description>` for documentation
- `test/<short-description>` for test-only changes
- `chore/<short-description>` for maintenance

Use lowercase words separated by hyphens. Avoid personal names and issue titles that contain spaces.

## Commits

Use Conventional Commit-style messages:

```text
<type>(<optional-scope>): <imperative summary>
```

Examples:

- `feat(bookings): add booking request validation`
- `fix(billing): reject negative meter readings`
- `docs(api): describe machine availability routes`

Keep commits focused. Include tests with behavior changes and update the relevant documentation when an interface or business rule changes.

## Review expectations

Before requesting review:

1. Run the relevant formatter, linter, and tests once those tools are configured.
2. Check that configuration examples contain no real credentials.
3. Describe behavior changes and any database or API compatibility impact.
4. Call out unresolved policy decisions rather than silently choosing a value.

## Module ownership

No individual maintainers or team assignments have been provided yet. Until maintainers are assigned, use the logical responsibility below to route review requests; this is a responsibility map, not a list of named owners.

| Area | Suggested reviewer responsibility |
| --- | --- |
| `backend/app/core/`, authentication, permissions | Backend platform / security maintainer |
| Farmers, fields, bookings, scheduling | Operations and booking domain maintainer |
| Machines, operators, jobs, maintenance, fuel, inventory, tools | Fleet operations maintainer |
| Billing, accounts, subsidies | Finance and program domain maintainer |
| Notifications and Hindi templates | Product / localization maintainer |
| Analytics | Data and reporting maintainer |
| `frontend/` | Frontend maintainer, plus the relevant domain maintainer |
| `docs/`, deployment, shared configuration | Project maintainer |

Maintainers should replace these role-based responsibilities with named owners or a formal ownership file when the team is known.
