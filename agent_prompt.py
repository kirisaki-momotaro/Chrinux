"""Manage the command workflow, personal preferences and local project guidance."""
from contextlib import nullcontext
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

from terminal_ui import confirm, prompt_tape

repo = Path(__file__).resolve().parent
personal = repo / "PROMPT.md"
ai_template = repo / "AI_PROMPT.md"
workflow = repo / "WORKFLOW.md"
prompt_names = {"workflow": "Chrinux workflow", "mine": "My prompts"}
home = Path.home()
private = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config") / "chrinux/preferences.md"
choices_file = private.with_name("enabled-prompts")


def check_block(file, tag, body):
    """Validate markers without writing, so a group of files can be checked first."""
    start, end = f"<!-- {tag} -->", f"<!-- /{tag} -->"
    original = file.read_text() if file.exists() else ""
    if start in body or end in body or original.count(start) != original.count(end) or original.count(start) > 1:
        sys.exit(f"Check the {tag} markers in {file} and your prompt.")
    if start in original and original.index(end) < original.index(start):
        sys.exit(f"Invalid marker order in {file}")
    return original, start, end


def replace_block(file, tag, body):
    """Update only our marked section, preserving the user's surrounding instructions."""
    original, start, end = check_block(file, tag, body)
    before, marker, rest = original.partition(start)
    if marker:
        after = rest.partition(end)[2]
    else:
        before += "\n\n" if original else ""
        after = "\n"
    if body:
        updated = before + start + "\n" + body + "\n" + end + after
    else:
        if not marker:
            return
        updated = before + after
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


def prompts_installed():
    return any(file.is_file() and "<!-- linux-custom-commands -->" in file.read_text()
               for file in instruction_files())


def prompt_choices():
    """Keep earlier combined installs intact. New machines start with only the workflow."""
    if choices_file.exists():
        saved = set(choices_file.read_text().split())
        if not saved <= prompt_names.keys():
            sys.exit("Unknown prompt selection. Check the enabled-prompts settings file.")
        return saved
    for file in instruction_files():
        if file.is_file():
            block = file.read_text().partition("<!-- linux-custom-commands -->")[2].partition("<!-- /linux-custom-commands -->")[0]
            if block:
                return {key for key, heading in (("workflow", "## Personal Linux commands"), ("mine", "## Working preferences")) if heading in block or (key == "workflow" and "## Personal macOS commands" in block)}
    return {"workflow"}


def personal_body():
    body = f"""## Working preferences

For each project, first inspect its instructions, manifests, build targets and tests.
Adapt the examples below to the actual stack and follow project conventions.
Treat the example layout as guidance for matching frameworks only.
Use available agent models and skills. Keep credentials, private paths and infrastructure details out of tracked instructions.

{personal.read_text().rstrip()}"""
    if private.is_file() and private.read_text().strip():
        body += "\n\n## Private additions\n\n" + private.read_text().rstrip()
    return body


def instruction_body(enabled):
    parts = []
    if "workflow" in enabled:
        # Expand the checkout path locally so the published template stays portable.
        guidance = workflow.read_text().rstrip()
        if sys.platform == "darwin":
            guidance = guidance.replace("personal Linux command", "personal macOS command")
            guidance = guidance.replace("Personal Linux commands", "Personal macOS commands")
        parts.append(guidance.replace("{{CHRINUX_REPO}}", str(repo)))
    if "mine" in enabled:
        parts.append(personal_body())
    return "\n\n".join(parts)


def refresh(enabled):
    body = instruction_body(enabled)
    if enabled and not body.strip():
        sys.exit("The selected prompt is empty. Check the template before applying.")
    for file in instruction_files():
        check_block(file, "linux-custom-commands", body)
    for file in instruction_files():
        replace_block(file, "linux-custom-commands", body)
    choices_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    choices_file.write_text(" ".join(sorted(enabled)) + "\n")
    print("Start new Codex and Claude Code sessions to load the changes.")


