#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ $OSTYPE == darwin* ]]; then
    bash test-macos.sh
    exec bash test-zsh.sh
fi
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export HOME=$sandbox ZDOTDIR=$sandbox XDG_CONFIG_HOME=$sandbox/.config
(
    # Simulate GitHub offline, then reject a damaged update.
    mkdir "$sandbox/release"
    cd "$sandbox/release"
    printf '#!/bin/sh\ntest "$1" = version\n' > gitleaks
    chmod +x gitleaks
    tar -czf archive gitleaks
    printf '#!/bin/sh\necho aarch64\n' > uname
    cat > curl <<'EOF'
#!/bin/bash
if [[ $2 == https://api.github.com/repos/gitleaks/gitleaks/releases/latest ]]; then
    echo '{"assets":[{"name":"example_linux_arm64.tar.gz","digest":"sha256:'"$digest"'","browser_download_url":"fixture"}]}' > "$4"
else
    test "$2" = fixture && cp "$HOME/release/archive" "$4"
fi
EOF
    chmod +x curl uname
    export PATH="$PWD:$PATH"
    export digest=$(sha256sum archive | cut -d' ' -f1)
    bash "$OLDPWD/dependencies.sh" gitleaks
    cmp gitleaks "$HOME/.local/bin/gitleaks"
    echo damaged >> archive
    if bash "$OLDPWD/dependencies.sh" gitleaks 2>/dev/null; then exit 1; fi
    cmp gitleaks "$HOME/.local/bin/gitleaks"

    # Verify an ARM64 tool, a failed refresh, and an external command without network access.
    printf '#!/bin/sh\ntest "$1" = --version\n' > lazygit
    tar -czf archive lazygit
    mv lazygit expected-lazygit
    sed -i 's|gitleaks/gitleaks|jesseduffield/lazygit|;s/example_linux/lazygit_1.0_linux/' curl
    digest=$(sha256sum archive | cut -d' ' -f1)
    mkdir isolated
    for cmd in curl uname; do ln -s "$PWD/$cmd" "isolated/$cmd"; done
    for cmd in jq sha256sum mkdir mktemp tar gzip chmod mv ln rm readlink cp; do
        ln -s "$(command -v "$cmd")" "isolated/$cmd"
    done
    PATH="$PWD/isolated" /bin/bash "$OLDPWD/dependencies.sh" lazygit
    cmp expected-lazygit "$HOME/.local/bin/lazygit"
    echo corrupt >> archive
    if PATH="$PWD/isolated" /bin/bash "$OLDPWD/dependencies.sh" lazygit 2>/dev/null; then exit 1; fi
    cmp expected-lazygit "$HOME/.local/bin/lazygit"
    ln -s /bin/true "$HOME/.local/bin/delta"
    bash "$OLDPWD/dependencies.sh" delta
    [[ $HOME/.local/bin/delta -ef /bin/true ]]

    # OSV ships a raw Linux binary with different architecture names.
    cat > curl <<'EOF'
#!/bin/bash
if [[ $2 == https://api.github.com/repos/google/osv-scanner/releases/latest ]]; then
    echo '{"assets":[{"name":"osv-scanner_linux_'"$asset_arch"'","digest":"sha256:'"$digest"'","browser_download_url":"fixture"}]}' > "$4"
else
    test "$2" = fixture && cp "$HOME/release/osv" "$4"
fi
EOF
    printf '#!/bin/sh\ntest "$1" = --version\n' > osv
    digest=$(sha256sum osv | cut -d' ' -f1)
    asset_arch=arm64 bash "$OLDPWD/dependencies.sh" osv-scanner
    printf '#!/bin/sh\necho x86_64\n' > uname
    asset_arch=amd64 bash "$OLDPWD/dependencies.sh" osv-scanner
    cp osv original
    echo damaged >> osv
    if asset_arch=amd64 bash "$OLDPWD/dependencies.sh" osv-scanner 2>/dev/null; then exit 1; fi
    cmp original "$HOME/.local/bin/osv-scanner"
    # A user replacing the managed link must keep their own scanner.
    mv "$HOME/.local/bin/osv-scanner" managed-link
    ln -s /bin/true "$HOME/.local/bin/osv-scanner"
    cp original osv
    if asset_arch=amd64 bash "$OLDPWD/dependencies.sh" osv-scanner 2>/dev/null; then exit 1; fi
    [[ $HOME/.local/bin/osv-scanner -ef /bin/true ]]
    mv -Tf managed-link "$HOME/.local/bin/osv-scanner"
    (
        # Substitute fixture hashes only in this offline copy of the installer.
        export HOME=$sandbox/reviewer PATH="$PWD:/usr/bin:/bin" fixtures=$PWD
        export CODEX_HOME=$HOME/.codex CLAUDE_CONFIG_DIR=$HOME/.claude XDG_CONFIG_HOME=$HOME/.config
        mkdir -p "$CODEX_HOME"
        echo unchanged > "$CODEX_HOME/config.toml"
        printf 'skill\n' > skill
        printf 'policy\n' > policy
        sed -E "s|^[a-f0-9]{64}  review/SKILL.md|$(sha256sum skill | cut -d' ' -f1)  review/SKILL.md|;
                s|^[a-f0-9]{64}  review/agents/openai.yaml|$(sha256sum policy | cut -d' ' -f1)  review/agents/openai.yaml|" \
            "$OLDPWD/dependencies.sh" > installer
        cat > curl <<'EOF'
#!/bin/bash
case "$2" in
    https://api.github.com/repos/backnotprop/plannotator/releases/latest)
        echo '{"assets":[{"name":"plannotator-linux-'"$asset_arch"'.gz","digest":"sha256:'"$digest"'","browser_download_url":"fixture"}]}' > "$4" ;;
    */plannotator-review/SKILL.md) cp "$fixtures/skill" "$4" ;;
    */plannotator-review/agents/openai.yaml) cp "$fixtures/policy" "$4" ;;
    fixture) cp "$fixtures/review.gz" "$4" ;;
    *) exit 1 ;;
esac
EOF
        bin=$HOME/.local/bin/plannotator
        review=$HOME/.agents/skills/plannotator-review
        gzip -c original > review.gz
        digest=$(sha256sum review.gz | cut -d' ' -f1)
        echo damaged >> policy
        if asset_arch=x64 bash installer plannotator 2>/dev/null; then exit 1; fi
        [[ ! -e $review && ! -e $bin ]]
        echo policy > policy
        asset_arch=x64 bash installer plannotator
        cmp original "$bin"
        cmp skill "$review/SKILL.md"
        cmp policy "$review/agents/openai.yaml"
        echo personal > "$review/SKILL.md"
        printf '#!/bin/sh\necho aarch64\n' > uname
        asset_arch=arm64 bash installer plannotator
        echo damaged >> review.gz
        if asset_arch=arm64 bash installer plannotator 2>/dev/null; then exit 1; fi
        cmp original "$bin"
        unlink "$bin"
        ln -s /bin/true "$bin"
        bash installer plannotator
        [[ $bin -ef /bin/true && $(<"$review/SKILL.md") == personal ]]
        [[ $(<"$CODEX_HOME/config.toml") == unchanged && ! -e $CLAUDE_CONFIG_DIR && ! -e $XDG_CONFIG_HOME ]]
    )
    # No package downloads or changes to a user's external Semgrep installation.
    cat > uv <<'EOF'
#!/bin/bash
set -eu
case "$1" in
    venv) mkdir -p "$3/bin" ;;
    pip)
        [[ $6 == semgrep || $6 == showboat ]]
        [[ $* == "pip install --python $HOME/.local/share/linux-custom-commands/$6/bin/python --upgrade $6" ]]
        printf '#!/bin/sh\ntest "$1" = --version\n' > "${4%/*}/$6"
        chmod +x "${4%/*}/$6" ;;
    tool)
        if [[ $2 == dir ]]; then echo "$HOME/uv-tools"
        elif [[ $* == "tool upgrade semgrep" ]]; then touch upgraded
        else exit 1; fi ;;
