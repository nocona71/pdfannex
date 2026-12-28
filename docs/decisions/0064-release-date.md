# 0064 Release Please writes the release date

## Context

`\ProvidesPackage` had the date 2026/05/01 in every release, because Release
Please updated only the version number. `\usepackage{pdfannex}[YYYY/MM/DD]`
compares dates, so it could not ask for a minimum version.

## Decision

The line has the marker `x-release-please-version-date`, and `date-format` in
`.release-please-config.json` is `%Y/%m/%d`. Release Please then writes both.

## Consequences

The date is the day on which the release pull request was last updated, which
can be earlier than the day of the release. Releases up to 0.11.0 keep the old
date.
