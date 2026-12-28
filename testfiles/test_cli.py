"""End-to-end tests of local file inclusion and the optional CLI."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

CLI = ROOT / "cli" / "pdfannex"
NEEDS = shutil.which("texlua") and shutil.which("pdflatex") and shutil.which("pdftotext")
LATEX_ENGINES = ("pdflatex", "xelatex", "lualatex")
PLAIN_NEEDS = shutil.which("pdftotext") and all(shutil.which(engine) for engine in LATEX_ENGINES)
LOCAL_NAMES = (
    "sub dir/Steuerbescheid 2025 \u00dc.pdf",
    "100%.pdf",
    "a&b#c_d.pdf",
    "x?y=1.pdf",
    "-option.pdf",
    "literal%41.pdf",
)

if os.name == "nt":  # Windows has no such file names
    LOCAL_NAMES = tuple(name for name in LOCAL_NAMES if "?" not in name)

SRC = r"\documentclass{article}\pagestyle{empty}\begin{document}%s\end{document}"
HOST = r"""\documentclass{article}\usepackage{pdfannex}
\begin{document}
\includeannex[page-style=empty]{%s}{Doc}
\end{document}
"""


# LuaTeX does not recognise symbolic links on Windows (docs/security-review.md).
links_unknown_on_windows = unittest.expectedFailure if os.name == "nt" else lambda test: test


def sh(cmd, cwd, check=True, env=None, **kw):
    run_env = os.environ.copy()
    run_env.update({"HOME": str(cwd), "TEXINPUTS": f"{ROOT / 'tex'}{os.pathsep}"})
    if env:
        run_env.update(env)
    try:
        return subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, check=check, env=run_env, **kw
        )
    except subprocess.CalledProcessError as exc:
        raise AssertionError(
            f"command failed ({exc.returncode}): {cmd!r}\n"
            f"stdout:\n{exc.stdout}\nstderr:\n{exc.stderr}"
        ) from exc


def pdf(cwd, name, text):
    (Path(cwd) / f"{name}.tex").write_text(SRC % text)
    sh(["pdflatex", "-interaction=batchmode", f"{name}.tex"], cwd)


def tex_file_argument(name):
    return name.replace("%", r"\%").replace("#", r"\#").replace("&", r"\&").replace("_", r"\_")


def latex(cwd, source="a.pdf"):
    (Path(cwd) / "host.tex").write_text(HOST % source)
    return sh(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "host.tex"], cwd, check=False)


def write_requests(cwd, *sources):
    (Path(cwd) / "host.pdfannex-requests").write_text(
        "".join(s.encode().hex().upper() + "\n" for s in sources))


def cli(cwd, *args, check=True, env=None):
    return sh(["texlua", str(CLI), *args], cwd, check=check, env=env)


def text(cwd):
    return sh(["pdftotext", "host.pdf", "-"], cwd).stdout


@unittest.skipUnless(PLAIN_NEEDS, "pdflatex/xelatex/lualatex/pdftotext missing")
class PlainLocalFileNames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        includes = []
        for i, name in enumerate(LOCAL_NAMES):
            pdf(self.d, f"source{i}", f"NAME{i}")
            path = self.d / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(self.d / f"source{i}.pdf", path)
            includes.append(
                r"\includeannex[page-style=empty]{%s}{N%d}" % (tex_file_argument(name), i)
            )
        (self.d / "host.tex").write_text(
            r"\documentclass{article}\usepackage[utf8]{inputenc}\usepackage{pdfannex}"
            r"\pagestyle{empty}\begin{document}" + "".join(includes) + r"\end{document}"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_local_names_are_literal_across_engines_without_the_cli(self):
        for engine in LATEX_ENGINES:
            with self.subTest(engine=engine):
                run = sh(
                    [engine, "-interaction=nonstopmode", "-halt-on-error", "host.tex"],
                    self.d,
                    check=False,
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                output = text(self.d)
                for i in range(len(LOCAL_NAMES)):
                    self.assertIn(f"NAME{i}", output)
                self.assertFalse((self.d / "host.pdfannex-requests").exists())


@unittest.skipUnless(NEEDS, "texlua/pdflatex/pdftotext missing")
class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        pdf(self.d, "a", "ALPHA")
        pdf(self.d, "b", "BETA")
        cli(self.d, "init")

    def tearDown(self):
        self.tmp.cleanup()

    def lock(self):
        latex(self.d)
        return cli(self.d, "prepare", "host.tex")

    def test_files_are_confined_to_the_project(self):
        (self.d / "sub").mkdir()
        cases = [("../x.pdf", "permission-denied"),
                 ("/etc/passwd", "invalid-source"),
                 ("pdfannex://file/a.pdf?rev=2", "unsupported-source-option"),
                 ("missing.pdf", "resource-not-found")]
        try:
            target = self.d / "target.pdf"
            target.write_bytes(b"")
            os.symlink(target, self.d / "link.pdf")
            if os.name != "nt":  # see links_unknown_on_windows
                cases.append(("link.pdf", "permission-denied"))
        except (NotImplementedError, OSError):
            pass
        for src, code in cases:
            write_requests(self.d, src)
            run = cli(self.d, "prepare", "host.tex", check=False)
            self.assertNotEqual(run.returncode, 0, src)
            self.assertIn(code, run.stderr, src)
            self.assertFalse((self.d / "pdfannex.lock").read_text().count("passwd"), src)

    def test_lock_store_and_rebuild(self):
        self.assertIn("1 source(s) locked", self.lock().stdout)
        lock = json.loads((self.d / "pdfannex.lock").read_text())
        entry = lock["sources"]["pdfannex://file/a.pdf"]
        self.assertTrue((self.d / ".pdfannex/objects/sha256" / entry["sha256"][:2]
                         / f"{entry['sha256']}.pdf").exists())
        self.assertEqual(entry["resolver"], "file")
        self.assertEqual(latex(self.d).returncode, 0)
        self.assertIn("ALPHA", text(self.d))
        cli(self.d, "verify", "host.tex")

    def test_build_ignores_changed_source_until_update(self):
        self.lock()
        shutil.copy(self.d / "b.pdf", self.d / "a.pdf")
        latex(self.d)
        self.assertIn("ALPHA", text(self.d))
        self.assertIn("update-available", cli(self.d, "status", "host.tex").stdout)
        self.assertEqual(cli(self.d, "prepare", "host.tex").returncode, 0)  # fast path
        self.assertIn("ALPHA", text(self.d))
        cli(self.d, "update", "host.tex")
        latex(self.d)
        self.assertIn("BETA", text(self.d))
        self.assertIn("up-to-date", cli(self.d, "status", "host.tex").stdout)

    def test_exact_recovery_and_hash_mismatch(self):
        self.lock()
        shutil.rmtree(self.d / ".pdfannex/objects")
        self.assertEqual(cli(self.d, "prepare", "host.tex").returncode, 0)
        shutil.rmtree(self.d / ".pdfannex/objects")
        shutil.copy(self.d / "b.pdf", self.d / "a.pdf")
        run = cli(self.d, "prepare", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("hash mismatch", run.stderr)

    def test_corrupt_store_fails_verify(self):
        self.lock()
        obj = next((self.d / ".pdfannex/objects").rglob("*.pdf"))
        obj.write_bytes(obj.read_bytes() + b"tamper")
        run = cli(self.d, "verify", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("hash does not match", run.stderr)

    def test_failed_batch_keeps_old_lock(self):
        self.lock()
        before = (self.d / "pdfannex.lock").read_text()
        write_requests(self.d, "a.pdf", "missing.pdf")
        run = cli(self.d, "update", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("resource-not-found", run.stderr)
        self.assertEqual((self.d / "pdfannex.lock").read_text(), before)

    def test_unusual_file_names(self):
        (self.d / "sub dir").mkdir()
        names = ["sub dir/Steuerbescheid 2025 \u00dc.pdf", "100%.pdf", "a&b#c_d.pdf"]
        if os.name != "nt":
            names.append("x?y=1.pdf")
        for i, name in enumerate(names):
            pdf(self.d, f"n{i}", f"NAME{i}")
            shutil.move(self.d / f"n{i}.pdf", self.d / name)
        tex = "".join(r"\includeannex[page-style=empty]{%s}{N%d}" % (
            tex_file_argument(n), i) for i, n in enumerate(names))
        (self.d / "host.tex").write_text(
            r"\documentclass{article}\usepackage[utf8]{inputenc}\usepackage{pdfannex}"
            r"\begin{document}" + tex + r"\end{document}")
        build = lambda eng: sh([eng, "-interaction=nonstopmode", "-halt-on-error", "host.tex"],
                               self.d, check=False)
        build("pdflatex")
        cli(self.d, "prepare", "host.tex")
        for n in names:
            (self.d / n).unlink()   # only the store can satisfy the build now
        for engine in ("pdflatex", "xelatex", "lualatex"):
            with self.subTest(engine=engine):
                (self.d / "host.pdfannex-requests").unlink()
                self.assertEqual(build(engine).returncode, 0)
                out = text(self.d)
                for i in range(len(names)):
                    self.assertIn(f"NAME{i}", out)
                # Every engine must write the same requests the CLI locked.
                cli(self.d, "verify", "host.tex")

    def test_requests_are_opt_in(self):
        (self.d / "pdfannex.lock").unlink()
        latex(self.d)
        self.assertFalse((self.d / "host.pdfannex-requests").exists())
        cli(self.d, "init")
        self.assertIn("already exists", cli(self.d, "init").stdout)
        latex(self.d)
        self.assertTrue((self.d / "host.pdfannex-requests").exists())
        self.assertIn("1 source(s) locked", cli(self.d, "prepare", "host.tex").stdout)

    def test_non_pdf_is_rejected(self):
        (self.d / "a.pdf").write_text("not a pdf")
        latex(self.d)
        run = cli(self.d, "prepare", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("not a PDF", run.stderr)

    def test_unknown_scheme_needs_a_resolver(self):
        latex(self.d)
        write_requests(self.d, "pdfannex://nowhere/1")
        run = cli(self.d, "prepare", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("pdfannex-resolver-nowhere", run.stderr)

    def test_unlocked_file_uri_is_a_latex_error(self):
        # Remote sources give a placeholder page instead: test_placeholders.py.
        run = latex(self.d, "pdfannex://file/a.pdf")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("is not resolved", run.stdout)


@unittest.skipUnless(shutil.which("texlua"), "texlua missing")
class CliProcess(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.project = self.d / "project dir"
        self.project.mkdir()
        cli(self.project, "init")

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_enables_latexmk_only_where_nothing_is_configured(self):
        rc = self.project / ".latexmkrc"
        self.assertIn("pdfannex_latexmkrc", rc.read_text())
        generated = rc.read_bytes()
        self.assertIn("already exists", cli(self.project, "init").stdout)
        self.assertEqual(rc.read_bytes(), generated)
        for name in (".latexmkrc", "latexmkrc"):
            with self.subTest(name=name):
                rc.unlink(missing_ok=True)
                own = self.project / name
                own.write_text("$pdf_mode = 4;\n")
                run = cli(self.project, "init")
                self.assertIn(f"to build with latexmk, add this to {name}:", run.stdout)
                self.assertIn("pdfannex_latexmkrc", run.stdout)
                self.assertEqual(own.read_text(), "$pdf_mode = 4;\n")
                own.unlink()
                self.assertFalse(rc.exists())

    def test_init_can_leave_latexmk_alone(self):
        (self.project / ".latexmkrc").unlink()
        cli(self.project, "init", "--no-latexmk")
        self.assertFalse((self.project / ".latexmkrc").exists())
        self.assertNotEqual(cli(self.project, "init", "--nonsense", check=False).returncode, 0)

    def test_file_source_with_path_spaces(self):
        shutil.copy(ROOT / "testfiles" / "support" / "a1.pdf", self.project / "a1.pdf")
        write_requests(self.project, "a1.pdf")
        doc = str(Path("project dir") / "host.tex")
        run = cli(self.d, "prepare", doc)
        self.assertIn("1 source(s) locked", run.stdout)
        self.assertTrue((self.project / "pdfannex.lock").exists())

    def test_missing_resolver_reports_on_stderr(self):
        write_requests(self.project, "pdfannex://nowhere/1")
        run = cli(self.project, "prepare", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("no resolver 'pdfannex-resolver-nowhere'", run.stderr)
        self.assertEqual(run.stdout, "")

    @unittest.skipUnless(os.name == "nt", "Windows drive paths only")
    def test_drive_path_is_not_a_project_relative_file(self):
        write_requests(self.project, "C:/Windows/win.ini")
        run = cli(self.project, "prepare", "host.tex", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("invalid-source", run.stderr)

    def test_resolver_script_on_path_runs_through_texlua(self):
        resolver_dir = self.d / "resolver %PATH% scripts"
        resolver_dir.mkdir()
        resolver = resolver_dir / "pdfannex-resolver-mock"
        resolver.write_text(
            'local request = io.stdin:read("a")\n'
            'if request:find(\'"operation":"describe"\', 1, true) then\n'
            '  io.write(\'{"protocolVersions":[1],"schemes":["mock"],"capabilities":["resolve"]}\')\n'
            'else\n'
            '  local path = assert(os.getenv("PDFANNEX_TEST_PDF"))\n'
            '  path = path:gsub("\\\\", "\\\\\\\\"):gsub(\'"\', \'\\\\"\')\n'
            '  io.write(\'{"protocolVersion":1,"results":[{"id":"pdfannex://mock/1",\' ..\n'
            '    \'"resolved":"pdfannex://mock/1","artifact":{"path":"\' .. path .. \'"}}]}\')\n'
            'end\n'
        )
        write_requests(self.project, "pdfannex://mock/1")
        env = {
            "PATH": str(resolver_dir) + os.pathsep + os.environ["PATH"],
            "PDFANNEX_TEST_PDF": str(ROOT / "testfiles" / "support" / "a1.pdf"),
        }
        run = cli(self.project, "prepare", "host.tex", env=env)
        self.assertIn("1 source(s) locked", run.stdout)

    def run_mock_resolver(self, body):
        bin_dir = self.d / "bin"
        bin_dir.mkdir()
        (bin_dir / "pdfannex-resolver-mock").write_text(body)
        write_requests(self.project, "pdfannex://mock/1")
        env = {
            "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
            "PDFANNEX_TEST_REQUEST": str(self.d / "request"),
        }
        return cli(self.project, "prepare", "host.tex", check=False, env=env)

    def use_utf8_console(self):
        """.NET adds a byte order mark to redirected input on such a console."""
        if os.name != "nt":
            return
        import ctypes
        kernel32 = ctypes.windll.kernel32
        previous = kernel32.GetConsoleCP()
        self.assertTrue(kernel32.SetConsoleCP(65001), "no console to configure")
        self.addCleanup(kernel32.SetConsoleCP, previous)

    def test_resolver_receives_only_the_json_request(self):
        self.use_utf8_console()
        self.run_mock_resolver(
            'local file = assert(io.open(os.getenv("PDFANNEX_TEST_REQUEST"), "wb"))\n'
            'file:write(io.read("a")); file:close()\n'
        )
        request = (self.d / "request").read_bytes()
        self.assertEqual(request[:1], b"{", request[:20])
        self.assertEqual(json.loads(request)["operation"], "describe")

    def test_resolver_exit_status_is_reported(self):
        run = self.run_mock_resolver('io.read("a"); os.exit(3)\n')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("resolver exited with status 3", run.stderr)

    def test_stderr_has_no_powershell_progress_records(self):
        run = self.run_mock_resolver('io.read("a"); io.stderr:write("from resolver\\n"); os.exit(3)\n')
        self.assertIn("from resolver", run.stderr)
        self.assertNotIn("CLIXML", run.stderr)

    def test_replacing_the_lock_is_silent(self):
        shutil.copy(ROOT / "testfiles" / "support" / "a1.pdf", self.project / "a1.pdf")
        write_requests(self.project, "a1.pdf")
        for command in ("prepare", "update"):
            with self.subTest(command=command):
                self.assertEqual(cli(self.project, command, "host.tex").stderr, "")


@unittest.skipUnless(NEEDS and shutil.which("latexmk"), "TeX tools or latexmk missing")
class PlainLatexmk(unittest.TestCase):
    """`pdfannex init` is the only setup that `latexmk` needs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.project = self.d / "project"
        self.project.mkdir()
        shutil.copy(ROOT / "testfiles" / "support" / "a1.pdf", self.project / "a.pdf")
        (self.project / "host.tex").write_text(HOST % "a.pdf")
        self.bin = self.d / "bin"
        self.bin.mkdir()
        # Without a pdfannex command that this machine may have.
        path = [d for d in os.environ["PATH"].split(os.pathsep) if not (Path(d) / "pdfannex").exists()]
        # Nor an installed pdfannex.
        empty = self.d / "texmf"
        empty.mkdir()
        self.env = {"PATH": os.pathsep.join([str(self.bin), *path]),
                    "TEXMFHOME": str(empty), "TEXMFLOCAL": str(empty)}

    def install_scripts(self):
        """Lets kpsewhich find this checkout's scripts before the usual ones."""
        self.env["TEXMFSCRIPTS"] = f"{ROOT / 'cli'}{os.pathsep}"

    def launcher(self, text):
        script = self.bin / "pdfannex"
        script.write_text("#!/bin/sh\n" + text)
        script.chmod(0o755)

    def latexmk(self):
        return sh(["latexmk", "-pdf", "-interaction=nonstopmode", "host.tex"],
                  self.project, check=False, env=self.env)

    @unittest.skipIf(os.name == "nt", "the launcher is a shell script")
    def test_init_then_latexmk_locks_the_annex(self):
        self.install_scripts()
        self.launcher(f'exec texlua "{CLI}" "$@"\n')
        cli(self.project, "init")
        run = self.latexmk()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("a.pdf", (self.project / "pdfannex.lock").read_text())
        self.assertTrue((self.project / ".pdfannex" / "resolved.tex").exists())

    def test_latexmk_runs_the_cli_without_a_pdfannex_command(self):
        self.install_scripts()
        cli(self.project, "init")
        run = self.latexmk()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("a.pdf", (self.project / "pdfannex.lock").read_text())

    def test_generated_file_does_not_need_pdfannex_installed(self):
        # A co-author or a build service may have only the .sty file.
        if os.name != "nt":
            self.launcher("exit 1\n")
        cli(self.project, "init")
        run = self.latexmk()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


