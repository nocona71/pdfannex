# 0047 No overfull boxes in generated PDFs

## Context

The manual had lines running past the right margin.

## Decision

Set `\emergencystretch` in the manual and fail the manual build on any overfull
box. Contributors also check the rendered pages.

## Consequences

Long unbreakable code must be moved into a `verbatim` block.
