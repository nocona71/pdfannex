# 0052 The spec describes current behavior

## Context

The spec was written as the v0.1 implementation contract. At 0.8.0 parts of it
were obsolete or differed from the code.

## Decision

- The spec describes current behavior; implementation phases are removed.
- The MCP bridge spike is dropped: Resolver Protocol 1 shipped and was validated
  with the Paperless-ngx adapter. MCP and resource-provider material is removed.
- `fullpage` stays the default layout, so existing documents do not change.
- The tested classes are `article`, `report`, `scrartcl`, `scrlttr2`, `memoir`.

## Consequences

The "Annexes" parent bookmark remains open (issue #20).