esac
EOF
    chmod +x uv
    bash "$OLDPWD/install-python-tool.sh" semgrep
    "$HOME/.local/bin/semgrep" --version
    bash "$OLDPWD/install-python-tool.sh" semgrep
    rm "$HOME/.local/bin/semgrep"
    echo external > "$HOME/.local/bin/semgrep"
    if bash "$OLDPWD/install-python-tool.sh" semgrep 2>/dev/null; then exit 1; fi
    grep -Fxq external "$HOME/.local/bin/semgrep"
    mkdir -p "$HOME/uv-tools/semgrep/bin"
    ln -s /bin/true "$HOME/uv-tools/semgrep/bin/semgrep"
    ln -sf "$HOME/uv-tools/semgrep/bin/semgrep" "$HOME/.local/bin/semgrep"
    bash "$OLDPWD/install-python-tool.sh" semgrep
    test -f upgraded
    bash "$OLDPWD/install-python-tool.sh" showboat
    "$HOME/.local/bin/showboat" --version
    unlink "$HOME/.local/bin/showboat"
    echo external > "$HOME/.local/bin/showboat"
    if bash "$OLDPWD/install-python-tool.sh" showboat 2>/dev/null; then exit 1; fi
    grep -Fxq external "$HOME/.local/bin/showboat"
    printf '#!/bin/bash\n[[ $* == "install --ignore-scripts --no-audit --no-fund --prefix $HOME/.local/share/linux-custom-commands/beautiful-mermaid beautiful-mermaid@latest" ]]\n' > npm
    printf '#!/bin/bash\n[[ $* == *renderMermaidASCII* ]]\n' > node
    chmod +x npm node
    bash "$OLDPWD/dependencies.sh" beautiful-mermaid
)
(
    # Keep browser tests isolated from the host package managers.
    mkdir "$sandbox/browser"
    for tool in mktemp rm; do
        ln -s "$(command -v "$tool")" "$sandbox/browser/$tool"
    done
    cd "$sandbox/browser"
    printf '#!/bin/sh\necho "$arch"\n' > uname
    printf '#!/bin/sh\nexec "$@"\n' > sudo
    printf '#!/bin/sh\necho "$2" > url\n: > "$4"\n' > curl
    cat > manager <<'EOF'
#!/bin/bash
if [[ $1 == install ]]; then
    test -f "${!#}" || exit 1
    echo "${!#}" >> installed
    printf '#!/bin/sh\nexit 0\n' > google-chrome-stable
    /bin/chmod +x google-chrome-stable
fi
EOF
    chmod +x uname sudo curl manager
    export PATH=$PWD
    /bin/ln -s manager apt-get
    arch=x86_64 /bin/bash "$OLDPWD/dependencies.sh" chrome
    [[ $(<url) == https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb ]]
    rm apt-get
    /bin/ln -s manager dnf
    arch=aarch64 /bin/bash "$OLDPWD/dependencies.sh" chrome
    [[ $(<url) == https://dl.google.com/linux/direct/google-chrome-stable_current_aarch64.rpm ]]
    [[ $(/usr/bin/wc -l < installed) == 2 ]]
)
export PATH="$sandbox:/usr/bin:/bin"
(
    # Simulate the upstream install so this test never changes the user's index settings.
    mkdir "$sandbox/memory"
    printf '#!/bin/sh\necho "touch $HOME/installed" > "$4"\n' > "$sandbox/memory/curl"
    printf '#!/bin/sh\ntest -f "$HOME/installed" && echo "$*" > "$HOME/settings"\n' > "$sandbox/memory/codebase-memory-mcp"
    chmod +x "$sandbox/memory/"*
    PATH="$sandbox/memory:$PATH" bash dependencies.sh memory
    [[ $(<"$sandbox/settings") == "config set auto_index true" ]]
)
printf '#!/bin/sh\nexit 1\n' > "$sandbox/sudo"
chmod +x "$sandbox/sudo"
mkdir "$sandbox/packages"
for dependency in python3 curl lsof git ssh jq xdg-user-dir gdbus tar gzip nautilus; do
    ln -s /bin/true "$sandbox/packages/$dependency"
done
cat > "$sandbox/packages/apt-get" <<'EOF'
#!/bin/bash
if [[ $1 == install ]]; then
    [[ ${*: -2} == "nano fzf" ]] || exit 1
    /bin/ln -s /bin/true "$HOME/packages/fzf"
    /bin/ln -s /bin/true "$HOME/packages/nano"
fi
EOF
printf '#!/bin/sh\nexec "$@"\n' > "$sandbox/packages/sudo"
chmod +x "$sandbox/packages/"{sudo,apt-get}
PATH="$sandbox/packages" /bin/bash dependencies.sh commands
[[ -x $sandbox/packages/nano && -x $sandbox/packages/fzf ]]
PATH="$sandbox/packages" /bin/bash dependencies.sh commands
(
    # Keep optional GPU setup offline and isolated from real drivers and browsers.
    export HOME="$sandbox/video" PATH="$sandbox/video/bin"
    /bin/mkdir -p "$PATH"
    export CLAUDE_CONFIG_DIR="$HOME/custom-claude"
    for tool in cat grep mkdir cp dirname awk sort ln; do /bin/ln -s "/usr/bin/$tool" "$PATH/$tool"; done
    for tool in python3 node playwright-cli playwright esbuild; do /bin/ln -s /bin/true "$PATH/$tool"; done
    printf '#!/bin/sh\nexec "$@"\n' > "$PATH/sudo"
    printf '#!/bin/sh\necho x86_64\n' > "$PATH/uname"
    printf '#!/bin/sh\necho GPU\n' > "$PATH/nvidia-smi"
    cat > "$PATH/apt-get" <<'STUB'
#!/bin/bash
if [[ $1 == install ]]; then
    echo "$*" >> "$HOME/packages"
    if [[ ${*: -1} == npm ]]; then
        printf '#!/bin/sh\necho "$*" > "$HOME/npm-args"\n' > "$HOME/bin/npm"
        /bin/chmod +x "$HOME/bin/npm"
    fi
fi
STUB
    cat > "$PATH/uv" <<'STUB'
#!/bin/bash
if [[ $1 == venv ]]; then
    mkdir -p env/bin
    printf '#!/bin/bash\n[[ $2 != *torch.ones* || $probe == yes ]]\n' > env/bin/python
    /bin/chmod +x env/bin/python
else
    echo "$6" >> "$HOME/backends"
fi
STUB
    /bin/chmod +x "$PATH"/{sudo,uname,nvidia-smi,apt-get,uv}
    /bin/bash dependencies.sh tutorial
    /bin/bash dependencies.sh tutorial
    [[ $(<"$HOME/packages") == "install -y -- npm" ]]
    # Simulate Ubuntu even when running the suite on a different distribution.
    /bin/sed "s|/etc/os-release|$HOME/os-release|" dependencies.sh > "$HOME/driver-test"
    echo ID=ubuntu > "$HOME/os-release"
    printf '#!/bin/sh\necho "driver : $candidate - distro non-free recommended"\n' > "$PATH/ubuntu-drivers"
    /bin/chmod +x "$PATH/ubuntu-drivers"
    if candidate=unrelated /bin/bash "$HOME/driver-test" nvidia 2>/dev/null; then exit 1; fi
    candidate=nvidia-driver-595-open /bin/bash "$HOME/driver-test" nvidia
    [[ $(<"$HOME/packages") == $'install -y -- npm\ninstall -- nvidia-driver-595-open' ]]
    probe=yes /bin/bash setup-tutorial.sh
    [[ $(<"$HOME/npm-args") == *"@motion-canvas/core@3 @motion-canvas/2d@3 esbuild@latest"* ]]
    codex_skill=$HOME/.agents/skills/record-tutorial
    claude_skill=$CLAUDE_CONFIG_DIR/skills/record-tutorial
    [[ $codex_skill -ef record-tutorial && $claude_skill -ef record-tutorial ]]
    /bin/rm "$claude_skill"
    mkdir "$claude_skill"
    echo personal > "$claude_skill/SKILL.md"
    probe=no /bin/bash setup-tutorial.sh
    [[ $codex_skill -ef record-tutorial && $(<"$claude_skill/SKILL.md") == personal ]]
    /bin/rm "$PATH/nvidia-smi"
    /bin/bash setup-tutorial.sh
    [[ $(<"$HOME/backends") == $'cu128\ncu128\ncpu\ncpu' ]]
)
mkdir -p "$HOME/Documents/team/demo-project/.git" "$HOME/sample/a b"
touch "$HOME/sample/.hidden"
for stub in code nautilus ollama tldr myip fzf; do
    printf '#!/bin/sh\nprintf "%%s\\n" "$@"\n' > "$sandbox/$stub"
    chmod +x "$sandbox/$stub"
done
export XDG_CURRENT_DESKTOP=GNOME
export CODEX_HOME=$sandbox/codex CLAUDE_CONFIG_DIR=$sandbox/claude
mkdir -p "$CODEX_HOME" "$CLAUDE_CONFIG_DIR"
echo "existing instructions" > "$CODEX_HOME/AGENTS.override.md"
mkdir -p "$XDG_CONFIG_HOME/chrinux"
echo "private example rule" > "$XDG_CONFIG_HOME/chrinux/preferences.md"
# First run installs only the workflow. Opting out persists across refreshes.
./setup-agents.sh
grep -Fq 'Wait for my answer' "$CLAUDE_CONFIG_DIR/CLAUDE.md"
if grep -Fq 'socratic-tutor' "$CLAUDE_CONFIG_DIR/CLAUDE.md"; then exit 1; fi
if grep -Fq 'private example rule' "$CLAUDE_CONFIG_DIR/CLAUDE.md"; then exit 1; fi
./setup-agents.sh configure mine <<< n
grep -Fq 'Wait for my answer' "$CLAUDE_CONFIG_DIR/CLAUDE.md"
./setup-agents.sh configure mine <<< y
grep -Fq 'private example rule' "$CLAUDE_CONFIG_DIR/CLAUDE.md"
[[ $(head -n 1 PROMPT.md) == '## My learning style (highest priority)' ]]
for file in "$CODEX_HOME/AGENTS.override.md" "$CLAUDE_CONFIG_DIR/CLAUDE.md"; do
    grep -Fq 'take priority over other style instructions, skill defaults and tool templates' "$file"
    for rule in 'simplest way to show it automatically' 'playground' 'socratic-tutor' 'Showboat' 'Beautiful Mermaid' 'standalone `$`'; do
        grep -Fq "$rule" "$file"
    done
done
if grep -Fq 'Wait for my answer' "$CLAUDE_CONFIG_DIR/CLAUDE.md"; then exit 1; fi
./setup-agents.sh configure <<< y
./setup-agents.sh apply
if grep -Fq 'linux-custom-commands' "$CODEX_HOME/AGENTS.override.md"; then exit 1; fi
./setup-agents.sh configure workflow mine
# Old installs have the combined block but no saved choices.
rm "$XDG_CONFIG_HOME/chrinux/enabled-prompts"
./setup-agents.sh
grep -Fx "existing instructions" "$CODEX_HOME/AGENTS.override.md"
for file in "$CODEX_HOME/AGENTS.override.md" "$CLAUDE_CONFIG_DIR/CLAUDE.md"; do
    [[ $(grep -Fc "$PWD/AGENTS.md" "$file") == 1 ]]
    [[ $(grep -Fc "private example rule" "$file") == 1 ]]
    grep -Fq 'operator mode on' "$file"
    grep -Fq 'Wait for my answer before changing Chrinux' "$file"
    grep -Fq 'Always check for private information' "$file"
    grep -Fq 'only if I approved publication' "$file"
done
project=$sandbox/project
git init -q "$project"
mkdir "$project/frontend"
touch "$project/frontend/angular.json"
echo "existing project instructions" > "$project/AGENTS.md"
launcher=$PWD/chrinux-setup
(
    cd "$project/frontend"
    "$launcher" project <<< n
    [[ ! -e ../CLAUDE.md ]]
    "$launcher" project <<< y
    "$launcher" project <<< y
)
grep -Fxq "existing project instructions" "$project/AGENTS.md"
[[ $(grep -Fc 'frontend/angular.json' "$project/AGENTS.md") == 1 ]]
grep -Fxq '@AGENTS.md' "$project/CLAUDE.md"
if grep -Fq 'private example rule' "$project/AGENTS.md"; then exit 1; fi
./install.sh
./install.sh
bin=$HOME/.local/share/linux-custom-commands/bin
[[ $(readlink -f "$bin/chrinux-setup") == "$PWD/chrinux-setup" ]]
[[ $(readlink -f "$bin/chrinux") == "$PWD/chrinux-setup" ]]
# Base setup loads embedded fzf shortcuts without the optional Zsh toolkit.
cat > "$sandbox/fzf" <<'STUB'
#!/bin/bash
case $1 in
    --bash) echo '__fzf_history__() { :; }' ;;
    --zsh) echo 'fzf-history-widget() { :; }' ;;
    *) exit 1 ;;
