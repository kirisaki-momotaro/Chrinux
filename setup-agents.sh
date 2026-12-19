#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bash dependencies.sh agents
repo=$(pwd -P)
codex=${CODEX_HOME:-$HOME/.codex}
claude=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
mkdir -p "$codex" "$claude"
instructions=$codex/AGENTS.md
if [[ -s $codex/AGENTS.override.md ]]; then
    instructions=$codex/AGENTS.override.md
fi

for file in "$instructions" "$claude/CLAUDE.md"; do
    python3 - "$file" "$repo" <<'PY'
from pathlib import Path
import sys

file = Path(sys.argv[1])
repo = Path(sys.argv[2])
start = "<!-- linux-custom-commands -->"
end = "<!-- /linux-custom-commands -->"
block = f"""{start}
When I ask to create a personal Linux command from any directory, read
`{repo}/AGENTS.md` and follow it in `{repo}`.
Test, install, commit and push that command unless I explicitly say otherwise.
Keep project-specific tooling in its project.
{end}"""
original = file.read_text() if file.exists() else ""
before, marker, rest = original.partition(start)
if marker:
    _, closing, after = rest.partition(end)
    if not closing:
        sys.exit(f"Missing closing marker in {file}")
    updated = before + block + after
else:
    updated = original + ("\n\n" if original else "") + block + "\n"
if updated != original:
    file.write_text(updated)
print(file)
PY
done
echo 'Start new Codex and Claude Code sessions to load the workflow.'
