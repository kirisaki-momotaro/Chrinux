#!/usr/bin/env python3
"""Interactive Linux command and agent setup."""
import curses
import os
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
    "agents": ("Global agent instructions", "Apply preferences to Codex and Claude Code."),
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


def menu(screen):
    curses.curs_set(0)
    highlight = curses.A_REVERSE
    accent = curses.A_BOLD
    pink = curses.A_BOLD
    if curses.has_colors() and not os.getenv("NO_COLOR"):
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_CYAN, -1)
        curses.init_pair(2, curses.COLOR_MAGENTA, -1)
        accent |= curses.color_pair(1)
        pink |= curses.color_pair(2)

    prompt_page = False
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
        options = prompts if prompt_page else tools
        keys = list(options)
        screen.erase()
        height, width = screen.getmaxyx()
        left = max(0, (width - 62) // 2)
        top = max(0, (height - 22) // 2)

        def line(row, text, style=0):
            if row + top < height and width > left + 1:
                screen.addnstr(top + row, left, text, width - left - 1, style)

        if height < 21 or width < 50:
            line(0, "Resize to 50 x 21 or press q to quit.")
            if screen.getch() in (27, ord("q")):
                return set()
            continue
        line(0, r"    /\_/\        CHRINUX SETUP           .--.", accent)
        title = "Agent prompts" if prompt_page else "Chris + Linux"
        line(1, f"   ( o.o )       {title}          |o_o |", pink)
        status = "Choose one" if prompt_page else f"{len(selected)} selected"
        line(2, f"    > ^ <        {status:23}" + r"/|:_/ |", accent)
        line(3, r"                                       (_/  \_)", pink)
        for index, tool in enumerate(keys):
            name = options[tool][0]
            if prompt_page:
                line(index + 5, f"  {name:36}", highlight if cursor == index else 0)
                continue
            action = "Update" if installed.get(tool, shutil.which(tool)) else "Install"
            if tool == "commands" and installed[tool]:
                action = "Add missing"
            if tool == "overwrite":
                action = "Optional"
            mark = "x" if tool in selected else " "
            pointer = ">" if cursor == index else " "
            line(index + 5, f"{pointer} [{mark}] {name:27} {action:12}",
                 highlight if cursor == index else 0)
        line(17, options[keys[cursor]][1], accent)
        line(18, " p Back to setup" if prompt_page else " p Agent prompts  (edit, sync, adapt project)", accent)
        line(19, " Up/Down move   Enter choose   q quit" if prompt_page else
             " Up/Down move   Space toggle   Enter run   q quit", pink)
        key = screen.getch()
        if key in (ord("q"), 27):
            return set()
        if key in (ord("p"), ord("P")):
            prompt_page = not prompt_page
            cursor = 0
        elif key in (curses.KEY_UP, ord("k"), curses.KEY_DOWN, ord("j")):
            cursor = (cursor + (-1 if key in (curses.KEY_UP, ord("k")) else 1)) % len(keys)
        elif key == ord(" ") and not prompt_page:
            tool = keys[cursor]
            selected.symmetric_difference_update({tool})
            if tool == "overwrite" and tool in selected:
                selected.add("commands")
            if tool == "commands" and tool not in selected:
                selected.discard("overwrite")
        elif key in (10, 13, curses.KEY_ENTER):
            return keys[cursor] if prompt_page else selected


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


def main():
    if len(sys.argv) > 1 or not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Usage: chrinux | chrinux prompt [--shared|apply|pull|push] | chrinux project")
        return 0 if sys.argv[1:] == ["--help"] else 2
    local_bin = str(prefix / "bin")
    original_path = os.environ["PATH"]
    os.environ["PATH"] = local_bin + ":" + original_path
    selected = curses.wrapper(menu)
    if isinstance(selected, str):
        # Preserve the caller's working directory for project detection.
        return subprocess.call([repo / "setup-agents.sh", selected])
    if not selected:
        print("No changes selected.")
        return 0
    os.environ["CHRINUX_MENU"] = "yes"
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
    print("\n(=^.^=)  Setup complete. Open a new terminal.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
