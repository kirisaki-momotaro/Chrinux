#!/usr/bin/env python3
"""Interactive Linux command and agent setup."""
import ast
import curses
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor, wait
import os
import pwd
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import agent_profiles as profiles
from agent_prompt import configure, edit_role, git, refresh, ai_template, edit_shared, file_diff, personal, prompt_choices, prompt_names
from security import configure_security, install_learning, install_security_skills, security_status
from terminal_ui import APPLE_TERMINAL, confirm, draw_pixels, panel, prompt_tape, setup_keyboard, transfer_scene
from tool_status import mac_app, mermaid_package, review_skill, status_report, tutorial_installed

repo = Path(__file__).resolve().parent
home = Path.home()
prefix = home / ".local"
root = prefix / "share/linux-custom-commands"
codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
plugin = "ponytail@ponytail"
tools = {
    "commands": ("Chrinux commands", "Set up fzf, tldr, Nano and Ctrl+R history search for Bash and Zsh."),
    "workflow": (prompt_names["workflow"], "Help agents add commands and update the Chrinux repo with your approval."),
    "mine": (prompt_names["mine"], "Use my coding preferences and adapt explanations to each question."),
    "vscode": ("Visual Studio Code", "Install or update VS Code so openrepo can launch your projects."),
    "zsh": ("Zsh + terminal toolkit", "Update Zsh, fuzzy search, suggestions and colors. Keep your theme."),
    "osv-scanner": ("OSV-Scanner", "Check packages for known vulnerabilities, even offline."),
    "semgrep": ("Semgrep", "Check source code for insecure patterns. Install in a Python environment."),
    "security-skills": ("Security skills", "Install security skills for Codex and Claude. Toggle the rules under Prompts."),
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
    "plannotator": ("Plannotator", "Review Git changes in a browser. Choose when reviews open under Skills."),
    "ast-grep": ("ast-grep", "Install syntax-aware code search in a separate Python environment."),
    "screenshot": ("Shift+Win+S screenshot", "Add Shift+Win+S to GNOME's screenshot picker. Keep Print Screen active."),
}
mac = sys.platform == "darwin"
if mac:
    tools.update({
        "chrome": ("Google Chrome", "Install or upgrade Google Chrome with Homebrew."),
        "screenshot": ("Mac Screenshot", "Open the built-in screenshot toolbar. You can also press Shift+Command+5."),
        "graphics": ("Mac graphics", "Check the Mac GPU and Metal support. Drivers ship with macOS."),
        "codex": ("Codex CLI", "Install or upgrade the Codex CLI with Homebrew."),
        "claude": ("Claude Code", "Install or upgrade Claude Code with Homebrew."),
    })
    del tools["nvidia"]
prompts = {
    "rules": ("Security rules", "Add or remove security instructions for both Codex and Claude Code."),
    "mine": ("PROMPT.md", "Codex and Claude preferences. Save and exit to publish publicly on GitHub."),
    "ai": ("AI_PROMPT.md", "Local ai modes. Save and exit to publish publicly on GitHub."),
}
assistants = {
    "codex": ("Codex", "Open Codex in the Chrinux checkout. Exit Codex to return here."),
    "claude": ("Claude Code", "Open Claude Code in the Chrinux checkout. Exit Claude to return here."),
}
support = {
    "ssh": ("Choose GitHub SSH key", "Test a key with GitHub and save its path only in this checkout."),
    "docs": ("Help and documentation", "Read installation steps, examples and troubleshooting tips offline."),
}

# Each row belongs to one category. The two clients share the same switches.
tool_groups = {
    "Chrinux": ("commands",),
    "Development": ("vscode", "chrome", "delta", "lazygit", "lazydocker", "ast-grep"),
    "AI and review": ("codex", "claude", "ollama", "rtk", "memory", "plannotator"),
    "Security": ("osv-scanner", "semgrep", "gitleaks"),
    "Terminal and desktop": ("zsh", "yazi", "bandwhich", "screenshot"),
    "Learning and video": ("beautiful-mermaid", "showboat", "tutorial", "graphics" if mac else "nvidia"),
    "Local prompt settings": ("workflow", "mine"),
}
skill_groups = {
    "Development": ("ponytail", "memory"),
    "Review": ("plannotator-review", "ponytail-review", "ponytail-audit"),
    "Security": profiles.skills,
    "Learning and video": (*profiles.learning_skills, "record-tutorial"),
    "Superpowers": ("superpowers", *profiles.powers),
}


