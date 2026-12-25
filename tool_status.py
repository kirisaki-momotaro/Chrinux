"""Read-only checks for the Chrinux status panel."""
from concurrent.futures import ThreadPoolExecutor
import filecmp
import agent_profiles as profiles
import http.client
import json
import os
import pwd
import plistlib
import sys
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import urlopen

from agent_prompt import instruction_body, instruction_files, prompt_choices, prompt_names, repo
from security import learning_status, security_status, skill_dirs

root = Path.home() / ".local/share/linux-custom-commands"
mermaid_package = root / "beautiful-mermaid/node_modules/beautiful-mermaid/package.json"
review_skill = Path.home() / ".agents/skills/plannotator-review/SKILL.md"
github = "https://api.github.com/repos/"
# Each path selects the version field in the publisher's JSON response.
terminal_releases = {
    "Yazi": "sxyazi/yazi", "Delta": "dandavison/delta", "Lazygit": "jesseduffield/lazygit",
    "Lazydocker": "jesseduffield/lazydocker", "Bandwhich": "imsnif/bandwhich",
}
sources = {
    **{name: (github + publisher + "/releases/latest", "tag_name") for name, publisher in terminal_releases.items()},
    "VS Code": ("https://update.code.visualstudio.com/api/releases/stable", 0),
    "Chrome": ("https://versionhistory.googleapis.com/v1/chrome/platforms/linux/channels/stable/versions?pageSize=1", "versions", 0, "version"),
    "Codex": ("https://registry.npmjs.org/@openai/codex/latest", "version"),
    "Claude Code": ("https://registry.npmjs.org/@anthropic-ai/claude-code/latest", "version"),
    "ast-grep": ("https://pypi.org/pypi/ast-grep-cli/json", "info", "version"),
    "tldr": ("https://pypi.org/pypi/tldr/json", "info", "version"),
    "Ollama": (github + "ollama/ollama/releases/latest", "tag_name"),
    "RTK": (github + "rtk-ai/rtk/releases/latest", "tag_name"),
    "Gitleaks": (github + "gitleaks/gitleaks/releases/latest", "tag_name"),
    "OSV-Scanner": (github + "google/osv-scanner/releases/latest", "tag_name"),
    "Semgrep": ("https://pypi.org/pypi/semgrep/json", "info", "version"),
    "Showboat": ("https://pypi.org/pypi/showboat/json", "info", "version"),
    "Plannotator": (github + "backnotprop/plannotator/releases/latest", "tag_name"),
    "Motion Canvas": ("https://registry.npmjs.org/@motion-canvas/core/latest", "version"),
    "esbuild": ("https://registry.npmjs.org/esbuild/latest", "version"),
    "Playwright CLI": ("https://registry.npmjs.org/@playwright/cli/latest", "version"),
    "Kokoro": ("https://pypi.org/pypi/kokoro/json", "info", "version"),
    "WhisperX": ("https://pypi.org/pypi/whisperx/json", "info", "version"),
    "FFmpeg bundle": ("https://pypi.org/pypi/imageio-ffmpeg/json", "info", "version"),
    "OpenCV": ("https://pypi.org/pypi/opencv-python-headless/json", "info", "version"),
    "Beautiful Mermaid": ("https://registry.npmjs.org/beautiful-mermaid/latest", "version"),
    "Codebase Memory": (github + "DeusData/codebase-memory-mcp/releases/latest", "tag_name"),
    "Ponytail": (github + "DietrichGebert/ponytail/releases/latest", "tag_name"),
    "Chrinux": (github + "kirisaki-momotaro/Chrinux/commits/main", "sha"),
}


mac = sys.platform == "darwin"
if mac:
    url, *keys = sources["Chrome"]
    sources["Chrome"] = (url.replace("/linux/", "/mac/"), *keys)


def mac_app(name):
    bundle = {"Chrome": "Google Chrome.app", "VS Code": "Visual Studio Code.app"}[name]
    for base in (Path("/Applications"), Path.home() / "Applications", Path.home() / "Downloads"):
        app = base / bundle
        try:
            with (app / "Contents/Info.plist").open("rb") as stream:
                identifier = plistlib.load(stream).get("CFBundleIdentifier")
            if identifier == {"Chrome": "com.google.Chrome", "VS Code": "com.microsoft.VSCode"}[name]:
                return app
        except (OSError, ValueError, AttributeError, plistlib.InvalidFileException):
            continue
    return None


