# 0049 Confirm inside the install script

## Context

Downloading, reading and running the install script took several commands.

## Decision

Document `curl ... | bash`. The script shows its functions and asks on the
terminal before it changes anything; `--yes` skips this. Download-then-read
stays documented. This partly supersedes decision 0048.

## Consequences

The prompt prevents surprises but cannot protect against a tampered script.
