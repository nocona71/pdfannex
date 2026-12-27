# 0059 Resolvers shell out for HTTPS

> **Corrected 2026-12-27**, after this was merged. The original Context claimed
> that in a document the socket library "is blocked in LuaTeX's restricted mode
> and loads only with `--shell-escape`". That was wrong: the library has been off
> by default since LuaTeX 1.17.0 as the fix for CVE-2023-32668, and either
> `--socket` or `--shell-escape` re-enables it. The original measurement compared
> only the default against `--shell-escape` and drew a conclusion the evidence did
> not support. **The decision is unaffected** — there is still no TLS with either
> switch — so this is a correction in place rather than a superseding decision.
> The Context also now records that the silent downgrade is a vendoring artefact
> which upstream LuaSocket fixed in 2022.

## Context

Resolver Protocol 1 resolvers are `texlua` programs
([0022](0022-cross-platform-cli-resolvers.md)), so a resolver that fetches over
the network could plausibly do it in Lua and depend on nothing but TeX Live. The
reference resolver does not: `pdfannex-docstore` is a `texlua` program that
invokes `curl`, and `pdfannex-paperless` calls the `pngx` client. Adapter authors
reasonably ask why, and until now the repository recorded the choice
([0014](0014-example-docstore-resolver.md) names curl) without the reason.

Measured on LuaTeX 1.22 (TeX Live, Linux) on 2026-12-27:

- `texlua` provides `socket`, `socket.http`, `mime` and `ltn12` — LuaSocket is
  there. It does **not** provide `ssl` or `ssl.https`: there is no LuaSec, so
  there is no TLS.
- An `https://` URL is not refused. `socket.url.parse` returns no port and
  `socket.http.PORT` is unset, so the request goes to port 80 in cleartext.
  Against a host whose two ports differ, `http.request("https://api.github.com/")`
  under `texlua` returns the **301** that host serves on port 80, where a real
  TLS request returns 200. LuaSocket reports success for a plaintext request
  made from an `https://` URL.
- Inside a document the library is off anyway: `require("socket.http")` has been
  disabled by default since LuaTeX **1.17.0** (2023-04-29), the fix for
  **CVE-2023-32668**, which had allowed any document to reach the network.
  Either `--socket` or `--shell-escape` re-enables it, and `ssl.https` is still
  absent when they do, so neither helps here.
- The downgrade is a **vendoring artefact, not inherent to LuaSocket**. TeX Live
  vendors LuaSocket **3.0-rc1**, tagged 2013-06-14, whose `src/http.lua` sets
  `_M.PORT = 80`, defaults `scheme = "http"` and never inspects the scheme
  `socket.url.parse` has already returned. Upstream **3.0.0** (2022-03-25)
  replaced that with a scheme table whose `https` entry does
  `assert(require("ssl.https"), 'LuaSocket: LuaSec not found')`, so the same call
  raises an error instead; `http.lua` is byte-identical in 3.1.0. rc1 was adopted
  for its Lua 5.2 support and upstream tagged nothing stable for the next nine
  years, so the gap is historical rather than a decision to keep it.

A silent downgrade is worse than an error. An adapter that authenticates with a
bearer token would put that token on the wire in the clear, and nothing in the
build output would say so.

## Decision

Resolvers that fetch over HTTPS delegate the request to an external program —
`curl`, or a service's own client — rather than performing it in Lua.

A resolver must not use `socket.http` for a URL whose scheme is `https`. A
resolver that cannot find the program it delegates to returns
`temporarily-unavailable` with an install hint, as `pdfannex-docstore` does, and
never falls back to an in-Lua request.

This is a constraint on resolvers. It does not change the package, which reaches
no network at all ([spec/05](../../spec/05-localization-policies-and-compat.md),
shell-escape policy), and it does not change the CLI, which performs no requests
itself.

## Consequences

Every network-using adapter carries an external dependency, which is a real cost:
it is the reason the `latexmk` integration has to report a missing tool clearly,
and the reason a prepared project is the only thing that builds where nothing can
be installed. That cost buys verified TLS and a certificate store maintained by
somebody else.

Bundling LuaSec with an adapter would remove the dependency and has not been
evaluated; it would mean per-platform binaries, OpenSSL linkage and a CA store to
keep current. Should that be taken up, supersede this decision rather than edit
it.

The measurements above are from one installation — TinyTeX, which is a reduced
package selection of TeX Live 2025 installed through `install-tl`, not a separate
build. A distribution could ship LuaSec, and MiKTeX is unchecked. The decision
does not depend on the absence being universal: a resolver cannot know which TeX
installation it is running on, so it cannot rely on TLS being present even where
it is.

Should the vendored LuaSocket ever be updated, the failure mode improves from a
silent cleartext request to a clear "LuaSec not found" error. That would make the
hazard visible but would not give a resolver TLS, so this decision would still
hold.
