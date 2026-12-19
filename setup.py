#!/usr/bin/env python3
"""Interactive Linux command and agent setup."""
import curses
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

repo = Path(__file__).resolve().parent
home = Path.home()
prefix = home / ".local"
root = prefix / "share/linux-custom-commands"
codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
plugin = "ponytail@ponytail"
tools = {
    "commands": ("Commands + tldr + Nano", "Install missing utilities and link chrinux-setup."),
    "overwrite": ("Overwrite conflicts", "Refresh all suite commands and override aliases."),
    "vscode": ("Visual Studio Code", "Latest stable editor for openrepo. Asks first."),
    "ollama": ("Ollama", "Local model runtime. Pick your model later in ai."),
    "codex": ("Codex CLI", "Latest official Codex release. Asks first."),
    "claude": ("Claude Code", "Latest official Claude Code release. Asks first."),
    "agents": ("Install shared prompt", "Apply to Codex and Claude Code in all projects."),
    "rtk": ("RTK", "Compress output. Choose agents in RTK setup."),
    "ponytail": ("Ponytail", "Add the plugin to installed agent CLIs."),
    "memory": ("Codebase Memory MCP", "Install local code indexing and agent hooks."),
    "ast-grep": ("ast-grep", "Search code by syntax using the ast-grep CLI."),
}
prompts = {
    "edit": ("Edit private additions", "Local only. Save in Nano to refresh both agents."),
    "--shared": ("Edit shared PROMPT.md", "Tracked by Git. Save locally before publishing."),
    "apply": ("Apply global instructions", "Refresh both agents on this machine."),
    "pull": ("Pull shared updates", "Fast-forward Chrinux and refresh both agents."),
    "push": ("Review and push shared edits", "Review the shared diff and confirm publication."),
    "project": ("Adapt current project", "Preview guidance for the current Git project."),
}


dashboard = {
    "tools": ("Install or update tools", "Choose commands, editors and agent integrations."),
    "apply": ("Install shared prompt", "Apply to Codex and Claude Code in all projects."),
    "update": ("Update Chrinux", "Pull main and refresh managed commands."),
    "prompts": ("Agent prompts", "Edit private or shared rules and sync agents."),
    "project": ("Adapt current project", "Preview guidance for the current Git project."),
    "ssh": ("Choose GitHub SSH key", "Select an existing key for this checkout only."),
    "push": ("Publish shared prompt", "Review PROMPT.md before pushing to GitHub."),
    "publish-command": ("Publish a command", "Review one executable from commands/ and push."),
}


def ssh_choices():
    """Only show public key filenames. SSH handles the private key."""
    choices = {"keep": ("Keep current settings", "Return without changing Git configuration.")}
    for path in sorted((home / ".ssh").glob("*.pub")):
        if path.is_file() and re.fullmatch(r"[\w.-]+\.pub", path.name) and not path.name.endswith("-cert.pub"):
            choices["ssh:" + path.name] = (path.name, "Test this identity for Chrinux before saving.")
    choices["ssh:default"] = ("Use default SSH settings", "Remove this checkout's SSH command override.")
    return choices


# Two pixel rows fit in each terminal cell. Dots are white, hashes are black.
SPANIEL = (
    "          .........",
    "        .............",
    "      .................",
    "     ...................",
    "    ...##...........##...",
    "    ..####.........####..",
    "   ..##.##.........#.###..",
    "  ..######.........######..",
    "  .##.###...........###.##.",
    " .###..#....#####....#..###.",
    " .##.#....#..######....#.##.",
    " .##.#...###########...#.##.",
    ".##..#...###########...#..##.",
    ".##.##...#.#######.#...##.##.",
    ".##.##....#########....##.##.",
    ".#.###.....#######.....###.#.",
    ".#.###.......###.......###.#.",
    " .#.##...#....#....#...##.#.",
    ".##.##.....#..#..#.....##.##.",
    ".##.###.....#####.....###.##.",
    " .##.###..##.....##..###.##.",
    " .#..####...........####..#.",
    "  ..##.###.........###.##..",
    "   ...#..###########..#...",
)

