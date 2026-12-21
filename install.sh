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
root=$HOME/.local/share/linux-custom-commands
bin=$root/bin
mkdir -p "$bin"
bash dependencies.sh commands
install -m644 dependencies.sh terminal_ui.py "$root/"
ln -sfnT "$PWD/AI_PROMPT.md" "$root/AI_PROMPT.md"
if [[ -t 0 && ${CHRINUX_MENU:-} != yes ]] && ! command -v gitleaks >/dev/null; then
    if read -rp "Install Gitleaks to scan for secrets before commits? [y/N] " answer && [[ $answer == [Yy] ]]; then
        bash dependencies.sh gitleaks
    fi
fi
if ! command -v code >/dev/null && [[ -t 0 && ${CHRINUX_MENU:-} != yes ]]; then
    if read -rp "Install the latest stable VS Code for openrepo? [y/N] " answer && [[ $answer == [Yy] ]]; then
        bash dependencies.sh vscode
    fi
fi
if ! command -v code >/dev/null && [[ ${CHRINUX_MENU:-} != yes ]]; then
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
    if [[ $update == yes && -e $bin/$name ]]; then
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
    if [[ $overwrite == yes || -L $bin/$launcher ]] || ! command -v "$launcher" >/dev/null; then
        ln -sfnT "$PWD/chrinux-setup" "$bin/$launcher"
    fi
done
install -m644 shell.sh "$root/shell.sh"
if [[ $update == no || ! -e $root/overwrite ]]; then
    echo "$overwrite" > "$root/overwrite"
fi
hook='[ -r "$HOME/.local/share/linux-custom-commands/shell.sh" ] && . "$HOME/.local/share/linux-custom-commands/shell.sh"'
for rc in "$HOME/.bashrc" "${ZDOTDIR:-$HOME}/.zshrc"; do
    if ! grep -Fxq "$hook" "$rc" 2>/dev/null; then
        printf '\n%s\n' "$hook" >> "$rc"
    fi
done
echo 'Open a new Bash or Zsh terminal to use the commands.'