next_review = {"manual": "auto", "auto": "off", "off": "manual"}

# Explain what the highlighted skill contributes before offering a switch.
skill_tips = {
    "ponytail": "Guides agents to keep code simple. Review and audit have separate switches.",
    "memory": "Helps agents find code and trace which functions call each other.",
    "ponytail-review": "Reviews your changes for unnecessary code.",
    "ponytail-audit": "Looks for unnecessary complexity across the project.",
    "security-checks": "Runs the security checks you request.",
    "security-best-practices": "Checks code against security guidance for its language.",
    "security-threat-model": "Identifies risks before an agent changes how data or access works.",
    "sharp-edges": "Finds APIs and settings that are easy to misuse.",
    "insecure-defaults": "Checks what happens when a security setting is missing.",
    "playground": "Builds interactive examples you can try offline.",
    "socratic-tutor": "Helps you practise by asking one question at a time.",
    "record-tutorial": "Records a walkthrough when you ask for a tutorial.",
    "superpowers": "Manages the whole Superpowers skill set for Codex and Claude.",
}


dashboard = {
    "tools": ("Tools", "Install software and choose which tools your agents can use."),
    "skills": ("Skills", "Manage skills for Codex and Claude Code."),
    "agents": ("Agents", "Choose active agents and edit their shared instructions."),
    "prompts": ("Prompts", "Manage security rules or edit the two shared prompts on GitHub."),
    "update": ("Update Chrinux + sync", "Pull main, then refresh commands, enabled prompts, skills and agents. Keep local switches."),
    "ai-model": ("Choose local AI model", "See installed Ollama models, download more and set the default for ai."),
    "assistants": ("Modify Chrinux with AI", "Choose Codex or Claude Code to edit Chrinux in this terminal."),
    "support": ("SSH and help", "Choose a GitHub SSH key or read the offline guide."),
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
    if mac:
        run("open", "-a", "Screenshot")
        return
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
    "on": (108, 2), "off": (174, 1), "request": (180, 3),
    "on-selected": (22, 0), "off-selected": (88, 0), "request-selected": (53, 0),
    "cream": (230, 7), "peach": (216, 3), "ink": (235, 0),
}


