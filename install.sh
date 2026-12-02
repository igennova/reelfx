#!/bin/sh
# reelfx installer: Python venv (numpy), `reelfx` on your PATH, and the Claude Code skills.
set -e
D="$(cd "$(dirname "$0")" && pwd)"
for t in ffmpeg npx whisper-cli; do command -v $t >/dev/null || echo "missing: $t (see README > Requirements)"; done
python3 -m venv "$D/.venv" && "$D/.venv/bin/pip" -q install numpy
mkdir -p "$HOME/.local/bin" && ln -sf "$D/bin/reelfx" "$HOME/.local/bin/reelfx"
mkdir -p "$HOME/.claude/skills"
for s in "$D"/skills/*/; do ln -sfn "$s" "$HOME/.claude/skills/$(basename "$s")"; done
echo "reelfx installed. Make sure ~/.local/bin is on PATH and set REELFX_WHISPER_MODEL if your whisper model isn't in ~/.cache/whisper."
