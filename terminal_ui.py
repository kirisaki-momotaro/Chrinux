"""Keyboard dialogs shared by the setup menu and Git actions."""
import curses
from contextlib import contextmanager
import os
import shutil
import sys
import textwrap
import threading


# Terminal.app leaves a gap above block glyphs. Paint solid cells with the
# background. In SF Mono, underlining a lower block fills its bottom gap.
# Reverse that block to paint the upper pixel without the top gap.
APPLE_TERMINAL = sys.platform == "darwin" and os.getenv("TERM_PROGRAM") == "Apple_Terminal"
BLOCKS = {
    "█": (" ", curses.A_REVERSE),
    "▀": ("▄", curses.A_REVERSE | curses.A_UNDERLINE),
    **{char: (char, curses.A_UNDERLINE) for char in "▁▂▃▄▅▆▇"},
}


def draw_pixels(screen, y, x, text, paint):
    """Draw a row of single-cell artwork without changing the source sprite."""
    if not APPLE_TERMINAL:
        screen.addstr(y, x, text, paint)
        return
    for offset, char in enumerate(text):
        glyph, attributes = BLOCKS.get(char, (char, 0))
        screen.addstr(y, x + offset, glyph, paint | attributes)


# Outside curses, turn off just reverse and underline so row colors survive.
ANSI_BLOCKS = str.maketrans({
    char: ("\033[7m" if attrs & curses.A_REVERSE else "")
          + ("\033[4m" if attrs & curses.A_UNDERLINE else "")
          + glyph + "\033[24;27m"
    for char, (glyph, attrs) in BLOCKS.items()
})


