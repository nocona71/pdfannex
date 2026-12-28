"""Check that the pages option accepts lists as well as ranges."""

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
SRC = (
    r"\documentclass{article}\pagestyle{empty}"
    r"\begin{document}P1\newpage P2\newpage P3\newpage P4\end{document}"
)
HOST = r"""\documentclass{article}\usepackage{pdfannex}
\begin{document}Host
\includeannex[page-style=empty,%s]{four.pdf}{Four}
\end{document}
"""


@unittest.skipUnless(ENGINES and shutil.which("pdflatex") and shutil.which("pdftotext"),
                     "tools missing")
class Pages(unittest.TestCase):
    def annex_text(self, engine, options):
        """Return the text of each sheet after the host page."""
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "four.tex").write_text(SRC)
            subprocess.run(["pdflatex", "-interaction=batchmode", "four.tex"], cwd=d,
                           check=True, capture_output=True)
            (d / "host.tex").write_text(HOST % options)
            env = locked.environment(tmp)
            run = subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error",
                                  "host.tex"], cwd=d, capture_output=True, text=True,
                                 errors="replace", env=env)
            self.assertEqual(run.returncode, 0, run.stdout[-2000:])
            text = subprocess.run(["pdftotext", "host.pdf", "-"], cwd=d, capture_output=True,
                                  text=True, check=True).stdout
            return [" ".join(sheet.split()) for sheet in text.split("\f")[1:-1]]

    def test_selections(self):
        cases = {
            "pages=3": ["P3"],
            "pages=2-3": ["P2", "P3"],
            "pages={1,3}": ["P1", "P3"],
            "pages={3-4,1}": ["P3", "P4", "P1"],
            "pages={1,{},3}": ["P1", "", "P3"],
            # The way to write a list for pdfannex 0.11.1 and older.
            "pages={{1,3}}": ["P1", "P3"],
            "pages={1,3},nup=2x1": ["P1 P3"],
        }
        for engine in ENGINES:
            for options, expected in cases.items():
                with self.subTest(engine=engine, options=options):
                    self.assertEqual(self.annex_text(engine, options), expected)


if __name__ == "__main__":
    unittest.main()