esac
STUB
bash --norc -ic '. "$HOME/.bashrc"; declare -F __fzf_history__' 2>/dev/null
if command -v zsh >/dev/null; then
    zsh -fic '. "$HOME/.zshrc"; (( $+functions[fzf-history-widget] ))'
fi
python3 -B - <<'PY'
import curses
import runpy
from unittest.mock import Mock, patch

ui = runpy.run_path("setup.py")
menu = ui["menu"]
assert "overwrite" not in ui["tools"]
for answer, arguments in [(False, ()), (True, ("--overwrite",))]:
    with patch.dict(ui["install"].__globals__, confirm=Mock(return_value=answer), run=Mock()) as env:
        ui["install"]("commands")
        env["run"].assert_called_once_with(ui["repo"] / "install.sh", *arguments)
# Only an explicit yes may change the account shell.
with patch.dict(ui["offer_default_zsh"].__globals__, confirm=Mock(), run=Mock()) as env, \
     patch.object(ui["pwd"], "getpwuid") as account, patch("shutil.which", return_value="/usr/bin/zsh"), \
     patch("pathlib.Path.read_text", return_value="/usr/bin/zsh\n"), patch("os.access", return_value=True):
    account.return_value.pw_shell = "/bin/bash"
    env["confirm"].return_value = False
    ui["offer_default_zsh"]()
    env["run"].assert_not_called()
    env["confirm"].return_value = True
    ui["offer_default_zsh"]()
    env["run"].assert_called_once_with("chsh", "-s", "/usr/bin/zsh")
    account.return_value.pw_shell = "/usr/bin/zsh"
    ui["offer_default_zsh"]()
    assert env["confirm"].call_count == 2

# The prompt animations must leave the terminal usable even if Git is interrupted.
import io
import os
import re
from terminal_ui import prompt_tape, transfer_scene

for scene in ("train", "cassette", "rocket", "update", "cat", "sushi", "tea"):
    title, art = transfer_scene(scene, 0)
    assert len(art) == 7 and art != transfer_scene(scene, 5)[1]
    for tick in range(36):
        assert [len(row) for row in transfer_scene(scene, tick)[1]] == [len(art[0])] * 7

output = io.StringIO()
with patch("sys.stdout", output):
    with prompt_tape("PROMPT.md", "Checking push access..."):
        pass
assert output.getvalue() == "PROMPT.md - Checking push access...\n"
for size in [(50, 21), (80, 27)]:
    with patch("sys.stdout") as out, patch("shutil.get_terminal_size", return_value=size), \
         patch.dict(os.environ, TERM="xterm", NO_COLOR="1"):
        out.encoding = "utf-8"
        try:
            with prompt_tape("AI_PROMPT.md", "Loading...", editing=True):
                raise KeyboardInterrupt
        except KeyboardInterrupt:
            pass
        frame = "".join(call.args[0] for call in out.write.call_args_list)
        assert "AI_PROMPT.md" in frame and "publishes publicly" in frame
        assert "║音║" in frame and "║渋║" in frame
        assert not re.search(r"\x1b\[[0-9;]+m", frame) and frame.endswith("\033[?25h\033[?1049l")

# The status dialog redefines pairs 58–62. Neither portrait can borrow them.
with patch.object(curses, "COLORS", 256, create=True), patch.object(curses, "init_pair") as init, \
     patch.object(curses, "color_pair", side_effect=lambda n: n):
    palette = ui["terminal_palette"](True)
    portrait = Mock(encoding="UTF-8")
    ui["mascot"](portrait, 0, 0, ui["SPANIEL"], palette, True)
    ui["lucky_cat"](portrait, 0, 0, 3, palette)
    assert ui["samurai"](0) != ui["samurai"](1)
    for tick in range(14):
        scene = ui["samurai"](tick)
        assert len(scene) == 30 and all(len(row) == 47 for row in scene)
        ui["mascot"](portrait, 0, 0, scene, palette, True)
    palette("ink", "cream")
    assert not {call.args[0] for call in init.call_args_list}.intersection(range(58, 63))

