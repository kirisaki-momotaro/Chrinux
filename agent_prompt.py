"""Manage shared defaults, private additions, and local project guidance."""
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

from terminal_ui import confirm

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


def instruction_files():
    codex = Path(os.getenv("CODEX_HOME") or home / ".codex")
    claude = Path(os.getenv("CLAUDE_CONFIG_DIR") or home / ".claude")
    override = codex / "AGENTS.override.md"
    instructions = override if override.is_file() and override.stat().st_size else codex / "AGENTS.md"
    return instructions, claude / "CLAUDE.md"


def instruction_body():
    body = f"""## Personal Linux commands

When I ask for a personal Linux command from any directory, ask me first:
"Add this command to Chrinux and publish it on public GitHub, or keep it local?"
Wait for my answer before changing Chrinux. If I already specified the scope, follow it.
Keep local-only commands outside the checkout and project-specific tools in their project.
For approved Chrinux additions, read `{repo}/AGENTS.md` and follow it in `{repo}`.
Test and install the command. Commit and push only if I approved publication.

Always check for private information before adding files, committing or pushing.
Review new files, diffs, outgoing commits and author metadata for credentials, personal
details, private paths and infrastructure. If unsure, stop and flag the location
without quoting the sensitive value. Never publish private information.

## Working preferences

For each project, first inspect its instructions, manifests, build targets and tests.
Adapt the examples below to the actual stack and follow project conventions.
Treat the example layout as guidance for matching frameworks only.
Use available agent models and skills. Keep credentials, private paths and infrastructure details out of tracked instructions.

{shared.read_text().rstrip()}"""
    if private.is_file() and private.read_text().strip():
        body += "\n\n## Private additions\n\n" + private.read_text().rstrip()
    return body


def refresh():
    body = instruction_body()
    for file in instruction_files():
        replace_block(file, "linux-custom-commands", body)
    print("Start new Codex and Claude Code sessions to load the changes.")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def check_remote():
    remote = "kirisaki-momotaro/chrinux-linux-setup-cli.git"
    urls = {f"git@github.com:{remote}", f"https://github.com/{remote}"}
    if git("branch", "--show-current") != "main" or git("remote", "get-url", "origin") not in urls:
        sys.exit("Use the Chrinux main checkout with the expected origin.")
    if git("remote", "get-url", "--push", "--all", "origin") not in urls:
        sys.exit("Unexpected push destination.")


def choose_ssh(name):
    """Test first so an unusable key cannot replace a working configuration."""
    check_remote()
    if name == "default":
        if confirm("Restore default SSH settings?", "Remove the SSH command override for this checkout. Git will use your normal SSH configuration. Your key files stay in place."):
            result = subprocess.run(["git", "config", "--local", "--unset-all", "core.sshCommand"], cwd=repo)
            if result.returncode not in (0, 5):
                result.check_returncode()
        return
    if not git("remote", "get-url", "origin").startswith("git@github.com:"):
        sys.exit("This checkout uses HTTPS. SSH selection requires an SSH remote.")
    if os.getenv("GIT_SSH_COMMAND"):
        sys.exit("GIT_SSH_COMMAND overrides checkout settings. Unset it and retry.")
    public = home / ".ssh" / name
    if not re.fullmatch(r"[\w.-]+\.pub", name) or not public.is_file():
        sys.exit("Select an existing .pub file.")
    # An agent-backed identity can use its public file even without a private file on disk.
    identity = public.with_suffix("") if public.with_suffix("").is_file() else public
    command = "ssh -o IdentitiesOnly=yes -i " + shlex.quote(str(identity))
    if not confirm("Change GitHub SSH identity?", f"Test {name} with GitHub. On success, replace this checkout's SSH setting with the selected identity path. Key contents stay local."):
        return
    git("-c", "core.sshCommand=" + command, "ls-remote", "--exit-code", "origin", "refs/heads/main")
    git("config", "--local", "core.sshCommand", command)
    print("Repository read access verified. SSH selection saved locally.")


