# 0066 References to any page of an annex

## Context

`\annexpageref` and `\annexlink` could refer only to the first page of an annex.
A page range had to be typed by hand (issue #103).

## Decision

Both commands take an optional argument: a number or `last`. No new command is
needed for the last page.

The number counts the sheets of the annex in the document, not the pages of the
source PDF. This is the only count that also works with `nup`, and pdfannex can
do it in its own page hook without internal macros of `pdfpages`.

Each sheet of a labeled annex gets a target `pdfannex.<annex>.<sheet>` and a line
in the `.aux` file. A placeholder page records the sheet `any`, which answers for
every page.

Labels are excluded from case changes, because running heads in capitals changed
them and the references showed `??`.

## Consequences

A number must be adapted when `pages` selects other pages. An annex without a
label writes nothing new. Without the optional argument, the commands work as
before. `testfiles/test_pageref.py` covers the page numbers, links and bookmarks.
