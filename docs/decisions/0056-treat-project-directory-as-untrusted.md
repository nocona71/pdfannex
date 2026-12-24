# 0056 The CLI treats the project directory as untrusted

## Context

The security review (`docs/security-review.md`) found that a cloned project
could make the CLI write outside itself or reuse tampered data.

## Decision

The CLI refuses to write through symbolic links, validates the lockfile and
resolver responses, rehashes stored objects, and ignores relative search path
entries. A linked `.pdfannex/` is no longer supported.

## Consequences

Projects that shared a store through a symbolic link must use a real
directory. Compiling a project still requires trusting it.