def pick_command():
    """Limit publication to one changed executable in the suite."""
    names = git("ls-files", "--modified", "--others", "--exclude-standard", "--", "commands").splitlines()
    names += git("diff", "--cached", "--name-only", "--", "commands").splitlines()
    candidates = []
    for name in sorted(set(names)):
        path = repo / name
        if (re.fullmatch(r"commands/[A-Za-z0-9_][A-Za-z0-9_.-]*", name)
                and path.is_file() and not path.is_symlink() and os.access(path, os.X_OK)
                and path.resolve().parent == repo / "commands"):
            candidates.append(path)
    if not candidates:
        sys.exit("No changed executable commands to publish.")
    for number, path in enumerate(candidates, 1):
        print(f"{number}) {path.name}")
    selection = input("Command number (Enter cancels): ").strip()
    if not selection:
        return None
    if not selection.isdecimal() or not 1 <= int(selection) <= len(candidates):
        sys.exit("Invalid command number.")
    return candidates[int(selection) - 1]


def publish(path):
    """Review one file and preserve unrelated staged work."""
    if path.is_symlink() or not path.is_file():
        sys.exit("Choose a regular file.")
    name = str(path.relative_to(repo))
    contents = path.read_bytes()
    if b"\0" in contents or not contents:
        sys.exit("Only nonempty text files can be published.")
    sensitive = (r"BEGIN .*PRIVATE KEY|ssh-(?:rsa|ed25519)\s+AAAA|github_pat_|gh[pousr]_|"
                 r"sk-[a-z0-9_-]{16}|AKIA[A-Z0-9]{16}|"
                 r"/(?:home|Users)/[^/ ]+/|https?://[^/\s]+:[^/\s]+@|"
                 r"(?:token|secret|password|api[_-]?key)\s*['\"]?\s*[:=]\s*\S+")
    if re.search(sensitive, contents.decode(), re.IGNORECASE):
        sys.exit("Possible sensitive information. Review the file locally.")
    git("fetch", "origin", "main")
    base = git("rev-parse", "HEAD")
    if base != git("rev-parse", "FETCH_HEAD"):
        sys.exit("Local and remote main differ. Sync the checkout before publishing.")
    tracked = bool(git("ls-files", "--", name))
    if tracked:
        diff = git("diff", "--no-ext-diff", "--no-textconv", "HEAD", "--", name)
    else:
        diff = "\n".join("+" + line for line in contents.decode().splitlines())
    if not diff:
        print("No changes to publish.")
        return
    if any(ord(char) < 32 and char not in "\n\t" for char in diff):
        sys.exit("Control characters in diff. Review the file locally.")
    details = f"Commit only {name} and push to the public Chrinux repository on GitHub (main). Anyone can read the content and commit metadata."
    if any("@users.noreply.github.com>" not in git("var", role)
           for role in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT")):
        details += " Your configured email will be public."
    if not confirm("Publish to GitHub?", details + "\n\n" + diff):
        return False
    if path.is_symlink() or path.read_bytes() != contents or git("rev-parse", "HEAD") != base:
        sys.exit("The checkout changed during review. Run the command again.")
    if not tracked:
        git("add", "--intent-to-add", "--", name)
    message = "docs: Update shared agent preferences" if path == shared else f"feat: Update {path.name} command"
    git("commit", "--only", "-m", message, "--", name)
    commit = git("rev-parse", "HEAD")
    if (git("rev-parse", commit + "^") != base or git("diff", "--name-only", base, commit) != name
            or subprocess.check_output(["git", "show", f"{commit}:{name}"], cwd=repo) != contents):
        sys.exit("Unexpected committed changes. Review the local commit before pushing.")
    git("push", "origin", commit + ":refs/heads/main")
    print("Published", commit[:8])
    return True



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
    if not confirm("Update project guidance?", f"Write marked sections in AGENTS.md and CLAUDE.md under {folder}. Changes stay local.\n\n{body}"):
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
    elif len(args) == 1 and args[0].startswith("ssh:"):
        choose_ssh(args[0][4:])
        return
    elif args in (["push"], ["publish-command"]):
        check_remote()
        if args == ["publish-command"]:
            path = pick_command()
            if path:
                publish(path)
            return
        if not publish(shared):
            return
    elif args in (["pull"], ["update"]):
        check_remote()
        details = "Fast-forward the Chrinux checkout from GitHub main. "
        if args == ["update"]:
            details += "Run the updated installer and replace managed command copies with the latest versions."
        else:
            details += "Apply the updated shared prompt to both agents on this machine."
        if not confirm("Pull Chrinux updates?", details):
            return
        git("pull", "--ff-only", "origin", "main")
        if args == ["update"]:
            subprocess.run([repo / "install.sh", "--update"], cwd=repo, check=True)
            return
    elif args and args != ["apply"]:
        sys.exit("Usage: chrinux prompt [--shared|apply|pull|push] or chrinux project")
    refresh()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, EOFError, UnicodeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Chrinux: {error}")
