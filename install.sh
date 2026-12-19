#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
overwrite=no
case "$*" in
    --overwrite) overwrite=yes ;;
    "") ;;
    *) echo "Usage: ./install.sh [--overwrite]" >&2; exit 2 ;;
esac
root=$HOME/.local/share/linux-custom-commands
bin=$root/bin
mkdir -p "$bin"
missing=()
for dep in python3 curl lsof; do
    command -v "$dep" >/dev/null || missing+=("$dep")
done
if ! command -v uv >/dev/null && command -v apt-get >/dev/null &&
   ! python3 -c 'import venv, ensurepip' 2>/dev/null; then
    missing+=(python3-venv)
fi
if (( ${#missing[@]} )); then
    if command -v apt-get >/dev/null; then
        sudo apt-get install "${missing[@]}"
    elif command -v dnf >/dev/null; then
        sudo dnf install "${missing[@]}"
    elif command -v pacman >/dev/null; then
        sudo pacman -S --needed "${missing[@]}"
    else
        echo "Install these dependencies and retry: ${missing[*]}" >&2
        exit 1
    fi
fi

for source_file in commands/* tldr; do
    name=${source_file##*/}
    if [[ $source_file != tldr ]]; then
        [[ -f $source_file && -x $source_file ]] || continue
        [[ $name =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$ && $name != tldr ]] || {
            echo "Invalid or reserved command name: $name" >&2
            exit 1
        }
    fi
    if [[ $overwrite == no ]] && { command -v "$name" >/dev/null || [[ -e $bin/$name || -L $bin/$name ]]; }; then
        echo "Skipping $name"
        continue
    fi
    echo "Installing $name"
    case $name in
        tldr)
            if command -v uv >/dev/null; then
                uv venv --allow-existing "$root/tldr"
                uv pip install --python "$root/tldr/bin/python" --upgrade tldr
            else
                python3 -m venv "$root/tldr"
                "$root/tldr/bin/python" -m pip install --upgrade tldr
            fi
            ln -sfnT "$root/tldr/bin/tldr" "$bin/tldr" ;;
        *) install -m755 "$source_file" "$bin/$name" ;;
    esac
done
install -m644 shell.sh "$root/shell.sh"
echo "$overwrite" > "$root/overwrite"
hook='[ -r "$HOME/.local/share/linux-custom-commands/shell.sh" ] && . "$HOME/.local/share/linux-custom-commands/shell.sh"'
for rc in "$HOME/.bashrc" "${ZDOTDIR:-$HOME}/.zshrc"; do
    if ! grep -Fxq "$hook" "$rc" 2>/dev/null; then
        printf '\n%s\n' "$hook" >> "$rc"
    fi
done
echo 'Open a new Bash or Zsh terminal to use the commands.'
