#!/usr/bin/env python3
"""Interactive Linux command and agent setup."""
import ast
import curses
import os
import pwd
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from agent_prompt import ai_template, edit_shared, file_diff, personal, prompt_choices, prompt_names
from terminal_ui import confirm, panel, setup_keyboard
from tool_status import status_report

repo = Path(__file__).resolve().parent
home = Path.home()
prefix = home / ".local"
root = prefix / "share/linux-custom-commands"
codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
plugin = "ponytail@ponytail"
tools = {
    "commands": ("Commands + tldr + Nano", "Install shell commands, tldr and Nano. Choose whether to replace conflicts."),
    "workflow": (prompt_names["workflow"], "Help agents add commands and update the Chrinux repo with your approval."),
    "mine": (prompt_names["mine"], "Use my coding and reply preferences in Codex and Claude across projects."),
    "vscode": ("Visual Studio Code", "Install or update VS Code so openrepo can launch your projects."),
    "zsh": ("Zsh + terminal toolkit", "Update Zsh, fuzzy search, suggestions and colors. Keep your theme."),
    "gitleaks": ("Gitleaks", "Scan staged changes for secrets before committing. No Git hooks are installed."),
    "ollama": ("Ollama", "Install Ollama locally. Use Choose local AI model to set the default for ai."),
    "codex": ("Codex CLI", "Install or update the Codex terminal agent using its official installer."),
    "claude": ("Claude Code", "Install or update Claude Code using its official installer."),
    "chrome": ("Google Chrome", "Install or update Chrome Stable system-wide from Google's Linux package."),
    "rtk": ("RTK", "Shorten command output for AI agents. RTK asks which agents to configure."),
    "ponytail": ("Ponytail", "Add or update the plugin that guides Codex and Claude toward simpler code."),
    "memory": ("Codebase Memory MCP", "Set up local code search and auto-index projects on first connection."),
    "ast-grep": ("ast-grep", "Install syntax-aware code search in a separate Python environment."),
    "screenshot": ("Shift+Win+S screenshot", "Add Shift+Win+S to GNOME's screenshot picker. Keep Print Screen active."),
}
prompts = {
    "mine": ("PROMPT.md", "Codex and Claude preferences. Save and exit to publish publicly on GitHub."),
    "ai": ("AI_PROMPT.md", "Local ai modes. Save and exit to publish publicly on GitHub."),
}
assistants = {
    "codex": ("Codex", "Open Codex in the Chrinux checkout. Exit Codex to return here."),
    "claude": ("Claude Code", "Open Claude Code in the Chrinux checkout. Exit Claude to return here."),
}
submenus = {"tools": tools, "prompts": prompts, "assistants": assistants}


dashboard = {
    "tools": ("Install or update tools", "Press U to review missing tools, updates and prompt changes together."),
    "prompts": ("Prompts", "Open the latest prompt from GitHub. Saved edits publish publicly."),
    "update": ("Update Chrinux", "Pull main from GitHub and refresh commands installed by Chrinux."),
    "status": ("Installation status", "See missing tools, available updates and prompt changes. Read only."),
    "ai-model": ("Choose local AI model", "See installed Ollama models, download more and set the default for ai."),
    "assistants": ("Modify Chrinux with AI", "Choose Codex or Claude Code to edit Chrinux in this terminal."),
    "ssh": ("Choose GitHub SSH key", "Test a key with GitHub and save its path only in this checkout."),
    "docs": ("Help and documentation", "Read installation steps, examples and troubleshooting tips offline."),
}


SCREENSHOT_KEY = ("org.gnome.shell.keybindings", "show-screenshot-ui")
SHORTCUT = "<Shift><Super>s"


def screenshot_bindings():
    """Read GNOME's existing shortcuts, including the typed empty array @as []."""
    desktop = os.getenv("XDG_CURRENT_DESKTOP", "").lower()
    if "gnome" not in desktop or not shutil.which("gsettings"):
        return None
    result = subprocess.run(["gsettings", "get", *SCREENSHOT_KEY], capture_output=True, text=True)
    if result.returncode:
        return None
    return ast.literal_eval(result.stdout.strip().removeprefix("@as "))


def has_shortcut(bindings):
    return any(key.lower() in ("<shift><super>s", "<super><shift>s") for key in bindings)