screen = Mock()
screen.getmaxyx.return_value = (24, 80)
with patch.object(curses, "curs_set"), patch.object(curses, "set_escdelay", create=True), patch.object(curses, "has_colors", return_value=False):
    screen.encoding = "UTF-8"
    for size, title in [((21, 50), " CHRINUX SETUP"), ((27, 80), " " + ui["WORDMARK"][0])]:
        screen.getmaxyx.return_value = size
        screen.addnstr.reset_mock()
        screen.addstr.reset_mock()
        screen.getch.side_effect = [ord("q")]
        assert not menu(screen)
        assert any(call.args[2] == title for call in screen.addnstr.call_args_list)
        painted = [call.args[2] for call in screen.addstr.call_args_list]
        width = 50 if size[1] == 50 else 74
        assert "╔" + "═" * (width - 2) + "╗" in painted
        assert "╚" + "═" * (width - 2) + "╝" in painted
        assert painted.count("║") == 2 * min(len(ui["dashboard"]), size[0] - 12)
        assert any("▄▄█" in call.args[2] for call in screen.addnstr.call_args_list)
        assert any("▀▀█" in call.args[2] for call in screen.addnstr.call_args_list)
        # Keep the original dog on both the home and tool selection screens.
        with patch.dict(menu.__globals__, mascot=Mock()) as env:
            screen.getch.side_effect = [10, ord("q")]
            assert not menu(screen)
            dog = ui["SPANIEL_FACE" if size[1] == 50 else "SPANIEL"]
            assert [call.args[3] for call in env["mascot"].call_args_list] == [dog, dog]
        tool_order = [name for members in ui["tool_groups"].values() for name in members]
        open_security = [10] + [curses.KEY_DOWN] * tool_order.index("osv-scanner")
        for color in (True, False):
            with patch.dict(os.environ, NO_COLOR="" if color else "1"), patch.object(curses, "has_colors", return_value=True), \
                 patch.object(curses, "start_color"), patch.object(curses, "use_default_colors"), \
                 patch.object(curses, "COLORS", 256, create=True), patch.object(curses, "init_pair") as colors, \
                 patch.object(curses, "color_pair", side_effect=lambda n: n):
                screen.addstr.reset_mock()
                screen.getch.side_effect = [ord("j"), 10, ord("q")]
                assert not menu(screen)
                labels = [c.args for c in screen.addstr.call_args_list if c.args[2] == "(ON)"]
                if color:
                    pairs = {c.args[0]: c.args[1:] for c in colors.call_args_list}
                    assert [pairs[row[3]] for row in labels[:2]] == [(22, 222), (108, -1)]
                else:
                    assert not labels
                screen.addstr.reset_mock()
                screen.getch.side_effect = open_security + [ord("a"), 10]
                assert menu(screen) == {"osv-scanner", "semgrep", "gitleaks"}
                assert any(call.args[2].startswith(" Security  ") for call in screen.addstr.call_args_list)
                assert any(c.args[2] == "(ON)" for c in screen.addstr.call_args_list) == color
                screen.getch.side_effect = open_security + [ord("a"), curses.KEY_END, ord("k"), ord("k"), 32, 10]
                assert menu(screen) == {"osv-scanner", "semgrep", "gitleaks", "nvidia"}
                screen.getch.side_effect = open_security + [ord(" "), curses.KEY_DOWN, ord(" "), 10]
                assert menu(screen) == {"osv-scanner", "semgrep"}
                screen.getch.side_effect = open_security + [ord("a"), 27, 27, 27]
                assert not menu(screen)
                for category, tools in ui["tool_groups"].items():
                    for index, tool in enumerate(tools):
                        if tool in ui["prompt_names"]:
                            continue
                        keys = [10] + [ord("j")] * tool_order.index(tool)
                        screen.getch.side_effect = keys + [10]
                        assert menu(screen) == ({"commands", "mine", "workflow", "configure"} if tool == "commands" else {tool})
                        screen.getch.side_effect = keys + [27, 27, 27]
                        assert not menu(screen)
                screen.getch.side_effect = open_security + [32, 27, curses.KEY_HOME, 10, 10]
                assert menu(screen) == {"commands", "mine", "workflow", "configure"}
        with patch.dict(menu.__globals__, security_status=lambda: "Enabled", panel=Mock(), configure_security=Mock()) as env, patch.object(ui["profiles"], "apply"):
            for accepted in (False, True):
                env["panel"].return_value = accepted
                screen.getch.side_effect = [ord("p"), 32, ord("q")]
                assert not menu(screen)
                assert env["configure_security"].called == accepted
                assert env["panel"].call_args.kwargs["confirm"]
            env["configure_security"].assert_called_once_with(False)
        for key, proceed in [(10, True), (27, False), (ord("q"), False)]:
            screen.getch.side_effect = [-1, key]
            assert ui["setup_intro"](screen) is proceed
            screen.timeout.assert_called_with(-1)
    # A key during the bounce is handled immediately and dialogs get blocking input.
    screen.getch.side_effect = [-1] + [curses.KEY_DOWN] * list(ui["dashboard"]).index("prompts") + [10, ord("j"), 10]
    assert menu(screen) == "mine"
    screen.timeout.assert_called_with(-1)
    assert any(call.args[2].startswith("█▀") for call in screen.addstr.call_args_list)
    screen.getmaxyx.return_value = (24, 80)
    settings = {"configure", "mine", "workflow"}
    with patch.dict(menu.__globals__, configure=Mock()) as env:
        screen.getch.side_effect = [10, curses.KEY_END, ord("k"), 32, ord("q")]
        assert not menu(screen)
        assert env["configure"].call_args.args == ({"mine"},)
    screen.getch.side_effect = [10, curses.KEY_END, ord("k"), ord("k"), 32, ord("k"), 32, 10]
    assert menu(screen) == {"tutorial", "nvidia"}
    screen.getch.side_effect = [ord(" "), ord("q")]
    assert not menu(screen)
    screen.getch.side_effect = [ord("p"), ord("k"), 10]
    assert menu(screen) == "ai"
    screen.getch.side_effect = [ord("s"), ord("k"), 10]
    assert menu(screen) == "ssh:default"
    with patch.dict(menu.__globals__, panel=Mock()) as env:
        screen.getch.side_effect = [curses.KEY_UP, 10, ord("j"), 10, ord("q")]
        assert not menu(screen)
        assert env["panel"].call_args.args[1] == "Chrinux guide"
        assert "!Chrinux home menu" not in env["panel"].call_args.args[2]
    screen.getch.side_effect = [ord("j")] * list(ui["dashboard"]).index("prompts") + [10, ord("j"), 10]
    assert menu(screen) == "mine"
    assert list(ui["prompts"]) == ["rules", "mine", "ai"]
    # Toggling or moving to a longer label must never shift another column.
    for height, width in [(21, 50), (27, 50), (27, 80)]:
        screen.getmaxyx.return_value = (height, width)
        for section, item in [("tools", "vscode"), ("tools", "mine"), ("skills", "plannotator-review"),
                              ("agents", "architect"), ("prompts", "mine")]:
            screen.addnstr.reset_mock()
            screen.addstr.reset_mock()
            screen.getch.side_effect = [ord("q")]
            assert not menu(screen, (section, item) if section != "prompts" else item)
            borders = [c.args[0] for c in screen.addstr.call_args_list if c.args[2] == "║"]
            rails = [c.args[0] for c in screen.addstr.call_args_list if c.args[2].startswith(("╔", "╚"))]
            assert sorted(borders) == sorted(list(range(rails[0] + 1, rails[1])) * 2)
            lines = [c.args[2] for c in screen.addnstr.call_args_list]
            states = [line for line in lines if line.rstrip().endswith(("(ON)", "(OFF)", "On request", "Automatic"))]
            assert states and all(line[59 if width == 80 else 35:].strip() in ui["LABEL_COLORS"] for line in states), states
            if section == "tools":
                if width == 80:
                    assert all(line[48:59].rstrip() in ("Detected", "Not found", "GNOME only", "Enabled", "Enable")
                               for line in states if "[ ]" in line), states
                if item == "mine":
                    assert any("My prompts" in line and "[ ]" not in line for line in states)
                else:
                    assert any("T toggle on/off" in line for line in lines)
        for mode, label, next_mode in [("manual", "On request", "Automatic"), ("auto", "Automatic", "Off"),
                                        ("off", "(OFF)", "On request")]:
            data = dict(ui["profiles"].preferences(), review=mode)
            with patch.object(ui["profiles"], "preferences", return_value=data):
                screen.addstr.reset_mock()
                screen.addnstr.reset_mock()
                screen.getch.side_effect = [ord("q")]
                assert not menu(screen, ("skills", "plannotator-review"))
                assert any("Plannotator review" in c.args[2] and c.args[2].rstrip().endswith(label)
                           for c in screen.addnstr.call_args_list)
                assert any(c.args[2].strip() == "Space for " + next_mode for c in screen.addstr.call_args_list)
    screen.getmaxyx.return_value = (24, 80)
    assert {"status", "ssh", "docs", "security"}.isdisjoint(ui["dashboard"])
    with patch.dict(menu.__globals__, profile_action=Mock()) as env:
        for section, item, toggle in [("skills", "plannotator-review", 32), ("agents", "architect", 32), ("tools", "showboat", ord("t"))]:
            screen.getch.side_effect = [toggle, toggle, ord("q")]
            assert not menu(screen, (section, item))
            assert [c.args for c in env["profile_action"].call_args_list[-2:]] == [(section, "toggle", item)] * 2
    # A preference switch must preserve the install queue and the active screen.
    with patch.object(curses, "wrapper", side_effect=AssertionError("Nested terminal session")):
        screen.addnstr.reset_mock()
        screen.getch.side_effect = open_security + [32, ord("t"), ord("j"), 10]
        assert menu(screen) == {"osv-scanner"}
        assert "osv-scanner" in ui["profiles"].preferences()["off"]
        assert any("[x] OSV-Scanner" in c.args[2] and "(OFF)" in c.args[2] for c in screen.addnstr.call_args_list)
        screen.getch.side_effect = open_security + [ord("t"), ord("q")]
        assert not menu(screen)
        assert "osv-scanner" not in ui["profiles"].preferences()["off"]
    screen.getch.side_effect = [10]
    assert menu(screen, ("agents", "test-writer")) == ("agents", "edit", "test-writer")
    screen.getch.side_effect = [ord("x")]
    assert menu(screen, ("agents", "test-writer")) == ("agents", "delete", "test-writer")
    screen.getch.side_effect = [ord("j"), 10] + [ord("j")] * 5 + [10]
    assert menu(screen) == ("skills", "install", "security-checks")
    screen.getch.side_effect = [ord("p"), curses.KEY_END, 10]
    assert menu(screen) == "ai"
    screen.getch.side_effect = [10]
    assert menu(screen, "ai") == "ai"
    screen.getch.side_effect = [27, ord("q")]
    assert not menu(screen, "mine")
    screen.getch.side_effect = [ord("j")] * list(ui["dashboard"]).index("ai-model") + [10]
    assert menu(screen) == "ai-model"
    open_assistants = [curses.KEY_DOWN] * list(ui["dashboard"]).index("assistants") + [10]
    screen.getch.side_effect = open_assistants + [10]
    assert menu(screen) == "codex"
    screen.getch.side_effect = open_assistants + [curses.KEY_DOWN, 10]
    assert menu(screen) == "claude"
    screen.getch.side_effect = open_assistants + [27, 27]
    assert not menu(screen)
    assert not set(ui["dashboard"]).intersection(ui["prompts"])
    assert "edit" not in ui["prompts"] and "agents" not in ui["tools"]
    with patch.dict(menu.__globals__, status_report=Mock(return_value=("summary", {})), panel=Mock()) as env:
        screen.getch.side_effect = [ord("v"), 10, ord("V"), ord("q")]
        assert not menu(screen)
        assert env["panel"].call_count == 2
        env["panel"].assert_called_with(screen, "Installation status", "summary", status=True)
        screen.getch.side_effect = [10, ord("u"), ord("q")]
        assert not menu(screen)
        env["status_report"].return_value = ("summary", {"gitleaks": ["Gitleaks: Missing"], "configure": ["Claude prompt: Needs refresh"]})
        for accept in (False, True):
            env["panel"].return_value = accept
            screen.getch.side_effect = [10, ord("U"), ord("q")]
            assert menu(screen) == (settings | {"batch", "gitleaks"} if accept else set())
            assert "Gitleaks: Missing" in env["panel"].call_args.args[2]
            assert env["panel"].call_args.kwargs["confirm"]
        screen.getch.side_effect = [ord("u")]
        assert menu(screen) == settings | {"batch", "gitleaks"}
    from terminal_ui import model_picker, panel, status_rows
    with patch.object(curses, "newwin") as window, patch.dict(menu.__globals__, file_diff=Mock()) as env:
        box = window.return_value
        for size, changes in [((21, 50), "-old\n+" + "new " * 200), ((27, 80), "")]:
            screen.getmaxyx.return_value = size
            env["file_diff"].return_value = changes
            box.reset_mock()
            box.getch.side_effect = [curses.KEY_DOWN, curses.KEY_END, 27]
            screen.getch.side_effect = [ord("p"), curses.KEY_DOWN, ord("d"), curses.KEY_DOWN, 10]
            assert menu(screen) == "ai"
            env["file_diff"].assert_called_with("PROMPT.md")
            rows = [call.args[2] for call in box.addnstr.call_args_list]
            if changes:
                assert "-old" in rows and any(row.startswith("+ new") for row in rows)
            else:
                assert "No changes to PROMPT.md." in rows
    for size in ((12, 40), (24, 80)):
        screen.getmaxyx.return_value = size
        def pick(keys):
            screen.getch.side_effect = keys
            return model_picker(screen, "two", ["one", "two:latest"], [("three", 2)], 10)
        assert pick([10]) == ("model", "two:latest")
        assert pick([curses.KEY_UP, 10]) == ("model", "one")
        assert pick([curses.KEY_DOWN, 10]) == ("model", "three")
        assert pick([curses.KEY_END, 10, 27, 27]) == ("cancel", None)
        assert pick([ord("o")]) == ("open", None)
        assert pick([ord("d"), *map(ord, "new:1b"), 10]) == ("model", "new:1b")
        screen.getch.side_effect = [27]
        assert model_picker(screen, "", [], [], 1) == ("cancel", None)
    screen.getmaxyx.return_value = (24, 80)
    report = "# Tools\nCode: 1.0   Up to date\nBrowser: 2.0   Update available to 3.0\n  Server: unreachable\n# Settings\nPrompt: Missing\nRTK: Version unknown"
    for width in (42, 72):
        labels, _, totals = status_rows("# Security\nAgent rules: Enabled\nOSV-Scanner: Missing\nSemgrep: 1.0   Update available to 2.0", width)
        assert totals == {"OK": 1, "Review": 1, "Issue": 1}
        assert all(len(label + result) <= width for label, result, _ in labels)
        lines, sections, counts = status_rows(report, width)
        assert counts == {"OK": 1, "Review": 2, "Issue": 2}
        assert len(sections) == 2 and lines[sections[1]][2] == "heading"
        assert all(len(label + result) <= width for label, result, _ in lines)
        assert any(result.startswith("[!] Update") for _, result, _ in lines)
        assert any(result == "[x] unreachable" for _, result, _ in lines)
    with patch.object(curses, "newwin") as window:
        box = window.return_value
        box.getch.side_effect = [10]
        assert not panel(screen, "Publish?", "Public changes", confirm=True)
        box.getch.side_effect = [9, 27]
        assert not panel(screen, "Publish?", "Public changes", confirm=True)
        box.getch.side_effect = [curses.KEY_RIGHT, 10]
        assert panel(screen, "Publish?", "Public changes", confirm=True)

