# 0050 Remove the predecessor style and spike scripts

## Context

`legacy/` and `spike/` were reference material and throwaway experiments for the
first implementation. Nothing builds or tests against them.

## Decision

Delete both directories. This supersedes the layout in decision 0003.

## Consequences

The files remain in the git history. Older decisions and findings still name
them.
