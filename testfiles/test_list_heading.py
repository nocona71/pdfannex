"""The annex list heading must be class-neutral and overridable.

Letter classes such as scrlttr2 define no \\section, so the list heading must
not depend on it (spec/03, "List Heading"; spec/05 class independence).
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "testfiles"))
import locked  # noqa: E402

LETTER = r"""\documentclass{scrlttr2}
\usepackage{pdfannex}
\pdfannexsetup{annex-name=Enclosure, heading=Enclosures}
%s
\begin{document}
\begin{letter}{X}\opening{Hi}
Body, see \annexref{a}.
\closing{Bye}
\listofannexes
\end{letter}
\includeannex[label=a]{a3.pdf}{Three}
\end{document}
"""

ARTICLE = r"""\documentclass{article}
\usepackage{pdfannex}
\begin{document}
Body.
\listofannexes
\includeannex[label=a]{a3.pdf}{Three}
\end{document}
"""

OVERRIDE = r"\renewcommand\pdfannexheading[1]{\par\textit{Attached: #1}\par}"


def build(source, jobname="d"):
    """Build source and return the text of its first page."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copy(ROOT / "testfiles/support/a3.pdf", work)
        (work / f"{jobname}.tex").write_text(source)
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "TEXINPUTS": f"{ROOT / 'tex'}:"}
        build_cmd = ["pdflatex", "-interaction=nonstopmode", f"{jobname}.tex"]
        locked.lock_inputs(work, jobname, env, build_cmd)
        for _ in range(2):
            subprocess.run([*build_cmd, "-halt-on-error"], cwd=work, check=True,
                           capture_output=True, env=env)
        text = subprocess.run(["pdftotext", "-f", "1", "-l", "1", f"{jobname}.pdf", "-"],
                              cwd=work, check=True, capture_output=True, env=env, text=True)
        return text.stdout


@unittest.skipUnless(shutil.which("pdflatex") and shutil.which("pdftotext"), "tools missing")
class ListHeading(unittest.TestCase):
    def test_letter_class_without_section(self):
        text = build(LETTER % "")
        self.assertIn("Enclosures", text)
        self.assertIn("Enclosure 1: Three", text)

    def test_sectioning_class_still_uses_a_heading(self):
        text = build(ARTICLE)
        self.assertIn("Annexes", text)
        self.assertIn("Annex 1: Three", text)

    def test_heading_is_overridable(self):
        text = build(LETTER % OVERRIDE)
        self.assertIn("Attached: Enclosures", text)


if __name__ == "__main__":
    unittest.main()
