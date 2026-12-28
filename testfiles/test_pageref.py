"""Check references to the first, an inner and the last page of an annex."""

from itertools import groupby
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]
DOC = r"""\documentclass{%s}
\usepackage{pdfannex}
\begin{document}
%s
\end{document}
"""


@unittest.skipUnless(ENGINES and shutil.which("pdftohtml"), "tools missing")
class PageReferences(unittest.TestCase):
    def compile(self, doc, engine="pdflatex", resolved=None):
        """Return the first sheet's lines without spaces, its links as (text, sheet), and the
        bookmarks."""
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            shutil.copy(ROOT / "testfiles/support/a3.pdf", d)
            if resolved:
                (d / ".pdfannex").mkdir()
                (d / ".pdfannex/resolved.tex").write_text(resolved)
            (d / "host.tex").write_text(doc)
            env = locked.environment(tmp)
            for _ in range(3):
                run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=d,
                                     capture_output=True, text=True, errors="replace", env=env)
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "host.pdf"], cwd=d,
                                 capture_output=True, check=True).stdout
            root = ET.fromstring(xml)
            page = root.find("page")
            lines = {}
            for text in page.iter("text"):
                lines.setdefault(text.get("top"), []).append("".join("".join(text.itertext()).split()))
            # A reference shown as ?? has no target; XeLaTeX leaves its link empty.
            targets = [(a, a.get("href").rpartition("#")[2]) for a in page.iter("a")]
            links = [("".join(a.itertext()).strip(), int(sheet)) for a, sheet in targets if sheet]
            return (["".join(line) for line in lines.values()], links,
                    [item.text for item in root.iter("item")])

    def test_pages_and_links(self):
        refs = "\n\n".join(
            r"%s \annexpageref{%s}, \annexpageref[2]{%s}, \annexpageref[last]{%s}." % ((n,) * 4)
            for n in ("whole", "list", "nup", "roman"))
        doc = DOC % ("article", refs + r"""

Read \annexlink[2]{whole}{inner}, \annexlink[last]{whole}{end}, \annexlink{whole}{start}.
\includeannex[label=whole]{a3.pdf}{Whole}
\includeannex[label=list,pages={1,3}]{a3.pdf}{List}
\includeannex[label=nup,nup=2x1]{a3.pdf}{Two-up}
\clearpage\pagenumbering{roman}
\includeannex[label=roman,pages=2-3]{a3.pdf}{Roman}""")
        for engine in ENGINES:
            with self.subTest(engine=engine):
                lines, links, _ = self.compile(doc, engine)
                self.assertEqual(lines[:4], [
                    "whole2,3,4.", "list5,6,6.", "nup7,8,8.", "romani,ii,ii."])
                # pdftohtml joins neighbouring links to the same page.
                self.assertEqual([sheet for sheet, _ in groupby(s for _, s in links)],
                                 [2, 3, 4, 5, 6, 7, 8, 9, 10, 3, 4, 2])
                self.assertEqual([text.rstrip(",.") for text, _ in links[-3:]],
                                 ["inner", "end", "start"])

    def test_missing_page_and_label(self):
        lines, _, _ = self.compile(DOC % ("article", r"""
A\annexpageref[4]{a}B\annexpageref[last]{no}C\annexlink[4]{a}{text}
\includeannex[label=a]{a3.pdf}{Three}"""))
        self.assertEqual(lines[0], "A??B??Ctext")

    def test_places_that_treat_text_differently(self):
        refs = r"\annexpageref{a}/\annexpageref[2]{a}/\annexpageref[last]{a}"
        doc = DOC % ("article", r"""
Text\footnote{Foot REFS}
\begin{table}[h]\caption{Caption REFS}
\begin{tabular}{l}\annexlink[last]{a}{cell} REFS\\\end{tabular}\end{table}
\section{Heading REFS\protect\footnote{Headfoot REFS}}
\section[{Short REFS}]{Long}
\fbox{\parbox{6cm}{Box REFS}}

\MakeUppercase{Upper REFS}

Spaces \annexpageref[ 2 ]{a}
\includeannex[label=a]{a3.pdf}{Title REFS}
\listofannexes""".replace("REFS", refs))
        for engine in ENGINES:
            with self.subTest(engine=engine):
                lines, _, marks = self.compile(doc, engine)
                text = "\n".join(lines)
                for place in ("Foot", "Caption", "cell", "Heading", "Headfoot", "Box", "UPPER"):
                    self.assertIn(place + "2/3/4", text)
                self.assertIn("Spaces3", text)
                self.assertNotIn("??", text)
                self.assertIn("Short 2/3/4", marks)
                self.assertIn("Annex 1: Title 2/3/4", marks)

    def test_heading_and_bookmark(self):
        for engine in ENGINES:
            with self.subTest(engine=engine):
                lines, _, marks = self.compile(DOC % ("article", r"""
\section{Pages \annexpageref{a} to \annexpageref[last]{a}, \annexlink[2]{a}{inner}
  and \annexlink{a}{start}, not \annexpageref[9]{a}}
\includeannex[label=a]{a3.pdf}{Three}"""), engine)
                self.assertEqual(lines[0], "1Pages2to4,innerandstart,not??")
                self.assertEqual(marks[0], "Pages 2 to 4, inner and start, not ??")

    def test_continued_pagination(self):
        lines, links, _ = self.compile(DOC % ("scrlttr2", r"""
\begin{letter}{X}\opening{Hi}
Pages \annexpageref{a} to \annexpageref[last]{a}.\closing{Bye}\end{letter}
\begin{letter}{Y}\opening{Hi}Body.\closing{Bye}
\includeannex[label=a,pagination=continue]{a3.pdf}{Three}\end{letter}"""))
        self.assertIn("Pages3to5.", lines)
        self.assertEqual([sheet for _, sheet in links], [3, 5])

    def test_placeholder_stands_for_every_page(self):
        source = "pdfannex://mock/1"
        lines, links, _ = self.compile(DOC % ("article", r"""
\annexpageref{a}, \annexpageref[1]{a}, \annexpageref[7]{a}, \annexpageref[last]{a}
\includeannex[label=a]{%s}{Lease}""" % source),
            resolved=r"\PdfAnnexProvideMissingArtifact{%s}{not-found}" % source)
        self.assertEqual(lines[0], "2,2,2,2")
        self.assertEqual({sheet for _, sheet in links}, {2})


if __name__ == "__main__":
    unittest.main()
