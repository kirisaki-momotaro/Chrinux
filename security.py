"""Install the optional security skills without taking ownership of personal files."""
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
import re
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

from agent_prompt import check_block, instruction_files, replace_block, repo

# Pin the skill sources independently. Insecure Defaults later became a Claude-only workflow.
sources = (
    ("openai", "49f948faa9258a0c61caceaf225e179651397431",
     "0bdf4c58d334509076ff62d92dbe38fc5e44bcdc1d21b27cc500cccc9ec3bfe0",
     {"security-best-practices": "skills/.curated", "security-threat-model": "skills/.curated"}),
    ("trailofbits", "c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5",
     "43cd8f28dc27b65b04c01e5e9857af31573ceea1f17e75e5e38883c214019ba8",
     {"sharp-edges": "plugins/sharp-edges/skills"}),
    ("trailofbits", "9ea55c598763f7cb87ab56933d773d7dc34344a0",
     "f59a00ebc0f92d849c89ff6c3c33d27a2b837bd860f79acac66d1105a0bdde9f",
     {"insecure-defaults": "plugins/insecure-defaults/skills"}),
)
skills = ["security-checks"] + [name for *_, paths in sources for name in paths]
base = Path.home() / ".local/share/linux-custom-commands/security"
# Keep learning tools on their own release so they never enable security rules.
learning_sources = (
    ("anthropics/claude-plugins-official", "c9308d8f85c0dd11919e9c9620743e5246980241",
     "3129a20061a00ffddb0ac0c4b3901579ae2def97287261fd0368db7ddbd1c1a5",
     {"playground": "plugins/playground/skills"}),
    ("janestreet/agent_skills", "45a7e47ad18b692e0df94df5619bc38b482f3d51",
     "92c9eefbe2b61a3da05a698dea33b1efa3dabd832699b8d99ce8a73fd7347470",
     {"socratic-tutor": ""}),
)
learning_base = base.parent / "learning"
learning_skills = [name for *_, paths in learning_sources for name in paths]
tag = "chrinux-security"
rules = """## Security checks

Select skills by intent and risk, and reassess as the task changes. Load sharp-edges with Ponytail on coding tasks. Use insecure-defaults for production configuration, permissions and missing settings. Use security-best-practices for security-sensitive Python, JavaScript/TypeScript and Go.

Before designing or implementing features that change access, trust boundaries or sensitive data flows, use security-threat-model. Examples include login, roles, sharing, uploads, payments and integrations. Plan safeguards and tests without a separate report.

When asked to run security checks or review security, follow security-checks within the requested scope. Keep reviews read-only and report in chat unless asked for changes or a file. Keep existing pre-commit checks."""
# Upstream expects an explicit audit request. Feature work only needs targeted guidance.
guidance = {
    "security-threat-model": "Before designing or building features that change access, trust boundaries or sensitive data flows, identify safeguards and tests. Use the full threat model workflow only for a requested report.",
    "security-best-practices": "Apply secure coding practices to relevant Python, JavaScript/TypeScript and Go changes and security reviews.",
}


def skill_dirs():
    return Path.home() / ".agents/skills", instruction_files()[1].parent / "skills"


def managed(path, base):
    """Recognize our links even when the target needs repair."""
    return path.is_symlink() and path.readlink() == base / "current" / path.name


def release_path():
    """Include reference updates and local workflow changes in the installed version."""
    version = sha256(str((sources, guidance)).encode())
    version.update((repo / "security-checks/SKILL.md").read_bytes())
    return base / version.hexdigest()


def learning_release():
    return learning_base / sha256(str(learning_sources).encode()).hexdigest()


def bundle_status(base, skills, release):
    """Compare local links with the pinned release without reading personal skills."""
    current = base / "current"
    if not current.is_symlink():
        return "Off"
    if current.readlink() != release or not all((directory / name / "SKILL.md").is_file()
                                               for directory in skill_dirs() for name in skills):
        return "Needs refresh"
    if not all(managed(directory / name, base) for directory in skill_dirs() for name in skills):
        return "Personal skills"
    return "Enabled"


