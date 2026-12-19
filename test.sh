#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export HOME=$sandbox ZDOTDIR=$sandbox XDG_CONFIG_HOME=$sandbox/.config
export PATH="$sandbox:/usr/bin:/bin"
printf '#!/bin/sh\nexit 1\n' > "$sandbox/sudo"
chmod +x "$sandbox/sudo"
mkdir -p "$HOME/Documents/team/demo-project/.git" "$HOME/sample/a b"
touch "$HOME/sample/.hidden"
for stub in code nautilus ollama tldr myip; do
    printf '#!/bin/sh\nprintf "%%s\\n" "$@"\n' > "$sandbox/$stub"
    chmod +x "$sandbox/$stub"
done
export XDG_CURRENT_DESKTOP=GNOME
export CODEX_HOME=$sandbox/codex CLAUDE_CONFIG_DIR=$sandbox/claude
mkdir -p "$CODEX_HOME" "$CLAUDE_CONFIG_DIR"
echo "existing instructions" > "$CODEX_HOME/AGENTS.override.md"
./setup-agents.sh
./setup-agents.sh
grep -Fx "existing instructions" "$CODEX_HOME/AGENTS.override.md"
for file in "$CODEX_HOME/AGENTS.override.md" "$CLAUDE_CONFIG_DIR/CLAUDE.md"; do
    [[ $(grep -Fc "$PWD/AGENTS.md" "$file") == 1 ]]
done
./install.sh
./install.sh
bin=$HOME/.local/share/linux-custom-commands/bin
[[ ! -e $bin/myip && ! -e $bin/tldr ]]
[[ $(wc -l < "$HOME/.bashrc") == 2 ]]
export PATH="$bin:$PATH"
[[ $(lsfiles "$HOME/sample") == .hidden ]]
[[ $(lsfolders "$HOME/sample") == "a b" ]]
[[ $(files "$HOME/sample/.hidden") == $'--select\n'"$HOME/sample/.hidden" ]]
[[ $(openrepo demo-projct) == "$HOME/Documents/team/demo-project" ]]
openrepo --complete | grep -Fx demo-project
if killport 65536; then exit 1; fi
bash -c '. ~/.bashrc && complete -p openrepo'
if command -v zsh >/dev/null; then
    zsh -fc '. ~/.zshrc && whence -w openrepo' | grep -F 'openrepo: function'
fi
if [[ -n ${LIL_HELPER_URL:-} ]]; then
    ai --help <<< 1 | grep 'Usage: ai'
    ai --help </dev/null | grep 'Usage: ai'
fi
echo 'Smoke checks passed'
