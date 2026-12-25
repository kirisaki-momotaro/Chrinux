#!/usr/bin/env bash
set -euo pipefail
root=$HOME/.local/share/linux-custom-commands
export PATH="$HOME/.local/bin:$PATH"

packages() {
    local elevate=()
    if (( EUID != 0 )); then
        elevate=(sudo)
    fi
    if command -v apt-get >/dev/null; then
        if [[ ${apt_ready:-no} != yes ]]; then "${elevate[@]}" apt-get update; fi
        "${elevate[@]}" apt-get install -y -- "$@"
    elif command -v dnf >/dev/null; then
        "${elevate[@]}" dnf install -y "$@"
    elif command -v zypper >/dev/null; then
        "${elevate[@]}" zypper install "$@"
    elif command -v pacman >/dev/null; then
        "${elevate[@]}" pacman -S --needed --noconfirm "$@"
    else
        echo "Install the following packages and retry: $*" >&2
        exit 1
    fi
}

require() {
    local cmd package missing=()
    for cmd in "$@"; do
        command -v "$cmd" >/dev/null && continue
        package=$cmd
        case "$cmd" in
            python3) if command -v pacman >/dev/null; then package=python; fi ;;
            node) package=nodejs ;;
            ubuntu-drivers) package=ubuntu-drivers-common ;;
            ssh) package=openssh-client
                if command -v dnf >/dev/null; then package=openssh-clients; fi
                if command -v pacman >/dev/null; then package=openssh; fi ;;
            gdbus) package=glib2
                if command -v apt-get >/dev/null; then package=libglib2.0-bin; fi ;;
            xdg-user-dir) package=xdg-user-dirs ;;
            awk) package=gawk ;;
            xargs) package=findutils ;;
            sha256sum|tee) package=coreutils ;;
        esac
        missing+=("$package")
    done
    if (( ${#missing[@]} )); then
        packages "${missing[@]}"
        for cmd in "$@"; do
            command -v "$cmd" >/dev/null || { echo "Still missing $cmd" >&2; exit 1; }
        done
    fi
}

zsh_tools() {
    # Install by package name even when the binary exists, so reruns get updates.
    local fd=fd-find shell brew apt_ready=no
    local -a login_tools=()
    if ! command -v chsh >/dev/null; then
        if command -v apt-get >/dev/null; then login_tools=(passwd)
        elif command -v dnf >/dev/null; then login_tools=(util-linux-user)
        else login_tools=(util-linux); fi
    fi
    if command -v pacman >/dev/null || command -v zypper >/dev/null; then fd=fd; fi
    packages zsh git fzf ripgrep "$fd" bat tmux zoxide "${login_tools[@]}"
    apt_ready=yes
    # Some older distributions do not package these extras.
    local extra
    for extra in eza btop; do
        packages "$extra" || echo "Optional package unavailable: $extra" >&2
    done

    # A Linuxbrew login shell can be different from the system zsh on PATH.
    shell=$(getent passwd "$(id -u)" | cut -d: -f7)
    brew=${shell%/*}/brew
    if [[ ${shell##*/} == zsh && -x $brew ]] && "$brew" list --versions zsh >/dev/null; then
        "$brew" upgrade zsh
    fi
}

python_tools() {
    require python3
    if ! command -v uv >/dev/null && ! python3 -c 'import venv, ensurepip' 2>/dev/null; then
        if command -v apt-get >/dev/null; then
            packages python3-venv
        else
            packages python3-pip
        fi
        python3 -c 'import venv, ensurepip'
    fi
}

vendor_install() (
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    curl -fsSL "$1" -o "$temp/install.sh"
    "$2" "$temp/install.sh" "${@:3}"
)

chrome() (
    case "$(uname -m)" in
        x86_64) deb_arch=amd64; rpm_arch=x86_64 ;;
        aarch64|arm64) deb_arch=arm64; rpm_arch=aarch64 ;;
        *) echo "Chrome requires x86-64 or ARM64." >&2; exit 1 ;;
    esac
    if command -v apt-get >/dev/null; then
        package="google-chrome-stable_current_$deb_arch.deb"
    elif command -v dnf >/dev/null || command -v zypper >/dev/null; then
        package="google-chrome-stable_current_$rpm_arch.rpm"
    else
        echo "Chrome setup requires apt-get, dnf or zypper." >&2
        exit 1
    fi
    require curl
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    curl -fsSL "https://dl.google.com/linux/direct/$package" -o "$temp/$package"
    packages "$temp/$package"
    google-chrome-stable --version
)

