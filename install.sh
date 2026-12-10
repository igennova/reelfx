#!/bin/sh
# reelfx installer: Python venv (numpy), `reelfx` on your PATH, the Claude Code skills, then `reelfx doctor`.
set -e
D="$(cd "$(dirname "$0")" && pwd)"
for t in ffmpeg npx whisper-cli; do command -v $t >/dev/null || echo "missing: $t (see README > Install)"; done

# Pick a Python that can build a venv with pip (very new releases sometimes ship a broken ensurepip).
rm -rf "$D/.venv"
for py in ${REELFX_PYTHON:-} python3.13 python3.12 python3.11 python3.10 python3.14 python3; do
  command -v "$py" >/dev/null 2>&1 || continue
  "$py" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null || continue
  if "$py" -m venv "$D/.venv" >/dev/null 2>&1 && "$D/.venv/bin/python" -m pip -q install numpy anthropic mcp >/dev/null 2>&1; then
    echo "python: $("$D/.venv/bin/python" --version) -> $D/.venv"; break
  fi
  rm -rf "$D/.venv"
done
"$D/.venv/bin/python" -c 'import numpy' 2>/dev/null || { echo "reelfx: could not create a Python 3.10+ venv with numpy. Install Python 3.12 (brew install python@3.12) or set REELFX_PYTHON."; exit 1; }

mkdir -p "$HOME/.local/bin" && ln -sf "$D/bin/reelfx" "$HOME/.local/bin/reelfx"
mkdir -p "$HOME/.claude/skills"
for s in "$D"/skills/*/; do ln -sfn "$s" "$HOME/.claude/skills/$(basename "$s")"; done
echo "reelfx installed. Make sure ~/.local/bin is on PATH."
"$D/bin/reelfx" doctor || echo "Run: reelfx doctor --fix   (downloads a Whisper model if that is what is missing)"
