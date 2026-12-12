#!/bin/bash
# Glance one-line installer for macOS:
#   curl -fsSL https://raw.githubusercontent.com/lunashirley/glance/main/get.sh | bash
# It downloads the latest release, runs its install.sh, then deletes the download.
# Options go to install.sh:  ... | bash -s -- --uninstall   (or --dry-run)
# GLANCE_ZIP installs from another URL or a local zip instead of the latest release.

# Everything runs from main, so a download cut short runs nothing.
main() {
  set -e
  local zip="${GLANCE_ZIP:-https://github.com/lunashirley/glance/releases/latest/download/Glance.zip}"
  GLANCE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/glance.XXXXXX")"
  trap 'rm -rf "$GLANCE_TMP"' EXIT
  local tmp="$GLANCE_TMP"
  echo "Downloading Glance..."
  case "$zip" in
    http*) curl -fsSL "$zip" -o "$tmp/Glance.zip" ;;
    *) cp "$zip" "$tmp/Glance.zip" ;;
  esac
  unzip -q "$tmp/Glance.zip" -d "$tmp"
  # stdin is this script when piped into bash, so the installer must not read it.
  bash "$tmp"/Glance-*/install.sh "$@" </dev/null
}

main "$@"
