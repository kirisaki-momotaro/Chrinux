#!/usr/bin/env bash
set -euo pipefail
root=$HOME/.local/share/linux-custom-commands
case "$1" in
    tldr) package=tldr; destination=$root/bin ;;
    ast-grep) package=ast-grep-cli; destination=$HOME/.local/bin ;;
    showboat)
        package=showboat; destination=$HOME/.local/bin
        if [[ ( -e $destination/showboat || -L $destination/showboat ) && ! $destination/showboat -ef $root/showboat/bin/showboat ]]; then
            echo "External Showboat in ~/.local/bin. Update it with its package manager." >&2
            exit 1
        fi ;;
    semgrep)
        package=semgrep; destination=$HOME/.local/bin
        export SEMGREP_SEND_METRICS=off SEMGREP_ENABLE_VERSION_CHECK=0
        # Keep a pre-existing uv installation under its original manager.
        if command -v uv >/dev/null && [[ -L $destination/semgrep && $destination/semgrep -ef $(uv tool dir)/semgrep/bin/semgrep ]]; then
            uv tool upgrade semgrep
            exec "$destination/semgrep" --disable-version-check --version
        fi
        if [[ ( -e $destination/semgrep || -L $destination/semgrep ) && ! $destination/semgrep -ef $root/semgrep/bin/semgrep ]]; then
            echo "External Semgrep in ~/.local/bin. Update it with its package manager." >&2
            exit 1
        fi ;;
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
if [[ $OSTYPE == darwin* ]]; then
    [[ ! -d $destination/$1 ]] || exit 1
    ln -sfh "$environment/bin/$1" "$destination/$1"
else
    ln -sfnT "$environment/bin/$1" "$destination/$1"
fi