def configure(enabled, *, ask=confirm):
    if "mine" not in enabled and private.with_name("profiles.json").exists():
        from agent_profiles import preferences
        if preferences()["agents"]:
            sys.exit("Disable Chrinux agents before turning off their shared My prompts instructions.")
    removed = prompt_choices() - enabled
    if removed and prompts_installed():
        names = ", ".join(prompt_names[key] for key in sorted(removed))
        if not ask("Turn off prompts?", f"Remove {names} from Codex and Claude Code on this machine? Your template files and other instructions stay intact. No keeps your previous prompt settings."):
            return
    refresh(enabled)


def git(*args, progress=None):
    if args[0] in ("pull", "fetch", "push"):
        # Fail closed on unreachable remotes instead of waiting for credentials.
        with progress or nullcontext():
            result = subprocess.run(["git", *args], cwd=repo, text=True, timeout=45,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE if progress else None,
                                    env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        # Keep errors visible after the animation restores the original screen.
        if result.returncode and result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        result.check_returncode()
        return result.stdout.strip()
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def check_remote():
    urls = {prefix + "kirisaki-momotaro/" + name + ".git"
            for prefix in ("git@github.com:", "https://github.com/")
            for name in ("Chrinux", "chrinux", "chrinux-linux-setup-cli")}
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


def file_diff(name):
    """Compare one file with the last commit, including staged and unstaged edits."""
    return git("diff", "--no-color", "--no-ext-diff", "--no-textconv", "HEAD", "--", name)


def private_email():
    return all("@users.noreply.github.com>" in git("var", role)
               for role in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"))


def sync_editor(path, *, new=False, local=False):
    """Only start Nano from a clean copy of the public branch."""
    check_remote()
    name = str(path.relative_to(repo))
    # A local role may be shared for the first time, but never absorb staged edits.
    expected = f"?? {name}" if local else ""
    if git("status", "--porcelain", "--untracked-files=all", "--", name) != expected:
        sys.exit(f"Review local changes to {path.name} first. Press D to see them.")
    if not private_email():
        sys.exit("Set a GitHub no-reply email for this checkout before auto-publishing.")
    git("pull", "--ff-only", "origin", "main",
        progress=prompt_tape(path.name, "Loading from GitHub main...", editing=True, scene="crane" if path.parent == repo / "agents" else "train"))
    base = git("rev-parse", "HEAD")
    if base != git("rev-parse", "FETCH_HEAD"):
        sys.exit("Local commits need review. No automatic push.")
    # A public repository can be readable even when this account cannot push.
    git("push", "--dry-run", "origin", "HEAD:refs/heads/main",
        progress=prompt_tape(path.name, "Checking push access...", editing=True))
    if (path.parent.is_symlink() or path.is_symlink() or (path.exists() if new else not path.is_file())
            or git("status", "--porcelain", "--untracked-files=all", "--", name) != expected):
        sys.exit("Check the selected file. New names must be unused and existing files must be clean.")
    return base


def edit_shared(path, *, new=False):
    """Edit a prompt or role. Compare against the post-pull file so exiting is safe."""
    role = path.parent == repo / "agents"
    before = path.read_bytes() if path.is_file() and not path.is_symlink() else None
    local = role and not new and before is not None and not git("ls-files", "--", str(path.relative_to(repo)))
    base = sync_editor(path, new=new, local=local)
    if new:
        path.parent.mkdir(exist_ok=True)
    original = None if new else path.read_bytes()
    subprocess.run(["bash", repo / "dependencies.sh", "editor"], check=True)
    if local:
        print("Local agent. Review the entire file before sharing it publicly.", flush=True)
    else:
        print(f"Saving and exiting publishes {path.name} publicly on GitHub.", flush=True)
    subprocess.run(["nano", path], check=True)
    if new and not path.exists():
        return
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        sys.exit("Review the selected file before syncing.")
    edited = path.read_bytes() != original
    if edited:
        check_remote()
        if path == ai_template:
            subprocess.run([repo / "commands/ai", "--validate-prompt"], check=True)
        if not publish(path, editor_base=base, first_share=local):
            return
    if path == ai_template and (edited or original != before):
        subprocess.run([repo / "commands/ai", "--apply-prompt"], check=True)
    sync_roles()


def sync_roles():
    """A pull from any shared editor may also bring changes to other roles."""
    if "mine" in prompt_choices():
        refresh(prompt_choices())
    if private.with_name("profiles.json").exists():
        from agent_profiles import sync
        sync()


def publish(path, *, editor_base=None, delete=False, first_share=False):
    """Review one file and preserve unrelated staged work."""
    role = path.parent == repo / "agents"
    if role:
        from agent_profiles import role_file, definition
        if path != role_file(path.stem) or not editor_base:
            sys.exit("Select an agent from the Agents menu.")
        if not delete and path.is_file():
            definition(path)
    if path.is_symlink() or not path.is_file() or (delete and not role):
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
    prompt = path in (personal, workflow, ai_template)
    git("fetch", "origin", "main",
        progress=prompt_tape(name, "Checking for newer changes...") if prompt else None)
    base = git("rev-parse", "HEAD")
    if base != git("rev-parse", "FETCH_HEAD") or (editor_base and editor_base != base):
        sys.exit("Local and remote main differ. Sync the checkout before publishing.")
    tracked = bool(git("ls-files", "--", name))
    if delete:
        if not tracked or file_diff(name) or not confirm("Delete shared agent?", f"Delete {name} publicly on GitHub main and remove managed copies on sync?"):
            return False
        diff = "Delete " + name
    elif tracked:
        diff = file_diff(name)
    else:
        diff = "\n".join("+" + line for line in contents.decode().splitlines())
    if not diff:
        print("No changes to publish.")
        return
    if any(ord(char) < 32 and char not in "\n\t" for char in diff):
        sys.exit("Control characters in diff. Review the file locally.")
    details = f"Commit only {name} and push to the public Chrinux repository on GitHub (main). Anyone can read the content and commit metadata."
    hidden_email = private_email()
    if not hidden_email:
        details += " Your configured email will be public."
    if editor_base:
        if (not role and (path not in (personal, ai_template) or not tracked)) or not hidden_email:
            sys.exit("Check the prompt and Git identity before publishing.")
        if first_share:
            if tracked or not confirm("Publish local agent?", details + "\n\n" + diff):
                return False
        else:
            print(diff, flush=True)
    elif not confirm("Publish to GitHub?", details + "\n\n" + diff):
        return False
    if path.is_symlink() or path.read_bytes() != contents or git("rev-parse", "HEAD") != base:
        sys.exit("The checkout changed during review. Run the command again.")
    message = f"docs: Update {path.name}" if prompt else f"feat: Update {path.name} command"
    if role:
        message = f"feat: {'Delete' if delete else 'Update' if tracked else 'Add'} {path.stem} agent"
    if editor_base and not shutil.which("gitleaks"):
        print("Gitleaks unavailable. Only built-in privacy checks ran.", file=sys.stderr)
    elif editor_base:
        # Scan the selected change in a temporary index, leaving other staged work alone.
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(temp) / "index"))
            for command in (["git", "read-tree", base], ["git", "rm", "--cached", "--", name] if delete else ["git", "add", "--", name],
                            ["gitleaks", "git", "--pre-commit", "--redact", "--staged"]):
                subprocess.run(command, cwd=repo, env=env, check=True)
        if path.read_bytes() != contents or git("rev-parse", "HEAD") != base:
            sys.exit("The checkout changed during the scan.")
    if path.is_symlink() or path.parent.is_symlink() or path.read_bytes() != contents or git("rev-parse", "HEAD") != base:
        sys.exit("Checkout changed before committing.")
    if not tracked:
        git("add", "--intent-to-add", "--", name)
    if delete:
        path.unlink()
    try:
        git("commit", "--only", "-m", message, "--", name)
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
        if delete and not path.exists() and not path.is_symlink():
            path.write_bytes(contents)
        raise
    commit = git("rev-parse", "HEAD")
    if (git("rev-parse", commit + "^") != base or git("diff", "--name-only", base, commit) != name
            or (bool(git("ls-tree", commit, "--", name)) if delete else
                subprocess.check_output(["git", "show", f"{commit}:{name}"], cwd=repo) != contents)):
        sys.exit("Unexpected committed changes. Review the local commit before pushing.")
    if editor_base:
        check_remote()
        if git("log", "-1", "--format=%ae%n%ce", commit).count("@users.noreply.github.com") != 2:
            sys.exit("Review the local commit identity before pushing.")
    git("push", "origin", commit + ":refs/heads/main",
        progress=prompt_tape(name, "Pushing to public GitHub main...", scene="maple" if role else "rocket") if prompt or role else None)
    print("Published", commit[:8])
    return True