from pathlib import Path
import os

import tool_status as status
with patch.object(status, "latest", return_value="1.2.3"):
    status.mermaid_package.parent.mkdir(parents=True)
    status.mermaid_package.write_text('{"version":"1.0.0"}')
    assert "Update available" in status.tool_check(("Beautiful Mermaid", "beautiful-mermaid"))
    status.mermaid_package.write_text('{"version":"private example rule"}')
    assert status.tool_check(("Beautiful Mermaid", "beautiful-mermaid")).endswith("Version unknown")

assert "Update available" in status.comparison("1.9", "1.10")
assert "Ahead" in status.comparison("1.10", "1.9")
assert "Latest unknown" in status.comparison("1.10", None)
with patch.object(status.shutil, "which", return_value=True), patch.object(status, "output", side_effect=["nano: /bin/nano", "Installed: 1.0  Candidate: 2.0", ""]):
    assert "Update available to 2.0 (APT nano)" in status.package_status("/bin/nano", "1.0")
with patch.object(status, "urlopen", side_effect=TimeoutError):
    assert status.latest("Ollama") is None
with patch.object(status.shutil, "which", return_value=None):
    assert "Missing" in status.tool_check(("Ollama", "ollama"))
with patch.object(status, "latest", return_value="1.2.3"), patch.object(status, "output", side_effect=[None, "ollama version is 1.2.3", None]):
    assert "failed" in status.tool_check(("Ollama", "ollama"))
    check = status.tool_check(("Ollama", "ollama"))
    assert "Up to date" in check and "unreachable" in check
with patch.object(status.shutil, "which", return_value="gitleaks"), patch.object(status, "latest", return_value="1.2.3"), patch.object(status, "output", return_value="1.2.3") as run:
    assert "Up to date" in status.tool_check(("Gitleaks", "gitleaks"))
    assert run.call_args.args[-1] == "version"
    assert "Up to date" in status.tool_check(("Semgrep", "semgrep"))
    assert "--metrics=off" in run.call_args.args
    run.return_value = "osv-scanner version: 2.8.1\nosv-scalibr version: 0.5.4"
    assert "2.8.1" in status.tool_check(("OSV-Scanner", "osv-scanner"))
    run.return_value = "osv-scanner version: 1.0"
    assert "External installation" in status.tool_check(("OSV-Scanner", "osv-scanner"))
    run.return_value = "plannotator 1.0"
    check = status.tool_check(("Plannotator", "plannotator"))
    assert "External installation" in check and "Review skill: Missing" in check
    for width in (42, 72):
        labels, _, totals = status_rows(check, width)
        assert totals == {"OK": 0, "Review": 1, "Issue": 1}
        assert all(len(label + result) <= width for label, result, _ in labels)
    with patch.object(status.shutil, "which", return_value=status.root / "plannotator"), patch.object(status, "review_skill") as skill:
        skill.is_file.return_value = True
        check = status.tool_check(("Plannotator", "plannotator"))
        assert "Update available" in check and "Review skill: Installed" in check
checks = list(status.prompt_checks())
assert "Codex prompt: Up to date" in checks and "Claude prompt: Up to date" in checks
assert "private example rule" not in str(checks)
# The security bundle uses a separate block. Simulate pinned archives entirely offline.
from io import BytesIO
from zipfile import ZipFile
from hashlib import sha256
import security

instructions = {file: file.read_text() for file in status.instruction_files()}
shared, claude = security.skill_dirs()
custom = shared / "sharp-edges/SKILL.md"
custom.parent.mkdir(parents=True)
custom.write_text("Personal skill\nallowed-tools: Bash\n")
archives = {}
pins = []
for owner, revision, _, paths in security.sources:
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, folder in paths.items():
            path = f"skills-{revision}/{folder}/{name}/"
            archive.writestr(path + "SKILL.md", f"---\nname: {name}\ndescription: example\nallowed-tools: Bash\n---\n")
            archive.writestr(path + "references/example.md", "Example")
    archives[revision] = buf.getvalue()
    pins.append((owner, revision, sha256(buf.getvalue()).hexdigest(), paths))

def fetch(url, timeout):
    return BytesIO(archives[url.rsplit("/", 1)[1]])

# Learning skills share checksum and link handling, never the security switches.
learning_pins = []
for repository, revision, _, paths in security.learning_sources:
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, folder in paths.items():
            path = Path(repository.split("/")[-1] + "-" + revision) / folder / name
            archive.writestr(str(path / "SKILL.md"), "name: example\nallowed-tools: Bash\n")
    archives[revision] = buf.getvalue()
    learning_pins.append((repository, revision, sha256(buf.getvalue()).hexdigest(), paths))
with patch.object(security, "learning_sources", learning_pins), patch.object(security, "urlopen", side_effect=fetch) as download:
    assert security.learning_status() == "Off"
    security.install_learning()
    security.install_learning()
    assert security.learning_status() == "Enabled" and download.call_count == 2
    for name in security.learning_skills:
        assert (shared / name).samefile(claude / name)
        assert "allowed-tools" not in (shared / name / "SKILL.md").read_text()
    assert all(file.read_text() == body for file, body in instructions.items())
    assert security.security_status() == "Off"
    active = (security.learning_base / "current").resolve()
    with patch.object(security, "learning_sources", [(*learning_pins[0][:2], "bad", learning_pins[0][-1])]):
        try:
            security.install_learning()
            raise AssertionError("Accepted damaged learning skills")
        except RuntimeError as error:
            assert "Checksum mismatch" in str(error)
        assert (security.learning_base / "current").resolve() == active
    (shared / "playground").unlink()
    (shared / "playground").mkdir()
    (shared / "playground/SKILL.md").write_text("Personal skill")
    security.install_learning()
    assert security.learning_status() == "Personal skills"
    assert (shared / "playground/SKILL.md").read_text() == "Personal skill"
    assert "Personal skill" not in (claude / "playground/SKILL.md").read_text()