vscode() (
    require curl tar gzip
    if [[ $(command -v code || :) == /snap/bin/code ]]; then
        sudo snap refresh code
        exit
    fi
    case "$(uname -m)" in
        x86_64) arch=x64 ;;
        aarch64) arch=arm64 ;;
        armv7l) arch=armhf ;;
        *) echo "Install VS Code for $(uname -m) and retry." >&2; exit 1 ;;
    esac
    if command -v apt-get >/dev/null || command -v dnf >/dev/null; then
        format=deb
        if ! command -v apt-get >/dev/null; then format=rpm; fi
        temp=$(mktemp -d)
        trap 'rm -rf "$temp"' EXIT
        curl -fsSL "https://update.code.visualstudio.com/latest/linux-$format-$arch/stable" -o "$temp/code.$format"
        packages "$temp/code.$format"
    else
        mkdir -p "$root" "$HOME/.local/bin"
        temp=$(mktemp -d "$root/vscode.XXXXXX")
        trap 'rm -rf "$temp"' EXIT
        curl -fsSL "https://update.code.visualstudio.com/latest/linux-$arch/stable" |
            tar -xz --strip-components=1 -C "$temp"
        test -x "$temp/bin/code"
        version=$(basename "$temp")
        mv -T "$temp" "$root/$version-release"
        ln -sfnT "$root/$version-release/bin/code" "$HOME/.local/bin/code"
    fi
    code --version
)

# Verify the selected GitHub asset in the caller's staging directory before running it.
download_release() {
    local publisher=$1 suffix=$2 asset digest
    curl -fsSL "https://api.github.com/repos/$publisher/releases/latest" -o release.json
    asset=$(jq -ce --arg suffix "$suffix" '.assets[] | select(.name | endswith($suffix))' release.json)
    # Bandwhich 0.23.1 predates GitHub asset digests. Pin only these two exact archives.
    case "$publisher/$(jq -r .name <<< "$asset")" in
        imsnif/bandwhich/bandwhich-v0.23.1-x86_64-unknown-linux-musl.tar.gz)
            digest=sha256:fec93e01c393cd3ef8aa168a675dffb8fa4841d5fd93390b5d14f238ae29e59c ;;
        imsnif/bandwhich/bandwhich-v0.23.1-aarch64-unknown-linux-musl.tar.gz)
            digest=sha256:6bbf084e5280a1a10833b8f466728ff428a7d637282c0487d6fcda0c4781357a ;;
        *) digest=$(jq -er '.digest | select(test("^sha256:[a-f0-9]{64}$"))' <<< "$asset") ;;
    esac
    curl -fsSL "$(jq -er .browser_download_url <<< "$asset")" -o download
    echo "${digest#sha256:}  download" | sha256sum -c -
}

# Stage only the requested executable. Keep external commands and failed updates intact.
terminal_tool() (
    local tool=$1 arch go_arch temp bin=$HOME/.local/bin
    if [[ -e $bin/$tool || -L $bin/$tool ]] || command -v "$tool" >/dev/null; then
        if [[ ! -L $bin/$tool || $(readlink "$bin/$tool") != "$root/$tool" ]]; then
            echo "Keeping external $tool. Update it with its original installer."
            exit 0
        fi
    fi
    case $(uname -m) in
        x86_64) arch=x86_64; go_arch=x86_64 ;;
        aarch64|arm64) arch=aarch64; go_arch=arm64 ;;
        *) echo "$tool requires Linux x86-64 or ARM64." >&2; exit 1 ;;
    esac
    require curl jq sha256sum
    if [[ $tool == yazi ]]; then require unzip; else require tar gzip; fi
    mkdir -p "$bin" "$root"
    temp=$(mktemp -d "$root/.$tool.XXXXXX")
    trap 'rm -rf "$temp"' EXIT
    cd "$temp"
    case $tool in
        yazi)
            download_release sxyazi/yazi "yazi-$arch-unknown-linux-musl.zip"
            unzip -p download "yazi-$arch-unknown-linux-musl/yazi" > "$tool" ;;
        delta)
            download_release dandavison/delta "-$arch-unknown-linux-gnu.tar.gz"
            tar -xOzf download --wildcards 'delta-*/delta' > "$tool" ;;
        lazygit)
            download_release jesseduffield/lazygit "_linux_$go_arch.tar.gz"
            tar -xOzf download "$tool" > "$tool" ;;
        lazydocker)
            download_release jesseduffield/lazydocker "_Linux_$go_arch.tar.gz"
            tar -xOzf download "$tool" > "$tool" ;;
        bandwhich)
            download_release imsnif/bandwhich "-$arch-unknown-linux-musl.tar.gz"
            tar -xOzf download "$tool" > "$tool" ;;
    esac
    chmod 755 "$tool"
    "./$tool" --version
    mv -T "$tool" "$root/$tool"
    if [[ ! -L $bin/$tool ]]; then ln -sT "$root/$tool" "$bin/$tool"; fi
)