def edit_role(name, action):
    """Keep local switches separate from shared edits and confirmed deletions."""
    from agent_profiles import role_file
    path = role_file(name)
    if action == "delete":
        if publish(path, editor_base=sync_editor(path), delete=True):
            sync_roles()
    elif action in ("edit", "add"):
        edit_shared(path, new=action == "add")
    else:
        sys.exit("Unknown agent action.")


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
    if len(args) == 2 and args[0] == "agent":
        edit_role(args[1], "edit")
        return
    if args == ["apply"]:
        import agent_profiles as profiles
        refresh(prompt_choices())
        profiles.sync()
        return
    if args in (["mine"], ["--shared"], ["ai"]):
        edit_shared(ai_template if args == ["ai"] else personal)
        return
    if args == ["apply-ai"]:
        if confirm("Install ai prompt?", "Apply AI_PROMPT.md to all four ai modes on this machine? An existing prompt file is backed up locally. No leaves your checkout edits in place. Nothing is pushed."):
            subprocess.run([repo / "commands/ai", "--apply-prompt"], check=True)
        return
    if args == ["project"]:
        project()
        return
    if args[:1] == ["configure"] and set(args[1:]) <= prompt_names.keys():
        configure(set(args[1:]))
        return
    if args in (["edit"], ["workflow"]):
        target = private if args == ["edit"] else workflow
        if target == private:
            private.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            private.touch(mode=0o600, exist_ok=True)
            private.chmod(0o600)
        subprocess.run(["bash", repo / "dependencies.sh", "editor"], check=True)
        subprocess.run(["nano", target], check=True)
        key = "workflow" if target == workflow else "mine"
        if key not in prompt_choices() or not prompts_installed():
            print("Saved. Enable", prompt_names[key], "in setup to use it.")
            return
    elif len(args) == 1 and args[0].startswith("ssh:"):
        choose_ssh(args[0][4:])
        return
    elif args in (["push"], ["push-workflow"], ["push-ai"], ["publish-command"]):
        check_remote()
        if args == ["publish-command"]:
            path = pick_command()
            if path:
                publish(path)
            return
        publish({"push": personal, "push-workflow": workflow, "push-ai": ai_template}[args[0]])
        return
    elif args in (["pull"], ["update"]):
        check_remote()
        details = "Fast-forward the Chrinux checkout from GitHub main. "
        if args == ["update"]:
            details += "Refresh managed commands, enabled prompts, agents and Superpowers. Keep local choices and private additions."
        else:
            details += "Refresh enabled prompts, agents and Superpowers for both clients on this machine."
        if not confirm("Pull Chrinux updates?", details):
            return
        if args == ["update"]:
            progress = prompt_tape("KOUSHIN", "Updating Chrinux from GitHub...", scene="update")
        else:
            progress = prompt_tape("PROMPTS", "Syncing from GitHub main...", scene="train")
        git("pull", "--ff-only", "origin", "main", progress=progress)
        if args == ["update"]:
            subprocess.run([repo / "install.sh", "--update"], cwd=repo, check=True)
        # Run the freshly pulled code, including any updated agent format.
        subprocess.run([sys.executable, "-B", repo / "agent_prompt.py", "apply"], cwd=repo, check=True)
        return
    elif args:
        sys.exit("Usage: chrinux prompt [workflow|mine|ai|agent NAME|apply|apply-ai|pull|push|push-workflow|push-ai] or chrinux project")
    refresh(prompt_choices())


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, EOFError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"Chrinux: {error}")
