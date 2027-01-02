# Decision log

One short file per decision: `NNNN-title.md` with Context, Decision, Consequences.
Add a new file whenever a design or process decision is made. Never silently change old ones; supersede them.

| # | Decision | Status |
|---|---|---|
| 0001 | [Spec split by topic into `spec/`](0001-spec-split-by-topic.md) | accepted |
| 0002 | [Use `pagecommand*` for first-page work](0002-pagecommand-first-page.md) | accepted |
| 0003 | [Legacy code lives in `legacy/`; `spec/` is the live source](0003-legacy-and-spec-layout.md) | superseded by 0050 |
| 0004 | [Dev/CI/release infra from paperlessngx-latex](0004-dev-ci-release-infra.md) | accepted |
| 0005 | [Devcontainer needs texlive-fonts-recommended](0005-devcontainer-fonts-recommended.md) | accepted |
| 0006 | [`pagecommand` plus first-page flag](0006-pagecommand-with-first-page-flag.md) | accepted (supersedes 0002) |
| 0007 | [List of annexes built from `.aux`](0007-aux-based-list-of-annexes.md) | superseded by 0070 |
| 0008 | [Fit-to-sheet scaling may enlarge small pages](0008-fit-to-sheet-may-enlarge.md) | accepted |
| 0009 | [`pagination=continue` via shipout counter](0009-pagination-continue-shipout-counter.md) | accepted; counter changed by 0069 |
| 0010 | [Default branch is `main`](0010-default-branch-main.md) | accepted |
| 0011 | [End-to-end test of the CTAN archive](0011-ctan-archive-e2e-test.md) | accepted |
| 0012 | [Per-file n-up (`nup` key)](0012-nup-per-file.md) | accepted |
| 0013 | [File resolver is the first Resolver Protocol 1 adapter](0013-file-resolver-first-adapter.md) | partly superseded by 0015 |
| 0014 | [Example docstore resolver and `\NewAnnexSource`](0014-example-docstore-resolver.md) | partly superseded by 0016 and 0032 |
| 0015 | [CLI handles plain files itself](0015-cli-handles-plain-files.md) | accepted |
| 0016 | [Package adapters for CTAN distribution](0016-package-adapters-for-ctan.md) | accepted |
| 0017 | [Keep adapter CI separable](0017-adapter-ci-composite-action.md) | adapter extracted; superseded by 0032 |
| 0018 | [Track only intentional project files](0018-track-only-intentional-files.md) | accepted |
| 0019 | [Fast isolated package tests and CTAN end-to-end coverage](0019-package-test-levels.md) | superseded by 0020 and 0032 |
| 0020 | [TeX Live package-manager end-to-end tests](0020-texlive-package-manager-e2e.md) | partly superseded by 0032 |
| 0021 | [Use the host Docker daemon from the devcontainer](0021-devcontainer-docker-access.md) | accepted |
| 0022 | [Cross-platform CLI resolver execution](0022-cross-platform-cli-resolvers.md) | accepted |
| 0023 | [Quote Windows child-process arguments](0023-windows-child-process-arguments.md) | accepted |
| 0024 | [Use native Windows paths for atomic replacement](0024-native-windows-paths-for-file-replacement.md) | accepted |
| 0025 | [Use a temporary backup for Windows file replacement](0025-backup-for-windows-file-replacement.md) | accepted |
| 0026 | [Report the package version from the CLI](0026-cli-uses-package-version.md) | accepted |
| 0027 | [Document manual native TeX Live installation check](0027-manual-native-texlive-sanity-check.md) | accepted |
| 0028 | [Opt-in `latexmk` source bootstrap](0028-opt-in-latexmk-bootstrap.md) | accepted; failed fetches changed by 0062 |
| 0029 | [Install TDS artifacts in a native user tree](0029-texmfhome-tds-installer.md) | partly superseded by 0032 |
| 0030 | [Support `latexmk` output directories](0030-latexmk-output-directories.md) | accepted |
| 0031 | [Smoke-test release TDS artifacts with first-build `latexmk`](0031-release-tds-latexmk-smoke-test.md) | adapter half moved to pdfannex-docstore; partly superseded by 0032 |
| 0032 | [Keep core packaging and QA in the core repository](0032-core-repository-owns-core-package-only.md) | accepted |
| 0033 | [Use plain-text annex references in PDF bookmarks](0033-plain-text-references-in-bookmarks.md) | accepted |
| 0034 | [Preserve local PDF paths literally](0034-preserve-local-pdf-paths-literally.md) | accepted |
| 0035 | [Track reproducible showcase PDF fixtures](0035-track-showcase-pdf-fixtures.md) | accepted |
| 0036 | [Use larger manual PDF previews](0036-larger-manual-pdf-previews.md) | accepted |
| 0037 | [Submit CTAN releases after tagged release checks](0037-submit-ctan-after-release-checks.md) | superseded by 0043 |
| 0038 | [Review manual CTAN submissions before upload](0038-review-manual-ctan-submissions.md) | accepted |
| 0039 | [Close issue #1 for per-file n-up](0039-close-issue-1-per-file-nup.md) | accepted |
| 0040 | [Bound APT waits in GitHub Actions](0040-bound-apt-waits-in-github-actions.md) | accepted |
| 0041 | [Prefer HTTPS Ubuntu archive on hosted runners](0041-prefer-https-ubuntu-archive.md) | accepted |
| 0042 | [Use the CTAN form for initial package submission](0042-ctan-web-form-for-initial-submission.md) | accepted |
| 0043 | [Make CTAN submission a manual release action](0043-manual-ctan-release-action.md) | partly superseded by 0045 |
| 0044 | [Class-neutral, overridable annex list heading](0044-class-neutral-annex-list-heading.md) | accepted |
| 0045 | [Attach release assets automatically](0045-attach-release-assets-automatically.md) | accepted; publishing changed by 0061 |
| 0046 | [Add custom text to annex hyperlinks](0046-custom-annex-link-text.md) | accepted |
| 0047 | [No overfull boxes in generated PDFs](0047-no-overfull-boxes-in-pdfs.md) | accepted |
| 0048 | [Ship the install script with each release](0048-release-install-script.md) | partly superseded by 0049 |
| 0049 | [Confirm inside the install script](0049-confirm-inside-install-script.md) | accepted |
| 0050 | [Remove the predecessor style and spike scripts](0050-remove-legacy-and-spike.md) | accepted |
| 0051 | [Relative links in the README](0051-relative-readme-links.md) | accepted |
| 0052 | [The spec describes current behavior](0052-spec-describes-current-behaviour.md) | accepted |
| 0053 | [Distribute through GitHub releases](0053-distribute-through-github-releases.md) | accepted |
| 0054 | [Squash-merge pull requests](0054-squash-merge-only.md) | accepted |
| 0055 | [Check prerequisites before each make target](0055-check-prerequisites-first.md) | accepted |
| 0056 | [The CLI treats the project directory as untrusted](0056-treat-project-directory-as-untrusted.md) | accepted |
| 0057 | [Include a file name or refuse it by name](0057-file-name-support.md) | accepted; names without extension changed by 0068 |
| 0058 | [Explain pdfannex with a README comic](0058-readme-comic.md) | partly superseded by 0072 |
| 0059 | [Resolvers shell out for HTTPS](0059-resolvers-shell-out-for-https.md) | accepted |
| 0060 | [`pdfannex init` sets up `latexmk`](0060-init-writes-latexmkrc.md) | accepted |
| 0061 | [Publish a release once it has its files](0061-publish-complete-releases.md) | accepted |
| 0062 | [Placeholder pages for unavailable PDFs](0062-placeholder-pages.md) | accepted (partly supersedes 0028); `update` changed by 0071 |
| 0063 | [Run the checks in parallel](0063-parallel-checks.md) | accepted |
| 0064 | [Release Please writes the release date](0064-release-date.md) | accepted |
| 0065 | [Annexes in the table of contents](0065-toc-entry.md) | accepted; way of writing the entry changed by 0070 |
| 0066 | [References to any page of an annex](0066-page-references.md) | accepted |
| 0067 | [Standard references to annex labels](0067-standard-references.md) | accepted |
| 0068 | [Follow LaTeX conventions](0068-latex-conventions.md) | accepted (partly supersedes 0057) |
| 0069 | [Use the kernel's page counter](0069-kernel-page-counter.md) | accepted |
| 0070 | [Standard contents lists](0070-standard-contents-lists.md) | accepted |
| 0071 | [`update` keeps unavailable PDFs](0071-update-keeps-unavailable-pdfs.md) | accepted (partly supersedes 0062) |
| 0072 | [Show the store as a treasure chest in the README comic](0072-treasure-chest-comic.md) | accepted (partly supersedes 0058) |
| 0073 | [`export` copies locked PDFs to a visible folder](0073-export-visible-folder.md) | accepted |
| 0074 | [Title page of an annex](0074-title-page.md) | accepted |
| 0075 | [Title above the pages of an annex](0075-title-on-pages.md) | accepted |