def latest(name):
    """Treat unavailable or unexpected release data as unknown."""
    url, *fields = sources[name]
    try:
        with urlopen(url, timeout=4) as response:
            value = json.load(response)
        for key in fields:
            value = value[key]
        if isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}" if name == "Chrinux" else r"v?\d+(?:\.\d+)+", value):
            return value.lstrip("v")
    except (OSError, ValueError, LookupError, TypeError, http.client.HTTPException):
        pass
    return None


def output(*args):
    """Run a bounded check without showing paths, model names or other private output."""
    try:
        return subprocess.check_output(args, cwd=repo, stdin=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, text=True, timeout=4,
                                       env=dict(os.environ, LC_ALL="C")).strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def comparison(version, release):
    if not release:
        return f"{version}   Latest unknown"
    if version == release:
        return f"{version}   Up to date"
    # Compare numbers so 1.10 sorts after 1.9.
    if tuple(map(int, version.split("."))) < tuple(map(int, release.split("."))):
        return f"{version}   Update available to {release}"
    return f"{version}   Ahead of {release}"


def package_status(path, version):
    """Compare system packages with the local APT index without refreshing it."""
    if shutil.which("apt-cache") and shutil.which("dpkg-query"):
        owner = output("dpkg-query", "-S", path)
        if owner and owner.partition(":")[0] in ("nano", "tldr", "tldr-hs"):
            policy = output("apt-cache", "policy", owner.partition(":")[0]) or ""
            match = re.search(r"Installed: (\S+)\s+Candidate: (\S+)", policy)
            if match and "(none)" not in match.groups():
                if match[1] == match[2]:
                    return f"{version}   Up to date (APT cache)"
                # A pinned APT candidate can be older than the installed package.
                if output("dpkg", "--compare-versions", match[1], "lt", match[2]) is not None:
                    package = owner.partition(":")[0]
                    return f"{version}   Update available to {match[2]} (APT {package})"
                return f"{version}   APT candidate {match[2]}"
    return f"{version}   Check package manager"


def tool_check(item):
    name, command = item
    if command == "beautiful-mermaid":
        if not mermaid_package.exists():
            return f"{name}: Missing"
        try:
            version = json.loads(mermaid_package.read_text())["version"]
            if not re.fullmatch(r"\d+(?:\.\d+)+", version):
                return f"{name}: Version unknown"
        except (OSError, ValueError, TypeError, KeyError):
            return f"{name}: Version check failed"
        return f"{name}: {comparison(version, latest(name))}"
    if mac and name in ("Chrome", "VS Code"):
        app = mac_app(name)
        if app:
            try:
                with (app / "Contents/Info.plist").open("rb") as stream:
                    version = plistlib.load(stream)["CFBundleShortVersionString"]
                if not isinstance(version, str) or not re.fullmatch(r"\d+(?:\.\d+)+", version):
                    return f"{name}: Version unknown"
                state = comparison(version, latest(name))
                if app.parent == Path.home() / "Downloads":
                    # Never queue a second copy of an app launched outside Applications.
                    state = state.replace("Update available to", "External installation, update to")
                    state += " (Downloads)"
                return f"{name}: {state}"
            except (OSError, KeyError, ValueError, plistlib.InvalidFileException):
                return f"{name}: Version check failed"
    path = shutil.which(command)
    if not path:
        return f"{name}: Missing"
    if mac and command == "nano" and Path(path).resolve() == Path("/usr/bin/pico"):
        # Apple ships Pico as nano. Its version request succeeds with exit status 1.
        try:
            result = subprocess.run([path, "-version"], stdin=subprocess.DEVNULL, capture_output=True,
                                    text=True, timeout=4)
            version = result.stdout.strip()
            if result.returncode in (0, 1) and re.fullmatch(r"Pico [0-9.]+", version):
                return f"{name}: {version}   macOS built-in"
        except (OSError, subprocess.SubprocessError, UnicodeError):
            pass
        return f"{name}: Pico   macOS built-in"
    if command == "semgrep":
        result = output(path, "--disable-version-check", "--metrics=off", "--version")
    else:
        result = output(path, "version" if command == "gitleaks" else "--version")
    if result is None:
        return f"{name}: Version check failed"
    match = re.search(r"\b\d+(?:\.\d+)+\b", result)
    if not match:
        return f"{name}: Version unknown"
    version = match[0]
    if command == "fzf":
        return f"fzf: {version}   Installed"
    if name == "Nano" or (name == "tldr" and not Path(path).resolve().is_relative_to(root)):
        return f"{name}: {package_status(path, version)}"
    state = comparison(version, latest(name))
    managed = {"osv-scanner": root / command, "plannotator": root / command, "showboat": root / "showboat/bin/showboat"}
    if name in terminal_releases:
        managed[command] = root / command
    brew_owned = mac and "Cellar" in Path(path).resolve().parts
    if command in managed and not brew_owned and "Update available" in state and Path(path).resolve() != managed[command].resolve():
        state = state.replace("Update available to", "External installation, update to")
    if name == "Ollama":
        state += "\n  Server: " + ("responding" if output(path, "list") is not None else "unreachable")
    if name == "Codebase Memory":
        setting = output(path, "config", "get", "auto_index")
        state += "\n  Auto-index: " + {"true": "on", "false": "off"}.get(setting, "unknown")
    if command == "plannotator":
        state += "\n  Review skill: " + ("Installed" if review_skill.is_file() else "Missing")
    return f"{name}: {state}"


