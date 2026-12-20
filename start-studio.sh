#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$ROOT/.lam-studio.pid"
LOG_FILE="$ROOT/studio.log"
PORT=8765

if python - <<'PY' >/dev/null 2>&1
import socket
s=socket.socket(); s.settimeout(.25)
try: s.connect(("127.0.0.1", 8765))
except OSError: raise SystemExit(1)
else: raise SystemExit(0)
finally: s.close()
PY
then
  echo "LAM-E Studio is already running on port $PORT."
else
  if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    echo "Removing a stale Studio process marker."
  fi
  nohup python "$ROOT/studio/server.py" > "$LOG_FILE" 2>&1 < /dev/null &
  echo $! > "$PID_FILE"
  ready=0
  for attempt in $(seq 1 30); do
    if python - <<'PY' >/dev/null 2>&1
import socket
s=socket.socket(); s.settimeout(.2)
try: s.connect(("127.0.0.1", 8765))
except OSError: raise SystemExit(1)
else: raise SystemExit(0)
finally: s.close()
PY
    then ready=1; break; fi
    sleep 0.2
  done
  if [[ "$ready" != 1 ]]; then
    echo "Could not start LAM-E Studio. Check: $LOG_FILE" >&2
    exit 1
  fi
  echo "LAM-E Studio started."
fi

PHONE_IP="$(python - <<'PY'
import socket
s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(("192.0.2.1", 80))
    print(s.getsockname()[0])
except OSError:
    print("PHONE-LAN-IP")
finally:
    s.close()
PY
)"
echo "On this phone: http://127.0.0.1:$PORT"
echo "On a computer on the SAME Wi-Fi: http://$PHONE_IP:$PORT"
echo "Keep Termux open and do not stop the Studio while using it."
if command -v termux-open-url >/dev/null 2>&1; then
  termux-open-url "http://127.0.0.1:$PORT" || true
fi