SPANIEL_FACE = (
    "        .........",
    "      .............",
    "    .................",
    "   ..###.........###..",
    "  ..##.##.......##.##..",
    " .#.#####.......#####.#.",
    " .##.##...#####...##.##.",
    ".##.#...##.###.##...#.##.",
    ".#.##...#########...##.#.",
    ".#.##....#######....##.#.",
    ".#.##......###......##.#.",
    " .#.##......#......##.#.",
    " .##.##..###.###..##.##.",
    "  ...#.#.........#.#...",
)


def mascot(screen, top, left, sprite, color):
    """Combine pairs of pixels into half-block characters for a square pixel grid."""
    if "UTF" not in str(screen.encoding).upper():
        screen.addstr(top + 2, left, r"U^ o w o ^U")
        return
    for row in range(0, len(sprite), 2):
        upper, lower = sprite[row:row + 2]
        for column, (a, b) in enumerate(zip(upper.ljust(30), lower.ljust(30))):
            if a == b == " ":
                continue
            if color and {a, b} == {"#", "."}:
                char, style = ("▀" if a == "#" else "▄"), curses.color_pair(5)
            else:
                pixel = "#" if color and "#" in (a, b) else "."
                char = (" ", "▄", "▀", "█")[2 * (a == pixel) + (b == pixel)]
                style = curses.color_pair(4 if pixel == "#" else 3) if color else 0
            screen.addstr(top + row // 2, left + column, char, style)


def menu(screen):
    curses.curs_set(0)
    highlight = curses.A_REVERSE
    accent = curses.A_BOLD
    pink = curses.A_BOLD
    color = curses.has_colors() and not os.getenv("NO_COLOR")
    if color:
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_CYAN, -1)
        curses.init_pair(2, curses.COLOR_MAGENTA, -1)
        curses.init_pair(3, curses.COLOR_WHITE, -1)
        curses.init_pair(4, curses.COLOR_BLACK, -1)
        curses.init_pair(5, curses.COLOR_BLACK, curses.COLOR_WHITE)
        accent |= curses.color_pair(1)
        pink |= curses.color_pair(2)

    options = dashboard
    installed = {
        "commands": (root / "bin/chrinux-setup").exists(),
        "agents": any((codex / name).is_file() and "linux-custom-commands" in (codex / name).read_text()
                      for name in ("AGENTS.md", "AGENTS.override.md")),
        "ponytail": any((base / "plugins/cache/ponytail/ponytail").exists() for base in (codex, claude)),
        "vscode": shutil.which("code"),
        "memory": shutil.which("codebase-memory-mcp"),
    }
    selected = set() if installed["commands"] else {"commands"}
    cursor = 0
    while True:
        checklist = options is tools
        keys = list(options)
        screen.erase()
        height, width = screen.getmaxyx()
        left = max(0, (width - 50) // 2)
        # Reserve one row per visible choice and three for the keyboard hints.
        available = height - min(len(keys), 11) - 3
        sprite = SPANIEL if available >= len(SPANIEL) // 2 else SPANIEL_FACE
        first_row = min(available, len(sprite) // 2 + 1)
        footer = min(first_row + 11, height - 3)
        top = max(0, (height - footer - 4) // 2)

        def line(row, text, style=0):
            if row + top < height and width > left + 1:
                screen.addnstr(top + row, left, text, width - left - 1, style)

        if height < 21 or width < 50:
            line(0, "Resize to 50 x 21 or press q to quit.")
            if screen.getch() in (27, ord("q")):
                return set()
            continue
        mascot(screen, top, left + (19 if sprite is SPANIEL else 21), sprite, color)
        line(1, "  CHRINUX SETUP", accent)
        title = "Chris + Linux"
        if checklist:
            title = "Setup tools"
        elif options is prompts:
            title = "Agent prompts"
        elif options is not dashboard:
            title = "GitHub SSH key"
        line(2, "  " + title, pink)
        status = f"{len(selected)} selected" if checklist else "Choose one"
        line(4, "  " + status, accent)
        first = max(0, cursor - 10)
        for index, tool in enumerate(keys[first:first + 11], first):
            name = options[tool][0]
            if not checklist:
                line(index - first + first_row, f" {'>' if cursor == index else ' '} {name:40}", highlight if cursor == index else 0)
                continue
            action = "Update" if installed.get(tool, shutil.which(tool)) else "Install"
            if tool == "commands" and installed[tool]:
                action = "Add missing"
            if tool == "overwrite":
                action = "Optional"
            mark = "x" if tool in selected else " "
            pointer = ">" if cursor == index else " "
            line(index + first_row, f"{pointer} [{mark}] {name:27} {action:12}",
                 highlight if cursor == index else 0)
        line(footer, options[keys[cursor]][1], accent)
        line(footer + 1, " p Agent prompts   s SSH key" if options is dashboard else " Esc Back to home", accent)
        line(footer + 2, " Up/Down move   Enter choose   q quit" if not checklist else
             " Up/Down move   Space toggle   Enter run   q quit", pink)
        key = screen.getch()
        if key == ord("q") or (key == 27 and options is dashboard):
            return set()
        if key == 27:
            options, cursor = dashboard, 0
        elif key in (ord("s"), ord("S")):
            options, cursor = ssh_choices(), 0
        elif key in (ord("p"), ord("P")):
            options, cursor = (dashboard if options is prompts else prompts), 0
        elif key in (curses.KEY_UP, ord("k"), curses.KEY_DOWN, ord("j")):
            cursor = (cursor + (-1 if key in (curses.KEY_UP, ord("k")) else 1)) % len(keys)
        elif key == ord(" ") and checklist:
            tool = keys[cursor]
            selected.symmetric_difference_update({tool})
            if tool == "overwrite" and tool in selected:
                selected.add("commands")
            if tool == "commands" and tool not in selected:
                selected.discard("overwrite")
        elif key in (10, 13, curses.KEY_ENTER):
            if checklist:
                if keys[cursor] == "agents":
                    selected.add("agents")
                return selected
            choice = keys[cursor]
            if choice == "ssh":
                options, cursor = ssh_choices(), 0
            elif choice == "keep":
                options, cursor = dashboard, 0
            elif choice in ("tools", "prompts"):
                options, cursor = (tools if choice == "tools" else prompts), 0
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


def install(tool, selected):
    if tool == "commands":
        args = ["--overwrite"] if "overwrite" in selected else []
        run(repo / "install.sh", *args)
    elif tool == "agents":
        run(repo / "setup-agents.sh")
    elif tool == "ponytail":
        run("bash", "dependencies.sh", "agents")
        ponytail()
    elif tool == "ast-grep":
        run("bash", "install-python-tool.sh", "ast-grep")
    else:
        run("bash", "dependencies.sh", tool)


def confirm_prompt():
    print("The shared prompt and private additions apply to all projects in new sessions.")
    return input("Install or update the shared prompt for Codex and Claude Code? [y/N] ").strip().lower() == "y"


def main():
    if len(sys.argv) > 1 or not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Usage: chrinux | chrinux prompt [--shared|apply|pull|push] | chrinux project")
        return 0 if sys.argv[1:] == ["--help"] else 2
    local_bin = str(prefix / "bin")
    original_path = os.environ["PATH"]
    os.environ["PATH"] = local_bin + ":" + original_path
    os.environ["CHRINUX_MENU"] = "yes"
    selected = curses.wrapper(menu)
    if isinstance(selected, str):
        if selected == "apply" and not confirm_prompt():
            return 0
        # Preserve the caller's working directory for project detection.
        return subprocess.call([repo / "setup-agents.sh", selected])
    if not selected:
        print("No changes selected.")
        return 0
    if selected & {"commands", "agents"}:
        if confirm_prompt():
            selected.add("agents")
        else:
            selected.discard("agents")
    failures = []
    for tool, (name, _) in tools.items():
        if tool not in selected or tool == "overwrite":
            continue
        if tool in {"vscode", "codex", "claude"}:
            if input(f"Install or update {name} to the latest release? [y/N] ").lower() != "y":
                continue
        print(f"\n> {name}", flush=True)
        try:
            install(tool, selected)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            failures.append(name)
            print(f"Failed to set up {name} — {error}", file=sys.stderr)
    if selected & {"codex", "claude", "rtk", "memory", "ast-grep", "vscode"} and local_bin not in original_path.split(":"):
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
