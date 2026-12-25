#!/usr/bin/env bash
# No network, sudo, account changes or access to the user's startup files.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME=$tmp ZDOTDIR=$tmp/config XDG_CONFIG_HOME=$tmp/config
export PATH=$tmp/stubs:/usr/bin:/bin
root=$HOME/.local/share/linux-custom-commands
mkdir -p "$tmp/stubs" "$ZDOTDIR" "$root/bin"
ln -s "$PWD/chrinux-setup" "$root/bin/chrinux"
cp shell.sh "$root/"
echo no > "$root/overwrite"
printf '#!/bin/sh\nexec "$@"\n' > "$tmp/stubs/sudo"
printf '#!/bin/sh\necho "$*" >> "$HOME/packages"\n' > "$tmp/stubs/apt-get"
printf '#!/bin/sh\necho "example:x:1:1::/tmp:/bin/bash"\n' > "$tmp/stubs/getent"
for tool in tmux rg bat fd eza; do ln -s "$(type -P true)" "$tmp/stubs/$tool"; done
cat > "$tmp/stubs/git" <<'STUB'
#!/bin/bash
set -eu
[[ $1 == clone && ! -f $HOME/fail ]] || exit 1
dir=${!#}
mkdir -p "$dir"
case ${dir##*/} in
    fzf-tab) echo 'enable-fzf-tab() { :; }' > "$dir/fzf-tab.plugin.zsh" ;;
    zsh-autosuggestions) echo '_zsh_autosuggest_start() { :; }' > "$dir/zsh-autosuggestions.zsh" ;;
    zsh-syntax-highlighting) echo '_zsh_highlight() { :; }' > "$dir/zsh-syntax-highlighting.zsh" ;;
esac
STUB
printf '#!/bin/sh\necho "fzf-history-widget() { :; }"\n' > "$tmp/stubs/fzf"
printf '#!/bin/sh\necho "__zoxide_z() { :; }"\n' > "$tmp/stubs/zoxide"
chmod +x "$tmp/stubs/"{sudo,apt-get,getent,git,fzf,zoxide}

if [[ $OSTYPE == darwin* ]]; then
    printf '#!/bin/sh\necho "$*" >> "$HOME/packages"\n[ "$1" != list ]\n' > "$tmp/stubs/brew"
    chmod +x "$tmp/stubs/brew"
    bash dependencies.sh zsh
    grep -qx 'install --formula ripgrep' "$HOME/packages"
else
# The same package request upgrades installed tools on the next run.
bash dependencies.sh zsh
grep -Fq 'zsh git fzf ripgrep fd-find bat tmux zoxide' "$HOME/packages"
[[ $(grep -cx update "$HOME/packages") == 1 ]]
# Isolate the package-manager probes so even a failed test cannot reach sudo.
(
    mkdir "$tmp/managers"
    for cmd in id cut; do ln -s "$(command -v "$cmd")" "$tmp/managers/$cmd"; done
    for cmd in getent sudo; do ln -s "$tmp/stubs/$cmd" "$tmp/managers/$cmd"; done
    for manager in dnf pacman zypper; do
        ln -s "$tmp/stubs/apt-get" "$tmp/managers/$manager"
        PATH="$tmp/managers" /bin/bash dependencies.sh zsh
        if [[ $manager == dnf ]]; then expected=fd-find; else expected=fd; fi
        tail -3 "$HOME/packages" | grep -F "ripgrep $expected bat tmux zoxide" >/dev/null
        rm "$tmp/managers/$manager"
    done
)
fi
command -v zsh >/dev/null || exit 0
printf '%s\n' 'PROMPT="mine> "' 'alias ll="echo custom"' > "$ZDOTDIR/.zshrc"
cp "$ZDOTDIR/.zshrc" "$tmp/before"
bash setup-zsh.sh
cmp "$tmp/before" "$root"/zsh/zshrc.backup.*
cp "$ZDOTDIR/.zshrc" "$tmp/after"
bash setup-zsh.sh
cmp "$tmp/after" "$ZDOTDIR/.zshrc"
zsh -ic '[[ $PROMPT == "mine> " && $aliases[ll] == "echo custom" ]] && whence chrinux >/dev/null && (( $+functions[_zsh_highlight] ))'
previous=$(readlink "$root/zsh/current")
touch "$tmp/fail"
if bash setup-zsh.sh; then exit 1; fi
[[ $(readlink "$root/zsh/current") == "$previous" ]]
cmp "$tmp/after" "$ZDOTDIR/.zshrc"
echo "Zsh startup and recovery checks passed"
