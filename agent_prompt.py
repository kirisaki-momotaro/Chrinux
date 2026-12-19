"""Manage shared defaults, private additions, and local project guidance."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parent
shared = repo / "PROMPT.md"
home = Path.home()
private = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config") / "chrinux/preferences.md"


def replace_block(file, tag, body):
    """Update only our marked section, preserving the user's surrounding instructions."""
    start, end = f"<!-- {tag} -->", f"<!-- /{tag} -->"
    original = file.read_text() if file.exists() else ""
    if start in body or end in body or original.count(start) != original.count(end) or original.count(start) > 1:
        sys.exit(f"Check the {tag} markers in {file} and your prompt.")
    before, marker, rest = original.partition(start)
    if marker:
        _, closing, after = rest.partition(end)
        if not closing:
            sys.exit(f"Invalid marker order in {file}")
    else:
        before += "\n\n" if original else ""
        after = "\n"
    updated = before + start + "\n" + body + "\n" + end + after
    if updated != original:
        target = file.resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=target.parent, delete=False) as temp:
            temp.write(updated)
        os.replace(temp.name, target)
    print(file)


def refresh():
    codex = Path(os.getenv("CODEX_HOME") or home / ".codex")
    claude = Path(os.getenv("CLAUDE_CONFIG_DIR") or home / ".claude")
    override = codex / "AGENTS.override.md"
    instructions = override if override.is_file() and override.stat().st_size else codex / "AGENTS.md"
    body = f"""## Personal Linux commands

When I ask to create a personal Linux command from any directory, read
`{repo}/AGENTS.md` and follow it in `{repo}`.
Test, install, commit and push that command unless I explicitly say otherwise.
Keep project-specific tooling in its project.

## Working preferences

For each project, first inspect its instructions, manifests, build targets and tests.
Adapt the examples below to the actual stack and follow project conventions.
Treat the example layout as guidance for matching frameworks only.
Use available agent models and skills. Keep credentials, private paths and infrastructure details out of tracked instructions.

{shared.read_text().rstrip()}"""
    if private.is_file() and private.read_text().strip():
        body += "\n\n## Private additions\n\n" + private.read_text().rstrip()
    for file in (instructions, claude / "CLAUDE.md"):
        replace_block(file, "linux-custom-commands", body)
    print("Start new Codex and Claude Code sessions to load the changes.")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def sync(action):
    """Only publish the prompt from the Chrinux checkout, even inside another repo."""
    remote = "kirisaki-momotaro/chrinux-linux-setup-cli.git"
    urls = {f"git@github.com:{remote}", f"https://github.com/{remote}"}
    if git("branch", "--show-current") != "main" or git("remote", "get-url", "origin") not in urls:
        sys.exit("Use the Chrinux main checkout with the expected origin.")
    if action == "pull":
        git("pull", "--ff-only", "origin", "main")
        return
    if git("remote", "get-url", "--push", "--all", "origin") not in urls:
        sys.exit("Unexpected push destination.")
    git("fetch", "origin", "main")
    if git("rev-parse", "HEAD") != git("rev-parse", "FETCH_HEAD"):
        sys.exit("Local and remote main differ. Sync the checkout before publishing.")
    if shared.is_symlink() or not shared.is_file():
        sys.exit("PROMPT.md must be a regular file.")
    diff = git("diff", "HEAD", "--", shared.name)
    if not diff:
        print("No shared prompt edits.")
        return
    sensitive = (r"BEGIN .*PRIVATE KEY|github_pat_|ghp_|sk-[a-z0-9]{16}|/home/[^/ ]+/|"
                 r"(?:token|secret|password|api_key)\s*[:=]\s*\S+")
    if re.search(sensitive, shared.read_text(), re.IGNORECASE):
        sys.exit("Possible sensitive information in PROMPT.md. Move private details to chrinux prompt.")
    print(diff)
    if input("Commit and push only these public PROMPT.md changes? [y/N] ").lower() != "y":
        return
    if git("diff", "HEAD", "--", shared.name) != diff:
        sys.exit("The prompt changed during review. Run the command again.")
    git("commit", "--only", "-m", "docs: Update shared agent preferences", "--", shared.name)
    git("push", "origin", "HEAD:main")
    print("Published", git("rev-parse", "--short", "HEAD"))


def project():
    """Suggest project rules from known filenames without reading source or secrets."""
    folder = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    if any((folder / name).is_symlink() for name in ("AGENTS.md", "CLAUDE.md")):
        sys.exit("Review linked project instructions manually before adapting this project.")
    rules = {
        "angular.json": "Keep Angular pages, shared components, services and models in the existing app layout.",
        "pom.xml": "Use the existing Maven build. For Spring MVC, keep database queries in repositories.",
        "package.json": "Use existing package scripts and the package manager indicated by the lockfile.",
        "pyproject.toml": "Use the Python environment, formatter and tests configured in pyproject.toml.",
        "Makefile": "Check the Makefile for development and verification targets. Keep its help current.",
        "Dockerfile": "Check container builds and identify affected production containers before release.",
        "compose.yaml": "Check Compose services and highlight affected production containers.",
        "docker-compose.yml": "Check Compose services and highlight affected production containers.",
    }
    lines = ["## Project guidance", "", "Check local documentation and tests before editing. Update agent guidance when conventions change."]
    for base in (folder, folder / "frontend", folder / "backend"):
        for filename, rule in rules.items():
            path = base / filename
            if path.is_file():
                lines.append(f"- `{path.relative_to(folder)}` — {rule}")
    body = "\n".join(lines)
    print(folder, body, sep="\n")
    if input("Add this guidance to the project's agent files? [y/N] ").lower() != "y":
        return
    replace_block(folder / "AGENTS.md", "chrinux-project", body)
    claude = folder / "CLAUDE.md"
    if not claude.exists() or "@AGENTS.md" not in claude.read_text().splitlines():
        replace_block(claude, "chrinux-project", "@AGENTS.md")


def main(args):
    if args == ["project"]:
        project()
        return
    if args in (["edit"], ["--shared"]):
        target = shared if args == ["--shared"] else private
        if target == private:
            private.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            private.touch(mode=0o600, exist_ok=True)
            private.chmod(0o600)
        subprocess.run(["bash", repo / "dependencies.sh", "editor"], check=True)
        subprocess.run(["nano", target], check=True)
    elif args in (["push"], ["pull"]):
        sync(args[0])
    elif args and args != ["apply"]:
        sys.exit("Usage: chrinux prompt [--shared|apply|pull|push] or chrinux project")
    refresh()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, EOFError, subprocess.CalledProcessError) as error:
        sys.exit(f"Chrinux: {error}")