LABEL_COLORS = {
    "(ON)": "on", "Automatic": "on", "(OFF)": "off", "On request": "request",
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
            draw_pixels(screen, top + row // 2, left + column, char, paint)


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
    return progress(screen, style, scene, message, lambda: status_report(shortcut), color)


def progress(screen, style, scene, message, task, color=False):
    """Keep long downloads and checks inside the current terminal screen."""
    colors = ("cream", "cream", "peach", "lilac", "honey", "cream", "mint")
    with ThreadPoolExecutor(max_workers=1) as pool:
        report = pool.submit(task)
        tick = 0
        while True:
            height, width = screen.getmaxyx()
            screen.erase()
            if height >= 12 and width >= 46 and "UTF" in str(screen.encoding).upper():
                title, art = transfer_scene(scene, tick)
                portrait = scene == "cat" and color and height >= 16
                y = height // 2 - (7 if portrait else 5)
                screen.addstr(y, (width - len(title) - (3 if scene == "cat" else 2)) // 2, title, style("honey"))
                if portrait:
                    lucky_cat(screen, y + 2, width // 2 - 11, tick, style)
                else:
                    for i, row in enumerate(art):
                        draw_pixels(screen, y + i + 2, (width - len(row)) // 2, row, style(colors[i]))
                screen.addstr(y + (14 if portrait else 10), (width - len(message)) // 2, message, style("mint"))
            elif width > 1:
                screen.addnstr(0, 0, message, width - 1)
            screen.refresh()
            if wait([report], timeout=0.14).done:
                return report.result()
            tick += 1


def switch(active):
    return "(ON)" if active else "(OFF)"


def profile_rows(data):
    ponytail_ready = all((base / "plugins/cache/ponytail/ponytail").is_dir() for base in (codex, claude))
    roles = {name: (name, "Enter edits this prompt. Saving publishes it publicly on GitHub.",
                    switch(name in data["agents"])) for name in profiles.roles()}
    roles["+"] = ("+ Add shared agent", "Enter a unique name then edit in Nano. Saving publishes publicly.")
    roles["*"] = ("Enable all starter roles", "Enable the nine built-in roles locally in Codex and Claude.")
    roles["="] = ("Apply local definitions", "Refresh enabled agents and settings from this checkout without publishing.")
    names = [name for members in skill_groups.values() for name in members
             if data["powers"] or name not in profiles.powers]
    rows = {}
    for name in names:
        active = name not in data["off"]
        if name == "superpowers":
            active = data["powers"]
        if name == "plannotator-review":
            mode = data["review"]
            tip = {
                "manual": "The agent opens your code changes in a browser only when you ask.",
                "auto": "After checks, the agent opens large or risky changes in your browser while you're here.",
                "off": "Agents skip Plannotator reviews, even if you ask.",
            }[mode]
            rows[name] = ("Plannotator review", tip, switch(False) if mode == "off" else profiles.review_labels[mode])
        else:
            if name == "superpowers":
                missing_skill = not (profiles.power_base / "current").is_dir()
            elif name == "memory":
                missing_skill = not shutil.which("codebase-memory-mcp")
            elif name == "ponytail" or name.startswith("ponytail-"):
                missing_skill = not ponytail_ready
            else:
                missing_skill = not all((folder / name / "SKILL.md").is_file() for folder in profiles.skill_dirs())
            label = tools[name][0] if name in tools else name.replace("-", " ").capitalize()
            if name in profiles.powers:
                label = label.replace("superpowers", "Superpowers")
            state = switch(active)
            tip = skill_tips.get(name, "This switch affects only this Superpowers skill.")
            if active and missing_skill:
                tip = "Setup incomplete. " + tip
            rows[name] = (label, tip, state)
    return rows, roles


def profile_action(section, action, name, *, ask=None, download=None):
    """Apply local switches separately from shared edits and package installs."""
    ask = ask or confirm
    data = profiles.preferences()
    off = set(data["off"])
    if section == "agents":
        if action in ("edit", "delete"):
            if name == "+":
                name = input("New agent name (blank cancels): ").strip()
                if not name:
                    return
                action = "add"
            edit_role(name, action)
            return
        enabled = set(data["agents"])
        if name == "*":
            enabled.update(profiles.starters & set(profiles.roles()))
        elif name != "=":
            enabled.symmetric_difference_update({name})
        data["agents"] = sorted(enabled)
    elif name == "superpowers" or (name in profiles.powers and action == "install"):
        if action == "install" or not data["powers"]:
            if not ask("Enable Superpowers?", "Install verified skills for both clients. Keep existing personal skills. No hooks or branch changes."):
                return
            if download:
                download(profiles.install_powers)
            else:
                with prompt_tape("Superpowers", "Checking the pinned release...", scene="bamboo"):
                    profiles.install_powers()
            data["powers"] = True
        else:
            data["powers"] = False
    elif action == "install":
        bundle = ("learning" if name in profiles.learning_skills else "security-skills" if name in profiles.skills
                  else "tutorial" if name == "record-tutorial" else "plannotator" if name == "plannotator-review"
                  else "memory" if name == "memory" else "ponytail")
        run_selection({bundle}, str(prefix / "bin"), os.environ["PATH"])
        return
    elif name == "plannotator-review":
        mode = next_review[data["review"]]
        if mode == "manual":
            off.discard("plannotator")
        if mode == "auto" and ("plannotator" in off or not shutil.which("plannotator")):
            if not shutil.which("plannotator"):
                if not ask("Plannotator is missing", "Use Enter to install the CLI first. Switch review off instead?"):
                    return
                mode = "off"
            elif ask("Enable Plannotator too?", "Automatic review needs the CLI. Enable agent use on this machine?"):
                off.discard("plannotator")
            else:
                return
        data["review"] = mode
    else:
        off.symmetric_difference_update({name})
        if name in ("learning", "tutorial"):
            group = profiles.learning_skills if name == "learning" else ["record-tutorial"]
            if name in off:
                off.update(group)
            else:
                off.difference_update(group)
        elif name in profiles.learning_skills and name not in off:
            off.discard("learning")
        elif name == "record-tutorial" and name not in off:
            off.discard("tutorial")
        if "plannotator" in off:
            data["review"] = "off"
    data["off"] = sorted(off)
    if section == "agents" and (data["agents"] or (name == "=" and "mine" in prompt_choices())):
        enabled = prompt_choices()
        if "mine" not in enabled:
            if not ask("Enable My prompts?", "Roles need the shared instructions from PROMPT.md in Codex and Claude. No keeps your current settings."):
                return
            enabled.add("mine")
        refresh(enabled)
    profiles.apply(data)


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

    try:
        data = profiles.preferences()
        skill_rows, role_rows = profile_rows(data)
    except (ValueError, OSError) as error:
        panel(screen, "Check local settings", str(error))
        return set()
    groups = {"tools": tool_groups, "skills": skill_groups}
    menus = {"home": dashboard, "prompts": prompts, "assistants": assistants, "support": support}
    page, cursor, first = "home", 0, 0
    if isinstance(resume, tuple):
        page, item = resume
        members = [k for names in groups[page].values() for k in names] if page in groups else list(role_rows)
        cursor = members.index(item) if item in members else 0
    elif resume:
        page, cursor = "prompts", list(prompts).index(resume)

    def ask(title, details):
        return panel(screen, title, details, confirm=True)

    def download(task):
        return progress(screen, style, "bamboo", "Checking the pinned skills...", task)

    bindings = None if mac else screenshot_bindings()
    screenshot_status = "Built in" if mac else "GNOME only"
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
        "beautiful-mermaid": mermaid_package.is_file(),
        "plannotator": shutil.which("plannotator") and review_skill.is_file(),
    }
    if mac:
        del installed["nvidia"]
        installed.update(graphics=True, chrome=mac_app("Chrome"), vscode=installed["vscode"] or mac_app("VS Code"))
    installed["zsh"] = (root / "zsh/current/terminal.zsh").is_file()
    for tool in tools:
        if tool not in installed and tool not in prompt_names and tool != "screenshot":
            installed[tool] = shutil.which(tool)
    detection = {tool: "Detected" if found else "Not found" for tool, found in installed.items()}
    detection["screenshot"] = screenshot_status
    rules_state = security_status()
    selected = set()
    initial_prompts = prompt_choices()
    previous_tip = None
    while True:
        checklist = page == "tools"
        skill_list = page == "skills"
        # Headings take up screen space, but arrow keys move only between items.
        categories = groups.get(page, {})
        menus.update(tools=tools, skills=skill_rows, agents=role_rows)
        options = menus[page]
        rows = []
        category = {}
        for heading, members in categories.items():
            rows.append(heading)
            for name in members:
                if name in options:
                    rows.append(name)
                    category[name] = heading
        keys = list(category or options)
        if not categories:
            rows = keys
        cursor = min(cursor, len(keys) - 1)
        focus = rows.index(keys[cursor])
        screen.erase()
        height, width = screen.getmaxyx()
        content_width = min(74, max(50, width - 6))
        left = max(0, (width - content_width) // 2)
        # Keep the header and keyboard hints visible while long menus scroll.
        available = height - min(len(rows), 12) - 2
        sprite = SPANIEL if content_width >= 56 and height > 21 and available >= len(SPANIEL) // 2 else SPANIEL_FACE
        first_row = max(9, len(sprite) // 2 + 1)
        visible = min(len(rows), 12, height - first_row - 3)
        footer = first_row + visible + 1
        top = max(0, (height - footer - 2) // 2)

        def line(row, text, style=0):
            if row + top < height and width > left + 1:
                if APPLE_TERMINAL:
                    draw_pixels(screen, top + row, left, text[:width - left - 1], style)
                else:
                    screen.addnstr(top + row, left, text, width - left - 1, style)

        if height < 21 or width < 50:
            line(0, "Resize to 50 x 21 or press q to quit.")
            if screen.getch() in (27, ord("q")):
                return set()
            continue
        sprite_left = content_width - max(map(len, sprite))
        mascot(screen, top, left + sprite_left, sprite, style, color)
        title = ("Chrinux for macOS" if mac else "Chris + Linux") if page == "home" else "GitHub SSH key" if page == "ssh" else dashboard[page][0]
        item = keys[cursor]
        description = options[item][1]
        # Keep the action on its own line so wrapping never hides the next key.
        hint = ""
        show_setup = checklist and content_width >= 60
        if checklist and item not in prompt_names:
            if item == "commands" and installed[item]:
                description = "Add missing commands or refresh existing copies, including fzf, tldr and Nano."
            if item == "screenshot" and not mac and bindings is None:
                description = "This shortcut needs a GNOME desktop session with the screenshot picker."
            if not show_setup:
                description = detection[item] + ". " + description
            if item in data["off"]:
                hint = "T lets agents use it"
            else:
                hint = "T disables for agents"
        elif skill_list and item == "plannotator-review":
            hint = "Space for " + profiles.review_labels[next_review[data["review"]]]
        elif skill_list or (page == "agents" and item not in ("+", "*", "=")):
            hint = "Space turns it off" if options[item][2] == "(ON)" else "Space turns it on"
        elif checklist or (page == "prompts" and item == "rules"):
            active = item in initial_prompts if checklist else rules_state != "Off"
            hint = "Space turns it off" if active else "Space turns it on"
        if page == "prompts" and item == "rules" and rules_state not in ("Enabled", "Off"):
            description = rules_state + ". " + description
        utf = "UTF" in str(screen.encoding).upper()
        # Keep a gap beside the full portrait when there is room.
        tip_x = sprite_left - int(sprite_left >= 41)
        padding = 3 if tip_x >= 38 else 1
        tail = 3 if padding == 3 else 2
        text_width = tip_x - tail - 2 * padding
        hints = textwrap.wrap(hint, text_width)
        details = textwrap.wrap(description, text_width, max_lines=first_row - 3 - len(hints))
        details.extend(hints)
        # Larger portraits leave room for an extra curve above and below the text.
        depth = 2 if utf and first_row >= 13 and len(details) <= 3 else 1
        room = first_row - len(details) - 2 * depth - 1
        if sprite_left >= len(WORDMARK[0]) + 2 and room >= 5 and utf:
            for row, pixels in enumerate(WORDMARK):
                line(row, " " + pixels, style("honey" if row < 2 else "peach") | curses.A_BOLD)
            start = min(6, room)
        else:
            line(0, " CHRINUX SETUP", style("honey") | curses.A_BOLD)
            start = min(3, room)
        status = f"{title}   {cursor + 1}/{len(keys)}"
        if checklist and selected:
            status += f"   {len(selected)} queued"
        if page == "prompts" and notice:
            status = "Prompts   In sync"
        # Inset the selection so the rails stay separate from the highlight.
        span = content_width - 4
        wood = style("wood")
        rail = ("═" if utf else "-") * (content_width - 2)
        for row, corners in ((first_row - 1, "╔╗"), (footer - 1, "╚╝")):
            start_cap, end_cap = corners if utf else "++"
            screen.addstr(top + row, left, start_cap + rail + end_cap, wood)
        screen.addstr(top + first_row - 1, left + 3, f" {status} ", style("honey"))

        # Anchor the columns by their left edges, even when ON changes to OFF.
        state_col = span - 11
        if checklist or skill_list or page in ("agents", "prompts"):
            column = " For agents " if checklist else " State "
            screen.addstr(top + first_row - 1, left + 1 + state_col, column, style("honey"))
        if show_setup:
            screen.addstr(top + first_row - 1, left + 1 + state_col - 11, " Setup ", style("honey"))

        # Leave room for the category name above the first visible item.
        first = max(0, min(first, len(rows) - visible, focus - int(bool(categories))), focus - visible + 1)
        shown = rows[first:first + visible]
        if categories and shown[0] in category:
            if shown[1] in category:
                shown[0] = category[shown[1]]
            else:
                shown = rows[first + 1:first + visible + 1]
        # Do not orphan a heading at the bottom of the window.
        if shown[-1] in categories:
            shown.pop()
        # A skipped heading can leave a blank row at either end of the list.
        for y in range(top + first_row, top + footer - 1):
            for x in (left, left + content_width - 1):
                screen.addstr(y, x, "║" if utf else "|", wood)
        for offset, tool in enumerate(shown):
            y = top + offset + first_row
            if tool in categories:
                rule = "─" if utf else "-"
                screen.addstr(y, left + 2, f" {tool}  ".ljust(span, rule), lilac)
                continue
            name = options[tool][0]
            current = tool == keys[cursor]
            paint = highlight if current else style("cream")
            pointer = ">" if current else " "
            state = options[tool][2] if len(options[tool]) == 3 else ""
            if options is prompts and tool == "rules":
                state = switch(rules_state != "Off")
            if checklist and tool in prompt_names:
                state = switch(tool in initial_prompts)
            prefix = f"{pointer}  "
            if checklist:
                if tool in prompt_names:
                    prefix = f"{pointer}     "
                else:
                    prefix = f"{pointer} [{'x' if tool in selected else ' '}] "
                    state = switch(tool not in data["off"])
            end = state_col if state else span
            if show_setup:
                end -= 11
            room = end - len(prefix) - 1
            if len(name) > room:
                name = name[:room - 1] + ("…" if utf else ".")
            row = (prefix + name).ljust(end)
            if show_setup:
                row += detection.get(tool, "").ljust(11)
            screen.addnstr(y, left + 2, (row + state).ljust(span), span, paint)
            if color and state:
                hue = LABEL_COLORS[state]
                shade = style(hue + "-selected", "honey") if current else style(hue)
                screen.addstr(y, left + 2 + state_col, state, shade)
        actions = "Enter open"
        navigation = "Esc back    V status    ? help"
        if page == "home":
            actions = "Enter open    U updates    V status"
            navigation = "P prompts    S SSH    ? help    Q quit"
        elif checklist and item not in prompt_names:
            action = f"install {len(selected)} queued" if selected else "install/update"
            queue = "unqueue" if item in selected else "queue"
            actions = f"Space {queue}    Enter {action}"
            navigation = "T toggle on/off    Esc back    ? help"
        elif skill_list:
            toggle = "change mode" if item == "plannotator-review" else "toggle on/off"
            actions = f"Space {toggle}    Enter install/update"
        elif checklist or (page == "prompts" and item == "rules"):
            actions = "Space toggle on/off" + ("    D read rules" if page == "prompts" else "")
        elif page == "prompts":
            actions = "Enter sync + edit    D diff"
        elif page == "agents":
            actions = "Enter apply" if item in ("*", "=") else "Enter add" if item == "+" else "Space toggle on/off    Enter edit    D diff"
            navigation = "A add    X delete    Esc back    ? help" if item not in ("+", "*", "=") else navigation
        line(footer, " " + actions, accent)
        line(footer + 1, " " + navigation, lilac)
        # Let the bubble spring away from the muzzle. A key interrupts any frame.
        tip = page, item, description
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
                              detail.center(bubble_width), style("ink", "cream") | (curses.A_BOLD if i >= len(details) - len(hints) else 0))
            point = top + body + len(details) // 2
            if utf:
                draw_pixels(screen, point - 1, left + tip_x - tail, "▄", style("cream"))
            point_text = "█" + "▀" * (tail - 1) if offset == 0 else "█".ljust(tail)
            draw_pixels(screen, point, left + tip_x - tail, point_text if utf else ">", style("cream"))
            screen.timeout(55 if frame < len(offsets) - 1 else -1)
            key = screen.getch()
            if key != -1:
                break
        screen.timeout(-1)
        if key == ord("q") or (key == 27 and options is dashboard):
            return set()
        batch = page in ("home", "tools") and key in (ord("u"), ord("U"))
        if batch or key in (ord("v"), ord("V")):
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
            screen.touchwin()
            continue
        if key in (ord("?"), ord("h")) or (
            options is support and key in (10, 13, curses.KEY_ENTER) and keys[cursor] == "docs"
        ):
            guide = (repo / "README.md").read_text()
            guide = re.sub(r"(?m)^(?:~~~.*|!\[.*\]\(.*\)|\|[ |:-]+\|)$", "", guide)
            guide = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", guide)
            panel(screen, "Chrinux guide", guide.replace("**", "").replace("`", ""))
            screen.touchwin()
            continue
        item = keys[cursor]
        enter = key in (10, 13, curses.KEY_ENTER)
        tool_toggle = checklist and key in (ord("t"), ord("T"))
        rules = page == "prompts" and item == "rules"
        prompt = checklist and item in prompt_names
        role = page == "agents" and item not in ("+", "*", "=")
        if rules and key in (ord("d"), ord("D")):
            from security import rules as security_text
            panel(screen, "Security rules", security_text)
            continue
        toggle = key == 32 and (skill_list or role or prompt or rules)
        apply_row = enter and (rules or prompt or (page == "agents" and item in ("*", "=")))
        if tool_toggle or toggle or apply_row:
            # Keep curses active. CLI helpers normally print paths and open their own dialogs.
            try:
                with redirect_stdout(None):
                    if rules:
                        enable = enter or rules_state == "Off"
                        details = ("Install the security skills and enable global rules for both clients?"
                                   if enable else "Remove Chrinux security rules only? Keep installed skills and scanners.")
                        if ask("Security rules", details):
                            if enable:
                                download(lambda: configure_security(True))
                            else:
                                configure_security(False)
                            profiles.apply(data)
                            rules_state = security_status()
                    elif prompt:
                        configure(initial_prompts ^ {item}, ask=ask)
                    else:
                        profile_action(page, "toggle", item, ask=ask, download=download)
                data = profiles.preferences()
                skill_rows, role_rows = profile_rows(data)
                initial_prompts = prompt_choices()
                notice = ""
            except (OSError, RuntimeError, ValueError, SystemExit, subprocess.SubprocessError) as error:
                panel(screen, "Settings stopped", str(error))
            continue
        if skill_list and enter:
            return ("skills", "install", item)
        if page == "agents":
            if key in (ord("a"), ord("A")):
                return ("agents", "edit", "+")
            if role and key in (ord("x"), ord("X")):
                return ("agents", "delete", item)
            if enter:
                return ("agents", "edit", item)
        if (page == "prompts" or role) and key in (ord("d"), ord("D")):
            name = prompts[item][0] if options is prompts else f"agents/{item}.md"
            try:
                changes = file_diff(name)
                if options is role_rows and not changes and not git("ls-files", "--", name):
                    changes = "\n".join("+" + line for line in profiles.definition(profiles.role_file(item)).splitlines())
                changes = changes or f"No changes to {name}."
            except (OSError, ValueError, subprocess.CalledProcessError):
                changes = "Could not read the diff. Check your local Git checkout."
            if any(ord(char) < 32 and char not in "\n\t" for char in changes):
                changes = "Control characters in diff. Review the file locally."
            panel(screen, name + " diff", changes, diff=True)
            screen.touchwin()
            continue
        if key == 27:
            selected.clear()
            first = 0
            if page == "ssh":
                page, cursor = "support", 0
            else:
                page, cursor = "home", list(dashboard).index(page)
        elif key in (ord("s"), ord("S")) or (page == "support" and enter and item == "ssh"):
            menus["ssh"] = ssh_choices()
            page, first, cursor = "ssh", 0, 0
            selected.clear()
        elif key in (ord("p"), ord("P")):
            page, first, cursor = ("home" if page == "prompts" else "prompts"), 0, 0
            selected.clear()
        elif key in (curses.KEY_HOME, curses.KEY_END):
            cursor = 0 if key == curses.KEY_HOME else len(keys) - 1
        elif key in (curses.KEY_UP, ord("k"), curses.KEY_DOWN, ord("j")):
            cursor = (cursor + (-1 if key in (curses.KEY_UP, ord("k")) else 1)) % len(keys)
        elif checklist and key in (ord("a"), ord("A")):
            installs = set(categories[category[item]]) - prompt_names.keys()
            if installs <= selected:
                selected.difference_update(installs)
            else:
                selected.update(installs)
        elif checklist and key == 32:
            selected.symmetric_difference_update({item})
        elif enter:
            if checklist:
                queued = selected or {item}
                if "commands" in queued:
                    return queued | initial_prompts | {"configure"}
                return queued
            if page == "home" and item in menus:
                page, cursor, first = item, 0, 0
            elif page == "ssh" and item == "keep":
                page, cursor = "support", 0
            else:
                return item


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
    elif tool == "security-skills":
        install_security_skills()
    elif tool == "graphics" and mac:
        run("bash", "setup-tutorial.sh", "drivers")
    elif tool == "screenshot":
        enable_screenshot()
    else:
        run("bash", "dependencies.sh", tool)


def main():
    if len(sys.argv) > 1 or not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Usage: chrinux | chrinux prompt [workflow|mine|ai|agent NAME|apply|apply-ai|pull|push|push-workflow|push-ai] | chrinux project")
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
        if isinstance(selected, tuple):
            section, action, name = selected
            resume = (section, name)
            try:
                profile_action(section, action, name)
            except (OSError, RuntimeError, ValueError, SystemExit, subprocess.SubprocessError) as error:
                curses.wrapper(panel, "Settings stopped", str(error))
            except KeyboardInterrupt:
                pass
            continue
        if isinstance(selected, str) and selected in assistants:
            # Curses has released the terminal. Give the CLI the checkout and its normal permissions.
            name = assistants[selected][0]
            try:
                run(selected)
            except FileNotFoundError:
                curses.wrapper(panel, f"{name} unavailable", f"Select {tools[selected][0]} under Tools → AI and review, then try again.")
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
            except (OSError, subprocess.SubprocessError, ValueError, RuntimeError):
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
    for tool, (name, description) in tools.items():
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
            if not confirm("Install security skills?", (
                "Install Sharp Edges, Insecure Defaults, OpenAI Security Best Practices and Threat Model from GitHub. "
                "Add security-checks for both clients. Global rules stay unchanged. "
                "Keep existing skills and permissions. No scans run during installation."
            )):
                continue
        elif tool == "plannotator" and "batch" not in selected:
            if not confirm("Install or update Plannotator?", description + (
                " Download about 105 MB for a new CLI. Keep external installs, existing skills, hooks and settings."
            )):
                continue
        elif "batch" not in selected and tool not in {"commands", "screenshot", "zsh", "graphics"}:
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
    if profiles.settings.exists() and selected & {"tutorial", "learning", "security-skills", "ponytail", "plannotator", "profiles"}:
        try:
            profiles.sync()
        except (OSError, RuntimeError, ValueError, SystemExit) as error:
            print(error, file=sys.stderr)
            failures.append("Agent settings")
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
    if not mac and "commands" in selected and not shutil.which("code"):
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