def enable_screenshot():
    bindings = screenshot_bindings()
    if bindings is None:
        raise RuntimeError("Run setup in GNOME with the built-in screenshot picker and gsettings.")
    if not has_shortcut(bindings):
        run("gsettings", "set", *SCREENSHOT_KEY, repr([*bindings, SHORTCUT]))
        if not has_shortcut(screenshot_bindings() or []):
            raise RuntimeError("GNOME did not save the shortcut. Check keyboard settings.")
    print("Shift+Win+S opens the GNOME screenshot picker.")


def ssh_choices():
    """Only show public key filenames. SSH handles the private key."""
    choices = {"keep": ("Keep current settings", "Return without changing Git configuration.")}
    for path in sorted((home / ".ssh").glob("*.pub")):
        if path.is_file() and re.fullmatch(r"[\w.-]+\.pub", path.name) and not path.name.endswith("-cert.pub"):
            choices["ssh:" + path.name] = (path.name, "Test this identity with GitHub. Only its path is saved in local Git config.")
    choices["ssh:default"] = ("Use default SSH settings", "Remove Chrinux's SSH override. Git will use your normal SSH settings.")
    return choices


# Two pixels per terminal cell keep the wordmark square beside the dog.
WORDMARK = (
    "▄█▀▀▀ █   █ █▀▀▀▄ ▀█▀ █▄  █ █   █ █   █",
    "█     █▄▄▄█ █▄▄▄▀  █  █▀█ █ █   █  ▀▄▀",
    "█▄    █   █ █ ▀▄   █  █ ▀██ █   █ ▄▀ ▀▄",
    " ▀▀▀▀ ▀   ▀ ▀   ▀ ▀▀▀ ▀   ▀  ▀▀▀  ▀   ▀",
)

# Two rows per terminal cell. Chestnut curls frame a honey-colored face.
SPANIEL = (
    "            rrrrrrrrr",
    "         rrwwwwwwwwwwww",
    "       rrwwccchhhhhhccwww",
    "      rrwchggggggggggghcww",
    "     rrwhgggaaaaaaaggggghww",
    "    rrwhgaaaaabbbbaaaaaaghww",
    "   rrwgaabbbaaaaaaaabbbbagww",
    "  rrwgabbbbaaaaaaabonnnnogcww",
    " rrwcabnnnnobaagggaonwnnnbgww",
    "rrwwgonwnnnobghhhhhbnnnnnbaww",
    "rwwcaoonnnnbgghgggghbsnssgaaww",
    "wwcbagbsnssggghccccchgggabaoww",
    "wcobabaggaghhsssssnnssggaboaoww",
    "wobabbobgghsnnnnnnnnnnsgaoboabw",
    "obbaabbaggsnnnnnnnnnnnnsabbbaao",
    "obbabboggsnnnkkknnnkkknngobbabo",
    "obaabbbggsnnkkkknnnkkknngobabbo",
    "obaobbbaghnsnnnnknnnnnsgaobabbo",
    "obaobbaggghsnnnnknnnnshgabobbao",
    "obbabbaggghhhssskssshgggboababo",
    "obbaaobbaggggggbkbaagggaobbabao",
    "obbaabobbggaabbkkkbbaaggbobaabo",
    "oababboobbaagghhhhhggaabbobbaao",
    " obboabboobbbaaaaaaabbboobabbo",
)

SPANIEL_FACE = (
    "        rrrwwww",
    "     rwwwhhhhccwww",
    "   rrwhgaaaaaaaagcww",
    "  rrwgaabbaaaabbbaahww",
    " rrwabonnoagaonwnnbaghw",
    " rwagonwnnahhgbnnsbaabw",
    "rwbaabssaghhhssshggaobaww",
    "wobaobaghssnnnnnnsgaobabw",
    "obabbagsnnnnnnnnnnngaobbo",
    "obabobgsnkknnnnkknsgaobbo",
    "obaobbagnnnnnnnnnngaobabo",
    "obaobbaghhsnnnsshhgaobabo",
    "obbaobbagggbkbbgggaboabbo",
    " obbaboobbbbbbabbboobabo",
)

# Each pixel or menu role has a 256-color shade and a basic terminal fallback.
PALETTE = {
    " ": (-1, -1), "o": (52, 0), "b": (95, 1), "a": (130, 3),
    "g": (173, 3), "h": (180, 7), "c": (223, 7), "w": (231, 7),
    "n": (235, 0), "k": (232, 0), "s": (241, 4), "r": (160, 1),
    "honey": (222, 3), "mint": (121, 2), "lilac": (183, 5),
    "cream": (230, 7), "peach": (216, 3), "ink": (235, 0),
}


