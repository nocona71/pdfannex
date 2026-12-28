# 0070 Standard contents lists

## Context

`\listofannexes` was built from own `.aux` entries (decision 0007), and the
contents entry was written with `\addtocontents` (decision 0065). Packages that
style contents lists or change `\addcontentsline` did not see either of them
(issue #113, items 1 and 4a).

## Decision

- `\addcontentsline` writes both entries. The entries of the list go to the file
  `<jobname>.lpa`, which `\listofannexes` reads with `\@starttoc`. The extension
  is not `.loa`, because packages for algorithms use that.
- `\l@annex` prints an entry. It is defined for all classes, because letter
  classes lack what `\@dottedtocline` needs.
- `\@currentHref` is set to the target of the annex, so the entry links to it.
- pdfannex still makes the bookmark itself. It does not depend on `tocdepth`, and
  `bookmark=false` works. The hyperref option `bookmarkstype` is changed locally
  so that hyperref does not add a second one.
- The `.aux` file gets a line `\pdfannex@entry` for each entry of the list.
  LaTeX does not notice changes in contents files; with this line it still asks
  for another run.

## Consequences

The output does not change: the pages, links and bookmarks of documents in eight
classes were identical to those of 0.15.1. After an update, LaTeX has to run twice
before the list is complete. As with `\listoffigures`, a second `\listofannexes`
in the same document is empty.

`testfiles/test_contents_lists.py` covers the file, letter classes, styling with
`titletoc`, `tocloft`, the request for another run and `.aux` files of older
versions.
