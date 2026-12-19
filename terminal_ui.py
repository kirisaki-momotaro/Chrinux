"""Keyboard dialogs shared by the setup menu and Git actions."""
import curses
import os
import sys
import textwrap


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
            lines.append(("", f"{row[2:]} ".ljust(width, "-"), "heading"))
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
        # Narrow terminals put the result below the name and version.
        label = f"{name:<16} {version:<16} "
        if width < 60 or len(label) + 10 > width:
            for part in textwrap.wrap(f"{name}  {version}", width):
                lines.append((part, "", kind))
            label = "  "
        for index, part in enumerate(textwrap.wrap(result, width - len(label) - 4)):
            badge = f"[{mark}] " if index == 0 else "    "
            lines.append((label if index == 0 else " " * len(label), badge + part, kind))
    return lines, sections, counts


def panel(screen, title, text, *, confirm=False, status=False):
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
        if status:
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
                if paragraph.startswith("#"):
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
            else:
                box.addnstr(index + 3, 3, line, width - 6, heading if line.startswith("#") else 0)
        if confirm:
            box.addstr(rows + 4, 3, "  No  ", focus if not yes else 0)
            box.addstr(rows + 4, 12, "  Yes  ", focus if yes else 0)
            hint = "Tab choose   Enter confirm   Esc cancel"
            if end:
                hint = "Up/Down scroll   " + hint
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