def prompt_checks():
    """Compare installed prompts with this checkout without displaying private text."""
    try:
        enabled = prompt_choices()
        yield "# Prompts: " + (", ".join(name for key, name in prompt_names.items() if key in enabled) or "Off")
        expected = "<!-- linux-custom-commands -->\n" + instruction_body(enabled) + "\n<!-- /linux-custom-commands -->"
        for name, file in zip(("Codex", "Claude"), instruction_files()):
            text = file.read_text() if file.is_file() else ""
            if not enabled:
                if "<!-- linux-custom-commands -->" not in text:
                    continue
                status = "Needs refresh"
            else:
                status = "Up to date" if expected in text else "Needs refresh" if "<!-- linux-custom-commands -->" in text else "Missing"
            yield f"{name} prompt: {status}"
    except (OSError, UnicodeError, SystemExit):
        yield "Prompt: Check failed"
    ai = output(str(repo / "commands/ai"), "--prompt-status")
    yield "ai prompt: " + (ai if ai in ("Missing", "Up to date", "Differs from checkout") else "Check failed")


def local_checks(shortcut):
    yield "# Zsh"
    shell = pwd.getpwuid(os.getuid()).pw_shell
    yield "Login shell: " + ("Zsh enabled" if Path(shell).name == "zsh" else "Other shell")
    profile = Path(os.getenv("ZDOTDIR") or Path.home()) / ".zshrc"
    toolkit = root / "zsh/current"
    if toolkit.is_dir():
        try:
            active = "linux-custom-commands/zsh/current/terminal.zsh" in profile.read_text()
        except (OSError, UnicodeError):
            active = False
        yield "Startup hook: " + ("Enabled" if active else "Missing")
        for plugin in ("fzf-tab", "zsh-autosuggestions", "zsh-syntax-highlighting"):
            yield plugin + ": " + ("Installed" if (toolkit / plugin / (plugin + ".plugin.zsh")).is_file() else "Missing")
    else:
        yield "Toolkit: Not configured"
    yield "# Settings"
    yield ("Shift+Command+5: " if mac else "Shift+Win+S: ") + ("Disabled" if shortcut == "Enable" else shortcut)


