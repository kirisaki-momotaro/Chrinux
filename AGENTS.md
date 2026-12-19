# Personal Linux commands

When asked to create a reusable personal Linux shell command, work in this checkout even if the request came from another project. Keep project-specific tooling in its own project. Follow explicit requests to keep a change local or skip installation or publication.

1. Check the Git remote, branch, status and upstream. Use main on kirisaki-momotaro/linux-custom-commands. Fetch and fast-forward before editing. If there are unrelated local commits or conflicting edits, isolate the work in a clean worktree based on origin/main. Preserve existing work.
2. Add an executable file in commands/ with a shebang. Use the existing scripts as examples. Document usage and dependencies in README.md. Only change shell.sh when the command needs shell integration.
3. Exercise the new command safely with temporary data and run bash test.sh. Review the diff for secrets, machine-specific paths and unrelated changes.
4. Run ./install.sh from the permanent checkout. It discovers executable files and skips collisions. If updating an existing suite command, refresh only its managed copy with install -m755 commands/NAME "$HOME/.local/share/linux-custom-commands/bin/NAME". Respect unrelated existing commands. Check what a new shell resolves.
5. Commit only the requested files and push the requested command to origin/main. Verify the remote commit. Never force-push. If a separate worktree was necessary, fast-forward the permanent checkout when safe and install the new command there. Report the command, an example, install status and push result.
