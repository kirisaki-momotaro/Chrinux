#!/usr/bin/env bash
# Native BSD utilities and Python, with offline package, editor and model doubles.
set -euo pipefail
[[ $OSTYPE == darwin* ]] || { echo "Run this suite on macOS"; exit 2; }
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home with spaces" ZDOTDIR="$tmp/zsh" XDG_CONFIG_HOME="$tmp/config"
export CODEX_HOME="$tmp/codex" CLAUDE_CONFIG_DIR="$tmp/claude" CHRINUX_MENU=yes
unset LIL_HELPER_URL OLLAMA_HOST
mkdir -p "$HOME" "$ZDOTDIR" "$tmp/bin"
ln -s "$(command -v python3)" "$tmp/bin/python3"
export PATH="$tmp/bin:/usr/bin:/bin:/usr/sbin:/sbin"
root=$HOME/.local/share/linux-custom-commands
printf '#!/bin/sh\necho "$*" >> "$HOME/brew"\n[ "$1" != list ] || [ "$4" = git-delta ]\n' > "$tmp/bin/brew"
printf '#!/bin/sh\nprintf "%%s\\n" "$@" >> "$HOME/open"\n' > "$tmp/bin/open"
printf '#!/bin/sh\necho "NAME ID SIZE"\necho "sample:latest stub 1GB"\n' > "$tmp/bin/list"
cat > "$tmp/bin/ollama" <<'STUB'
#!/bin/bash
case $1 in
    list) exec "$HOME/../bin/list" ;;
    run) [[ $2 == sample* ]] && cat ;;
    *) exit 1 ;;
esac
STUB
cat > "$tmp/bin/uv" <<'STUB'
#!/bin/bash
set -eu
if [[ $1 == venv ]]; then
    mkdir -p "$3/bin"
elif [[ $1 == pip ]]; then
    executable=${6%-cli}
    printf '#!/bin/sh\necho "1.2.3"\n' > "${4%/*}/$executable"
    chmod +x "${4%/*}/$executable"
else exit 1; fi
STUB
for tool in jq fzf node npm espeak-ng ffmpeg rtk; do ln -s /usr/bin/true "$tmp/bin/$tool"; done
chmod +x "$tmp/bin/"{brew,open,ollama,list,uv}
printf '#!/bin/sh\necho arm64\n' > "$tmp/bin/uname"
chmod +x "$tmp/bin/uname"
for tool in menu commands agents editor ai zsh chrome vscode codex claude ollama nano delta yazi lazygit lazydocker bandwhich gitleaks osv-scanner tutorial rtk; do
    bash dependencies.sh "$tool"
done
grep -qx 'install --cask google-chrome' "$HOME/brew"
grep -qx 'upgrade --formula git-delta' "$HOME/brew"
if bash dependencies.sh nvidia 2>/dev/null; then exit 1; fi
echo '# personal' > "$ZDOTDIR/.zshrc"
echo 'profile' > "$HOME/.bash_profile"
./install.sh
./install.sh --update
[[ $(grep -c 'linux-custom-commands/shell.sh' "$ZDOTDIR/.zshrc") == 1 ]]
grep -qx '# personal' "$ZDOTDIR/.zshrc"
grep -q 'shell.sh' "$HOME/.bash_profile"
source "$root/shell.sh"
chrinux --help
lsfiles commands | grep -x files
lsfolders . | grep -x commands
files . README.md
grep -qx -- '-R' "$HOME/open"
openrepo .
grep -Fxq "$PWD" "$HOME/open"
grep -Fxq com.microsoft.VSCode "$HOME/open"
# Simulate unavailable editors. Finder must receive the directory as one argument.
cat > "$tmp/bin/open" <<'STUB'
#!/bin/bash
echo "$*" >> "$HOME/attempts"
[[ $1 != -b ]]
STUB
openrepo "$HOME"
[[ $(wc -l < "$HOME/attempts") -eq 3 ]]
[[ $(tail -1 "$HOME/attempts") == "$HOME" ]]
# No outbound request or disclosure of a real IP address.
cat > "$tmp/bin/curl" <<'STUB'
#!/bin/bash
[[ $* == '-fsS --max-time 10 https://api64.ipify.org' ]] || exit 1
[[ ! -e $HOME/offline ]] || exit 28
echo 2001:db8::1
STUB
chmod +x "$tmp/bin/curl"
[[ $(myip) == 2001:db8::1 ]]
touch "$HOME/offline"
if myip; then exit 1; fi
if killport 0 2>/dev/null; then exit 1; fi
printf '1\n' | ai --choose-model
ai --prompt-status | grep -qx 'Up to date'
ai -c example | grep -q 'macOS'
ai -v example | grep -q 'plain language'
echo example | ai -e | grep -q 'plain sentence'
ai -m sample example | grep -q 'macOS'
if ai -m absent example 2>/dev/null; then exit 1; fi
mv "$tmp/bin/ollama" "$tmp/bin/ollama.off"
cp "$HOME/brew" "$HOME/before"
if printf 'y\n' | ai --choose-model 2>/dev/null; then exit 1; fi
cmp "$HOME/before" "$HOME/brew"
mv "$tmp/bin/ollama.off" "$tmp/bin/ollama"
for tool in semgrep showboat ast-grep; do bash install-python-tool.sh "$tool"; test -x "$HOME/.local/bin/$tool"; done
python3 -B - <<'PY'
from unittest.mock import patch
import setup, tool_status as status
import plistlib
from pathlib import Path
if Path("/usr/bin/nano").resolve().name == "pico":
    assert status.tool_check(("Nano", "nano")).startswith("Nano: Pico")