def command_checks():
    yield "# Commands compared with this checkout"
    for source in sorted((repo / "commands").iterdir()):
        if not source.is_file() or not os.access(source, os.X_OK):
            continue
        target = root / "bin" / source.name
        active = shutil.which(source.name)
        try:
            if active and (not target.exists() or not Path(active).samefile(target)):
                state = "External command on PATH"
            elif not target.is_file():
                state = "Missing"
            elif not os.access(target, os.X_OK):
                state = "Not executable"
            elif not filecmp.cmp(source, target, shallow=False):
                state = "Differs from checkout"
            else:
                state = "Up to date" if active else "Installed outside PATH"
        except OSError:
            state = "Check failed"
        yield f"{source.name}: {state}"


def tutorial_installed():
    """Only mark a usable recording environment as installed."""
    return all((root / "tutorial" / item).is_file() for item in (
        "tutorial.py", "env/bin/python", "env/bin/ffmpeg", "node_modules/.bin/playwright-cli",
        "models/config.json", "models/kokoro-v1_0.pth", "models/af_heart.pt",
        "models/wav2vec2_fairseq_base_ls960_asr_ls960.pth",
    ))


def tutorial_checks(pool):
    """Read package metadata without starting a browser or loading GPU models."""
    if mac:
        yield "Mac graphics: Drivers managed by macOS, CPU narration available"
    else:
        driver = output("nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader") or ""
        version = driver.partition("\n")[0]
        if re.fullmatch(r"\d+(?:\.\d+)+", version):
            yield f"NVIDIA driver: {version}   Installed"
        else:
            yield "NVIDIA driver: CPU available"
    if not tutorial_installed():
        yield "Tutorial video tools: Optional install"
        return
    for agent, directory in zip(("Codex", "Claude"), skill_dirs()):
        skill = directory / "record-tutorial"
        if not (skill / "SKILL.md").is_file():
            state = "Check failed" if skill.is_symlink() or skill.exists() else "Missing"
        else:
            state = "Installed" if skill.resolve() == repo / "record-tutorial" else "Personal skill"
        yield f"{agent} video skill: {state}"
    folder = root / "tutorial"
    packages = {"Kokoro": "kokoro", "WhisperX": "whisperx", "FFmpeg bundle": "imageio_ffmpeg",
                "OpenCV": "opencv_python_headless"}
    node_tools = {"Playwright CLI": "@playwright/cli", "Motion Canvas": "@motion-canvas/core", "esbuild": "esbuild"}
    releases = {name: pool.submit(latest, name) for name in (*node_tools, *packages)}
    for name, package in node_tools.items():
        try:
            manifest = folder / "node_modules" / package / "package.json"
            version = json.loads(manifest.read_text())["version"]
            if not isinstance(version, str) or not re.fullmatch(r"\d+(?:\.\d+)+", version):
                raise ValueError
            yield f"{name}: {comparison(version, releases[name].result())}"
        except FileNotFoundError:
            yield f"{name}: Missing"
        except (OSError, ValueError, LookupError, TypeError):
            yield f"{name}: Check failed"
    site = folder / "env/lib/python3.12/site-packages"
    for name, package in packages.items():
        versions = [path.name.partition("-")[2].removesuffix(".dist-info") for path in site.glob(package + "-*.dist-info")]
        if len(versions) == 1 and re.fullmatch(r"\d+(?:\.\d+)+", versions[0]):
            yield f"{name}: {comparison(versions[0], releases[name].result())}"
        else:
            yield f"{name}: Check failed"


