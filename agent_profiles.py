"""One Markdown definition per role, with machine-only choices for both clients."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

from agent_prompt import check_block, instruction_files, private, replace_block, repo
from security import install_skills, managed, skill_dirs, base, learning_base, learning_skills, skills

# Keep the preference keys stable when changing the wording in the menu and report.
review_labels = {"manual": "On request", "auto": "Automatic", "off": "Off"}
agents = repo / "agents"
starters = set("architect frontend-implementer backend-implementer test-designer test-writer test-reviewer code-reviewer security-reviewer verifier".split())
settings = private.with_name("profiles.json")
role_pattern = re.compile(r"[a-z][a-z0-9-]{0,47}")
powers = """brainstorming diagnosing-superpowers dispatching-parallel-agents executing-plans
finishing-a-development-branch receiving-code-review requesting-code-review subagent-driven-development
systematic-debugging test-driven-development using-git-worktrees using-superpowers
verification-before-completion writing-plans writing-skills""".split()
power_base = base.parent / "superpowers"
revision = "522986dabe61efd8bee711a6ffe30df679cf6195"
power_source = ("obra/superpowers", revision,
                "48c03ec35a557c144e45c6ddf6f067833c24a10b04fd94af11981e9618731fb2",
                dict.fromkeys(powers, "skills"))
bundles = {**dict.fromkeys(powers, power_base), **dict.fromkeys(skills, base),
           **dict.fromkeys(learning_skills, learning_base)}


def role_file(name):
    if not role_pattern.fullmatch(name) or agents.is_symlink():
        raise ValueError("Use a lowercase agent name with letters, digits and hyphens.")
    path = agents / (name + ".md")
    if path.is_symlink():
        raise ValueError("An agent must be a regular Markdown file.")
    return path


def roles():
    return sorted(p.stem for p in agents.glob("*.md")
                  if role_pattern.fullmatch(p.stem) and role_file(p.stem).is_file())


def definition(path):
    body = path.read_text().strip()
    if not body or any(ord(c) < 32 and c not in "\n\t" for c in body):
        raise ValueError("Write an agent description first, followed by its instructions.")
    return body


def preferences():
    if not settings.exists():
        return {"agents": [], "off": [], "review": "manual", "powers": False}
    data = json.loads(settings.read_text())
    if (not isinstance(data, dict) or data.get("review") not in tuple(review_labels)
            or type(data.get("powers")) is not bool
            or any(not isinstance(data.get(k), list) or not all(isinstance(s, str)
                   and role_pattern.fullmatch(s) for s in data[k]) for k in ("agents", "off"))):
        raise ValueError("Check profiles.json before changing agent settings.")
    return data


def write_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def generated(name, body, codex):
    """The first line doubles as the description shown when choosing a role."""
    description = json.dumps(body.splitlines()[0], ensure_ascii=False)
    if codex:
        text = f'name = "{name}"\ndescription = {description}\ndeveloper_instructions = {json.dumps(body, ensure_ascii=False)}\n'
        start = ""
    else:
        text = f"name: {name}\ndescription: {description}\n---\n\n{body}\n"
        start = "---\n"
    return start + "# chrinux " + sha256(text.encode()).hexdigest() + "\n" + text


def role_changes(enabled):
    """Preflight both clients. Never replace an unrelated agent or a local edit."""
    for client, suffix in zip(instruction_files(), (".toml", ".md")):
        folder = client.parent / "agents"
        if folder.is_symlink():
            raise ValueError("Check the linked agent directory before syncing.")
        for name in sorted(enabled | {p.stem for p in folder.glob("*" + suffix)
                                      if role_pattern.fullmatch(p.stem)}):
            target = folder / (name + suffix)
            if target.is_symlink() and name not in enabled:
                continue
            if target.is_symlink():
                raise ValueError(f"Keeping personal link for {name}.")
            old = target.read_text() if target.exists() else None
            if old is not None:
                marker, _, rest = old.removeprefix("---\n").partition("\n")
                if not marker.startswith("# chrinux ") and name not in enabled:
                    continue
                if marker != "# chrinux " + sha256(rest.encode()).hexdigest():
                    raise ValueError(f"Keeping personal or edited agent {name}. Review it before syncing.")
            new = generated(name, definition(role_file(name)), suffix == ".toml") if name in enabled else None
            if old != new:
                yield target, new


def instructions(data):
    off = sorted({"codebase-memory-mcp" if key == "memory" else key for key in data["off"]})
    return ("## Chrinux settings on this machine\nEnabled Chrinux agents: "
            + (", ".join(data["agents"]) or "none") +
            "\nDisabled tools and skills: " + (", ".join(off) or "none") +
            ("\nSkip disabled tools and skills even if other instructions require them." if off else "") +
            "\nSuperpowers: " + ("enabled" if data["powers"] else "disabled") +
            "\nPlannotator review: " + data["review"])


def skill_changes(data):
    """Only disconnect links owned by Chrinux. Keep the downloaded files."""
    for directory in skill_dirs():
        for name, root in bundles.items():
            path = directory / name
            active = name not in data["off"] and (root != power_base or data["powers"])
            if managed(path, root) and not active:
                yield path, None
            elif active and not path.exists() and not path.is_symlink() and (root / "current" / name / "SKILL.md").is_file():
                yield path, root / "current" / name
        for name, active in (("chrinux-review", data["review"] == "auto"),
                             ("record-tutorial", "record-tutorial" not in data["off"] and
                              (base.parent / "tutorial/tutorial.py").is_file())):
            path = directory / name
            source = repo / name
            owned = path.is_symlink() and path.readlink() == source
            if active and not owned:
                if not path.exists() and not path.is_symlink():
                    if not (source / "SKILL.md").is_file():
                        raise ValueError(f"Check the {name} skill in the checkout.")
                    yield path, source
                elif name == "chrinux-review":
                    raise ValueError("Keeping personal chrinux-review skill.")
            elif owned and not active and (name in data["off"] or name == "chrinux-review"):
                yield path, None


def apply(data):
    if data["agents"] and not agents.is_dir():
        raise ValueError("Missing agents directory. Check the checkout before syncing.")
    enabled = set(data["agents"]) & set(roles())
    data["agents"] = sorted(enabled)
    changes = list(role_changes(enabled))
    links = list(skill_changes(data))
    body = instructions(data)
    for client in instruction_files():
        check_block(client, "chrinux-settings", body)
    for target, text in changes:
        if text is None:
            target.unlink()
        else:
            write_file(target, text)
    for path, source in links:
        if source is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(source)
    for client in instruction_files():
        replace_block(client, "chrinux-settings", body)
    write_file(settings, json.dumps(data, indent=2) + "\n")


def status():
    """Report drift without exposing instructions or personal filenames."""
    if not settings.exists():
        return "Not configured"
    data = preferences()
    enabled = set(data["agents"]) & set(roles())
    if (len(enabled) != len(data["agents"]) or list(role_changes(enabled)) or list(skill_changes(data))
            or any(not f.is_file() or instructions(data) not in f.read_text() for f in instruction_files())
            or data["powers"] and ((power_base / "current").resolve() != power_base / revision
                                   or any(not (power_base / revision / name / "SKILL.md").is_file() for name in powers))):
        return "Needs refresh"
    return f"{len(enabled)} enabled, in sync"


def sync():
    if settings.exists():
        data = preferences()
        if data["powers"]:
            install_powers()
        apply(data)


def install_powers():
    install_skills(power_base, powers, power_base / revision, (power_source,))
