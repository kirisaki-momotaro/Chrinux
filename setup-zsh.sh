#!/usr/bin/env bash
# Stage a complete release before switching the startup hook to it.
set -euo pipefail
cd "$(dirname "$0")"
root=$HOME/.local/share/linux-custom-commands
base=$root/zsh
rc=${ZDOTDIR:-$HOME}/.zshrc
hook='[ -r "$HOME/.local/share/linux-custom-commands/zsh/current/terminal.zsh" ] && source "$HOME/.local/share/linux-custom-commands/zsh/current/terminal.zsh"'
umask 077
mkdir -p "$base" "$(dirname "$rc")"
release=$(mktemp -d "$base/release.XXXXXXXX")
trap 'rm -rf -- "$release"' EXIT

bash dependencies.sh zsh
for plugin in Aloxaf/fzf-tab zsh-users/zsh-autosuggestions zsh-users/zsh-syntax-highlighting; do
    git clone --quiet --depth 1 "https://github.com/$plugin.git" "$release/${plugin#*/}"
done
cp terminal.zsh fzf.sh "$release/"
zsh -n "$release/terminal.zsh"
if [[ -e $rc ]]; then
    zsh -n "$rc"
    backup=$(mktemp "$base/zshrc.backup.XXXXXXXX")
    cat "$rc" > "$backup"
    echo "Saved startup file to $backup"
fi

# Test with a temporary home. Do not execute arbitrary user startup code.
mkdir "$release/check"
HOME="$release/check" ZDOTDIR="$release/check" XDG_CONFIG_HOME="$release/check" zsh -fic '
    source "$1"
    print -r -- check | fzf --filter=check >/dev/null || exit 1
    (( $+functions[_zsh_highlight] && $+functions[_zsh_autosuggest_start] &&
       $+functions[enable-fzf-tab] && $+functions[fzf-history-widget] &&
       $+functions[__zoxide_z] )) || exit 1
    for tool in fzf rg fd bat tmux zoxide; do whence "$tool" >/dev/null || { print -u2 "Missing $tool"; exit 1; }; done
' chrinux "$release/terminal.zsh"
rm -rf -- "$release/check"

# A Zsh-only setup on a new machine also needs the Chrinux launchers and commands.
if [[ ! -x $root/bin/chrinux || ! -r $root/shell.sh ]]; then
    CHRINUX_MENU=yes ./install.sh
fi

# Keep existing customizations and only add missing hooks.
shell_hook='[ -r "$HOME/.local/share/linux-custom-commands/shell.sh" ] && . "$HOME/.local/share/linux-custom-commands/shell.sh"'
for line in "$shell_hook" "$hook"; do
    if ! grep -Fxq "$line" "$rc" 2>/dev/null; then
        printf '\n%s\n' "$line" >> "$rc"
    fi
done
ln -s "$release" "$release/active"
if [[ $OSTYPE == darwin* ]]; then
    python3 -c 'import os,sys; os.replace(*sys.argv[1:])' "$release/active" "$base/current"
else
    mv -Tf "$release/active" "$base/current"
fi
trap - EXIT
echo "Zsh toolkit ready. Open a new Zsh terminal. Try Ctrl+R, Ctrl+T, Alt+C, Tab and z."
