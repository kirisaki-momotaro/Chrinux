# Chrinux development

Use the current branch unless the user requests another one. Keep Bash dependency checks in dependencies.sh and the Python menu in setup.py. Run `make test` before committing. Keep this guide and the README current. Use commit subjects like `feat: Add a command`.

Keep [tutorial tools](README.md#optional-local-tutorial-recording) opt-in. Test setup with fake package managers and GPU probes in a temporary home. Preserve CPU operation without NVIDIA. Keep driver checks read-only and driver installation separate from video setup and batch updates. Test explicit confirmation, cancellation and the Ubuntu package filter. Verify changes to narration with a short fictional scene, checking both the WAV and the word timings. Keep Motion Canvas and esbuild in the private tutorial environment. Keep [record-tutorial](record-tutorial/SKILL.md) aligned with the installer. Test repeat installs and personal skill preservation for both agents. Verify animation setup by bundling a short scene. Never track model weights or recordings.

WORKFLOW.md contains the default Chrinux repository workflow. Keep {{CHRINUX_REPO}} portable and preserve approval and privacy checks. PROMPT.md contains opt-in personal preferences. Test each selection separately, removal and migration from the old combined block. Keep local additions, private originals, secrets, account names, machine paths and deployment details out of tracked guidance. Agent setup must preserve existing instructions outside managed blocks. Project adaptation runs from the caller's directory. Prompt operations run in the Chrinux checkout. Test changes with isolated home, Codex and Claude configuration directories.

Keep option descriptions in setup.py and confirmation dialogs in terminal_ui.py. Default to No, include the consequences and show the diff before publishing. The in-app guide reads README.md. For menu changes, check the plain inset menu frame below the portrait in color and monochrome, the compact spaniel at 50×21, the full sprite and pixel wordmark at 80×27, keyboard navigation and cancellation. Test screenshot changes with GSETTINGS_BACKEND=keyfile and a temporary XDG_CONFIG_HOME. Exercise SSH and publishing with temporary checkouts and fake identities. Keep SSH selection local to the checkout. Keep command publishing out of the menu. Manual prompt publication requires confirmation. In the two shared editors, saving and exiting authorizes automatic publication of only the selected file. Check GitHub access and fast-forward before editing. Test against a temporary bare remote, including offline access, scan failures and unrelated staged work. Check both curves of the speech bubble and verify keys interrupt its animation immediately. Check the KOUSHIN update sign, train, cassette and rocket in color and monochrome, restore the cursor on failure and keep redirected output plain. Keep D for offline diffs and reload the launcher after Update Chrinux.

AI_PROMPT.md holds portable text for the four ai modes. Never copy a local prompt file, model choice, helper or backup into Git. Quote prompt text as literal data for the shell helper. Validate all four sections before automatic publication. Keep private edits and manual installation local. Test model switching, cancellation and failed downloads with a stub Ollama and isolated XDG_CONFIG_HOME. Verify Esc and arrow keys in both menus and dialogs. Test “Choose local AI model” from Chrinux and the picker in installed ai, including its noninteractive fallback. Keep terminal_ui.py installed next to dependencies.sh.

Run `gitleaks git --pre-commit --redact --staged` before committing when installed. Test installer failures with a fake release and preserve the existing binary on checksum mismatch.

Keep Plannotator opt-in. Install only the verified CLI and pinned manual Codex review skill in dependencies.sh. Preserve external binaries, personal skills, hooks and settings. Test both Linux architectures, failed checksums and repeat installs offline. Keep first installation out of U and skip prompt refresh when selecting Plannotator alone.

Keep the Security checklist independent of tools and prompts. Test OSV-Scanner and Gitleaks with fake GitHub releases and Semgrep with stub uv. V and U share scanner checks. Only explicit confirmation in Security may enable the agent rules. Keep the read-only review in security-checks/SKILL.md. Pin and verify upstream archives in security.py, strip permission grants and preserve personal skills and unrelated instructions. In isolated agent homes, test repeat installs, damaged downloads and disabling only the chrinux-security block. Never run scans on a user's project during setup.

Validate both agents' markers before installing. Keep personal skills separate between agents, repair incomplete managed releases and preserve external scanner installations. Test all three cases offline.

Keep the cross-project privacy checks in PROMPT.md independent of WORKFLOW.md. Verify them with only My prompts enabled.

Keep prompt actions in one menu each. Preserve the private preferences file when changing the UI. Add read-only checks in tool_status.py for new tools, with fixed public release URLs and offline tests. Never display raw agent instructions or subprocess errors in the report. Keep version comparisons separate from service health. When adding results, check the status_rows markers and counts in terminal_ui.py at narrow and wide sizes, including NO_COLOR.

Use the same read-only scan for V and U. Test the lucky cat, sushi conveyor and Ollama startup cup with stubs. Keep menu colors separate from dialog pairs 58–62 and verify the speech bubble after closing status. Test missing and outdated tools, skipped unknown versions, prompt differences, cancellation and confirmed batch installation with stubs. Preserve disabled prompts and external commands.

Never replace the spaniel on any menu. Keep the neon samurai in the separate setup intro only. Verify the 47-column scene at 50×21 and 80×27, Enter to skip and Esc to cancel before running any installer.

Keep [fzf](README.md#terminal-search-and-utilities) in base command setup for Bash and Zsh. Test Ctrl+R without the optional Zsh plugins. Keep Yazi, Delta, Lazygit, Lazydocker and Bandwhich individually selectable. Preserve external installs and verify release checksums before replacement. Bandwhich 0.23.1 lacks GitHub digests, so its fallback hashes apply only to those exact archives. Never grant capture privileges automatically.

Keep Zsh optional. Test setup-zsh.sh and terminal.zsh with a temporary HOME and ZDOTDIR. Never use live package managers or chsh in tests. Verify repeated updates, failed staging, alias and theme preservation, and both outcomes of the separate login-shell question. Never track startup files, command history or backups.

Test both “Modify Chrinux with AI” choices with stub CLIs from outside the checkout. Run them in the checkout after curses releases the terminal. Preserve normal permission prompts and return home on exit.

Capture README demos from an isolated terminal with a temporary home and simulated network and service operations. Review frames for private details and check that the offline guide skips image markup.

Keep learning preferences first in PROMPT.md under **My prompts**. They take priority over other style and tool defaults. Preserve automatic explanation choices, short answers, the standalone `$` expansion and the separate local ai modes. Check learning skills with pinned, simulated archives independently of security rules. Test both agents, existing skills, repeat installs and bad checksums. Stub npm, Node and uv. Keep learning skills out of batch updates.

## Personal Linux commands

Test Chrome package selection with stub downloads and package managers. Keep browser installation opt-in.
Verify Codebase Memory setup enables auto_index after installation using a stub CLI in the temporary home.

Before adding a personal Linux command, ask whether to add it to Chrinux and publish it publicly or keep it local. Wait for an answer unless the user already specified the scope. Keep local-only commands outside this checkout and project-specific tools in their own project. Follow the steps below only for approved Chrinux additions. Respect requests to skip installation or publication.

Always check new files, diffs, outgoing commits and author metadata for private information before staging, committing or pushing. Look for secrets, personal details, machine paths and private infrastructure. Stop on a possible leak and identify the location without repeating sensitive values.

1. Check the Git remote, branch, status and upstream. Use main on kirisaki-momotaro/chrinux-linux-setup-cli. Fetch and fast-forward before editing. If there are unrelated local commits or conflicting edits, isolate the work in a detached worktree based on origin/main. Preserve existing work.
2. Add an executable file in commands/ with a shebang. Use the existing scripts as examples. Identify every runtime dependency. Add missing executable checks and package mappings to dependencies.sh for apt, dnf and pacman so setup installs them automatically. Keep optional large downloads opt-in. Test missing and already installed dependencies with fake package managers in test.sh. Document usage and dependencies in README.md. Only change shell.sh when the command needs shell integration.
3. Exercise the new command safely with temporary data and run bash test.sh. Review the diff for secrets, machine-specific paths and unrelated changes.
4. Run ./install.sh from the permanent checkout. It discovers executable files and skips collisions. If updating an existing suite command, refresh only its managed copy with install -m755 commands/NAME "$HOME/.local/share/linux-custom-commands/bin/NAME". Respect unrelated existing commands. Check what a new shell resolves.
5. With publication approval, commit just the requested files and push the requested command to origin/main. Verify the remote commit. Never force-push. If a separate worktree was necessary, fast-forward the permanent checkout when safe and install the new command there. Report the command, an example, install status and push result.
