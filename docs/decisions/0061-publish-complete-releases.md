# 0061 Publish a release once it has its files

## Context

Release Please published a release at once, and its files followed about five
minutes later. Until then the install command, which downloads from
`releases/latest`, failed with error 404 (decision 0045).

## Decision

Release Please creates the release as a draft. `ctan-release.yml` attaches the
files and then publishes it. Release Please still creates the tag at once,
because the workflow checks it out and Release Please needs it to find the
previous release.

## Consequences

The latest release always has its files. If a check or the build fails, the
release stays a draft and users keep getting the previous version; re-running
the failed job publishes it.