def transfer_scene(scene, tick):
    """Return one pixel scene. Japanese title characters occupy two cells."""
    if scene in ("crane", "maple", "bamboo"):
        # Paint each frame on a fixed grid so old leaves and wing tips disappear.
        rows = [list(" " * 34) for _ in range(7)]

        def ink(y, x, text):
            for i, char in enumerate(text, x):
                if 0 <= i < 34 and char != " ":
                    rows[y][i] = char

        if scene == "crane":
            title = "飛鶴  /  CRANES AT DAWN"
            ink(0, 25, "▄██▄")
            ink(1, 25, "▀██▀")
            ink(3, 10, "╱╲")
            ink(4, 8, "╱▀▀▀▀╲")
            ink(5, 1, "▂▃▅▆▅╱      ╲▅▃▂   ▂▅▇▆▄")
            for x, y in ((0, 1), (-9, 2), (-16, 0)):
                wing = ("╲╱", "─╮", "╱╲", "─╮")[(tick // 2 + y) % 4]
                ink(y, (tick + x) % 44 - 7, "─" + wing + "━╭•")
            ink(6, -(tick // 2 % 6), "╴ ━╸  " * 7)
        elif scene == "maple":
            title = "紅葉  /  MAPLE BRIDGE"
            ink(0, 0, "╲━━┳━━━━┯━━╮")
            ink(1, 2, "╲ ╰━━╮ ✦  ✧")
            ink(2, 6, "╭┬━┳━┳━┳━┳━┳━┳━┬╮")
            ink(3, 3, "╭┬━┷┷━┻━┻━┻━┻━┻━┻━┷┷━┬╮")
            ink(4, 0, "━━┷┷━━╯              ╰━━┷┷━━━━━━━")
            for i in range(6):
                step = (tick // 2 + 5 * i) % 21
                ink(step % 6, (5 * i + step + step % 3) % 34, "✦❧✧"[step % 3])
            ink(6, -(tick % 7), " ─╴ ╶─ " * 6)
        else:
            title = "竹林  /  FIREFLIES"
            for x in (1, 6, 24, 30):
                for y in range(7):
                    ink(y, x, "╞╡" if (y + x) % 4 == 0 else "││")
                ink(x % 5, x - 1, "◢╱  ◥" if (tick // 4 + x) % 2 else "◤  ╲◣")
            ink(1, 15, "◐")
            ink(5, 10, "▂▃▄▅▆▅▄▃▂")
            ink(6, 8, "▅▆▇████████▆▅")
            for i in range(7):
                ink((tick // 4 + i * 3) % 6, (tick // 3 + i * 5) % 34, "·✧✦✧"[(tick + i) % 4])
        return title, ["".join(row) for row in rows]
    if scene == "cat":
        eyes = "─   ─" if tick % 16 in (0, 1) else "●   ●"
        paw, wrist = ("╭─╮", "│╹│") if tick % 8 < 4 else ("   ", "╭─╮")
        return "招き猫  /  MANEKI NEKO", [
            "    ✧    ╱╲___╱╲      ·   ",
            f"        ( {eyes} )   {paw}   ",
            f"   ·    (  =ω=  )   {wrist}   ",
            "        ╭━┳━◉━┳━╯───╯ │   ",
            "       (  ╰───╯  )────╯   ",
            "    ✧   ╰─∪───∪─╯     ✧   ",
            "   ━━━━━━━━━━━━━━━━━━━━   ",
        ]
    if scene == "sushi":
        # Plates move across a repeating belt with no implied percentage.
        plates = [" ▄▀▀▀▀▄     ▄▄▄▄▄     ▄███▄   ",
                  " ▀████▀    ▐█████▌    █ ▀ █   ",
                  "╰──────╯   ╰─────╯   ╰─────╯  "]
        shift = tick % 30
        return "回転  /  SUSHI EXPRESS", [
            "      ·      ✦      ·         ",
            "   ✧     ╭───────╮       ✧    ",
            "         ╰─SUSHI─╯            ",
            *((row * 2)[shift:shift+30] for row in plates),
            ("━●━━" * 9)[tick % 4:][:30],
        ]
    if scene == "tea":
        steam = ("╭  ╮  ╭", "╰  ╯  ╰", " ╮  ╭  ")
        return "喫茶  /  MIDNIGHT CAFE", [
            *(steam[(i + tick // 2) % 3].center(24) for i in range(2)),
            "     ╭───────────╮      ",
            "     │  ◕ ᴗ ◕    ├──╮   ",
            "     ╰╮         ╭┴──╯   ",
            "      ╰─────────╯       ",
            "   ╰────────────────╯   ",
        ]
    if scene == "update":
        # Two pixels per cell spell 更新. Light bars travel up either side.
        sign = [
            "▀▀▀▀▀▀█▀▀▀▀▀▀   ▄▄▄█▄▄▄   ▄▄▀",
            " █▀▀▀▀█▀▀▀▀█     ▀▄ ▄▀  █▀   ",
            " █▄▄▄▄█▄▄▄▄█    ▀▀▀█▀▀▀ █▄▄▄▄",
            " █▄▄▄▄█▄▄▄▄█    ▀▀▀█▀▀▀ █  █ ",
            "  ▀▄  █          ▄▀█▀▄  █  █ ",
            "   ▄█▀▄▄        ▀  █   █   █ ",
            "▄▀▀     ▀▀▀▀▀     ▄█  ▀    █ ",
        ]
        lights = "░▒▓█▓▒░" * 2
        return "東京  /  CHRINUX", [
            f"{light}   {row}   {light}" for light, row in zip(lights[tick % 7:], sign)
        ]
    if scene == "train":
        # Scroll the distant skyline more slowly than the foreground sleepers.
        skyline = "▂▅▆▃▃▇▇▂▁▅▃▅▅▂▇▃▃▂"
        city = (skyline * 3)[tick // 2 % len(skyline):][:36]
        rail = ("━━╋━" * 10)[tick % 4:][:36]
        return "東京  /  TOKYO NIGHT LINE", [
            "  ·      ✦          ·       ▄██▄    ",
            "      ·       ▄   ·     ✧   ▀██▀  · ",
            city,
            " ───╭─────────────────────────╮     ",
            "  ──│ ▪ ▣▣ ▣▣ ││ ▣▣ ▣▣ ││ ▣▣  ╰╮    ",
            " ───╰━●●━━━━━━━━━━━━━━━━━━━●●━━╯    ",
            rail,
        ]
    if scene == "rocket":
        # Stars fall past the ship as its exhaust pulses.
        ship = ["   ▲   ", "  ╱█╲  ", "  █◉█  ", " ◢███◣ ", " ▀▐█▌▀ ",
                "  ░▓░  ", "   ░   " if tick % 2 else "  ▒█▒  "]
        sky = ["  ·      ✦    ", "       ·      ", "    ▪       · ", " ✧       ·    ",
               "      ·       ", "  ·        ▪  ", "        ·     "]
        return "発射  /  ARCADE '96", [
            sky[(i-tick) % 7] + row + sky[(i-tick+3) % 7] for i, row in enumerate(ship)
        ]
    reel = "|/-\\"[tick % 4]
    tape = ("░▒▓█▓▒░ " * 3)[tick % 8:][:14]
    return "渋谷  /  SHIBUYA MIX", [
        "╭──────────────────────────────────╮",
        "│  CHRINUX                  ▰▰▰ A  │",
        "│  ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  │",
        "│         STEREO   /   C-90        │",
        f"│   ( {reel} )  {tape}  ( {reel} )   │",
        "│    ╭────────────────────────╮    │",
        "╰────┴──●─────▪──────▪─────●──┴────╯",
    ]


@contextmanager
def prompt_tape(name, message, *, editing=False, scene="cassette"):
    """Show activity during a quiet operation outside curses."""
    width, height = shutil.get_terminal_size()
    term = os.getenv("TERM", "dumb")
    if (not sys.stdout.isatty() or term == "dumb"
            or width < 46 or height < 14 or (sys.stdout.encoding or "").lower() != "utf-8"):
        print(f"{name} - {message}", flush=True)
        yield
        return

    pink, cyan, violet, white = "95", "96", "94", "97"
    background = ""
    if os.getenv("COLORTERM") in ("truecolor", "24bit"):
        pink, cyan, violet, white = "38;2;255;79;173", "38;2;43;248;255", "38;2;162;125;255", "97"
        background = "\033[48;2;17;9;39m"
    elif "256color" in term:
        pink, cyan, violet, white = "38;5;205", "38;5;51", "38;5;141", "38;5;231"
        # Apple's 256-color palette renders 17 as saturated blue instead of near-black.
        background = "\033[48;5;233m" if APPLE_TERMINAL else "\033[48;5;17m"
    reset = "\033[0m"
    if "NO_COLOR" in os.environ:
        pink = cyan = violet = white = background = reset = ""
    # Four full-width characters fit each vertical neon sign.
    signs = {
        "crane": ("千羽飛翔", "朝日富士"),
        "maple": ("紅葉狩り", "秋の夕暮"),
        "bamboo": ("竹林小径", "蛍の光芒"),
        "update": (),
        "tea": ("珈琲時間", "深夜営業"),
        "train": ("東京駅前", "深夜営業"),
        "cassette": ("音楽喫茶", "渋谷駅前"),
        "rocket": ("電脳遊戯", "新宿東口"),
    }[scene]
    stop = threading.Event()

    def draw(tick):
        title, art = transfer_scene(scene, tick)
        colors = (cyan, pink, violet, pink, cyan, pink, violet)
        if scene == "update":
            # A bright scan line travels through the lettering.
            colors = [cyan, violet, violet, pink, pink, cyan, cyan]
            colors[tick % 7] = white
        if scene in ("crane", "maple", "bamboo"):
            gold, moss, vermilion = ("33", "32", "31") if not os.getenv("NO_COLOR") else ("", "", "")
            colors = {"crane": (gold, white, white, violet, white, cyan, cyan),
                      "maple": (vermilion, gold, pink, vermilion, gold, pink, cyan),
                      "bamboo": (moss, gold, moss, cyan, gold, moss, cyan)}[scene]
        footer = "Local model service" if scene == "tea" else "GitHub  /  main"
        if scene == "bamboo":
            footer = "Chrinux  /  Skills"
        rows = [(pink, title), ("", ""), *zip(colors, art), ("", ""), (white, name), (cyan, message),
                (pink, "Save + exit publishes publicly on GitHub" if editing else footer)]
        top = (height - len(rows)) // 2
        frame = []
        for i, (color, line) in enumerate(rows):
            # Each title starts with two double-width kanji.
            line = line[:width - 3]
            cells = len(line) + (2 if i == 0 else 0)
            if APPLE_TERMINAL and 2 <= i < 2 + len(art):
                line = line.translate(ANSI_BLOCKS)
            ink = f"\033[{color}m" if color else ""
            frame.append(f"\033[{top+i+1};{(width-cells)//2+1}H{ink}{line}")
        for side, sign in enumerate(signs):
            x = width // 2 + (19 if side else -22)
            tube, glow = (pink, cyan) if side else (cyan, pink)
            for i, text in enumerate(["╔══╗", *(f"║{char}║" for char in sign), "╚══╝"]):
                # Light one letter at a time, keeping the rest of the sign steady.
                shade = glow if i == (tick // 3 + side * 2) % 4 + 1 else tube
                ink = f"\033[{shade}m" if shade else ""
                frame.append(f"\033[{top+i+3};{x}H{ink}{text}")
        print("".join(frame), end="", flush=True)

    def spin():
        tick = 0
        while not stop.wait(0.13):
            tick += 1
            draw(tick)

    # Keep Git on the main thread so Ctrl+C still interrupts the transfer.
    worker = threading.Thread(target=spin, daemon=True)
    try:
        print("\033[?1049h" + background + "\033[2J\033[?25l", end="")
        draw(0)
        worker.start()
        yield
    finally:
        stop.set()
        if worker.is_alive():
            worker.join()
        print(reset + "\033[?25h\033[?1049l", end="", flush=True)


def setup_keyboard():
    """Give arrow-key sequences a short window without delaying a standalone Esc."""
    if "ESCDELAY" not in os.environ and hasattr(curses, "set_escdelay"):
        curses.set_escdelay(40)
    curses.curs_set(0)


def status_rows(text, width):
    """Align the results and keep the status marker visible without terminal colors."""
    lines, sections = [], []
    counts = {"OK": 0, "Review": 0, "Issue": 0}
    for row in text.splitlines():
        if row.startswith("#"):
            sections.append(len(lines))
            for part in textwrap.wrap(row[2:], width):
                lines.append(("", (part + " ")[:width].ljust(width, "-"), "heading"))
            continue
        name, _, detail = row.partition(": ")
        version, gap, result = detail.partition("   ")
        if not gap:
            version, result = "", detail
        if result.startswith("Up to date") or result in ("Enabled", "Installed", "Zsh enabled", "responding", "on"):
            kind, mark = "OK", "+"
        elif result in ("Missing", "Not executable", "unreachable") or result.endswith("failed"):
            kind, mark = "Issue", "x"
        else:
            kind, mark = "Review", "!"
        counts[kind] += 1
        # Fit short checks on one line even in a narrow terminal.
        label = f"{name:<16} {version:<16} "
        if width < 60:
            label = f"{name} {version}".rstrip() + "  "
        if len(label) + 10 > width:
            for part in textwrap.wrap(f"{name}  {version}", width):
                lines.append((part, "", kind))
            label = "  "
        for index, part in enumerate(textwrap.wrap(result, width - len(label) - 4)):
            badge = f"[{mark}] " if index == 0 else "    "
            lines.append((label if index == 0 else " " * len(label), badge + part, kind))
    return lines, sections, counts


def panel(screen, title, text, *, confirm=False, status=False, diff=False):
    """Show scrollable details. Every confirmation starts with No selected."""
    setup_keyboard()
    heading, focus = curses.A_BOLD, curses.A_REVERSE | curses.A_BOLD
    styles = dict.fromkeys(("OK", "Review", "Issue"), curses.A_BOLD)
    if curses.has_colors() and not os.getenv("NO_COLOR"):
        curses.start_color()
        curses.use_default_colors()
        gold = 222 if curses.COLORS >= 256 else curses.COLOR_YELLOW
        curses.init_pair(61, gold, -1)
        curses.init_pair(62, curses.COLOR_BLACK, gold)
        heading |= curses.color_pair(61)
        focus = curses.color_pair(62) | curses.A_BOLD
        if status or diff:
            shades = (121, 215, 203) if curses.COLORS >= 256 else (curses.COLOR_GREEN, curses.COLOR_YELLOW, curses.COLOR_RED)
            for pair, (kind, shade) in enumerate(zip(styles, shades), 58):
                curses.init_pair(pair, shade, -1)
                styles[kind] |= curses.color_pair(pair)
    styles["heading"] = heading
    offset = 0
    yes = False
    while True:
        height, width = screen.getmaxyx()
        if height < 12 or width < 38:
            return False
        width = min(width - 2, 86)
        if status:
            lines, sections, counts = status_rows(text, width - 6)
        else:
            lines, sections = [], []
            for paragraph in text.splitlines():
                if diff and paragraph.startswith(("+", "-")):
                    # Keep the change marker visible when long prompt lines wrap.
                    lines.extend(textwrap.wrap(paragraph, width - 6, subsequent_indent=paragraph[0] + " "))
                    continue
                if paragraph.startswith("@@" if diff else "#"):
                    sections.append(len(lines))
                lines.extend(textwrap.wrap(paragraph, width - 6, replace_whitespace=False) or [""])
        rows = min(height - 9, max(3, len(lines)))
        end = max(0, len(lines) - rows)
        offset = min(max(offset, 0), end)
        box = curses.newwin(rows + 7, width, (height - rows - 7) // 2, (screen.getmaxyx()[1] - width) // 2)
        box.keypad(True)
        box.box()
        box.addnstr(1, 2, title, width - 12, heading)
        if end:
            box.addstr(1, width - 9, f"{100 * (offset + rows) // len(lines):3}%")
        if status:
            column = 3
            for kind, count in counts.items():
                summary = f"{count} {kind}" + ("s" if kind == "Issue" and count != 1 else "")
                box.addstr(2, column, summary, styles[kind])
                column += len(summary) + 3
        for index, line in enumerate(lines[offset:offset + rows]):
            if status:
                label, result, kind = line
                if label:
                    box.addnstr(index + 3, 3, label, width - 6)
                if result:
                    box.addnstr(index + 3, 3 + len(label), result, width - 6 - len(label), styles[kind])
            elif diff:
                style = {"+": styles["OK"], "-": styles["Issue"], "@": heading}.get(line[:1], 0)
                box.addnstr(index + 3, 3, line, width - 6, style)
            else:
                box.addnstr(index + 3, 3, line, width - 6, heading if line.startswith("#") else 0)
        if confirm:
            box.addstr(rows + 4, 3, "  No  ", focus if not yes else 0)
            box.addstr(rows + 4, 12, "  Yes  ", focus if yes else 0)
            hint = "Tab choose   Enter confirm   Esc cancel"
            if end:
                hint = "Up/Down scroll   " + hint
        elif diff:
            hint = "Up/Down scroll   [ ] jump   Esc back"
        else:
            hint = "Up/Down scroll   [ ] section   Esc back"
        box.addnstr(rows + 5, 2, hint, width - 4)
        key = box.getch()
        if key in (27, ord("q"), ord("n"), ord("N")):
            return False
        if key in (10, 13, curses.KEY_ENTER):
            return yes
        if confirm and key in (ord("y"), ord("Y")):
            return True
        if confirm and key in (9, curses.KEY_LEFT, curses.KEY_RIGHT):
            yes = not yes if key == 9 else key == curses.KEY_RIGHT
        elif key in (curses.KEY_UP, ord("k")):
            offset -= 1
        elif key in (curses.KEY_DOWN, ord("j")):
            offset += 1
        elif key in (curses.KEY_NPAGE, ord(" ")):
            offset += rows
        elif key == curses.KEY_PPAGE:
            offset -= rows
        elif key == curses.KEY_HOME:
            offset = 0
        elif key == curses.KEY_END:
            offset = end
        elif not confirm and key == ord("]"):
            offset = next((line for line in sections if line > offset), end)
        elif not confirm and key == ord("["):
            offset = max((line for line in sections if line < offset), default=0)


def confirm(title, details):
    """Keep the text prompt for direct scripted use outside a terminal."""
    if sys.stdin.isatty() and sys.stdout.isatty() and os.getenv("TERM") not in (None, "dumb"):
        return curses.wrapper(panel, title, details, confirm=True)
    print(details)
    return input(f"{title} [y/N] ").strip().lower() == "y"


def model_picker(screen, current, installed, downloads, ram):
    """Choose a model without writing settings. Headings scroll but never take focus."""
    setup_keyboard()
    gold = mint = lilac = curses.A_BOLD
    focus = curses.A_REVERSE | curses.A_BOLD
    if curses.has_colors() and not os.getenv("NO_COLOR"):
        curses.use_default_colors()
        shades = (222, 121, 183) if curses.COLORS >= 256 else (curses.COLOR_YELLOW, curses.COLOR_GREEN, curses.COLOR_CYAN)
        for number, shade in enumerate(shades, 1):
            curses.init_pair(number, shade, -1)
        curses.init_pair(4, 235 if curses.COLORS >= 256 else curses.COLOR_BLACK, shades[0])
        gold, mint, lilac, focus = (curses.color_pair(i) | curses.A_BOLD for i in range(1, 5))

    rows, choices = [], []
    divider = "─" if "UTF" in str(screen.encoding).upper() else "-"

    def option(label, note, hint):
        choices.append(len(rows))
        rows.append((label, note, hint))

    cursor = 0
    if installed:
        rows.append(("INSTALLED", "", ""))
        for name in installed:
            active = name in (current, current + ":latest")
            if active:
                cursor = len(choices)
            option(name, "Current" if active else "Ready", "Use this model for ai. No download needed.")
    if downloads:
        rows.append(("SUGGESTED DOWNLOADS", "", ""))
        for name, size in downloads:
            option(name, f"{size:g} GB  ~{size / ram:.0%}", "Download size vs. RAM. Actual memory use varies.")
    rows.append(("MORE OPTIONS", "", ""))
    option("Open Ollama", "o", "Browse Ollama and refresh the list on return.")
    option("Download by name", "d", "Enter a model tag and review the download.")

    offset = 0
    typed = None
    while True:
        height, columns = screen.getmaxyx()
        screen.erase()
        if height < 12 or columns < 40:
            screen.addnstr(0, 0, "Resize to 40 x 12 or press Esc.", max(0, columns - 1))
            if screen.getch() in (27, ord("q")):
                return "cancel", None
            continue
        width = min(72, columns - 4)
        left = (columns - width) // 2
        gaps = len(rows) - len(choices) - 1
        spacing = gaps if height >= len(rows) + gaps + 7 else 0
        visible = min(len(rows), height - 7)
        top = (height - visible - spacing - 7) // 2

        def line(y, text, style=0):
            screen.addnstr(top + y, left, text, width, style)

        line(0, "CHRINUX  /  AI MODEL", gold)
        memory = f"{ram:.1f} GB RAM"
        screen.addstr(top, left + width - len(memory), memory, lilac)
        line(1, "Current: " + (current or "Not set"), mint)
        selected = choices[cursor]
        offset = max(0, min(offset, selected - 1, len(rows) - visible))
        offset = max(offset, selected - visible + 1)
        gap = 0
        for index in range(offset, offset + visible):
            label, note, hint = rows[index]
            if spacing and index and not note:
                gap += 1
            y = 3 + index - offset + gap
            if not note:
                line(y, (" " + label + " ").ljust(width, divider), lilac)
                continue
            room = width - len(note) - 6
            if len(label) > room:
                label = label[:room - 3] + "..."
            prefix = " > " if index == selected else "   "
            line(y, prefix + label.ljust(width - len(note) - 4) + note + " ",
                 focus if index == selected else mint if note == "Current" else 0)
        footer = visible + spacing + 4
        if typed is not None:
            line(footer, "Model tag: " + typed[-(width - 13):] + "_", gold)
            line(footer + 1, "Enter review   Esc cancel", lilac)
        else:
            label, _, hint = rows[selected]
            line(footer, hint if len(label) < width - 18 else label, mint)
            line(footer + 1, "Up/Down move   Enter select   Esc back" if width >= 40 else "Up/Down   Enter select   Esc back", lilac)
        key = screen.getch()
        enter = key in (10, 13, curses.KEY_ENTER)
        if typed is not None:
            if key == 27:
                typed = None
            elif key in (8, 127, curses.KEY_BACKSPACE):
                typed = typed[:-1]
            elif enter and typed and typed[0].isalnum():
                return "model", typed
            elif 32 <= key <= 126 and (chr(key).isalnum() or chr(key) in "._:/-"):
                typed += chr(key)
            continue
        if key in (27, ord("q")):
            return "cancel", None
        if key == ord("o") or (enter and cursor == len(choices) - 2):
            return "open", None
        if key == ord("d") or (enter and cursor == len(choices) - 1):
            cursor = len(choices) - 1
            typed = ""
        elif enter:
            return "model", label
        elif key in (curses.KEY_UP, ord("k"), curses.KEY_DOWN, ord("j")):
            cursor = (cursor + (-1 if key in (curses.KEY_UP, ord("k")) else 1)) % len(choices)
        elif key in (curses.KEY_HOME, curses.KEY_END):
            cursor = 0 if key == curses.KEY_HOME else len(choices) - 1