@unittest.skipUnless(shutil.which("texlua"), "texlua missing")
class CliHardening(unittest.TestCase):
    """The project directory may come from someone else."""

    SOURCE = "pdfannex://bad/1"
    PDF = ROOT / "testfiles" / "support" / "a1.pdf"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.project = self.d / "project"
        self.project.mkdir()
        shutil.copy(self.PDF, self.project / "a.pdf")
        write_requests(self.project, "a.pdf")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, command="prepare", env=None):
        args = [command] if command == "init" else [command, "host.tex"]
        return cli(self.project, *args, check=False, env=env)

    def assertFails(self, run, message):
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn(message, run.stderr)
        self.assertNotIn("traceback", run.stderr)

    def symlink(self, target, link):
        try:
            os.symlink(target, link, target_is_directory=target.is_dir())
        except (NotImplementedError, OSError):
            self.skipTest("symbolic links unavailable")

    def test_planted_temporary_file_link_is_not_followed(self):
        victim = self.d / "victim"
        victim.write_text("original")
        self.symlink(victim, self.project / "pdfannex.lock.tmp")
        self.assertEqual(self.run_cli("init").returncode, 0)
        self.assertEqual(victim.read_text(), "original")
        self.assertFalse((self.project / "pdfannex.lock").is_symlink())

    @links_unknown_on_windows
    def test_linked_lock_is_not_written(self):
        self.symlink(self.d / "victim", self.project / "pdfannex.lock")
        self.assertFails(self.run_cli("init"), "symbolic link")
        self.assertFalse((self.d / "victim").exists())

    @links_unknown_on_windows
    def test_linked_store_is_not_written(self):
        outside = self.d / "outside"
        outside.mkdir()
        self.symlink(outside, self.project / ".pdfannex")
        self.assertFails(self.run_cli(), "symbolic link")
        self.assertEqual(list(outside.iterdir()), [])

    def test_invalid_lock_entries_are_rejected(self):
        for entry in ({}, {"sha256": 5}, {"sha256": "../../x"}, {"sha256": "a" * 63 + "}"},
                      {"sha256": "a" * 64, "resolved": 5}, 7):
            (self.project / "pdfannex.lock").write_text(
                json.dumps({"schema": 1, "sources": {"pdfannex://file/a.pdf": entry}}))
            for command in ("prepare", "verify"):
                with self.subTest(entry=entry, command=command):
                    self.assertFails(self.run_cli(command), "invalid entry")
        self.assertFalse((self.project / ".pdfannex").exists())

    def test_tampered_object_is_restored(self):
        self.assertEqual(self.run_cli().returncode, 0)
        obj = next((self.project / ".pdfannex/objects").rglob("*.pdf"))
        for command in ("prepare", "update"):
            with self.subTest(command=command):
                obj.write_bytes(b"tampered")
                self.assertEqual(self.run_cli(command).returncode, 0)
                self.assertEqual(obj.read_bytes(), self.PDF.read_bytes())

    def test_malformed_resolver_responses_leave_no_lock(self):
        bin_dir = self.d / "bin"
        bin_dir.mkdir()
        env = {"PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}
        write_requests(self.project, self.SOURCE)
        good = '{"id":"%s","artifact":{"path":"a.pdf"},' % self.SOURCE
        describe = '{"protocolVersions":[1],"schemes":["bad"]}'
        for response in ("5", '{"results":5}', '{"results":[{}]}', '{"results":[5]}',
                         '{"error":"boom"}', '{"results":[' + good + '"error":"boom"}]}',
                         '{"results":[' + good + '"resolved":5}]}'):
            (bin_dir / "pdfannex-resolver-bad").write_text(
                'local q = io.read("a")\n'
                'io.write(q:find("describe", 1, true) and [==[%s]==] or [==[%s]==])\n'
                % (describe, response))
            with self.subTest(response=response):
                self.assertFails(self.run_cli(env=env), "malformed response")
                self.assertFalse((self.project / "pdfannex.lock").exists())

    def test_resolver_in_the_project_is_not_run(self):
        (self.project / "pdfannex-resolver-bad.lua").write_text('io.open("ran", "w"):close()\n')
        write_requests(self.project, self.SOURCE)
        for entry in ("", "."):
            with self.subTest(path_entry=entry):
                env = {"PATH": os.environ["PATH"] + os.pathsep + entry}
                self.assertFails(self.run_cli(env=env), "no resolver")
                self.assertFalse((self.project / "ran").exists())

    def test_library_in_the_project_is_not_loaded(self):
        (self.d / "bin").mkdir()
        script = self.d / "bin" / "pdfannex"
        shutil.copy(CLI, script)
        (self.project / "pdfannex-lib.lua").write_text('io.open("ran", "w"):close() os.exit(0)\n')
        # Search only the project, so that an installed pdfannex cannot answer.
        env = {"TEXMFSCRIPTS": "."}
        run = sh(["texlua", str(script), "prepare", "host.tex"], self.project, check=False, env=env)
        self.assertFails(run, "cannot locate pdfannex-lib.lua")
        self.assertFalse((self.project / "ran").exists())


if __name__ == "__main__":
    unittest.main()