with patch.object(security, "sources", pins), patch.object(security, "urlopen", side_effect=fetch) as download:
    assert security.security_status() == "Off"
    codex_file, claude_file = instructions
    claude_file.write_text("<!-- chrinux-security -->")
    try:
        security.configure_security(True)
        raise AssertionError("Accepted invalid markers")
    except RuntimeError as error:
        assert "markers" in str(error)
    assert codex_file.read_text() == instructions[codex_file]
    download.assert_not_called()
    claude_file.write_text(instructions[claude_file])
    security.install_security_skills()
    assert security.security_status() == "Off"
    security.configure_security(True)
    security.configure_security(True)
    assert download.call_count == len(pins)
    assert security.security_status() == "Personal skills"
    for file, original in instructions.items():
        assert file.read_text().startswith(original)
        assert file.read_text().count("<!-- chrinux-security -->") == 1
    for name in security.skills:
        skill = shared / name / "SKILL.md"
        other = claude / name / "SKILL.md"
        assert skill.samefile(other) == (skill != custom)
        assert "allowed-tools:" not in other.read_text()
        assert "Personal skill" not in other.read_text()
    assert custom.read_text() == "Personal skill\nallowed-tools: Bash\n"
    assert (claude / "security-threat-model/references/example.md").read_text() == "Example"
    active = (security.base / "current").resolve()
    (claude / "security-threat-model").unlink()
    assert security.security_status() == "Needs refresh"
    security.configure_security(True)
    assert security.security_status() == "Personal skills"
    custom.parent.rename(shared / "personal-backup")
    (active / "security-threat-model/SKILL.md").unlink()
    security.configure_security(True)
    assert security.security_status() == "Enabled"
    assert download.call_count == 2 * len(pins)
    # A bad last archive must never activate a partially refreshed bundle.
    with patch.object(security, "guidance", {}):
        archives[pins[-1][1]] = b"damaged"
        try:
            security.configure_security(True)
            raise AssertionError("Accepted a bad checksum")
        except RuntimeError as error:
            assert "Checksum mismatch" in str(error)
        assert (security.base / "current").resolve() == active
    security.configure_security(False)
    assert security.security_status() == "Off"
    for file, original in instructions.items():
        assert file.read_text().strip() == original.strip()
    assert (shared / "personal-backup/SKILL.md").read_text() == "Personal skill\nallowed-tools: Bash\n"

status.instruction_files()[1].write_text("<!-- linux-custom-commands -->")
assert "Claude prompt: Needs refresh" in list(status.prompt_checks())

# Unknown versions and a stopped service must not trigger reinstallations.
review_row = "Plannotator: Missing"
def fake_check(item):
    name, command = item
    if name in status.terminal_releases or name in ("fzf", "Codebase Memory"):
        return name + ": Missing"
    return {"Nano": "Nano: 1.0   Update available to 2.0 (APT nano)",
            "Plannotator": review_row,
            "OSV-Scanner": "OSV-Scanner: Missing", "Semgrep": "Semgrep: 1.0   Update available to 2.0",
            "Gitleaks": "Gitleaks: Missing", "VS Code": "VS Code: 1.0   Update available to 2.0",
            "Ollama": "Ollama: 1.0   Up to date\n  Server: unreachable"}.get(name, name + ": Latest unknown")

with patch.object(status, "tool_check", side_effect=fake_check), patch.object(status, "latest", return_value=None):
    report, plan = status.status_report("Disabled")
    assert report.index("Claude prompt: Needs refresh") < report.index("Gitleaks: Missing") < report.index("VS Code: 1.0")
    assert {"gitleaks", "osv-scanner", "semgrep", "vscode", "configure", "nano"} <= plan.keys()
    assert {"yazi", "delta", "lazygit", "lazydocker", "bandwhich"} <= plan.keys()
    assert "fzf: Missing" in plan["commands"]
    assert {"memory", "ponytail"} <= plan.keys()
    disabled = dict(status.profiles.preferences(), off=["memory", "ponytail"])
    with patch.object(status.profiles, "preferences", return_value=disabled):
        report_off, updates = status.status_report("Disabled")
        assert "Codebase Memory: Missing" in report_off
        assert not {"memory", "ponytail"} & updates.keys()
        assert "gitleaks" in updates
    assert "Plannotator: Missing" in report
    assert "Plannotator review: On request" in report
    assert "Tutorial video tools: Optional install" in report
    assert not {"tutorial", "nvidia"} & plan.keys()
    with patch.object(status, "tutorial_installed", return_value=True):
        report, updates = status.status_report("Disabled")
        assert "Motion Canvas: Missing" in report and "tutorial" in updates
    with patch.object(status, "tutorial_checks", return_value=["Kokoro: 0.9.4   Update available to 0.9.5"]):
        assert "tutorial" in status.status_report("Disabled")[1]
    assert not {"learning", "security-skills", "plannotator"} & plan.keys()
    assert "Learning skills: Needs refresh" in report
    assert not {"ollama", "claude", "codex", "screenshot", "apply-ai"} & plan.keys()
    assert "private example rule" not in report
    for width in (42, 72):
        lines, _, counts = status_rows(report, width)
        assert all(len(label + result) <= width for label, result, _ in lines)
        assert any("Gitleaks" in label for label, _, _ in lines[:12])
    review_row = "Plannotator: 1.0   Update available to 2.0"
    assert "plannotator" not in status.status_report("Disabled")[1]
    with patch.object(status, "review_skill") as skill:
        skill.is_file.return_value = True
        assert status.status_report("Disabled")[1]["plannotator"] == [review_row]

with patch.dict(ui["run_selection"].__globals__, install=Mock(), run=Mock(), confirm=Mock()) as env, patch("subprocess.call", return_value=0) as call:
    assert ui["run_selection"]({"batch", "commands", "gitleaks", "configure", "workflow"}, "/bin", "/bin") == 0
    env["install"].assert_called_once_with("gitleaks")
    env["run"].assert_called_once_with(ui["repo"] / "install.sh", "--update")
    env["confirm"].assert_not_called()
    call.assert_called_once_with([ui["repo"] / "setup-agents.sh", "configure", "workflow"])
    env["confirm"].return_value = False
    env["install"].reset_mock()
    assert ui["run_selection"]({"plannotator"}, "/bin", "/bin") == 0
    assert ui["run_selection"]({"tutorial", "nvidia"}, "/bin", "/bin") == 0
    env["install"].assert_not_called()
    assert ui["run_selection"]({"osv-scanner", "semgrep", "gitleaks", "security-skills", "ponytail"}, "/bin", "/bin") == 0
    env["install"].assert_not_called()
    env["confirm"].return_value = True
    assert ui["run_selection"]({"osv-scanner", "semgrep", "gitleaks", "security-skills", "ponytail"}, "/bin", "/bin") == 0
    assert {c.args[0] for c in env["install"].call_args_list} == {"osv-scanner", "semgrep", "gitleaks", "security-skills", "ponytail"}
    assert call.call_count == 1

with patch.dict(ui["run_selection"].__globals__, confirm=Mock(return_value=True), run=Mock()) as env:
    assert ui["run_selection"]({"tutorial", "nvidia"}, "/bin", "/bin") == 0
    assert [c.args for c in env["run"].call_args_list] == [
        ("bash", "dependencies.sh", "tutorial"), ("bash", "setup-tutorial.sh"), ("bash", "dependencies.sh", "nvidia")]
    assert env["confirm"].call_count == 2
    env["run"].reset_mock()
    assert ui["run_selection"]({"batch", "nvidia"}, "/bin", "/bin") == 0
    env["run"].assert_not_called()

# Run interactive agents from another directory without contacting either service.
import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, PATH=folder), \
     patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True), \
     patch("sys.argv", ["setup.py"]), patch.object(curses, "wrapper", side_effect=["codex", "claude", set()]) as choose:
    for name in ("codex", "claude"):
        stub = Path(folder) / name
        stub.write_text('#!/bin/sh\ntest "$#" = 0 && pwd > "$0.cwd"\n')
        stub.chmod(0o755)
    previous = Path.cwd()
    try:
        os.chdir(folder)
        assert ui["main"]() == 0
    finally:
        os.chdir(previous)
    for name in ("codex", "claude"):
        assert (Path(folder) / (name + ".cwd")).read_text().strip() == str(ui["repo"])
    choose.assert_called_with(menu, None, "")
    choose.side_effect = ["codex", None, set()]
    (Path(folder) / "codex").unlink()
    assert ui["main"]() == 0
    assert "under Tools" in choose.call_args_list[-2].args[2]

# Cancelling the intro returns home before any package or prompt changes.
with patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True), patch("sys.argv", ["setup.py"]), \
     patch.dict(ui["main"].__globals__, run_selection=Mock()) as env, \
     patch.object(curses, "wrapper", side_effect=[{"commands"}, False, set()]):
    assert ui["main"]() == 0
    env["run_selection"].assert_not_called()

# Updates replace the running menu. Editors resume on the same row without stdin prompts.
with patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True), patch("sys.argv", ["setup.py"]), \
     patch.dict(ui["main"].__globals__, edit_shared=Mock(), run_selection=Mock(return_value=0)) as env, \
     patch.object(curses, "wrapper", side_effect=["ai", "update", set()]) as choose, patch("os.execv", side_effect=SystemExit(0)) as restart, \
     patch("builtins.input", side_effect=AssertionError("Unexpected pause")):
    try:
        ui["main"]()
    except SystemExit as exit_status:
        assert exit_status.code == 0
    env["edit_shared"].assert_called_once_with(ui["ai_template"])
    assert choose.call_args_list[1].args[1] == "ai"
    launcher = ui["repo"] / "chrinux-setup"
    restart.assert_called_once_with(launcher, [str(launcher)])