app = Path.home() / "Downloads/Visual Studio Code.app"
(app / "Contents").mkdir(parents=True)
metadata = app / "Contents/Info.plist"
metadata.write_bytes(plistlib.dumps(dict(CFBundleIdentifier="com.microsoft.VSCode", CFBundleShortVersionString="1.0")))
with patch.object(status, "latest", return_value="2.0"), patch.object(status, "Path", wraps=Path) as paths:
    paths.home.return_value = Path.home()
    paths.side_effect = lambda name: Path.home() / "empty" if name == "/Applications" else Path(name)
    assert status.mac_app("VS Code") == app
    row = status.tool_check(("VS Code", "code"))
    assert "Downloads" in row and "Update available" not in row
    metadata.write_bytes(plistlib.dumps(dict(CFBundleIdentifier="other")))
    assert status.mac_app("VS Code") is None
assert 'nvidia' not in setup.tools
assert all(key in setup.tools for group in setup.tool_groups.values() for key in group)
with patch.object(setup, 'run') as run:
    setup.install('screenshot')
    run.assert_called_with('open', '-a', 'Screenshot')
    setup.install('graphics')
    run.assert_called_with('bash', 'setup-tutorial.sh', 'drivers')
with patch.object(status, 'latest', return_value=None):
    text, plan = status.status_report('Built in')
    assert 'Shift+Command+5' in text and 'NVIDIA' not in text
    assert 'nvidia' not in plan and 'Mac graphics' in text
    assert 'ai: Up to date' in text, text
import agent_prompt
assert 'Personal macOS commands' in agent_prompt.instruction_body({'workflow'})
with patch.object(agent_prompt, 'git', side_effect=['main', 'git@github.com:kirisaki-momotaro/Chrinux.git',
                                                  'git@github.com:kirisaki-momotaro/Chrinux.git']):
    agent_prompt.check_remote()
PY
# Exercise the real Bash 3.2 kill builtin against our own temporary process only.
sleep 20 &
child=$!
printf '#!/bin/sh\necho "%s"\n' "$child" > "$tmp/bin/lsof"
chmod +x "$tmp/bin/lsof"
killport 12345
wait "$child" 2>/dev/null && exit 1
# Keep the optional tutorial stack offline. Validate argument selection and skill links.
printf '#!/bin/sh\necho "$*" > "$HOME/node-args"\n' > "$tmp/bin/npm-stub"
ln -sf "$tmp/bin/npm-stub" "$tmp/bin/npm"
printf '#!/bin/sh\ncase "$1" in -m) echo arm64 ;; *) echo Darwin ;; esac\n' > "$tmp/bin/uname"
cat > "$tmp/bin/uv" <<'STUB'
#!/bin/bash
set -eu
if [[ $1 == venv ]]; then
    mkdir -p env/bin
    ln -sf /usr/bin/true env/bin/python
else
    echo "$*" > "$HOME/torch-args"
fi
STUB
chmod +x "$tmp/bin/"{uname,npm-stub,uv}
for tool in playwright playwright-cli esbuild; do ln -s /usr/bin/true "$tmp/bin/$tool"; done
mkdir -p "$CLAUDE_CONFIG_DIR/skills/record-tutorial"
echo personal > "$CLAUDE_CONFIG_DIR/skills/record-tutorial/SKILL.md"
bash setup-tutorial.sh
bash setup-tutorial.sh
grep -q 'node-darwin-arm64@22' "$HOME/node-args"
grep -q -- '--prerelease if-necessary' "$HOME/torch-args"
grep -q 'whisperx==3.8.6' "$HOME/torch-args"
grep -q 'torch==2.8.0 ' "$HOME/torch-args"
if grep -qE 'torch-backend|[+]cpu|cu128' "$HOME/torch-args"; then exit 1; fi
[[ -L $HOME/.agents/skills/record-tutorial ]]
grep -qx personal "$CLAUDE_CONFIG_DIR/skills/record-tutorial/SKILL.md"
echo 'macOS checks passed'
