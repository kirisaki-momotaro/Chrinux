#!/usr/bin/env bash
set -euo pipefail
root=$HOME/.local/share/linux-custom-commands
case "$1" in
    tldr) package=tldr; destination=$root/bin ;;
    ast-grep) package=ast-grep-cli; destination=$HOME/.local/bin ;;
    *) exit 2 ;;
esac
bash "$(dirname "$0")/dependencies.sh" python-tools
environment=$root/$1
mkdir -p "$destination"
if command -v uv >/dev/null; then
    uv venv --allow-existing "$environment"
    uv pip install --python "$environment/bin/python" --upgrade "$package"
else
    python3 -m venv "$environment"
    "$environment/bin/python" -m pip install --upgrade "$package"
fi
"$environment/bin/$1" --version
ln -sfnT "$environment/bin/$1" "$destination/$1"
