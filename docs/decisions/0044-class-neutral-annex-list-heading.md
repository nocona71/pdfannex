# 0044 Class-neutral, overridable annex list heading

## Context

`\listofannexes` printed its heading with `\section*`. Letter classes define no
`\section`, so a document that places the list inside a `scrlttr2` letter fails
with `! Undefined control sequence. \listofannexes code ->\section *{...}`.
That contradicts `spec/03-inclusion-pipeline-and-multipass.md` ("List Heading":
do not hard-code `\section*{Annexes}`; use a class-neutral default and an
overridable heading implementation), the class independence of
`spec/05-localization-policies-and-compat.md`, which lists `letter` and
`scrlttr2` in the regression matrix, and the `scrlttr2` regression of
`spec/12-testing.md`, which must verify the list page.

## Decision

Render the heading through a new document command `\pdfannexheading{<text>}`,
which `\listofannexes` calls. Its default uses `\section*` where `\section`
exists and otherwise an unnumbered bold heading, so no class is named in the
test and sectioning classes keep their previous output. Documents redefine
`\pdfannexheading` to change the heading, for example to `\chapter*`.

## Consequences

The list works in letter classes without a workaround, and the heading is
documented as overridable. `testfiles/test_list_heading.py` covers the letter
class, a sectioning class and a redefinition.
