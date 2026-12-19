#!/usr/bin/env bash
set -euo pipefail
repo=$(dirname "$(readlink -f "$0")")
bash "$repo/dependencies.sh" agents
exec python3 -B "$repo/agent_prompt.py" "$@"
