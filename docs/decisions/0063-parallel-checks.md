# 0063 Run the checks in parallel

## Context

CI took about five minutes for a pull request. One job installed TeX Live
(99 s), ran all test files one after another (150 s, of which `test_filenames`
took 71 s) and built the archives. The end-to-end test of the archive waited
for that job.

## Decision

- `scripts/check` runs the test files in parallel. `test_filenames` runs on its
  own because it already uses all processors.
- `scripts/check filenames` and `scripts/check other` run one part each. CI runs
  them in two jobs; `make check` still runs everything.
- A third job builds the documentation and the archives. The end-to-end test
  waits only for this job.

## Consequences

TeX Live is installed three times per run, which uses more machine time in
exchange for a shorter wait. The archives are built and tested even if a test
fails; the run as a whole still fails.
