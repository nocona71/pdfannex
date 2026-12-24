#!/usr/bin/env bash
# Install or upgrade pdfannex from the latest GitHub release into TEXMFHOME.
set -euo pipefail

add_launcher() {
  local bin="$HOME/.local/bin"
  local launcher="$bin/pdfannex"
  local marker="# pdfannex launcher"

  if [[ -e "$launcher" || -L "$launcher" ]] && ! grep -qxF "$marker" "$launcher" 2>/dev/null; then
    printf 'Not replacing existing %s\n' "$launcher"
    return
  fi
  mkdir -p -- "$bin"
  # shellcheck disable=SC2016 # expanded when the launcher runs
  printf '%s\n' '#!/bin/sh' "$marker" \
    'exec texlua "$(kpsewhich -format=texmfscripts pdfannex)" "$@"' > "$launcher"
  chmod +x "$launcher"
  printf 'Added the pdfannex command: %s\n' "$launcher"
  case ":$PATH:" in
    *":$bin:"*) ;;
    *) printf 'Add %s to your PATH to use it.\n' "$bin" ;;
  esac
}

# A function, so that a truncated download piped into bash runs nothing.
main() {
  local base=https://github.com/nocona71/pdfannex/releases/latest/download
  local file
  tmp="$(mktemp -d)"
  trap 'rm -rf -- "$tmp"' EXIT

  for file in pdfannex.tds.zip install-texmfhome-tds.sh; do
    curl -fsSL -o "$tmp/$file" "$base/$file"
  done

  # "no recorded installation" is expected the first time.
  bash "$tmp/install-texmfhome-tds.sh" uninstall pdfannex || true
  bash "$tmp/install-texmfhome-tds.sh" install "$tmp/pdfannex.tds.zip"
  add_launcher
}

main "$@"
