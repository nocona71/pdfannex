"""pagination=continue must record physical pages under scrlttr2 (resets page counter)."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402
DOC = r"""\documentclass{scrlttr2}
\usepackage{pdfannex}
\begin{document}
\begin{letter}{X}\opening{Hi}Body.\closing{Bye}\end{letter}
\begin{letter}{Y}\opening{Hi}Body.\closing{Bye}
\includeannex[label=a,pagination=%s]{a3.pdf}{Three}
\end{letter}
\end{document}
"""


# The second page is discarded, so the annex is on the third page of the PDF.
DISCARDED = r"""\documentclass{article}
\usepackage{pdfannex}
\begin{document}
One\clearpage
\AddToHookNext{shipout/before}{\DiscardShipoutBox}Discarded\clearpage
Two
\includeannex[label=a,pagination=%s]{a3.pdf}{Three}
\end{document}
"""
ENGINES = [e for e in ("pdflatex", "lualatex", "xelatex") if shutil.which(e)]


def annex_page(mode, doc=DOC, engine="pdflatex"):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copy(ROOT / "testfiles/support/a3.pdf", work)
        (work / "l.tex").write_text(doc % mode)
        env = locked.environment(tmp)
        locked.lock_inputs(work, "l", env, [engine, "-interaction=nonstopmode", "l.tex"])
        for _ in range(2):
            subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error", "l.tex"],
                           cwd=work, check=True, capture_output=True, env=env)
        aux = (work / "l.aux").read_text()
        return int(re.search(r"\\pdfannex@newlabel\{a\}\{1\}\{(\d+)\}", aux).group(1))


@unittest.skipUnless(shutil.which("pdflatex"), "pdflatex missing")
class Pagination(unittest.TestCase):
    def test_inherit_follows_class_counter(self):
        self.assertEqual(annex_page("inherit"), 2)

    def test_continue_uses_physical_page(self):
        self.assertEqual(annex_page("continue"), 3)

    def test_continue_ignores_discarded_pages(self):
        for engine in ENGINES:
            with self.subTest(engine=engine):
                self.assertEqual(annex_page("continue", DISCARDED, engine), 3)


if __name__ == "__main__":
    unittest.main()
