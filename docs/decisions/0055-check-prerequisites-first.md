# 0055 Check prerequisites before each make target

## Context

Tests skip themselves when a tool is missing, so a run could pass without
testing anything, and other targets failed late.

## Decision

`scripts/require-tools` is the only dependency map. Each build and test target
runs it first and fails with the list of missing tools and TeX files.

## Consequences

A new dependency is added there and to the devcontainer and CI. No minimum
versions are checked.