def terminal_palette(color):
    """Allocate only the color pairs used by this terminal and sprite."""
    pairs = {}

    def style(foreground, background=" "):
        if not color:
            return curses.A_REVERSE if background != " " else 0
        shade = 0 if curses.COLORS >= 256 else 1
        pair = PALETTE[foreground][shade], PALETTE[background][shade]
        if pair not in pairs:
            number = len(pairs) + 1
            curses.init_pair(number, *pair)
            pairs[pair] = curses.color_pair(number)
        return pairs[pair]

    return style


def mascot(screen, top, left, sprite, style, color):
    """Use the foreground for the upper pixel and the background for the lower."""
    if "UTF" not in str(screen.encoding).upper():
        screen.addstr(top + 2, left, "U^ o w o ^U", style("honey"))
        return
    for row in range(0, len(sprite), 2):
        upper, lower = sprite[row:row + 2]
        for column, (a, b) in enumerate(zip(upper.ljust(31), lower.ljust(31))):
            if a == b == " ":
                continue
            if not color:
                char = (" ", "▄", "▀", "█")[2 * (a in "ahgcwr") + (b in "ahgcwr")]
                paint = 0
            elif a == " ":
                char, paint = "▄", style(b)
            elif b == " " or a == b:
                char, paint = ("▀" if b == " " else "█"), style(a)
            else:
                char, paint = "▀", style(a, b)
            screen.addstr(top + row // 2, left + column, char, paint)


def menu(screen, resume=None, notice=""):
    setup_keyboard()
    color = curses.has_colors() and not os.getenv("NO_COLOR")
    if color:
        curses.start_color()
        curses.use_default_colors()
    style = terminal_palette(color)
    highlight = style("ink", "honey") | curses.A_BOLD
    accent = style("mint") | curses.A_BOLD
    lilac = style("lilac") | curses.A_BOLD


    options = prompts if resume else dashboard
    bindings = screenshot_bindings()
    screenshot_status = "GNOME only"
    if bindings is not None:
        screenshot_status = "Enabled" if has_shortcut(bindings) else "Enable"
    installed = {
        "commands": (root / "bin/chrinux-setup").exists(),
        "ponytail": any((base / "plugins/cache/ponytail/ponytail").exists() for base in (codex, claude)),
        "vscode": shutil.which("code"),
        "chrome": shutil.which("google-chrome-stable") or shutil.which("google-chrome"),
        "memory": shutil.which("codebase-memory-mcp"),
    }
    installed["zsh"] = (root / "zsh/current/terminal.zsh").is_file()
    selected = set() if installed["commands"] else {"commands"}
    initial_prompts = prompt_choices()
    enabled = initial_prompts.copy()
    cursor = list(prompts).index(resume) if resume else 0
    while True:
        checklist = options is tools
        keys = list(options)
        screen.erase()
        height, width = screen.getmaxyx()
        content_width = min(74, max(50, width - 6))
        left = max(0, (width - content_width) // 2)
        # Keep the header and keyboard hints visible while long menus scroll.
        available = height - min(len(keys), 12) - 2
        sprite = SPANIEL if available >= len(SPANIEL) // 2 else SPANIEL_FACE
        first_row = min(available, len(sprite) // 2 + 1)
        footer = min(first_row + 12, height - 2)
        top = max(0, (height - footer - 3) // 2)

        def line(row, text, style=0):
            if row + top < height and width > left + 1:
                screen.addnstr(top + row, left, text, width - left - 1, style)

        if height < 21 or width < 50:
            line(0, "Resize to 50 x 21 or press q to quit.")
            if screen.getch() in (27, ord("q")):
                return set()
            continue
        sprite_left = content_width - max(map(len, sprite))
        mascot(screen, top, left + sprite_left, sprite, style, color)
        title = "Chris + Linux"
        if checklist:
            title = "Setup tools"
        elif options is prompts:
            title = "Prompts"
        elif options is assistants:
            title = dashboard["assistants"][0]
        elif options is not dashboard:
            title = "GitHub SSH key"
        description = options[keys[cursor]][1]
        if keys[cursor] == "screenshot" and screenshot_status == "Enabled":
            description = "Shift+Win+S already opens the GNOME screenshot picker on this machine."
        if keys[cursor] == "screenshot" and bindings is None:
            description = "This shortcut needs a GNOME desktop session with the screenshot picker."
        details = textwrap.wrap(description, sprite_left - 2)
        # Reserve the description and counter before choosing the larger title.
        room = first_row - len(details) - 1
        if sprite_left >= len(WORDMARK[0]) + 2 and room >= 5 and "UTF" in str(screen.encoding).upper():
            for row, pixels in enumerate(WORDMARK):
                line(row, " " + pixels, style("honey" if row < 2 else "peach") | curses.A_BOLD)
            line(4, " " + title, lilac)
            start = min(6, room)
        else:
            line(0, " CHRINUX SETUP", style("honey") | curses.A_BOLD)
            line(1, " " + title, lilac)
            start = min(3, room)
        for index, detail in enumerate(details):
            line(start + index, " " + detail, style("cream"))
        status = f"Tools {len(selected)}  Prompts {len(enabled)}" if checklist else f"{cursor + 1} of {len(keys)}"
        if options is prompts:
            status = notice or "Enter sync + edit   D view diff"
        line(first_row - 1, " " + status, style("honey"))
        visible = min(12, height - first_row - 2)
        first = max(0, cursor - visible + 1)
        for index, tool in enumerate(keys[first:first + visible], first):
            name = options[tool][0]
            if not checklist:
                line(index - first + first_row, f" {'>' if cursor == index else ' '} {name:<{content_width - 4}}", highlight if cursor == index else style("cream"))
                continue
            action = "Detected" if installed.get(tool, shutil.which(tool)) else "Install"
            if tool == "zsh" and installed[tool]:
                action = "Refresh"
            if tool == "commands" and installed[tool]:
                action = "Add missing"
            checked = tool in selected or tool in enabled
            if tool in prompt_names:
                action = "On" if checked else "Off"
            mark = "x" if checked else " "
            pointer = ">" if cursor == index else " "
            row = index - first + first_row
            if tool == "screenshot":
                action = screenshot_status
            line(row, f"{pointer} [{mark}] {name:<{content_width - 20}} {action:12}",
                 highlight if cursor == index else style("cream"))
            if cursor != index:
                screen.addstr(top + row, left + content_width - 13, action, style("mint" if checked else "peach"))
        line(footer, " p Prompts   s SSH key   v Status   ? Help" if options is dashboard else
             " u Install missing + updates  v Status  Esc Back" if checklist else " Esc Back to home   v Status   ? Help", accent)
        line(footer + 1, " Up/Down move   Enter choose   q quit" if not checklist else
             " Up/Down move   Space toggle   Enter run   q quit", lilac)
        key = screen.getch()
        if key == ord("q") or (key == 27 and options is dashboard):
            return set()
        batch = (checklist or options is dashboard) and key in (ord("u"), ord("U"))
        if batch or key in (ord("v"), ord("V")) or (
            key in (10, 13, curses.KEY_ENTER) and keys[cursor] == "status"
        ):
            screen.erase()
            line(1, " Checking installations and latest versions...", accent)
            screen.refresh()
            report, plan = status_report(screenshot_status)
            screen.erase()
            screen.refresh()
            if not batch:
                panel(screen, "Installation status", report, status=True)
            elif not plan:
                panel(screen, "No automatic updates", "No missing tools or confirmed updates found. Press V to review unknown versions and other checks.")
            else:
                # The scan is independent of manual selections and never enables optional prompts.
                details = ["Includes optional software. Installers may change settings and require sudo."]
                if "commands" in plan:
                    details.append("Refresh the managed command bundle and tldr. Keep external commands.")
                if "apply-ai" in plan:
                    details.append("Replacing the ai prompt requires separate confirmation.")
                for reasons in plan.values():
                    details.extend("- " + reason for reason in reasons)
                if panel(screen, "Install and update", "\n".join(details), confirm=True):
                    return set(plan) | {"batch"} | (initial_prompts if "configure" in plan else set())
            screen.clear()
            continue
        if key in (ord("?"), ord("h")) or (
            key in (10, 13, curses.KEY_ENTER) and keys[cursor] == "docs"
        ):
            guide = (repo / "README.md").read_text()
            guide = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", guide)
            guide = re.sub(r"(?m)^(?:~~~.*|\|[ |:-]+\|)$", "", guide)
            panel(screen, "Chrinux guide", guide.replace("**", "").replace("`", ""))
            screen.clear()
            continue
        if options is prompts and key in (ord("d"), ord("D")):
            name = prompts[keys[cursor]][0]
            try:
                changes = file_diff(name) or f"No changes to {name}."
            except (OSError, UnicodeError, subprocess.CalledProcessError):
                changes = "Could not read the diff. Check your local Git checkout."
            if any(ord(char) < 32 and char not in "\n\t" for char in changes):
                changes = "Control characters in diff. Review the file locally."
            panel(screen, name + " diff", changes, diff=True)
            screen.clear()
            continue
        if key == 27:
            options, cursor = dashboard, 0
        elif key in (ord("s"), ord("S")):
            options, cursor = ssh_choices(), 0
        elif key in (ord("p"), ord("P")):
            options, cursor = (dashboard if options is prompts else prompts), 0
        elif key in (curses.KEY_HOME, curses.KEY_END):
            cursor = 0 if key == curses.KEY_HOME else len(keys) - 1
        elif key in (curses.KEY_UP, ord("k"), curses.KEY_DOWN, ord("j")):
            cursor = (cursor + (-1 if key in (curses.KEY_UP, ord("k")) else 1)) % len(keys)
        elif key == ord(" ") and checklist:
            tool = keys[cursor]
            target = enabled if tool in prompt_names else selected
            target.symmetric_difference_update({tool})
        elif key in (10, 13, curses.KEY_ENTER):
            if checklist:
                # Turning off the last prompt must never run the highlighted installer.
                if not selected and enabled == initial_prompts and keys[cursor] not in prompt_names:
                    selected.add(keys[cursor])
                return selected | enabled | {"configure"}
            choice = keys[cursor]
            if choice == "ssh":
                options, cursor = ssh_choices(), 0
            elif choice == "keep":
                options, cursor = dashboard, 0
            elif choice in submenus:
                options, cursor = submenus[choice], 0
            else:
                return choice


def run(*args):
    subprocess.run(args, cwd=repo, check=True)


def ponytail():
    agents = [name for name in ("codex", "claude") if shutil.which(name)]
    if not agents:
        raise RuntimeError("Install Codex or Claude Code first.")
    for agent in agents:
        marketplace = [agent, "plugin", "marketplace"]
        listing = subprocess.check_output([*marketplace, "list"], text=True)
        if "ponytail" in listing.lower():
            run(*marketplace, "upgrade" if agent == "codex" else "update", "ponytail")
        else:
            run(*marketplace, "add", "DietrichGebert/ponytail")
        if agent == "codex":
            run(agent, "plugin", "add", plugin)
            print("Review Ponytail hooks in Codex /hooks before starting a new thread.")
        else:
            plugins = subprocess.check_output(["claude", "plugin", "list"], text=True)
            run(agent, "plugin", "update" if plugin in plugins else "install", plugin)


def offer_default_zsh():
    """Only change the login shell after the toolkit passes its startup checks."""
    current = pwd.getpwuid(os.getuid()).pw_shell
    if Path(current).name == "zsh":
        print("Zsh is already your login shell.")
        return
    allowed = Path("/etc/shells").read_text().splitlines()
    target = next((path for path in (shutil.which("zsh"), "/usr/bin/zsh", "/bin/zsh")
                   if path in allowed and os.access(path, os.X_OK)), None)
    if not target or not shutil.which("chsh"):
        print("Zsh is ready. Changing the login shell requires chsh and an entry in /etc/shells.")
        return
    if confirm("Make Zsh your default shell?", f"Change your login shell from {current} to {target} with chsh. This may ask for your password and takes effect on your next login. No keeps your current shell."):
        run("chsh", "-s", target)


def install(tool):
    if tool == "commands":
        overwrite = confirm("Overwrite existing commands?",
                            "Yes refreshes all Chrinux commands and tldr. Matching aliases and functions will be overridden in new shells.\n\nNo installs only missing commands and keeps existing names.")
        args = ["--overwrite"] if overwrite else []
        run(repo / "install.sh", *args)
    elif tool == "zsh":
        if confirm("Install or update the Zsh toolkit?", (
            "Update Zsh and terminal tools through your package manager. A Homebrew login Zsh is updated through Brew too. This may ask for your password.\n\n"
            "Install fzf, zoxide, ripgrep, fd, bat, tmux and, where available, eza and btop. Download and load three GitHub plugins for fuzzy Tab completion, suggestions and syntax highlighting.\n\n"
            "Back up .zshrc and add a startup hook. Keep your theme and aliases. Install missing Chrinux commands on a new machine. Changing your login shell is a separate choice."
        )):
            run("bash", "setup-zsh.sh")
            offer_default_zsh()
    elif tool == "ponytail":
        run("bash", "dependencies.sh", "agents")
        ponytail()
    elif tool == "ast-grep":
        run("bash", "install-python-tool.sh", "ast-grep")
    elif tool == "screenshot":
        enable_screenshot()
    else:
        run("bash", "dependencies.sh", tool)


def main():
    if len(sys.argv) > 1 or not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Usage: chrinux | chrinux prompt [workflow|mine|ai|apply|apply-ai|pull|push|push-workflow|push-ai] | chrinux project")
        return 0 if sys.argv[1:] == ["--help"] else 2
    local_bin = str(prefix / "bin")
    original_path = os.environ["PATH"]
    os.environ["CHRINUX_MENU"] = "yes"
    resume, notice = None, ""
    while True:
        selected = curses.wrapper(menu, resume, notice)
        resume, notice = None, ""
        if not selected:
            return 0
        if isinstance(selected, str) and selected in assistants:
            # Curses has released the terminal. Give the CLI the checkout and its normal permissions.
            name = assistants[selected][0]
            try:
                run(selected)
            except FileNotFoundError:
                curses.wrapper(panel, f"{name} unavailable", f"Select {tools[selected][0]} under Install or update tools, then try again.")
            except (OSError, subprocess.CalledProcessError) as error:
                curses.wrapper(panel, f"{name} stopped", str(error))
            except KeyboardInterrupt:
                pass
            continue
        if selected in ("mine", "ai"):
            resume = selected
            try:
                edit_shared(personal if selected == "mine" else ai_template)
                notice = "In sync with GitHub   D view diff"
            except SystemExit as error:
                curses.wrapper(panel, "Prompt sync stopped", str(error))
            except (OSError, subprocess.SubprocessError, UnicodeError):
                curses.wrapper(panel, "Prompt sync stopped", "Check GitHub access, Git status and local files. Saved edits stay local if the push failed.")
            continue
        os.environ["PATH"] = local_bin + ":" + original_path
        result = run_selection(selected, local_bin, original_path)
        os.environ["PATH"] = original_path
        if selected == "update" and result == 0:
            # Replace this process so updated Python modules and menus load together.
            os.execv(repo / "chrinux-setup", [str(repo / "chrinux-setup")])
        if selected == "ai-model" and result == 0:
            continue
        if input("\nEnter: back to menu    q: quit  ").strip().lower() == "q":
            return result


def run_selection(selected, local_bin, original_path):
    if isinstance(selected, str):
        if selected == "ai-model":
            return subprocess.call([repo / "commands/ai", "--choose-model"])
        # Preserve the caller's working directory for project detection.
        return subprocess.call([repo / "setup-agents.sh", selected])
    failures = []
    for package in sorted(selected & {"nano", "tldr", "tldr-hs"}):
        try:
            run("bash", "dependencies.sh", package)
        except (OSError, subprocess.CalledProcessError):
            failures.append(package)
    for tool, (name, _) in tools.items():
        if tool in prompt_names or tool not in selected:
            continue
        if "batch" not in selected and tool in {"vscode", "chrome", "codex", "claude", "ollama", "rtk", "memory", "gitleaks", "ponytail", "ast-grep"}:
            if not confirm(f"Install or update {name}?", tools[tool][1] + " This can replace the installed version and change local configuration."):
                continue
        print(f"\n> {name}", flush=True)
        try:
            if tool == "commands" and "batch" in selected:
                run(repo / "install.sh", "--update")
            else:
                install(tool)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            failures.append(name)
            print(f"Failed to set up {name} — {error}", file=sys.stderr)
    if "apply-ai" in selected and subprocess.call([repo / "setup-agents.sh", "apply-ai"]):
        failures.append("ai prompt")
    if "batch" not in selected and "commands" in selected and tools["commands"][0] not in failures and (root / "bin/ai").is_file():
        if confirm("Choose the local AI model?", "List installed Ollama models and select a default for ai. No keeps your current setting. You can also choose later from the home menu."):
            if subprocess.call([repo / "commands/ai", "--choose-model"]):
                failures.append("Choose local AI model")
    if "configure" in selected:
        enabled = sorted(selected & prompt_names.keys())
        if subprocess.call([repo / "setup-agents.sh", "configure", *enabled]):
            failures.append("Prompts")
    if selected & {"codex", "claude", "rtk", "memory", "gitleaks", "ast-grep", "vscode"} and local_bin not in original_path.split(":"):
        print('Add this to your shell startup file: export PATH="$HOME/.local/bin:$PATH"')
    if "commands" in selected and not shutil.which("code"):
        print("Select Visual Studio Code in chrinux-setup before using openrepo.")
    if failures:
        print("Retry these selections: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("\nSetup complete. Open a new terminal.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)