scanner_install() (
    local tool=$1 publisher suffix arch
    bin=$HOME/.local/bin
    if [[ $tool == osv-scanner && ( -e $bin/$tool || -L $bin/$tool ) ]]; then
        if [[ ! -L $bin/$tool || $(readlink "$bin/$tool") != "$root/$tool" ]]; then
            echo "External OSV-Scanner in ~/.local/bin. Update it with its original installer." >&2
            exit 1
        fi
    fi
    require curl jq sha256sum
    if [[ $tool == gitleaks ]]; then
        require tar gzip git
        publisher=gitleaks/gitleaks
        case "$(uname -m)" in
            x86_64) arch=x64 ;;
            aarch64|arm64) arch=arm64 ;;
            armv7l) arch=armv7 ;;
            armv6l) arch=armv6 ;;
            i?86) arch=x32 ;;
            *) echo "Unsupported Gitleaks architecture" >&2; exit 1 ;;
        esac
        suffix="_linux_$arch.tar.gz"
    else
        publisher=google/osv-scanner
        case "$(uname -m)" in
            x86_64) arch=amd64 ;;
            aarch64|arm64) arch=arm64 ;;
            *) echo "OSV-Scanner requires x86-64 or ARM64." >&2; exit 1 ;;
        esac
        suffix="osv-scanner_linux_$arch"
    fi
    mkdir -p "$bin"
    temp=$(mktemp -d "$bin/.$tool.XXXXXX")
    trap 'rm -rf "$temp"' EXIT
    cd "$temp"
    download_release "$publisher" "$suffix"
    if [[ $tool == gitleaks ]]; then
        tar -xzf download gitleaks
        ./gitleaks version
        mv -fT gitleaks "$bin/gitleaks"
    else
        install -m755 download osv-scanner
        ./osv-scanner --version
        mkdir -p "$root"
        mv -fT osv-scanner "$root/osv-scanner"
        if [[ ! -L $bin/$tool ]]; then ln -sT "$root/$tool" "$bin/$tool"; fi
    fi
)

plannotator_install() (
    local bin=$HOME/.local/bin/plannotator skill=$HOME/.agents/skills/plannotator-review
    local source=https://raw.githubusercontent.com/backnotprop/plannotator/v0.29.51/apps/skills/core/plannotator-review
    local existing arch temp platform=linux
    if [[ $OSTYPE == darwin* ]]; then platform=darwin; fi
    existing=$(command -v plannotator || :)
    if [[ -L $bin && $(readlink "$bin") == "$root/plannotator" ]]; then
        existing=
    elif [[ -z $existing && ( -e $bin || -L $bin ) ]]; then
        echo "Cannot replace existing ~/.local/bin/plannotator." >&2
        exit 1
    fi
    require git
    mkdir -p "$root"
    temp=$(mktemp -d "$root/.plannotator.XXXXXX")
    trap 'rm -rf "$temp"' EXIT
    cd "$temp"
    # Fetch only the manual Codex skill. The full upstream setup can also enable hooks.
    if [[ ! -e $skill && ! -L $skill ]]; then
        require curl sha256sum
        mkdir -p review/agents
        curl -fsSL "$source/SKILL.md" -o review/SKILL.md
        curl -fsSL "$source/agents/openai.yaml" -o review/agents/openai.yaml
        sha256sum -c - <<'CHECKSUMS'
a8825021da1fca8d31447081af0c20f626be462e3bb7d923fd49e5f546d7c68a  review/SKILL.md
9e928f07b26f69d78f92ce3fb2d16efc427e4daa5f640d01a19cc23131b8be24  review/agents/openai.yaml
CHECKSUMS
    elif [[ ! -f $skill/SKILL.md ]]; then
        echo "Existing plannotator-review has no SKILL.md. Left it untouched." >&2
        exit 1
    fi
    if [[ -z $existing ]]; then
        case "$(uname -m)" in
            x86_64) arch=x64 ;;
            aarch64|arm64) arch=arm64 ;;
            *) echo "Plannotator requires x86-64 or ARM64." >&2; exit 1 ;;
        esac
        require curl jq sha256sum gzip
        download_release backnotprop/plannotator "plannotator-$platform-$arch.gz"
        gzip -dc download > plannotator
        chmod 755 plannotator
        ./plannotator --version
        mkdir -p "$HOME/.local/bin"
        if [[ $platform == darwin ]]; then
            python3 -c 'import os,sys; os.replace("plannotator", sys.argv[1])' "$root/plannotator"
            if [[ ! -L $bin ]]; then ln -sh "$root/plannotator" "$bin"; fi
        else
            mv -fT plannotator "$root/plannotator"
            if [[ ! -L $bin ]]; then ln -sT "$root/plannotator" "$bin"; fi
        fi
    else
        echo "Keeping external Plannotator. Update it with its original installer."
    fi
    if [[ -d review ]]; then
        mkdir -p "$HOME/.agents/skills"
        if [[ $platform == darwin ]]; then
            python3 -c 'import os,sys; os.rename("review", sys.argv[1])' "$skill"
        else
            mv -T review "$skill"
        fi
    fi
    echo 'Start a fresh Codex session and use $plannotator-review.'
)

