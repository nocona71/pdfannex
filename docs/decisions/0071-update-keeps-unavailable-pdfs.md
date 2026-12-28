# 0071 `update` keeps unavailable PDFs

## Context

`update` stopped at the first source that was not available and changed nothing
(decision 0062). A document that was deleted from its archive is never
available again, so from then on no other source of the project could be
updated.

## Decision

`update` treats an unavailable source like `prepare` does: it is reported and
does not hold back the others.

- Its lock entry stays, and so does the stored PDF. The build does not change for
  this annex and shows no placeholder.
- If the stored PDF is missing too, or the source was never locked, the annex gets
  a placeholder page, as after `prepare`.
- The exit status is 3, as for `prepare`, so scripts notice an incomplete update.

Errors other than unavailability, such as an invalid PDF or a missing local
file, still leave the lock and the map unchanged.

## Consequences

After `update`, some annexes can be new while others are still old. This is
already possible when sources change at different times, and each kept source is
named. If no server can be reached, nothing changes and the status is 3 instead
of 1.
