"""Placeholder pages for remote PDFs that cannot be fetched."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from test_cli import CLI, LATEX_ENGINES, NEEDS, PLAIN_NEEDS, ROOT, cli, sh

SERVER = "https://archive.example.invalid"
DOC = r"""\documentclass{article}
\usepackage{pdfannex}
%s
\begin{document}
See \annexref{one}, page \annexpageref{one}, and \annexref{two}, page \annexpageref{two}.
\listofannexes
\includeannex[label=one]{pdfannex://mock/1}{Invoice \& more}
\includeannex[label=two]{pdfannex://mock/2}{Letter}
\end{document}
"""
# Answers each request with the error named in ERROR-<number>, or with a PDF:
# the file named in PDF-<number>, or else "pdf".
RESOLVER = r"""
local dir = os.getenv("MOCK_DIR")
local function read(name)
  local f = io.open(dir .. "/" .. name); if not f then return end
  local s = f:read("a"); f:close(); return s
end
local request = io.stdin:read("a")
if request:find('"operation":"describe"', 1, true) then
  io.write('{"protocolVersions":[1],"schemes":["mock"],"capabilities":["resolve"]}')
  return
end
local log = io.open(dir .. "/calls", "a"); log:write("call\n"); log:close()
local out, seen = {}, {}
for n in request:gmatch("pdfannex://mock/(%d+)") do
  if not seen[n] then
    seen[n] = true
    local id = '{"id":"pdfannex://mock/' .. n .. '",'
    local code = read("ERROR-" .. n)
    if code then
      out[#out + 1] = id .. '"error":{"code":"' .. code .. '","message":"SERVER failed"}}'
    else
      out[#out + 1] = id .. '"resolved":"pdfannex://mock/' .. n .. '","artifact":{"path":"'
        .. dir .. '/' .. (read("PDF-" .. n) or "pdf") .. '"}}'
    end
  end
end
io.write('{"protocolVersion":1,"results":[' .. table.concat(out, ",") .. ']}')
""".replace("SERVER", SERVER)


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.project = self.d / "project"
        self.mock = self.d / "mock"
        empty = self.d / "texmf"
        for folder in (self.project, self.mock, empty):
            folder.mkdir()
        shutil.copy(ROOT / "testfiles/support/a1.pdf", self.mock / "pdf")
        (self.mock / "pdfannex-resolver-mock").write_text(RESOLVER)
        path = [d for d in os.environ["PATH"].split(os.pathsep) if not (Path(d) / "pdfannex").exists()]
        self.env = {"PATH": os.pathsep.join([str(self.mock), *path]), "MOCK_DIR": self.mock.as_posix(),
                    "TEXMFHOME": str(empty), "TEXMFLOCAL": str(empty),
                    "TEXMFSCRIPTS": f"{ROOT / 'cli'}{os.pathsep}"}
        self.write()
        cli(self.project, "init")

    def write(self, preamble=""):
        (self.project / "host.tex").write_text(DOC % preamble)

    def break_(self, number, code):
        (self.mock / f"ERROR-{number}").write_text(code)

    def recover(self, number):
        (self.mock / f"ERROR-{number}").unlink()

    def calls(self):
        log = self.mock / "calls"
        return len(log.read_text().splitlines()) if log.exists() else 0

    def latex(self, engine="pdflatex", runs=2):
        for _ in range(runs):
            run = sh([engine, "-interaction=nonstopmode", "-halt-on-error", "host.tex"],
                     self.project, check=False, env=self.env)
        return run

    def prepare(self, command="prepare"):
        return cli(self.project, command, "host.tex", check=False, env=self.env)

    def latexmk(self):
        return sh(["latexmk", "-pdf", "-interaction=nonstopmode", "host.tex"],
                  self.project, check=False, env=self.env)

    def text(self):
        out = sh(["pdftotext", "-layout", "-enc", "ASCII7", "host.pdf", "-"], self.project).stdout
        return " ".join(out.split())

    def log(self):
        # TeX breaks log lines at 79 characters; LaTeX prefixes continued ones.
        lines = (self.project / "host.log").read_text(errors="replace").splitlines()
        return " ".join(" ".join(lines).replace("(pdfannex)", "").split())

    def lock(self):
        return json.loads((self.project / "pdfannex.lock").read_text())["sources"]

    def map(self):
        return (self.project / ".pdfannex/resolved.tex").read_text()


@unittest.skipUnless(NEEDS, "texlua/pdflatex/pdftotext missing")
class Placeholders(Project):
    def test_unfetched_pdf_gives_a_placeholder_and_a_warning(self):
        run = self.latex()
        self.assertEqual(run.returncode, 0, run.stdout)
        text = self.text()
        self.assertIn("See Annex 1, page 2, and Annex 2, page 3.", text)
        self.assertIn("Annex 1: Invoice & more This page is a placeholder.", text)
        self.assertIn("has not been fetched yet", text)
        self.assertIn("pdfannex://mock/2", text)
        self.assertIn("Placeholder for 'pdfannex://mock/1'", self.log())
        self.assertIn("2 annexes are placeholders", self.log())

    @unittest.skipUnless(PLAIN_NEEDS, "an engine is missing")
    def test_every_engine(self):
        for engine in LATEX_ENGINES:
            with self.subTest(engine):
                run = self.latex(engine)
                self.assertEqual(run.returncode, 0, run.stdout)
                self.assertIn("Annex 2, page 3.", self.text())

    def test_each_reason_is_on_the_page_without_the_resolver_message(self):
        self.latex(runs=1)
        for code, reason in (("temporarily-unavailable", "did not respond"),
                             ("authentication-required", "access"),
                             ("permission-denied", "no permission"),
                             ("resource-not-found", "was not found"),
                             ("unsupported-client", "program is not installed"),
                             ("never-heard-of", "could not be fetched")):
            with self.subTest(code):
                self.break_(1, code)
                run = self.prepare()
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn(SERVER, run.stderr)
                self.assertEqual(self.latex().returncode, 0)
                self.assertIn(reason, self.text())
                self.assertIn(reason, self.log())
                for name in ("host.pdf", "host.log", "pdfannex.lock", ".pdfannex/resolved.tex"):
                    self.assertNotIn(SERVER.encode(), (self.project / name).read_bytes())

    def test_unknown_code_cannot_inject_tex(self):
        self.latex(runs=1)
        self.break_(1, "x}\\\\input{y")
        self.assertEqual(self.prepare().returncode, 3)
        self.assertNotIn("input", self.map())

    def test_unusual_source_name(self):
        source = "mock/\u00dcber \\& 50\\%_x \\#1/"
        (self.project / "host.tex").write_text(
            (DOC % "").replace("mock/2", source), encoding="utf-8")
        for engine in LATEX_ENGINES:
            if shutil.which(engine):
                with self.subTest(engine):
                    run = self.latex(engine)
                    self.assertEqual(run.returncode, 0, run.stdout)
                    self.assertIn("ber & 50%_x #1/", self.text())

    def test_missing_resolver(self):
        self.latex(runs=1)
        (self.mock / "pdfannex-resolver-mock").unlink()
        self.assertEqual(self.prepare().returncode, 3)
        self.assertEqual(self.latex().returncode, 0)
        self.assertIn("resolver for this source is not installed", self.text())

    def test_other_pdfs_are_locked_and_the_missing_one_is_retried(self):
        self.latex(runs=1)
        self.break_(1, "temporarily-unavailable")
        self.prepare()
        self.assertEqual(list(self.lock()), ["pdfannex://mock/2"])
        self.latex()
        self.assertIn("1 annex is a placeholder", self.log())
        self.recover(1)
        self.assertEqual(self.prepare().returncode, 0)
        self.assertEqual(len(self.lock()), 2)
        self.latex()
        self.assertNotIn("placeholder", self.text())

    def test_locked_pdf_needs_no_server(self):
        self.latex(runs=1)
        self.prepare()
        self.break_(1, "temporarily-unavailable")
        self.assertEqual(self.prepare().returncode, 0)

    def test_lost_copy_keeps_its_lock_entry(self):
        self.latex(runs=1)
        self.prepare()
        before = self.lock()
        shutil.rmtree(self.project / ".pdfannex")
        self.break_(1, "temporarily-unavailable")
        self.assertEqual(self.prepare().returncode, 3)
        self.assertEqual(self.lock(), before)
        self.latex()
        self.assertIn("1 annex is a placeholder", self.log())

    def offer_new_version(self, number):
        shutil.copy(ROOT / "testfiles/support/a3.pdf", self.mock / "new")
        (self.mock / f"PDF-{number}").write_text("new")

    def test_update_keeps_a_lost_pdf_and_advances_the_others(self):
        one, two = "pdfannex://mock/1", "pdfannex://mock/2"
        self.latex(runs=1)
        self.prepare()
        before = self.lock()
        self.offer_new_version(2)
        for code in ("resource-not-found", "temporarily-unavailable", "permission-denied"):
            with self.subTest(code):
                self.break_(1, code)
                run = self.prepare("update")
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn(f"{one}: {code}", run.stderr)
                self.assertIn(f"{one}: not updated, the locked PDF is kept", run.stderr)
                self.assertNotIn("placeholder", run.stderr)
                self.assertEqual(self.lock()[one], before[one])
                self.assertNotEqual(self.lock()[two]["sha256"], before[two]["sha256"])
        self.assertEqual(self.prepare("verify").returncode, 0)
        self.latex()
        self.assertNotIn("placeholder", self.text())

    def test_update_without_any_server_changes_nothing(self):
        self.latex(runs=1)
        self.prepare()
        files = [self.project / "pdfannex.lock", self.project / ".pdfannex/resolved.tex"]
        before = [f.read_bytes() for f in files]
        (self.mock / "pdfannex-resolver-mock").unlink()
        run = self.prepare("update")
        self.assertEqual(run.returncode, 3)
        self.assertEqual(run.stderr.count("the locked PDF is kept"), 2)
        self.assertEqual([f.read_bytes() for f in files], before)

    def test_update_with_a_lost_copy_keeps_the_lock_entry(self):
        self.latex(runs=1)
        self.prepare()
        before = self.lock()
        shutil.rmtree(self.project / ".pdfannex")
        self.break_(1, "resource-not-found")
        run = self.prepare("update")
        self.assertEqual(run.returncode, 3)
        self.assertNotIn("is kept", run.stderr)
        self.assertIn("1 PDF(s) not available", run.stderr)
        self.assertEqual(self.lock(), before)
        self.latex()
        self.assertIn("1 annex is a placeholder", self.log())

    def test_update_with_a_source_that_was_never_locked(self):
        self.latex(runs=1)
        self.break_(1, "resource-not-found")
        run = self.prepare("update")
        self.assertEqual(run.returncode, 3)
        self.assertIn("1 PDF(s) not available", run.stderr)
        self.assertEqual(list(self.lock()), ["pdfannex://mock/2"])

    def test_update_with_an_error_changes_nothing(self):
        self.latex(runs=1)
        self.prepare()
        before = self.lock(), self.map()
        self.offer_new_version(2)
        for code in ("invalid-artifact", "invalid-source"):
            with self.subTest(code):
                self.break_(1, code)
                self.assertEqual(self.prepare("update").returncode, 1)
                self.assertEqual((self.lock(), self.map()), before)

    def test_invalid_source_is_still_an_error(self):
        self.latex(runs=1)
        self.break_(1, "invalid-source")
        self.assertEqual(self.prepare().returncode, 1)
        self.assertFalse(self.lock())

    def test_strict_turns_placeholders_into_errors(self):
        self.write(r"\pdfannexsetup{strict}")
        run = self.latex(runs=1)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("is not resolved", run.stdout)

    def test_placeholder_can_be_redefined(self):
        self.write(r"\renewcommand\pdfannexplaceholder[3]{Platzhalter #1}")
        self.assertEqual(self.latex().returncode, 0)
        self.assertIn("Platzhalter Annex 2: Letter", self.text())

    def test_verify_reports_a_placeholder_once(self):
        self.latex(runs=1)
        self.break_(1, "temporarily-unavailable")
        self.prepare()
        run = self.prepare("verify")
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stderr.strip(), "pdfannex: pdfannex://mock/1: requested but not locked")


@unittest.skipUnless(NEEDS and shutil.which("latexmk"), "TeX tools or latexmk missing")
class PlaceholdersWithLatexmk(Project):
    def test_build_succeeds_and_next_build_fetches_the_pdf(self):
        self.break_(1, "temporarily-unavailable")
        run = self.latexmk()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("did not respond", self.text())
        self.assertEqual(self.calls(), 1, "one attempt per build")
        self.recover(1)
        run = self.latexmk()  # the document itself has not changed
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertNotIn("placeholder", self.text())
        calls = self.calls()
        self.latexmk()
        self.assertEqual(self.calls(), calls, "locked PDFs need no resolver")

    def test_strict_fails_only_if_the_pdf_stays_missing(self):
        self.write(r"\pdfannexsetup{strict}")
        self.break_(1, "temporarily-unavailable")
        run = self.latexmk()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("did not respond", self.log())
        self.recover(1)
        run = self.latexmk()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertNotIn("placeholder", self.text())


if __name__ == "__main__":
    unittest.main()
