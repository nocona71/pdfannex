# 0054 Squash-merge pull requests

## Context

Merge commits carried the pull request title in their body, so release-please
listed each change twice: once for the branch commit and once for the merge.

## Decision

Allow only squash merging. The squash commit takes the pull request title and
body.

## Consequences

One commit per pull request on `main`, so the title must be a Conventional
Commit. Branch commits are not kept on `main`. Published release notes keep
their duplicates.
