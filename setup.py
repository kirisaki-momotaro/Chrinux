#!/usr/bin/env python3
"""Interactive Linux command and agent setup."""
import ast
import curses
from concurrent.futures import ThreadPoolExecutor, wait
import os
import pwd
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from agent_prompt import ai_template, edit_shared, file_diff, personal, prompt_choices, prompt_names
from security import configure_security, install_learning, learning_status, security_status
from terminal_ui import confirm, panel, setup_keyboard, transfer_scene
from tool_status import mermaid_package, review_skill, status_report, tutorial_installed

repo = Path(__file__).resolve().parent
home = Path.home()
prefix = home / ".local"
root = prefix / "share/linux-custom-commands"
codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
plugin = "ponytail@ponytail"
tools = {
    "commands": ("Commands, fzf, tldr, Nano", "Install commands and Ctrl+R history search for Bash and Zsh."),
    "workflow": (prompt_names["workflow"], "Help agents add commands and update the Chrinux repo with your approval."),
    "mine": (prompt_names["mine"], "Use my coding preferences and adapt explanations to each question."),
    "vscode": ("Visual Studio Code", "Install or update VS Code so openrepo can launch your projects."),
    "zsh": ("Zsh + terminal toolkit", "Update Zsh, fuzzy search, suggestions and colors. Keep your theme."),
    "gitleaks": ("Gitleaks", "Scan staged changes for secrets before committing. No Git hooks are installed."),
    "tutorial": ("Tutorial video tools", "Install Motion Canvas, recording tools and the Codex and Claude video skill."),
    "nvidia": ("NVIDIA drivers", "Install or update Ubuntu's recommended graphics driver for CUDA. Reboot after changes."),
    "yazi": ("Yazi", "Browse files, preview contents and open files in desktop apps."),
    "delta": ("Delta", "Highlight Git diffs. Try git diff | delta. Keep existing Git settings."),
    "lazygit": ("Lazygit", "Review changes and manage Git branches in the terminal."),
    "lazydocker": ("Lazydocker", "Manage containers and logs using an existing Docker installation."),
    "bandwhich": ("Bandwhich", "Inspect network usage by process. Setup grants no capture privileges."),
    "ollama": ("Ollama", "Install Ollama locally. Use Choose local AI model to set the default for ai."),
    "codex": ("Codex CLI", "Install or update the Codex terminal agent using its official installer."),
    "claude": ("Claude Code", "Install or update Claude Code using its official installer."),
    "chrome": ("Google Chrome", "Install or update Chrome Stable system-wide from Google's Linux package."),
    "rtk": ("RTK", "Shorten command output for AI agents. RTK asks which agents to configure."),
    "ponytail": ("Ponytail", "Add or update the plugin that guides Codex and Claude toward simpler code."),
    "memory": ("Codebase Memory MCP", "Set up local code search and auto-index projects on first connection."),
    "learning": ("Learning skills", "Install Playground and Socratic Tutor for Codex and Claude from GitHub."),
    "beautiful-mermaid": ("Beautiful Mermaid", "Install Node.js and npm if needed and a local diagram renderer."),
    "showboat": ("Showboat", "Capture commands and their output in repeatable Markdown examples."),
    "plannotator": ("Plannotator", "Review Git changes in a browser with the CLI and Codex $plannotator-review skill."),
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
security = {
    "osv-scanner": ("OSV-Scanner", "Find dependencies with known vulnerabilities. Supports offline checks."),
    "semgrep": ("Semgrep", "Check source code for insecure patterns. Install in a Python environment."),
    "gitleaks": tools["gitleaks"],
    "security-skills": ("Agent security skills", "Set up five skills and review rules for Codex and Claude."),
    "ponytail": tools["ponytail"],
}
submenus = {"tools": tools, "prompts": prompts, "assistants": assistants, "security": security}


dashboard = {
    "tools": ("Install or update tools", "Press U to review missing tools, updates and prompt changes."),
    "prompts": ("Prompts", "Open the latest prompt from GitHub. Saved edits publish publicly."),
    "security": ("Security", "Set up dependency, code and secret checks plus security skills for agents."),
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
    "wood": (173, 3), "y": (220, 3),
    "m": (205, 5), "p": (51, 6), "v": (63, 4), "f": (198, 5), "u": (141, 5),
    "d": (17, 0), "i": (54, 4), "l": (218, 7), "t": (45, 6),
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
            # Dialogs redefine pairs 58–62. Keep cached menu colors out of that range.
            number = len(pairs) + 1
            if number >= 58:
                number += 5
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
                char = (" ", "▄", "▀", "█")[2 * (a in "ahgcwrmpyfult") + (b in "ahgcwrmpyfult")]
                paint = 0
            elif a == " ":
                char, paint = "▄", style(b)
            elif b == " " or a == b:
                char, paint = ("▀" if b == " " else "█"), style(a)
            else:
                char, paint = "▀", style(a, b)
            screen.addstr(top + row // 2, left + column, char, paint)


def samurai(tick):
    """A ronin on a ridge, backlit by a pink moon. Each character is one pixel."""
    # The right edge catches light from the blade. Dark indigo folds break up the cloak.
    figure = [
        "", "", "", "          vvvp",
        "        vikddkpp", "      vikddkkkddpp",
        "    vikddkkkkkkkddtp", "  vikddkkkkkkkkkkkddtp",
        " vkkkkkkkkkkkkkkkkkkkkt", "        ikkkkkkkp",
        "         ikkkkppk", "        kkkkkkkkt",
        "       tttkkkkkt", "      ivppppppt",
        "     ivkkkkkkkdp", "    ivkkdkkkkkdkt",
        "   ikkkkdkkkkkkdkt", "  ikkkkdkkidkkkddkt",
        " ikkikdkkkffkkkkkkkt", "  kkdkkiikkkkkkkkkk",
        "   kdkkkdkdkkkkk", "  ikkkkdkdkkiikkk",
        " ikkkkdkdkkkkiikkk", "ikkkidkkdkkkkkiikkt",
        "  kkkkkkkk  kkkkkkk", "    kkkk      kkkk",
        "   kkkk        kkk", "  kkkkk        kkkkt",
    ]
    rows = []
    for y in range(30):
        moon = "l" if y < 8 else "m" if y < 14 else "f" if y < 19 else "u"
        pixels = [moon if (x - 23)**2 + (y - 12)**2 < 150 else " " for x in range(47)]
        # Two ridgelines frame the figure. Petals drift behind the blade.
        for x in range(47):
            ridge = 17 + min(abs(x - 5), abs(x - 39)) // 2
            if y >= ridge:
                pixels[x] = "v" if y == ridge else "i"
            if y >= 23 + min(abs(x - 1), abs(x - 46)) // 3:
                pixels[x] = "d"
            if y >= 27 + abs(x - 23) // 7:
                pixels[x] = "k"
        for x in (3, 10, 14, 34, 41, 46):
            if (tick + x * 7) % 26 == y:
                pixels[(x - tick // 2) % 47] = "l"
        if y < len(figure):
            for x, ch in enumerate(figure[y], 11):
                if ch != " ":
                    pixels[x] = ch
        # The free end of the scarf ripples more than the knot at the neck.
        for x in range(2, 19):
            wave = (0, 1, 2, 2, 1, 0, -1, -2, -2, -1)[(x + tick) % 10]
            edge = 12 + round(wave * (19 - x) / 15)
            if y == edge:
                pixels[x] = "p"
            elif y == edge + 1 and x > 5:
                pixels[x] = "v"
        if 9 <= y < 18:
            x = 30 + (18 - y) * 3 // 2
            pixels[x:x+2] = "ww" if (tick + y) % 14 < 2 else "tp"
            if tick + y == 18:
                pixels[x-1:x+3] = "pwwp"
        if y == 18:
            pixels[29:32] = "yky"
        rows.append("".join(pixels))
    return rows


def setup_intro(screen):
    """Finish the animation before handing the terminal to interactive installers."""
    setup_keyboard()
    color = curses.has_colors() and not os.getenv("NO_COLOR")
    if color:
        curses.use_default_colors()
    style = terminal_palette(color)
    screen.timeout(90)
    try:
        for tick in range(14):
            height, width = screen.getmaxyx()
            if height < 18 or width < 47 or "UTF" not in str(screen.encoding).upper():
                break
            screen.erase()
            y = (height - 18) // 2
            mascot(screen, y, (width - 47) // 2, samurai(tick), style, color)
            screen.addstr(y + 15, width // 2 - 10, "侍  /  CHRINUX SETUP", style("p"))
            screen.addstr(y + 17, width // 2 - 15, "Preparing setup...   Esc cancel", style("u"))
            key = screen.getch()
            if key != -1:
                return key not in (27, ord("q"))
        return True
    finally:
        screen.timeout(-1)


def lucky_cat(screen, y, x, tick, style):
    """Reuse the spaniel's pixel renderer for the waving Maneki Neko."""
    eye = "ww" if tick % 18 in (0, 1) else "nn"
    body = [
        "   oo          oo",
        "   owo        owo",
        "   owwoooooooowwo",
        "   owrrwwgggwwrwo",
        "  owwrwwwgggwwrwwo",
        "  owwwwwwwwwwwwwwo",
        f"  oww{eye}wwwwww{eye}wwo",
        "  owwnnwwwwwwnnwwo",
        "  owrrwwwwrwwwrrwo",
        "  owwwwwbwbwbwwwwo",
        "   owwwwwbbbwwwwo",
        "    orrrrrrrrrro",
        "   owwrryyyrrwwwo",
        "  owwwwoyyyowwwwwo",
        "  owwwoyyyyyowwwwo",
        " owwwwoyyyyyowwwwo",
        " owwwwoyyyyyowwwwo",
        "  owwwoyyyyyowwwwo",
        "  owwwwoyyyowwwwwo",
        "  owwwwwooowwwwwo",
        "   ooooooooooooo",
        " rrrrrrrrrrrrrrrrrr",
    ]
    drop = (0, 1, 2, 3, 3, 2, 1, 0)[tick % 8]
    paw = [" ooo ", "owwwo", "obwbo"] + ["owwwo"] * (6 - drop) + ["wwwwo", "wwwo ", "ooo  "]
    for i, pixels in enumerate(paw, 3 + drop):
        body[i] = body[i].ljust(18) + pixels
    mascot(screen, y, x, body, style, True)
    screen.addstr(y + 8, x + 8, "福", style("o", "y"))


def scan_tools(screen, shortcut, batch, style, color):
    """Keep curses on the main thread while V and U run the same read-only scan."""
    scene = "sushi" if batch else "cat"
    message = "Checking for missing tools and updates..." if batch else "Checking installations and versions..."
    colors = ("cream", "cream", "peach", "lilac", "honey", "cream", "mint")
    with ThreadPoolExecutor(max_workers=1) as pool:
        report = pool.submit(status_report, shortcut)
        tick = 0
        while True:
            height, width = screen.getmaxyx()
            screen.erase()
            if height >= 12 and width >= 46 and "UTF" in str(screen.encoding).upper():
                title, art = transfer_scene(scene, tick)
                portrait = not batch and color and height >= 16
                y = height // 2 - (7 if portrait else 5)
                screen.addstr(y, (width - len(title) - (2 if batch else 3)) // 2, title, style("honey"))
                if portrait:
                    lucky_cat(screen, y + 2, width // 2 - 11, tick, style)
                else:
                    for i, row in enumerate(art):
                        screen.addstr(y + i + 2, (width - len(row)) // 2, row, style(colors[i]))
                screen.addstr(y + (14 if portrait else 10), (width - len(message)) // 2, message, style("mint"))
            elif width > 1:
                screen.addnstr(0, 0, message, width - 1)
            screen.refresh()
            if wait([report], timeout=0.14).done:
                return report.result()
            tick += 1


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
        "tutorial": tutorial_installed(),
        "nvidia": shutil.which("nvidia-smi"),
        "memory": shutil.which("codebase-memory-mcp"),
        "learning": learning_status() in ("Enabled", "Personal skills"),
        "beautiful-mermaid": mermaid_package.is_file(),
        "plannotator": shutil.which("plannotator") and review_skill.is_file(),
    }
    installed["zsh"] = (root / "zsh/current/terminal.zsh").is_file()
    rules_state = security_status()
    security_selection = set()
    selected = set() if installed["commands"] else {"commands"}
    initial_prompts = prompt_choices()
    enabled = initial_prompts.copy()
    cursor = list(prompts).index(resume) if resume else 0
    previous_tip = None
    while True:
        checklist = options is tools or options is security
        keys = list(options)
        screen.erase()
        height, width = screen.getmaxyx()
        content_width = min(74, max(50, width - 6))
        left = max(0, (width - content_width) // 2)
        # Keep the header and keyboard hints visible while long menus scroll.
        available = height - min(len(keys), 12) - 2
        sprite = SPANIEL if height > 21 and available >= len(SPANIEL) // 2 else SPANIEL_FACE
        first_row = max(9, len(sprite) // 2 + 1)
        visible = min(len(keys), 12, height - first_row - 3)
        footer = first_row + visible + 1
        top = max(0, (height - footer - 2) // 2)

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
        if options is security:
            title = "Security"
        elif checklist:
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
        utf = "UTF" in str(screen.encoding).upper()
        # Keep a gap beside the full portrait when there is room.
        tip_x = sprite_left - int(sprite_left >= 41)
        padding = 3 if tip_x >= 38 else 1
        tail = 3 if padding == 3 else 2
        details = textwrap.wrap(description, tip_x - tail - 2 * padding)
        # Larger portraits leave room for an extra curve above and below the text.
        depth = 2 if utf and first_row >= 13 and len(details) <= 3 else 1
        room = first_row - len(details) - 2 * depth - 1
        if sprite_left >= len(WORDMARK[0]) + 2 and room >= 5 and utf:
            for row, pixels in enumerate(WORDMARK):
                line(row, " " + pixels, style("honey" if row < 2 else "peach") | curses.A_BOLD)
            line(4, " " + title, lilac)
            start = min(6, room)
        else:
            line(0, " CHRINUX SETUP", style("honey") | curses.A_BOLD)
            line(1, " " + title, lilac)
            start = min(3, room)
        status = f"{cursor + 1} of {len(keys)}"
        if options is tools:
            status = f"Tools {len(selected)}  Prompts {len(enabled)}"
        elif options is security:
            status = f"Selected {len(security_selection)}   Agent rules: {rules_state}"
        elif options is prompts:
            status = notice or "Enter sync + edit   D view diff"
        # Inset the selection so the rails stay separate from the highlight.
        span = content_width - 4
        wood = style("wood")
        rail = ("═" if utf else "-") * (content_width - 2)
        for row, corners in ((first_row - 1, "╔╗"), (footer - 1, "╚╝")):
            start_cap, end_cap = corners if utf else "++"
            screen.addstr(top + row, left, start_cap + rail + end_cap, wood)
        screen.addstr(top + first_row - 1, left + 3, f" {status} ", style("honey"))

        first = max(0, cursor - visible + 1)
        for index, tool in enumerate(keys[first:first + visible], first):
            name = options[tool][0]
            y = top + index - first + first_row
            for x in (left, left + content_width - 1):
                screen.addstr(y, x, "║" if utf else "|", wood)
            paint = highlight if cursor == index else style("cream")
            pointer = ">" if cursor == index else " "
            if not checklist:
                screen.addnstr(y, left + 2, f" {pointer} {name:<{span - 3}}", span, paint)
                continue
            action = "Detected" if installed.get(tool, shutil.which(tool)) else "Install"
            if tool in ("zsh", "tutorial", "nvidia") and installed[tool]:
                action = "Refresh"
            if tool == "commands" and installed[tool]:
                action = "Add missing"
            checked = tool in (security_selection if options is security else selected)
            if tool == "security-skills":
                action = "Refresh" if rules_state != "Off" else "Set up"
            if tool in prompt_names:
                checked = tool in enabled
                action = "On" if checked else "Off"
            mark = "x" if checked else " "
            if tool == "screenshot":
                action = screenshot_status
            screen.addnstr(y, left + 2, f"{pointer} [{mark}] {name:<{span - 19}} {action:12}", span, paint)
            if cursor != index:
                screen.addstr(y, left + span - 10, action, style("mint" if checked else "peach"))
        line(footer, " p Prompts   s SSH key   v Status   ? Help" if options is dashboard else
             " a All   d Disable rules   v Status   Esc Back" if options is security else
             " u Install missing + updates  v Status  Esc Back" if checklist else " Esc Back to home   v Status   ? Help", accent)
        line(footer + 1, " Up/Down move   Enter choose   q quit" if not checklist else
             " Up/Down move   Space toggle   Enter run   q quit", lilac)
        # Let the bubble spring away from the muzzle. A key interrupts any frame.
        tip = keys[cursor], description
        margin = tip_x - max(map(len, details)) - 2 - tail
        offsets = (3, 0, 1, 0) if tip != previous_tip else (0,)
        previous_tip = tip
        for frame, offset in enumerate(offsets):
            inset = min(margin, offset)
            bubble_width = tip_x - tail - inset
            # Mirror the stepped pixel curve to keep both ends rounded.
            curve = " ▄▄" + "█" * (bubble_width - 6) + "▄▄ "
            edges = [curve] if utf else ["-" * bubble_width]
            if depth == 2:
                edges.insert(0, "     " + "▄" * (bubble_width - 10) + "     ")
            for i, edge in enumerate(edges):
                line(start + i, " " * inset + edge, style("cream"))
                line(start + 2 * depth + len(details) - 1 - i,
                     " " * inset + edge.replace("▄", "▀"), style("cream"))
            body = start + depth
            for i, detail in enumerate(details):
                line(body + i, " " * inset)
                screen.addstr(top + body + i, left + inset,
                              detail.center(bubble_width), style("ink", "cream"))
            point = top + body + len(details) // 2
            if utf:
                screen.addstr(point - 1, left + tip_x - tail, "▄", style("cream"))
            point_text = "█" + "▀" * (tail - 1) if offset == 0 else "█".ljust(tail)
            screen.addstr(point, left + tip_x - tail, point_text if utf else ">", style("cream"))
            screen.timeout(55 if frame < len(offsets) - 1 else -1)
            key = screen.getch()
            if key != -1:
                break
        screen.timeout(-1)
        if key == ord("q") or (key == 27 and options is dashboard):
            return set()
        batch = (options is tools or options is dashboard) and key in (ord("u"), ord("U"))
        if batch or key in (ord("v"), ord("V")) or (
            key in (10, 13, curses.KEY_ENTER) and keys[cursor] == "status"
        ):
            report, plan = scan_tools(screen, screenshot_status, batch, style, color)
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
            guide = re.sub(r"(?m)^(?:~~~.*|!\[.*\]\(.*\)|\|[ |:-]+\|)$", "", guide)
            guide = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", guide)
            panel(screen, "Chrinux guide", guide.replace("**", "").replace("`", ""))
            screen.clear()
            continue
        if options is security and key in (ord("d"), ord("D")):
            if rules_state == "Off":
                panel(screen, "Security", "Chrinux security rules are already off.")
            elif panel(screen, "Disable security rules?", "Remove only Chrinux's security instructions from Codex and Claude. Installed skills and scanners remain available.", confirm=True):
                return {"disable-security"}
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
        elif options is security and key in (ord("a"), ord("A")):
            security_selection = set() if len(security_selection) == len(security) else set(security)
        elif key == ord(" ") and checklist:
            tool = keys[cursor]
            target = security_selection if options is security else selected
            if tool in prompt_names:
                target = enabled
            target.symmetric_difference_update({tool})
        elif key in (10, 13, curses.KEY_ENTER):
            if options is security:
                # Never carry command defaults or pending prompt changes into Security.
                return security_selection or {keys[cursor]}
            if checklist:
                # Turning off the last prompt must never run the highlighted installer.
                if not selected and enabled == initial_prompts and keys[cursor] not in prompt_names:
                    selected.add(keys[cursor])
                if selected <= {"plannotator", "tutorial", "nvidia", "yazi", "delta", "lazygit", "lazydocker", "bandwhich"} and enabled == initial_prompts:
                    return selected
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
    elif tool == "tutorial":
        run("bash", "dependencies.sh", "tutorial")
        run("bash", "setup-tutorial.sh")
    elif tool == "learning":
        install_learning()
    elif tool in ("ast-grep", "semgrep", "showboat"):
        run("bash", "install-python-tool.sh", tool)
    elif tool in ("security-skills", "disable-security"):
        configure_security(tool == "security-skills")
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
        if isinstance(selected, set) and not curses.wrapper(setup_intro):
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
    choices = tools | security
    if "disable-security" in selected:
        choices["disable-security"] = ("Disable security rules", "")
    for tool, (name, description) in choices.items():
        if tool in prompt_names or tool not in selected:
            continue
        if tool == "nvidia":
            if "batch" in selected or not confirm("Install or update NVIDIA drivers?", (
                "Ubuntu only. Refresh APT and install the recommended NVIDIA driver system-wide. "
                "This can replace the current driver branch and affect the display. Requires sudo. "
                "Save work first. Reboot manually after changes, then refresh Tutorial video tools."
            )):
                continue
        elif tool == "tutorial":
            if not confirm("Install or update tutorial tools?", description + (
                " Downloads several GB for Playwright, animation, speech and captions. Links record-tutorial for both agents and preserves personal skills. Missing packages may need sudo. "
                "Leaves the system GPU driver unchanged."
            )):
                continue
        elif tool == "security-skills":
            if not confirm("Enable security reviews?", (
                "Install Sharp Edges, Insecure Defaults, OpenAI Security Best Practices and Threat Model from GitHub. "
                "Add security-checks and global Codex and Claude rules for all projects. "
                "Keep existing skills and permissions. No scans run during installation."
            )):
                continue
        elif tool == "plannotator" and "batch" not in selected:
            if not confirm("Install or update Plannotator?", description + (
                " Download about 105 MB for a new CLI. Keep external installs, existing skills, hooks and settings."
            )):
                continue
        elif "batch" not in selected and tool not in {"commands", "screenshot", "zsh", "disable-security"}:
            if not confirm(f"Install or update {name}?", description + " This can replace the installed version and change local configuration."):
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
    if selected & {"yazi", "delta", "lazygit", "lazydocker", "bandwhich", "codex", "claude", "rtk", "memory", "gitleaks", "ast-grep", "vscode", "osv-scanner", "semgrep", "showboat", "plannotator"} and local_bin not in original_path.split(":"):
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