install_mermaid() (
    # Keep the renderer out of the user's project and skip npm lifecycle scripts.
    mkdir -p "$root/beautiful-mermaid"
    cd "$root/beautiful-mermaid"
    npm install --ignore-scripts --no-audit --no-fund --prefix "$PWD" beautiful-mermaid@latest
    node --input-type=module -e 'import {renderMermaidASCII} from "beautiful-mermaid"; console.log(renderMermaidASCII("graph LR\nInput --> Output"))'
)

if [[ $OSTYPE == darwin* ]]; then
    source "$(dirname "$0")/macos.sh"
    mac_dependency "$1"
    exit 0
fi
case "$1" in
    yazi|delta|lazygit|lazydocker|bandwhich) terminal_tool "$1" ;;
    gitleaks|osv-scanner) scanner_install "$1" ;;
    plannotator) plannotator_install ;;
    menu)
        require python3
        python3 -c 'import curses' ;;
    commands)
        require python3 curl lsof git ssh jq nano xdg-user-dir gdbus tar gzip fzf
        if ! command -v nautilus dolphin nemo thunar >/dev/null; then
            require nautilus
        fi
        ;;
    zsh) zsh_tools ;;
    vscode) vscode ;;
    chrome) chrome ;;
    python-tools) python_tools ;;
    nvidia)
        if ! grep -qx 'ID=ubuntu' /etc/os-release || ! command -v apt-get >/dev/null; then
            echo "Automatic driver setup requires Ubuntu. See https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/" >&2
            exit 1
        fi
        require ubuntu-drivers
        sudo apt-get update
        # Accept only Ubuntu's recommended NVIDIA package, never arbitrary device output.
        driver=$(LC_ALL=C ubuntu-drivers devices | awk '$1 == "driver" && $NF == "recommended" && $3 ~ /^nvidia-driver-[0-9]+(-server)?(-open)?$/ {print $3}' | sort -u)
        if [[ -z $driver || $driver == *$'\n'* ]]; then
            echo "No unique recommended NVIDIA driver found. Check Additional Drivers in Ubuntu." >&2
            exit 1
        fi
        echo "Ubuntu recommends $driver. Review the package changes before continuing."
        sudo apt-get install -- "$driver"
        echo "After driver changes, reboot and refresh Tutorial video tools in Chrinux." ;;
    tutorial)
        require node npm grep
        python_tools ;;
    beautiful-mermaid)
        require node npm
        install_mermaid ;;
    ai) require git ssh curl jq ;;
    agents) require python3 git ssh ;;
    editor) require nano ;;
    nano|tldr|tldr-hs) packages "$1" ;;
    codex|claude)
        require git ssh curl tar gzip zstd jq sha256sum
        if [[ $1 == codex ]]; then
            vendor_install https://chatgpt.com/codex/install.sh sh
        else
            vendor_install https://claude.ai/install.sh bash latest
        fi
        "$1" --version ;;
    rtk)
        require curl tar gzip sha256sum jq
        vendor_install https://raw.githubusercontent.com/rtk-ai/rtk/master/install.sh sh
        rtk init -g ;;
    memory)
        require curl tar gzip sha256sum jq
        vendor_install https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh bash
        codebase-memory-mcp config set auto_index true ;;
    ollama)
        require curl tar gzip zstd awk grep sed tee xargs
        vendor_install https://ollama.com/install.sh sh
        ollama --version ;;
    *) echo "Unknown dependency group: $1" >&2; exit 2 ;;
esac
