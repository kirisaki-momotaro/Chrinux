# Sourced only by dependencies.sh on macOS. Leave Linux package detection alone.
brew_package() {
    local kind=$1 name=$2
    if ! command -v brew >/dev/null; then
        echo "Install Homebrew from https://brew.sh and load brew shellenv first." >&2
        return 1
    fi
    if brew list "$kind" --versions "$name" >/dev/null 2>&1; then
        brew upgrade "$kind" "$name"
    else
        brew install "$kind" "$name"
    fi
}

mac_require() {
    local cmd formula
    for cmd in "$@"; do
        command -v "$cmd" >/dev/null && continue
        case "$cmd" in
            python3) formula=python ;;
            npm) formula=node ;;
            ssh) formula=openssh ;;
            open|lsof) echo "Missing macOS utility: $cmd" >&2; return 1 ;;
            *) formula=$cmd ;;
        esac
        brew_package --formula "$formula"
        command -v "$cmd" >/dev/null || { echo "Still missing $cmd" >&2; return 1; }
    done
}

# The shared verified release installer uses the GNU checksum command name.
sha256sum() { shasum -a 256 "$@"; }

mac_dependency() {
    local tool=$1 package
    case "$tool" in
        menu|agents|commands|python-tools|tutorial)
            mac_require python3
            if ! python3 -c 'import sys, curses; sys.exit(sys.version_info < (3, 10))'; then
                echo 'Use Python 3.10+ with curses. Check python3 on PATH after brew install python.' >&2
                return 1
            fi ;;
    esac
    case "$tool" in
        menu) ;;
        agents) mac_require git ssh ;;
        ai) mac_require git ssh curl jq ;;
        editor) mac_require nano ;;
        commands) mac_require curl lsof git ssh jq nano fzf open ;;
        python-tools) command -v uv >/dev/null || python3 -c "import venv, ensurepip" || mac_require uv ;;
        tutorial)
            if [[ $(uname -m) != arm64 ]]; then
                echo "Tutorial tools require native Apple Silicon on Mac." >&2
                return 1
            fi
            mac_require uv node npm espeak-ng ffmpeg ;;
        zsh)
            for package in zsh git fzf ripgrep fd bat tmux zoxide eza btop; do
                brew_package --formula "$package"
            done ;;
        chrome) brew_package --cask google-chrome ;;
        vscode) brew_package --cask visual-studio-code ;;
        codex) brew_package --cask codex ;;
        claude) brew_package --cask claude-code ;;
        delta) brew_package --formula git-delta ;;
        nano|tldr|ollama|yazi|lazygit|lazydocker|bandwhich|gitleaks|osv-scanner)
            brew_package --formula "$tool" ;;
        rtk) brew_package --formula rtk; rtk init -g ;;
        memory)
            mac_require curl tar gzip git
            vendor_install https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh sh
            codebase-memory-mcp config set auto_index true ;;
        plannotator) mac_require git curl jq gzip; plannotator_install ;;
        beautiful-mermaid) mac_require node npm; install_mermaid ;;
        *) echo "Unsupported macOS dependency group: $tool" >&2; return 2 ;;
    esac
}
