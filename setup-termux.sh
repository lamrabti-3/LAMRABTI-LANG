#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python >/dev/null 2>&1; then
  echo "Python is not installed. Run: pkg install python -y" >&2
  exit 1
fi
if [[ -z "${PREFIX:-}" ]]; then
  echo "PREFIX is not set. Run this script inside Termux." >&2
  exit 1
fi

mkdir -p "$PREFIX/bin"
cat > "$PREFIX/bin/lam" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
exec python "$ROOT/lam.py" "\$@"
EOF
cat > "$PREFIX/bin/lam-studio" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
exec bash "$ROOT/start-studio.sh" "\$@"
EOF
chmod +x "$PREFIX/bin/lam" "$PREFIX/bin/lam-studio"
chmod +x "$ROOT/lam.py" "$ROOT/start-termux.sh" "$ROOT/start-studio.sh" "$ROOT/stop-studio.sh"

VERSION="$(cat "$ROOT/VERSION" 2>/dev/null || echo 0.8.1)"
echo "LAM-E $VERSION launchers installed."
echo "Run calculations: lam examples/physics_force.lam"
echo "Open drawing board: lam-studio"
