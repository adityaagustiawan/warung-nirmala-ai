#!/usr/bin/env bash
# Global CLI installer for Warung Nirmala AI ("warung" command) — Linux / macOS / WSL
#
# Remote one-liner:
#   curl -fsSL https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.sh | bash
#
# Local install (links current folder):
#   bash install.sh --local

set -euo pipefail

REPO_URL="${WARUNG_REPO_URL:-https://github.com/adityaagustiawan/warung-nirmala-ai.git}"
INSTALL_DIR="${WARUNG_HOME:-$HOME/.warung-nirmala}"
BIN_DIR="${WARUNG_BIN_DIR:-$HOME/.local/bin}"
LOCAL_MODE=0

if [ "${1:-}" = "--local" ]; then
  LOCAL_MODE=1
  INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

export UV_INSTALL_DIR="${UV_INSTALL_DIR:-$HOME/.local/bin}"
export PATH="$BIN_DIR:$UV_INSTALL_DIR:$PATH"
export UV_LINK_MODE=copy

step() { printf '\n\033[36m%s\033[0m\n' "$1"; }

step "[1/4] Preparing Warung Nirmala AI files"
if [ "$LOCAL_MODE" -eq 0 ]; then
  if [ -d "$INSTALL_DIR/.git" ]; then
    echo "Updating existing installation in $INSTALL_DIR..."
    git -C "$INSTALL_DIR" pull --ff-only
  else
    rm -rf "$INSTALL_DIR"
    if command -v git >/dev/null 2>&1; then
      git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
    else
      echo "git not found, downloading archive..."
      mkdir -p "$INSTALL_DIR"
      TMP_TAR="$(mktemp)"
      curl -fsSL "https://github.com/adityaagustiawan/warung-nirmala-ai/archive/refs/heads/main.tar.gz" -o "$TMP_TAR"
      tar -xzf "$TMP_TAR" --strip-components=1 -C "$INSTALL_DIR"
      rm -f "$TMP_TAR"
    fi
  fi
else
  echo "Using local directory: $INSTALL_DIR"
fi

cd "$INSTALL_DIR"
chmod +x run run_warung.py install.sh 2>/dev/null || true

step "[2/4] Setting up Python environment (uv + Python 3.13)"
if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

VENV_PY="$INSTALL_DIR/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  uv venv --python 3.13 "$INSTALL_DIR/.venv" || uv venv --python ">=3.11,<3.14" "$INSTALL_DIR/.venv"
fi
uv pip install --python "$VENV_PY" -r "$INSTALL_DIR/requirements.txt"

step "[3/4] Installing global 'warung' command & shell alias"
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/warung" <<EOF
#!/usr/bin/env bash
set -euo pipefail
exec "$INSTALL_DIR/run" "\$@"
EOF
chmod +x "$BIN_DIR/warung"

add_rc_entry() {
  local rc_file="$1"
  [ -f "$rc_file" ] || return 0
  if ! grep -q "# warung-nirmala-ai" "$rc_file" 2>/dev/null; then
    {
      echo ""
      echo "# warung-nirmala-ai"
      echo "export PATH=\"$BIN_DIR:\$PATH\""
      echo "alias warung=\"$BIN_DIR/warung\""
    } >> "$rc_file"
    echo "Updated $rc_file with 'warung' alias and PATH."
  fi
}

add_rc_entry "$HOME/.bashrc"
add_rc_entry "$HOME/.zshrc"

step "[4/4] Verifying installation"
"$BIN_DIR/warung" --check

printf '\n\033[32mInstalled successfully!\033[0m\n'
echo "Run 'warung' anywhere in your terminal (open a new shell or run: export PATH=\"$BIN_DIR:\$PATH\")."