# Only the confirmed update pull gets the KOUSHIN sign. Leave the installer interactive.
agent = runpy.run_path("agent_prompt.py")
with patch.dict(agent["main"].__globals__, check_remote=Mock(), confirm=Mock(return_value=True),
                git=Mock(), prompt_tape=Mock()) as env, patch("subprocess.run") as installer:
    agent["main"](["update"])
    assert env["prompt_tape"].call_args.kwargs["scene"] == "update"
    env["git"].assert_called_once_with("pull", "--ff-only", "origin", "main", progress=env["prompt_tape"].return_value)
    assert installer.call_count == 2
    assert installer.call_args_list[0].args[0] == [ui["repo"] / "install.sh", "--update"]
    assert installer.call_args.args[0][-1] == "apply"

publish = agent["publish"]
candidate = Path(os.environ["HOME"]) / "example"
candidate.write_text("password = example")
publish.__globals__["repo"] = candidate.parent
with patch("subprocess.check_output", side_effect=AssertionError("Git ran before screening")):
    try:
        publish(candidate)
    except SystemExit as error:
        assert "sensitive information" in str(error)
    else:
        raise AssertionError("Expected sensitive data to block publication")
PY
[[ ! -e $bin/myip && ! -e $bin/tldr ]]
[[ $(wc -l < "$HOME/.bashrc") == 2 ]]
export PATH="$bin:$PATH"
# Exercise the role lifecycle under both isolated homes without running any client.
(
    export HOME="$sandbox/profiles" XDG_CONFIG_HOME="$sandbox/profiles/config"
    export CODEX_HOME="$HOME/codex" CLAUDE_CONFIG_DIR="$HOME/claude"
    python3 -B - <<'PY'
from unittest.mock import patch
from pathlib import Path
import json
import setup
import agent_profiles as profiles
import agent_prompt
from terminal_ui import transfer_scene

for scene in ("maple", "crane", "bamboo"):
    frames = [transfer_scene(scene, t)[1] for t in range(32)]
    assert frames[0] != frames[4]
    assert all(len(frame) == 7 and all(len(line) == 34 for line in frame) for frame in frames)

def refused(action):
    try:
        action()
    except (ValueError, SystemExit):
        return
    raise AssertionError("Expected this operation to stop")

for bad in ("..", "x/y", "-x", "x.md", "Upper", ""):
    refused(lambda: profiles.role_file(bad))
assert profiles.starters <= set(profiles.roles())
codex, claude = agent_prompt.instruction_files()
with patch.object(setup, "confirm", return_value=False):
    setup.profile_action("agents", "apply", "*")
    assert not profiles.settings.exists()
with patch.object(setup, "confirm", return_value=True):
    setup.profile_action("agents", "apply", "*")
assert "9 enabled" in profiles.status()
for client in (codex, claude):
    assert "when i turn something off from chrinux" in client.read_text()
toml = codex.parent / "agents/verifier.toml"
markdown = claude.parent / "agents/verifier.md"
for file in (toml, markdown):
    assert "when i turn something off from chrinux" not in file.read_text()
    assert "run the relevant tests" in file.read_text()
assert json.loads(toml.read_text().split("developer_instructions = ")[1]) == profiles.definition(profiles.role_file("verifier"))
refused(lambda: agent_prompt.configure(set()))
setup.profile_action("agents", "toggle", "verifier")
assert not toml.exists() and not markdown.exists()
markdown.write_text("personal")
with patch.object(setup, "confirm", return_value=True):
    refused(lambda: setup.profile_action("agents", "toggle", "verifier"))
assert not toml.exists() and markdown.read_text() == "personal"
markdown.unlink()
with patch.object(setup, "confirm", return_value=True):
    setup.profile_action("agents", "toggle", "verifier")
original = markdown.read_text()
markdown.write_text(original + "local edit")
refused(lambda: setup.profile_action("agents", "toggle", "verifier"))
assert toml.exists() and markdown.read_text().endswith("local edit")
markdown.write_text(original)
toml.unlink()
assert profiles.status() == "Needs refresh"
profiles.sync()
assert toml.exists()
# Both switches must survive a fresh read and a sync, with all roles still usable.
for name in ("ponytail", "memory"):
    setup.profile_action("skills", "toggle", name)
profiles.sync()
data = profiles.preferences()
assert data["off"] == ["memory", "ponytail"] and "9 enabled" in profiles.status()
for client in (codex, claude):
    assert "Disabled tools and skills: codebase-memory-mcp, ponytail" in client.read_text()
for name in ("ponytail", "memory"):
    assert setup.profile_rows(data)[0][name][2] == "(OFF)"
    with patch.object(setup, "run_selection") as install:
        setup.profile_action("skills", "install", name)
        assert install.call_args.args[0] == {name}
    assert name in profiles.preferences()["off"]
setup.profile_action("tools", "toggle", "memory")
assert setup.profile_rows(profiles.preferences())[0]["memory"][2] == "(ON)"
assert profiles.preferences()["off"] == ["ponytail"]
setup.profile_action("skills", "toggle", "ponytail")
assert profiles.preferences()["off"] == []
with patch("shutil.which", return_value="/example"):
    setup.profile_action("skills", "toggle", "plannotator-review")
    for folder in profiles.skill_dirs():
        assert (folder / "chrinux-review/SKILL.md").is_file()
    setup.profile_action("tools", "toggle", "plannotator")
    assert profiles.preferences()["review"] == "off"
    assert all(not (d / "chrinux-review").exists() for d in profiles.skill_dirs())
with patch.object(setup, "confirm", return_value=True), patch.object(profiles, "install_powers"):
    setup.profile_action("skills", "toggle", "superpowers")
    assert profiles.preferences()["powers"]
    folder = profiles.power_base / "current/test-driven-development"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text("fixture")
    profiles.sync()
    for d in profiles.skill_dirs():
        assert (d / folder.name).is_symlink()
    setup.profile_action("skills", "toggle", folder.name)
    profiles.sync()
    assert all(not (d / folder.name).exists() for d in profiles.skill_dirs())
    setup.profile_action("skills", "toggle", "superpowers")
    assert not profiles.preferences()["powers"]
    assert folder.is_dir()
profiles.settings.write_text('{"agents":["../bad"]}')
refused(profiles.preferences)
assert toml.is_file()
PY
)
# Exercise both public editors with a local bare remote and no real network access.
(
    export HOME="$sandbox/sync" XDG_CONFIG_HOME="$sandbox/sync/config"
    export CODEX_HOME="$HOME/codex" CLAUDE_CONFIG_DIR="$HOME/claude"
    mkdir -p "$HOME/checkout/commands"
    cp agent_prompt.py agent_profiles.py security.py terminal_ui.py dependencies.sh AI_PROMPT.md "$HOME/checkout/"
    cp commands/ai "$HOME/checkout/commands/"
    cd "$HOME/checkout"
    export PATH="$HOME:$PATH" GIT_SSH_COMMAND="$HOME/ssh" GIT_SSH_VARIANT=ssh
    export GIT_AUTHOR_NAME=fixture GIT_COMMITTER_NAME=fixture
    export GIT_AUTHOR_EMAIL=fixture@users.noreply.github.com GIT_COMMITTER_EMAIL=fixture@users.noreply.github.com
    cat > "$HOME/ssh" <<'STUB'
#!/bin/bash
case ${*: -1} in
    git-upload-pack*) exec git upload-pack "$HOME/remote" ;;
    git-receive-pack*) [[ ! -e $HOME/offline ]] && exec git receive-pack "$HOME/remote" ;;
esac
exit 1
STUB
    cat > "$HOME/nano" <<'STUB'
#!/bin/bash
echo "$1" >> "$HOME/opened"
if [[ -n $EDIT ]]; then echo "$EDIT" >> "$1"; fi
STUB
    cat > "$HOME/gitleaks" <<'STUB'
