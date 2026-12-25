#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
overwrite=no
update=no
case "$*" in
    --overwrite) overwrite=yes ;;
    --update) update=yes ;;
    "") ;;
    *) echo "Usage: ./install.sh [--overwrite|--update]" >&2; exit 2 ;;
esac
# BSD ln uses -h to avoid following a destination symlink to a directory.
link_file() {
    if [[ $OSTYPE == darwin* ]]; then
        [[ ! -d $2 || -L $2 ]] || { echo "Keeping directory $2" >&2; return 1; }
        ln -sfh "$1" "$2"
    else
        ln -sfnT "$1" "$2"
    fi
}
root=$HOME/.local/share/linux-custom-commands
bin=$root/bin
mkdir -p "$bin"
bash dependencies.sh commands
install -m644 dependencies.sh terminal_ui.py "$root/"
if [[ $OSTYPE == darwin* ]]; then
    install -m644 macos.sh "$root/"
fi
link_file "$PWD/AI_PROMPT.md" "$root/AI_PROMPT.md"
if [[ -t 0 && ${CHRINUX_MENU:-} != yes ]] && ! command -v gitleaks >/dev/null; then
    if read -rp "Install Gitleaks to scan for secrets before commits? [y/N] " answer && [[ $answer == [Yy] ]]; then
        bash dependencies.sh gitleaks
    fi
fi
if [[ $OSTYPE != darwin* ]] && ! command -v code >/dev/null && [[ -t 0 && ${CHRINUX_MENU:-} != yes ]]; then
    if read -rp "Install the latest stable VS Code for openrepo? [y/N] " answer && [[ $answer == [Yy] ]]; then
        bash dependencies.sh vscode
    fi
fi
if [[ $OSTYPE != darwin* ]] && ! command -v code >/dev/null && [[ ${CHRINUX_MENU:-} != yes ]]; then
    echo "Select VS Code in chrinux-setup before using openrepo."
fi

for source_file in commands/* tldr; do
    name=${source_file##*/}
    if [[ $source_file != tldr ]]; then
        [[ -f $source_file && -x $source_file ]] || continue
        [[ $name =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$ && $name != tldr && $name != chrinux-setup && $name != chrinux ]] || {
            echo "Invalid or reserved command name: $name" >&2
            exit 1
        }
    fi
    # Migrate links from the initial macOS preview without replacing other programs.
    if [[ $OSTYPE == darwin* && $source_file != tldr && ! -e $bin/$name && ! -L $bin/$name &&
          $(command -v "$name" || :) -ef $source_file ]]; then
        echo "Registering $name"
    elif [[ $update == yes && -e $bin/$name ]]; then
        echo "Updating $name"
    elif [[ $overwrite == no ]] && { command -v "$name" >/dev/null || [[ -e $bin/$name || -L $bin/$name ]]; }; then
        echo "Skipping $name"
        continue
    else
        echo "Installing $name"
    fi
    case $name in
        tldr) bash install-python-tool.sh tldr ;;
        *) install -m755 "$source_file" "$bin/$name" ;;
    esac
    # Never replace an existing local prompt on update.
    if [[ $name == ai ]]; then
        python3 -B commands/ai --init-prompt
    fi
done
for launcher in chrinux chrinux-setup; do
    if [[ $overwrite == yes || -L $bin/$launcher || ( $OSTYPE == darwin* && ! -e $bin/$launcher ) ]] || ! command -v "$launcher" >/dev/null; then
        link_file "$PWD/chrinux-setup" "$bin/$launcher"
    fi
done
install -m644 fzf.sh shell.sh "$root/"
if [[ $update == no || ! -e $root/overwrite ]]; then
    echo "$overwrite" > "$root/overwrite"
fi
hook='[ -r "$HOME/.local/share/linux-custom-commands/shell.sh" ] && . "$HOME/.local/share/linux-custom-commands/shell.sh"'
profiles=("$HOME/.bashrc" "${ZDOTDIR:-$HOME}/.zshrc")
if [[ $OSTYPE == darwin* ]]; then
    # Login Bash reads only the first matching profile. Never mask an existing one.
    for profile in .bash_profile .bash_login .profile; do
        if [[ -f $HOME/$profile ]]; then
            if [[ $profile != .profile ]]; then profiles+=("$HOME/$profile"); fi
            break
        fi
    done
fi
for rc in "${profiles[@]}"; do
    if ! grep -Fxq "$hook" "$rc" 2>/dev/null; then
        printf '\n%s\n' "$hook" >> "$rc"
    fi
done
echo 'Open a new Bash or Zsh terminal to use the commands.'
