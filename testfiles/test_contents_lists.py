"""Check that the list of annexes and the contents entries use LaTeX's own mechanism."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]
DOC = r"""\documentclass{%s}
%s
\begin{document}
%s
\end{document}
"""
PACKAGE = r"\usepackage{pdfannex}"
ANNEXES = r"""
\includeannex{a3.pdf}{Lease \& \emph{terms}}
\includeannex[list=false]{a3.pdf}{Not listed}
\includeannex[toc=section]{a3.pdf}{Plan}"""


def has_file(name):
    return shutil.which("kpsewhich") and subprocess.run(
        ["kpsewhich", name], capture_output=True).returncode == 0


@unittest.skipUnless(ENGINES and shutil.which("pdftotext"), "tools missing")
class ContentsLists(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        shutil.copy(ROOT / "testfiles/support/a3.pdf", self.dir)
        self.env = locked.environment(self.tmp.name)

    def compile(self, body, preamble=PACKAGE, cls="article", engine="pdflatex", runs=2,
                clean=True):
        """Return the text of the first sheet without spaces, and the last log."""
        if clean:
            for old in self.dir.glob("host.*"):
                old.unlink()
        (self.dir / "host.tex").write_text(DOC % (cls, preamble, body))
        for _ in range(runs):
            run = subprocess.run([engine, "-interaction=nonstopmode", "host.tex"], cwd=self.dir,
                                 capture_output=True, text=True, errors="replace", env=self.env)
            errors = [line for line in run.stdout.splitlines() if line.startswith("!")]
            self.assertEqual(run.returncode, 0, errors)
        text = subprocess.run(["pdftotext", "-l", "1", "host.pdf", "-"], cwd=self.dir,
                              capture_output=True, check=True, text=True).stdout
        log = (self.dir / "host.log").read_text(errors="replace")
        return "".join(text.split()), " ".join(log.split())

    def test_contents_file(self):
        for engine in ENGINES:
            with self.subTest(engine=engine):
                text, _ = self.compile(r"\listofannexes" + ANNEXES, engine=engine)
                self.assertRegex(text, r"^AnnexesAnnex1:Lease&terms\.+2Annex3:Plan\.+8")
                self.assertNotIn("Notlisted", text)
                lines = (self.dir / "host.lpa").read_text().splitlines()
                self.assertEqual(len(lines), 2)
                self.assertRegex(lines[0], r"\\contentsline \{annex\}\{Annex 1: .*\}\{2\}"
                                           r"\{pdfannex\.1\}")

    def test_no_file_without_the_list(self):
        self.compile("X" + ANNEXES)
        self.assertFalse((self.dir / "host.lpa").exists())

    def test_letter_classes(self):
        body = (r"\begin{letter}{X}\opening{Hi}Body.\closing{Bye}\listofannexes\end{letter}"
                + ANNEXES)
        for cls in ("letter", "scrlttr2"):
            with self.subTest(cls=cls):
                text, _ = self.compile(body, cls=cls)
                self.assertRegex(text, r"AnnexesAnnex1:Lease&terms\.*2Annex3:Plan\.*8")

    def test_entries_can_be_styled(self):
        own = r"\makeatletter\renewcommand\l@annex[2]{\par[#2: #1]\par}\makeatother"
        text, _ = self.compile(r"\listofannexes" + ANNEXES, PACKAGE + own)
        self.assertIn("[8:Annex3:Plan]", text)

    @unittest.skipUnless(has_file("tocloft.sty"), "tocloft missing")
    def test_tocloft(self):
        for preamble in (PACKAGE + r"\usepackage{tocloft}", r"\usepackage{tocloft}" + PACKAGE):
            with self.subTest(preamble=preamble):
                text, _ = self.compile(r"\listofannexes\tableofcontents" + ANNEXES, preamble,
                                       runs=3)
                self.assertRegex(text, r"Annex1:Lease&terms\.+2Annex3:Plan\.+8Contents")
                self.assertRegex(text, r"ContentsAnnex3:Plan[ .]*8")

    @unittest.skipUnless(has_file("titletoc.sty"), "titletoc missing")
    def test_titletoc(self):
        style = (r"\usepackage{titletoc}"
                 r"\titlecontents{annex}[0pt]{}{STYLED }{STYLED }{ on \contentspage}")
        for preamble in (PACKAGE + style, style + PACKAGE):
            with self.subTest(preamble=preamble):
                text, _ = self.compile(r"\listofannexes" + ANNEXES, preamble)
                self.assertIn("STYLEDAnnex3:Planon8", text)

    def test_contents_entries_use_addcontentsline(self):
        spy = (r"\makeatletter\AtBeginDocument{\let\old\addcontentsline"
               r"\def\addcontentsline#1#2#3{\typeout{SPY #1 #2}\old{#1}{#2}{#3}}}\makeatother")
        _, log = self.compile(r"\listofannexes\tableofcontents" + ANNEXES, PACKAGE + spy)
        self.assertEqual(log.count("SPY lpa annex"), 2)
        self.assertEqual(log.count("SPY toc section"), 1)

    def test_rerun_is_announced(self):
        change = "may have changed"
        body = r"\listofannexes %s" + ANNEXES
        self.assertIn(change, self.compile(body % "", runs=1)[1])
        self.assertNotIn(change, self.compile(body % "", runs=1, clean=False)[1])
        self.assertIn(change, self.compile(body % r"\newpage Y", runs=1, clean=False)[1])
        self.assertNotIn(change, self.compile(body % r"\newpage Y", runs=1, clean=False)[1])

    def test_files_of_an_older_version(self):
        body = r"\listofannexes" + ANNEXES
        for old in self.dir.glob("host.*"):
            old.unlink()
        (self.dir / "host.aux").write_text(
            "\\relax\n\\pdfannex@loa{1}{Lease}{2}\n\\pdfannex@loa{3}{Plan}{8}\n")
        _, log = self.compile(body, runs=1, clean=False)
        self.assertIn("may have changed", log)
        text, log = self.compile(body, runs=1, clean=False)
        self.assertIn("Annex3:Plan", text)
        self.assertNotIn("may have changed", log)


if __name__ == "__main__":
    unittest.main()
