# 0046 Add custom text to annex hyperlinks

## Context

The package had `\annexref` and `\annexpageref`, but the v0.1 spec also
described linking arbitrary text to an annex. Without a public command,
authors had to use internal or hyperref details and the feature could not be
documented consistently.

## Decision

Add `\annexlink{label}{text}` as a public LaTeX command. It links the supplied
text to the semantic annex target established by the label. Make
`\annexpageref` use the same target for consistency, and remove internal
resolution commands from the public command reference.

Disable `\annexlink` in PDF-string contexts while retaining the displayed text
so it can be used safely in headings and bookmarks.

## Consequences

Authors can link phrases such as "see the contract" to an annex. The
implementation reuses annex `.aux` state and the existing hyperref destination;
it does not add a second reference system.