#!/bin/bash
[[ $* == "git --pre-commit --redact --staged" && ! -e $HOME/block ]] || exit 1
git diff --cached --name-only > "$HOME/scanned"
STUB
    chmod +x "$HOME/ssh" "$HOME/nano" "$HOME/gitleaks"
    git init -q -b main
    echo initial > PROMPT.md
    git add PROMPT.md AI_PROMPT.md
    git commit -qm initial
    git clone -q --bare . "$HOME/remote"
    git remote add origin git@github.com:kirisaki-momotaro/chrinux-linux-setup-cli.git
    git clone -q "$HOME/remote" "$HOME/peer"
    echo upstream >> "$HOME/peer/PROMPT.md"
    git -C "$HOME/peer" commit -qam upstream
    git -C "$HOME/peer" push -q origin main
    echo unrelated > other
    git add other
    touch "$HOME/offline"
    if python3 -B agent_prompt.py mine 2>/dev/null; then exit 1; fi
    [[ ! -e $HOME/opened ]]
    rm "$HOME/offline"
    grep -Fxq upstream PROMPT.md
    EDIT=changed python3 -B agent_prompt.py mine > "$HOME/transfer"
    grep -Fq "PROMPT.md - Checking push access" "$HOME/transfer"
    grep -Fq "PROMPT.md - Pushing to public GitHub main" "$HOME/transfer"
    [[ $(<"$HOME/scanned") == PROMPT.md && $(git diff --cached --name-only) == other ]]
    [[ $(git --git-dir="$HOME/remote" log -1 --format=%s) == "docs: Update PROMPT.md" ]]
    EDIT=example python3 -B agent_prompt.py ai
    [[ $(<"$HOME/scanned") == AI_PROMPT.md && $(commands/ai --prompt-status) == "Up to date" ]]
    mkdir -p "$XDG_CONFIG_HOME/chrinux"
    # Only the selected nested path may reach the fixture remote.
    role() {
        python3 -B -c 'from agent_prompt import edit_role; import sys; edit_role("fixture-role", sys.argv[1])' "$1"
    }
    # A starter exists in the checkout before the first public commit.
    mkdir agents
    echo "original role" > agents/starter.md
    before=$(git rev-parse HEAD)
    python3 -B agent_prompt.py agent starter </dev/null
    [[ $(git rev-parse HEAD) == "$before" ]]
    EDIT="first edit" python3 -B agent_prompt.py agent starter <<< n
    [[ $(tail -1 agents/starter.md) == "first edit" ]]
    [[ -z $(git --git-dir="$HOME/remote" ls-tree main agents/starter.md) ]]
    EDIT="share" python3 -B agent_prompt.py agent starter <<< y
    [[ $(<"$HOME/scanned") == agents/starter.md ]]
    [[ $(git --git-dir="$HOME/remote" show main:agents/starter.md | tail -1) == share ]]
    EDIT="tracked edit" python3 -B agent_prompt.py agent starter </dev/null
    [[ $(git --git-dir="$HOME/remote" show main:agents/starter.md | tail -1) == "tracked edit" ]]
    echo "pending" >> agents/starter.md
    if EDIT="unexpected" python3 -B agent_prompt.py agent starter 2>/dev/null; then exit 1; fi
    [[ $(tail -1 agents/starter.md) == pending ]]
    [[ $(git diff --cached --name-only) == other ]]
    EDIT="verify example behavior" role add
    [[ $(<"$HOME/scanned") == agents/fixture-role.md ]]
    [[ $(git diff --cached --name-only) == other ]]
    if EDIT=duplicate role add 2>/dev/null; then exit 1; fi
    echo mine > "$XDG_CONFIG_HOME/chrinux/enabled-prompts"
    python3 -B -c 'import agent_profiles as p; p.apply(dict(p.preferences(), agents=["fixture-role"]))'
    EDIT="check failures" role edit
    grep -q 'check failures' "$CODEX_HOME/agents/fixture-role.toml"
    grep -q 'check failures' "$CLAUDE_CONFIG_DIR/agents/fixture-role.md"
    git -C "$HOME/peer" pull -q --ff-only
    echo "new expectation" >> "$HOME/peer/agents/fixture-role.md"
    git -C "$HOME/peer" commit -qam 'Update role'
    git -C "$HOME/peer" push -q origin main
    python3 -B agent_prompt.py pull <<< y
    grep -q 'new expectation' "$CODEX_HOME/agents/fixture-role.toml"
    role delete <<< n
    test -f agents/fixture-role.md
    role delete <<< y
    [[ ! -e $CODEX_HOME/agents/fixture-role.toml && ! -e $CLAUDE_CONFIG_DIR/agents/fixture-role.md ]]
    [[ -z $(git --git-dir="$HOME/remote" ls-tree main agents/fixture-role.md) ]]
    [[ $(git diff --cached --name-only) == other ]]
    if EDIT="password = example" role add 2>/dev/null; then exit 1; fi
    [[ -z $(git --git-dir="$HOME/remote" ls-tree main agents/fixture-role.md) ]]
    rm agents/fixture-role.md
    before=$(git rev-parse HEAD)
    python3 -B agent_prompt.py ai
    touch "$HOME/block"
    if EDIT=blocked python3 -B agent_prompt.py mine 2>/dev/null; then exit 1; fi
    if EDIT=unexpected python3 -B agent_prompt.py mine 2>/dev/null; then exit 1; fi
    [[ $(tail -1 PROMPT.md) == blocked && $(git rev-parse HEAD) == "$before" ]]
    [[ $(git --git-dir="$HOME/remote" rev-parse main) == "$before" ]]
    rm "$HOME/block"
    printf '#!/bin/sh\nexit 1\n' > "$HOME/remote/hooks/pre-receive"
    chmod +x "$HOME/remote/hooks/pre-receive"
    if EDIT=retained python3 -B agent_prompt.py ai 2>/dev/null; then exit 1; fi
    [[ $(git rev-parse HEAD^) == "$before" && $(tail -1 AI_PROMPT.md) == retained ]]
    [[ $(git --git-dir="$HOME/remote" rev-parse main) == "$before" ]]
    if EDIT=unexpected python3 -B agent_prompt.py ai 2>/dev/null; then exit 1; fi
    [[ $(tail -1 AI_PROMPT.md) == retained ]]
)
# Exercise real GNOME settings in a file under the temporary HOME.
if command -v gsettings >/dev/null && GSETTINGS_BACKEND=keyfile gsettings get org.gnome.shell.keybindings show-screenshot-ui &>/dev/null; then
    GSETTINGS_BACKEND=keyfile python3 -B - <<'PY'
import runpy
import subprocess

ui = runpy.run_path("setup.py")
for existing in ([], ["Print", "<Alt>Print"], ["<Super><Shift>s"]):
    subprocess.run(["gsettings", "set", *ui["SCREENSHOT_KEY"], repr(existing)], check=True)
    ui["enable_screenshot"]()
    ui["enable_screenshot"]()
    expected = existing if ui["has_shortcut"](existing) else existing + ["<Shift><Super>s"]
    assert ui["screenshot_bindings"]() == expected
PY
fi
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
# Model choices stay local. No real downloads, agent prompts or network calls.
(
    export XDG_CONFIG_HOME=$sandbox/ai-settings
    mkdir -p "$XDG_CONFIG_HOME/ai"
    config=$XDG_CONFIG_HOME/ai/config
    printf '%s\n' '# keep this' 'AI_MODEL="first:1b" # my pick' > "$config"
    echo 'local prompt' > "$XDG_CONFIG_HOME/ai/prompts"
    cat > "$sandbox/ollama" <<'STUB'
#!/usr/bin/env bash
case "$1" in
    serve) touch "$HOME/running"; exit 0 ;;
    list)
        if [[ -e $HOME/start-cold && ! -e $HOME/running ]]; then exit 1; fi
        echo "NAME ID SIZE MODIFIED"
        echo "first:1b ab 1 GB now"
        echo "second:latest cd 2 GB now"
        if [[ -f $HOME/added ]]; then echo "added:2b ef 3 GB now"; fi
        exit 0 ;;
    launch) touch "$HOME/added" ;;
    pull) echo "$2" >> "$HOME/pulls"; [[ $2 != broken ]] ;;
    *) exit 1 ;;
esac
STUB
    chmod +x "$sandbox/ollama"
    touch "$HOME/start-cold"
    ai --choose-model <<< 2 > "$HOME/ai-output" 2>"$HOME/menu"
    [[ -e $HOME/running && ! -s $HOME/ai-output ]]
    grep -Fq 'first:1b  [current]' "$HOME/menu"
    grep -Fxq 'AI_MODEL="second:latest" # my pick' "$config"
    grep -Fxq '# keep this' "$config"
    ai --choose-model <<< $'o\n3' 2>/dev/null
    grep -Fq 'added:2b' "$config"
    cp "$config" "$HOME/before"
    ai --choose-model <<< $'d\ninvalid;name\nq' 2>/dev/null
    ai --choose-model <<< $'d\ncustom:2b\nn\nq' 2>/dev/null
    [[ ! -e $HOME/pulls ]]
    if ai --choose-model <<< $'d\nbroken\ny' 2>/dev/null; then exit 1; fi
    cmp "$config" "$HOME/before"
    ai --choose-model <<< $'d\ncustom:2b\ny' 2>/dev/null
    grep -Fq 'custom:2b' "$config"
    [[ $(grep -c '^AI_MODEL=' "$config") == 1 ]]
    [[ $(<"$XDG_CONFIG_HOME/ai/prompts") == 'local prompt' ]]
    [[ $(ai --prompt-status) == "Differs from checkout" ]]
    chrinux prompt apply-ai <<< y
    [[ $(ai --prompt-status) == "Up to date" ]]
    grep -Fxq 'local prompt' "$XDG_CONFIG_HOME"/ai/prompts.backup-*
    (
        source "$XDG_CONFIG_HOME/ai/prompts"
        [[ -n $PROMPT_DEFAULT && -n $PROMPT_DEFAULT_VERBOSE && -n $PROMPT_CMD && -n $PROMPT_EXPLAIN ]]
    )
    # Markdown is text, even though the helper sources a shell file.
    mkdir -p "$sandbox/quoted/bin"
    cp commands/ai "$sandbox/quoted/bin/"
    cp AI_PROMPT.md "$sandbox/quoted/"
    echo '$(touch "$HOME/unexpected")' >> "$sandbox/quoted/AI_PROMPT.md"
    "$sandbox/quoted/bin/ai" --apply-prompt
    ( source "$XDG_CONFIG_HOME/ai/prompts" )
    [[ ! -e $HOME/unexpected ]]
    # Capture what the helper receives, including one-time overrides.
    helper=$HOME/.local/share/linux-custom-commands/local-lil-helper
    mkdir "$helper"
    printf '#!/bin/sh\n. "$XDG_CONFIG_HOME/ai/config"\necho "$AI_MODEL $*"\n' > "$helper/ai"
    chmod +x "$helper/ai"
    [[ $(ai how are you </dev/null) == "custom:2b how are you" ]]
    [[ $(ai -m first:1b question </dev/null) == "custom:2b -m first:1b question" ]]
    rm "$helper/ai"
    rmdir "$helper"
)
if [[ -n ${LIL_HELPER_URL:-} ]]; then
    ai --choose-model <<< 1
    ai --help | grep 'Usage: ai'
    ai --help </dev/null | grep 'Usage: ai'
fi
bash test-zsh.sh
echo 'Smoke checks passed'
