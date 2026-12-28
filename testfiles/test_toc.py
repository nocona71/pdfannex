"""Check the entries that toc adds to the table of contents, and their bookmarks."""

from pathlib import Path
import re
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
%s
\begin{document}
\tableofcontents
\clearpage
%s
\end{document}
"""
SECTIONS = r"\section{One}Text\clearpage\section{Two}Text" "\n"
CHAPTERS = r"\chapter{One}Text\chapter{Two}Text" "\n"


def outline(node, depth=0):
    """Return (depth, title, sheet) for each bookmark."""
    found = []
    for child in node:
        if child.tag == "item":
            found.append((depth, child.text, int(child.get("page"))))
        elif child.tag == "outline":
            found += outline(child, depth + 1)
    return found


@unittest.skipUnless(ENGINES and shutil.which("pdftohtml"), "tools missing")
class Toc(unittest.TestCase):
    def compile(self, doc, engine="pdflatex", resolved=None, check=True):
        """Return the log, the .toc, the linked contents entries and the bookmarks."""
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
                if not check:
                    return run.stdout
                self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            toc = d / "host.toc"
            xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "host.pdf"], cwd=d,
                                 capture_output=True, check=True).stdout
            root = ET.fromstring(xml)
            links = {}
            for a in root.find("page").iter("a"):
                sheet = int(a.get("href").rpartition("#")[2])
                links[sheet] = links.get(sheet, "") + "".join(a.itertext())
            top = root.find("outline")
            return (toc.read_text() if toc.exists() else "", links,
                    outline(top) if top is not None else [])

    def test_section_entry(self):
        doc = DOC % ("article", "", SECTIONS + r"""
\includeannex[toc=section]{a3.pdf}{Lease \& \emph{terms}}
\includeannex{a3.pdf}{Not listed}
\includeannex[toc]{a3.pdf}{Default level}""")
        for engine in ENGINES:
            with self.subTest(engine=engine):
                toc, links, marks = self.compile(doc, engine)
                self.assertIn("Annex 1: Lease &", links[4])
                self.assertIn("Annex 3: Default level", links[10])
                self.assertNotIn("Not listed", toc)
                self.assertRegex(toc, r"\{section\}\{Annex 1:.*\}\{4\}\{pdfannex\.1\}")
                self.assertRegex(toc, r"\{section\}\{Annex 3:.*\}\{10\}\{pdfannex\.3\}")
                self.assertEqual(marks, [
                    (0, "One", 2), (0, "Two", 3), (0, "Annex 1: Lease & terms", 4),
                    (0, "Annex 2: Not listed", 7), (0, "Annex 3: Default level", 10)])

    def test_bookmark_follows_the_entry(self):
        doc = DOC % ("book", "", CHAPTERS + r"""
\includeannex[toc]{a3.pdf}{Chapter}
\includeannex[toc=section]{a3.pdf}{Section}
\includeannex[toc=chapter,bookmark=false]{a3.pdf}{No bookmark}
\includeannex{a3.pdf}{No entry}""")
        for engine in ENGINES:
            with self.subTest(engine=engine):
                toc, _, marks = self.compile(doc, engine)
                self.assertEqual(re.findall(r"\{(\w+)\}\{Annex (\d)", toc),
                                 [("chapter", "1"), ("section", "2"), ("chapter", "3")])
                self.assertEqual([m[:2] for m in marks], [
                    (0, "One"), (0, "Two"), (0, "Annex 1: Chapter"),
                    (1, "Annex 2: Section"), (1, "Annex 4: No entry")])

    def test_classes(self):
        for name, body, level in (("scrartcl", SECTIONS, "section"),
                                  ("scrreprt", CHAPTERS, "chapter"),
                                  ("memoir", CHAPTERS, "chapter")):
            with self.subTest(name=name):
                toc, links, _ = self.compile(
                    DOC % (name, "", body + r"\includeannex[toc]{a3.pdf}{Lease}"))
                self.assertIn("{%s}{Annex 1: Lease}" % level, toc)
                self.assertTrue(any("Annex 1: Lease" in text for text in links.values()), links)

    def test_contents_macro_without_chapters(self):
        # titletoc defines \l@chapter in every class.
        toc, _, _ = self.compile(DOC % (
            "article", r"\makeatletter\def\l@chapter{\undefined}\makeatother",
            SECTIONS + r"\includeannex[toc]{a3.pdf}{Lease}"))
        self.assertIn("{section}{Annex 1: Lease}", toc)

    def test_setup_none_and_names(self):
        toc, links, _ = self.compile(DOC % (
            "article",
            r"\pdfannexsetup{toc=subsection,annex-name=Appendix}"
            r"\renewcommand\theannex{\Alph{annex}}",
            SECTIONS + r"""
\includeannex{a3.pdf}{Lease}
\includeannex[toc=none]{a3.pdf}{Notes}"""))
        self.assertIn("{subsection}{Appendix A: Lease}{4}{pdfannex.A}", toc)
        self.assertIn("Appendix A: Lease", links[4])
        self.assertNotIn("Notes", toc)

    def test_tocdepth(self):
        _, links, _ = self.compile(DOC % (
            "article", r"\setcounter{tocdepth}{1}",
            SECTIONS + r"\includeannex[toc=subsection]{a3.pdf}{Lease}"))
        self.assertNotIn("Lease", "".join(links.values()))

    def test_no_entry_by_default(self):
        toc, _, marks = self.compile(DOC % (
            "book", "", CHAPTERS + r"\includeannex{a3.pdf}{Lease}"))
        self.assertNotIn("Lease", toc)
        self.assertEqual(marks[-1][:2], (1, "Annex 1: Lease"))

    def test_placeholder(self):
        source = "pdfannex://mock/1"
        _, links, _ = self.compile(
            DOC % ("article", "", SECTIONS + r"\includeannex[toc]{%s}{Lease}" % source),
            resolved=r"\PdfAnnexProvideMissingArtifact{%s}{not-found}" % source)
        self.assertIn("Annex 1: Lease", links[4])

    def test_class_without_contents(self):
        toc, _, marks = self.compile(r"""\documentclass{scrlttr2}\usepackage{pdfannex}
\begin{document}\begin{letter}{X}\opening{Hi}Body.\closing{Bye}
\includeannex[toc=chapter]{a3.pdf}{Lease}\end{letter}\end{document}""")
        self.assertEqual(toc, "")
        self.assertEqual([m[1] for m in marks], ["Annex 1: Lease"])

    def test_levels_that_cannot_work(self):
        for level, message in (("sectoin", "Unknown toc level 'sectoin'"),
                               ("chapter", "no table of contents level 'chapter'")):
            with self.subTest(level=level):
                log = self.compile(DOC % (
                    "article", "", r"\includeannex[toc=%s]{a3.pdf}{Lease}" % level), check=False)
                self.assertIn(message, " ".join(log.replace("(pdfannex)", "").split()))


if __name__ == "__main__":
    unittest.main()