def security_status():
    """Only show presence and freshness, never personal instruction text."""
    try:
        texts = [file.read_text() if file.is_file() else "" for file in instruction_files()]
        if not any(f"<!-- {tag} -->" in text for text in texts):
            return "Off"
        block = f"<!-- {tag} -->\n{rules}\n<!-- /{tag} -->"
        if not all(block in text for text in texts) or not (base / "current").is_symlink():
            return "Needs refresh"
        return bundle_status(base, skills, release_path())
    except (OSError, RuntimeError, UnicodeError):
        return "Check failed"


def download_skills(stage, sources):
    """Check each pinned download before copying just the requested skill folders."""
    for owner, revision, digest, paths in sources:
        repository = owner if "/" in owner else owner + "/skills"
        try:
            with urlopen(f"https://codeload.github.com/{repository}/zip/{revision}", timeout=35) as response:
                data = response.read(16 * 1024 * 1024)
        except (OSError, HTTPException) as error:
            raise RuntimeError(f"Could not download {owner} skills. Check network access.") from error
        if sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Checksum mismatch for {owner} skills. Aborting setup.")
        with ZipFile(BytesIO(data)) as archive:
            for name, folder in paths.items():
                prefix = str(Path(f"{repository.split('/')[-1]}-{revision}") / folder / name) + "/"
                for member in archive.namelist():
                    if not member.startswith(prefix) or member.endswith("/"):
                        continue
                    relative = Path(member[len(prefix):])
                    if relative.is_absolute() or ".." in relative.parts:
                        raise RuntimeError("Unsafe skill path.")
                    target = stage / name / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(member))
                file = stage / name / "SKILL.md"
                text = file.read_text()
                # Never grant tools extra permissions when activating a skill.
                text = re.sub(r"(?m)^allowed-tools:.*\n", "", text)
                if name in guidance:
                    text = re.sub(r"(?m)^description: .*", "description: " + guidance[name], text, count=1)
                    text = text.replace("\n---\n", "\n---\n\n<!-- Adapted by Chrinux -->\n" + guidance[name]
                                        + " Report in chat unless asked for a file.\n", 1)
                    text = text.replace("- Write the final Markdown to a file named", "- Only when requested, write a file named")
                    text = text.replace("When producing a report, you should write", "When asked for a report file, write")
                file.write_text(text)


def install_skills(base, skills, release, sources):
    """Switch a bundle together only after the downloads pass verification."""
    current = base / "current"
    base.mkdir(parents=True, exist_ok=True)
    for directory in skill_dirs():
        directory.mkdir(parents=True, exist_ok=True)
        for name in skills:
            path = directory / name
            if managed(path, base):
                continue
            if (path.exists() or path.is_symlink()) and not (path / "SKILL.md").is_file():
                raise RuntimeError(f"Check the existing {name} skill before retrying.")

    with tempfile.TemporaryDirectory(dir=base) as temp:
        stage = Path(temp)
        if not all((release / name / "SKILL.md").is_file() for name in skills):
            bundle = stage / "skills"
            download_skills(bundle, sources)
            if "security-checks" in skills:
                (bundle / "security-checks").mkdir()
                shutil.copyfile(repo / "security-checks/SKILL.md", bundle / "security-checks/SKILL.md")
            if release.exists():
                # Preserve the damaged copy until the verified replacement is ready.
                backup = Path(tempfile.mkdtemp(dir=base, prefix="incomplete-"))
                release.rename(backup / "skills")
            bundle.rename(release)
        link = stage / "current"
        link.symlink_to(release)
        link.replace(current)

    # Never make a personal skill from one agent available to the other.
    for directory in skill_dirs():
        for name in skills:
            path = directory / name
            if not path.exists():
                path.symlink_to(current / name)
            elif not managed(path, base):
                print(f"Keeping personal {name} instead of the bundled skill for this agent.")


def install_learning():
    install_skills(learning_base, learning_skills, learning_release(), learning_sources)


def learning_status():
    try:
        return bundle_status(learning_base, learning_skills, learning_release())
    except (OSError, RuntimeError):
        return "Check failed"


def install_security_skills():
    """Install verified skill files without changing either global prompt."""
    install_skills(base, skills, release_path(), sources)


def configure_security(enable):
    """Keep these rules independent of the two general prompt choices."""
    files = instruction_files()
    body = rules if enable else ""
    try:
        for file in files:
            check_block(file, tag, body)
        if enable:
            install_security_skills()
        for file in files:
            replace_block(file, tag, body)
    except (SystemExit, UnicodeError) as error:
        raise RuntimeError("Check security markers and encoding in both agent instruction files.") from error