def status_report(shortcut):
    """Return display text and the installer keys supported by this scan."""
    commands = {
        "Gitleaks": "gitleaks", "OSV-Scanner": "osv-scanner", "Semgrep": "semgrep",
        "Ollama": "ollama", "Codebase Memory": "codebase-memory-mcp",
        "VS Code": "code", "Chrome": "google-chrome-stable" if shutil.which("google-chrome-stable") else "google-chrome",
        "Codex": "codex", "Claude Code": "claude", "RTK": "rtk", "ast-grep": "ast-grep",
        "Nano": "nano", "tldr": "tldr", "fzf": "fzf",
        **{name: name.lower() for name in terminal_releases},
        "Showboat": "showboat", "Beautiful Mermaid": "beautiful-mermaid", "Plannotator": "plannotator",
    }
    # Only open network connections on request. Check independent publishers in parallel.
    with ThreadPoolExecutor(max_workers=12) as pool:
        remote = pool.submit(latest, "Chrinux")
        plugin = pool.submit(latest, "Ponytail")
        rows = list(pool.map(tool_check, commands.items()))
        video = list(tutorial_checks(pool))
    head = output("git", "rev-parse", "HEAD")
    upstream = remote.result()
    state = "Unknown" if not head or not upstream else "Up to date" if head == upstream else "Differs from GitHub main"
    # Keep each tool with its service details. A stopped service is not an update.
    missing, updates, current = [], [], []
    plan = {}
    for (name, command), row in zip(commands.items(), rows):
        first = row.splitlines()[0]
        if first.endswith(": Missing"):
            missing.append(row)
        elif "   Update available to " in first:
            updates.append(row)
        else:
            current.append(row)
            continue
        # A first install adds a Codex skill and requires an explicit menu selection.
        if command == "plannotator" and (first.endswith(": Missing") or not review_skill.is_file()):
            continue
        key = {"VS Code": "vscode", "Chrome": "chrome", "Codebase Memory": "memory",
               "Nano": "commands", "tldr": "commands", "fzf": "commands"}.get(name, command)
        apt = re.search(r"\(APT (nano|tldr|tldr-hs)\)$", first)
        plan.setdefault(apt[1] if apt else key, []).append(first)

    prompts = list(prompt_checks())
    for row in prompts:
        if row.endswith((": Missing", ": Needs refresh", ": Differs from checkout")):
            key = "apply-ai" if row.startswith("ai prompt:") else "configure"
            plan.setdefault(key, []).append(row)
    lines = [*prompts, "Learning skills: " + learning_status(), "# Security", "Agent rules: " + security_status()]
    if missing:
        lines.extend(["# Missing tools", *missing])
    if updates:
        lines.extend(["# Updates available", *updates])
    lines.extend(["# Installed versions", *current, "Chrinux commit: " + state, "# Ponytail cache"])
    for name, file in zip(("Codex", "Claude"), instruction_files()):
        cache = file.parent / "plugins/cache/ponytail/ponytail"
        versions = [d.name for d in cache.glob("*") if d.is_dir() and re.fullmatch(r"\d+(?:\.\d+)+", d.name)]
        state = comparison(versions[0], plugin.result()) if len(versions) == 1 else "Multiple versions" if versions else "Missing"
        if state == "Missing" or "   Update available to " in state:
            plan.setdefault("ponytail", []).append(f"Ponytail for {name}: {state}")
        lines.append(f"{name}: {state}")
    lines.append("# Tutorial video")
    for row in video:
        lines.append(row)
        if row.endswith(": Missing") or "   Update available to " in row:
            plan.setdefault("tutorial", []).append(row)
    settings = list(local_checks(shortcut))
    for row in settings:
        if row.endswith((": Missing", ": Not configured")):
            plan.setdefault("zsh", []).append("Zsh " + row)
    scripts = list(command_checks())
    if not (root / "bin/chrinux-setup").is_file():
        scripts.insert(1, "chrinux-setup: Missing")
    for hook in ("shell.sh", "fzf.sh"):
        if not (root / hook).is_file():
            scripts.append(f"{hook}: Missing")
        elif not filecmp.cmp(repo / hook, root / hook, shallow=False):
            scripts.append(f"{hook}: Differs from checkout")
    for row in scripts:
        if row.endswith((": Missing", ": Differs from checkout", ": Not executable")):
            plan.setdefault("commands", []).append(row)
    try:
        state = profiles.status()
        data = profiles.preferences()
        lines.extend(["# Chrinux agents", "Shared agents: " + state,
                      "Plannotator review: " + profiles.review_labels[data["review"]],
                      "Superpowers: " + ("Enabled" if data["powers"] else "Off")])
        if state == "Needs refresh":
            plan["profiles"] = ["Enabled agents and skills: Needs refresh"]
        for key in data["off"]:
            plan.pop(key, None)
    except (OSError, ValueError, RuntimeError):
        lines.append("Agent settings: Check failed")
    return "\n".join([*lines, *settings, *scripts]), plan
