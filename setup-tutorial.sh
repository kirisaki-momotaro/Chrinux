#!/usr/bin/env bash
# Install only on explicit request. Driver changes belong to the distribution.
set -euo pipefail
if [[ ${1:-} == drivers ]]; then
    if [[ $OSTYPE == darwin* ]]; then
        echo 'macOS supplies graphics drivers through Software Update. Narration uses CPU.'
        system_profiler SPDisplaysDataType | grep -Ei 'Chipset Model|Metal Support|Metal Family' || :
        exit 0
    fi
    nvidia-smi --query-gpu=name,driver_version --format=csv || echo 'No working NVIDIA driver detected. CPU mode is available.'
    if command -v ubuntu-drivers >/dev/null; then
        ubuntu-drivers devices || echo 'Unable to list recommended drivers.'
        echo 'Ubuntu: open Software & Updates → Additional Drivers to select the recommended driver.'
        echo 'Use Software Updater for updates. Reboot after driver changes, then run make tutorial-setup.'
    else
        echo 'Check your distribution and hardware before installing or updating a driver:'
        echo 'https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/'
    fi
    exit 0
fi

script_dir=$(cd "$(dirname "$0")" && pwd)
root=$HOME/.local/share/linux-custom-commands/tutorial
mkdir -p "$root"
cd "$root"
if ! command -v uv >/dev/null; then
    python3 -m venv bootstrap
    bootstrap/bin/python -m pip install uv
    export PATH="$root/bootstrap/bin:$PATH"
fi
# Keep the Node runtime private on distributions shipping older versions.
platform=linux
if [[ $OSTYPE == darwin* ]]; then
    platform=darwin
    if [[ $(uname -m) != arm64 ]]; then
        echo 'The pinned PyTorch stack needs native Apple Silicon Python on Mac.' >&2
        exit 1
    fi
fi
case $(uname -m) in
    x86_64) arch=x64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) echo 'Tutorial setup supports Linux x86_64 and aarch64.' >&2; exit 1 ;;
esac
npm install --prefix "$root" --ignore-scripts --no-audit --no-fund "node-$platform-$arch@22" @playwright/cli@latest \
    @motion-canvas/core@3 @motion-canvas/2d@3 esbuild@latest
export PATH="$root/node_modules/.bin:$PATH"
playwright-cli --version
esbuild --version
playwright install chromium

uv venv --allow-existing --python 3.12 env
install_stack() {
    local suffix=+$1 prerelease=disallow whisper='whisperx>=3.8.6,<4'
    if [[ $platform == darwin ]]; then
        # Stable WhisperX requires beta-only OpenTelemetry components via pyannote.
        prerelease=if-necessary
        whisper=whisperx==3.8.6
        suffix=
        set --
    else
        set -- --torch-backend "$1"
    fi
    uv pip install --python env/bin/python "$@" --upgrade --prerelease "$prerelease" \
        "torch==2.8.0$suffix" "torchaudio==2.8.0$suffix" "torchvision==0.23.0$suffix" \
        'kokoro>=0.9.4,<1' "$whisper" 'opencv-python-headless>=5.1,<6' imageio-ffmpeg \
        'https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl#sha256=1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85'
}
# A visible card can still lack a compatible driver or CUDA kernel.
if [[ $platform == darwin ]]; then
    echo 'Using macOS CPU wheels.'
    install_stack cpu
elif [[ $arch == x64 ]] && nvidia-smi -L 2>/dev/null | grep -q GPU &&
    install_stack cu128 && env/bin/python -c 'import torch; torch.ones(1, device="cuda").add_(1).item()'; then
    echo 'CUDA verified.'
else
    echo 'Using CPU. For NVIDIA driver help run make tutorial-drivers.'
    install_stack cpu
fi
# The private FFmpeg follows the tutorial environment's updates, leaving system tools alone.
env/bin/python - <<'PYTHON'
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
import subprocess

binary = get_ffmpeg_exe()
filters = subprocess.check_output([binary, "-hide_banner", "-filters"], text=True)
if not any(line.split()[1:2] == ["ass"] for line in filters.splitlines()):
    raise SystemExit("FFmpeg lacks libass subtitle support.")
link = Path("env/bin/ffmpeg")
if link.is_symlink():
    link.unlink()
link.symlink_to(binary)
PYTHON
env/bin/python -c 'import nltk; nltk.download("punkt_tab", quiet=True, raise_on_error=True)'
cp "$script_dir/tutorial.py" tutorial.py
env/bin/python -c 'from tutorial import prepare_models; prepare_models()'
# Link the bundled instructions only after the tools are ready. Keep personal skills.
for skills in "$HOME/.agents/skills" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"; do
    mkdir -p "$skills"
    skill=$skills/record-tutorial
    if [[ ! -e $skill && ! -L $skill ]]; then
        if [[ $platform == darwin ]]; then
            ln -sh "$script_dir/record-tutorial" "$skill"
        else
            ln -sT "$script_dir/record-tutorial" "$skill"
        fi
    elif [[ ! $skill -ef $script_dir/record-tutorial ]]; then
        echo "Keeping an existing record-tutorial skill in $skills."
    fi
done
echo "Tutorial tools installed in $root. Start a new Codex or Claude Code session to use record-tutorial."
