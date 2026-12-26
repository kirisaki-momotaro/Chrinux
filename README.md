# Chrinux Setup

A portable Bash and Zsh toolkit for opening projects, managing ports and files, and asking a local AI. Add commands from anywhere with Codex or Claude Code.

![Chrinux home menu, keyboard navigation through setup, toggling My prompts, browsing a sample status report, and opening the Prompts menu](docs/demos/setup-demo.gif)

## Install on a Mac

In Apple’s Terminal app, Chrinux adjusts how it draws pixel art so the menu and animations keep the detail shown in the demos. It uses the existing terminal font and leaves your settings alone.

Use a native terminal with Git, [Homebrew](https://brew.sh) on PATH and Python 3.10 or later with curses. Keep the checkout in place so the launchers can find it.

~~~bash
git clone git@github.com:kirisaki-momotaro/Chrinux.git ~/Chrinux
cd ~/Chrinux
./install.sh
~~~

Open a fresh terminal and run `chrinux`. The installer adds the shared shell hook to Bash and Zsh, initializes missing ai prompts and installs commands under `~/.local/share/linux-custom-commands`. This directory name is shared with Linux. Existing commands are skipped by default. To refresh managed commands, run `./install.sh --update`.

- **Desktop** — `files` opens folders or reveals files in Finder. `openrepo` tries the VS Code CLI, the VS Code app, Cursor and then Finder. Mac Screenshot opens the toolbar normally bound to Shift+Command+5.
- **Tools** — Homebrew handles Mac software and casks. Python utilities use separate environments. The Zsh toolkit is optional. Mac graphics reports hardware information and leaves drivers to Software Update.
- **Local AI** — Choose an Ollama model from the menu. On Mac, `ai` uses Ollama directly for questions, pipelines, `-v`, `-c`, `-e` and `-m`. The default Mac path needs no private repository. An existing helper checkout or an explicit `LIL_HELPER_URL` selects the original helper. Local prompts are preserved on update.
- **Video** — The optional tutorial stack targets Apple Silicon, macOS 15 or later and native ARM64 packages. It uses CPU narration, a private Node runtime and the same model checksum checks as Linux. It downloads several GB only when selected.
- **Development** — Run `make test` for offline Mac and Zsh checks. Installers and external applications are simulated. Run the Linux tests on Ubuntu separately.

## Install on a Linux machine

Run as your regular user with Git and Bash installed. If you have Make, `make help` lists the setup and test shortcuts. Use a permanent checkout so agents can find it later.

~~~bash
git clone git@github.com:kirisaki-momotaro/Chrinux.git ~/chrinux-linux-setup-cli
cd ~/chrinux-linux-setup-cli
./chrinux-setup
~~~

Chrinux opens a keyboard menu with a gold and peach pixel wordmark beside a chestnut cocker spaniel. A plain title replaces the wordmark when space or character support is limited. A slim wooden frame surrounds the menu options below the portrait. A smaller version fits short terminals. Use **Up/Down** or **j/k** to move, **Home/End** to jump, **Enter** to choose, **Esc** to go back and **q** to quit. The dog explains the highlighted option in a rounded pixel speech bubble. Press a key at any time to skip the animation. Press **?** for the offline guide from any menu. Use a terminal at least 50 columns wide and 21 lines high. Set `NO_COLOR=1` for monochrome. Menus and dialogs wait 40 ms to distinguish Esc from arrow keys. Set `ESCDELAY` in milliseconds to override this on slow connections.

| Home menu | What it does |
| --- | --- |
| Tools | Scroll through the categories. **Space** queues an installer, **A** selects or clears the current category and **Enter** runs the selection. **T** toggles whether agents may use the highlighted tool. **Esc** clears that queue. |
| Skills | Space changes local skill use. Enter installs or refreshes the selected bundle. Review the confirmation before installing. |
| Agents | Space switches a role on or off locally. A adds a shared role, Enter edits, D shows changes and X requests public deletion. |
| Prompts (**p**) | **Security rules** comes first, then PROMPT.md and AI_PROMPT.md. Changes to the security switch stay local. Saving either file in Nano publishes it publicly. |
| Update Chrinux + sync | The neon 更新 (KOUSHIN) sign runs while Git pulls from main. Chrinux then refreshes managed commands, enabled prompts, roles and Superpowers. Reloads the menu automatically and preserves external commands and your overwrite setting. |
| Choose local AI model | List installed Ollama models, open Ollama or download a new model. Save the default for `ai` on this machine. |
| Modify Chrinux with AI | Open Codex or Claude Code in the Chrinux checkout from any directory. Exit the assistant to return to the home menu. |
| SSH and help | Choose an existing GitHub SSH key for this checkout (**S**) or read the offline guide (**?**). |

Press **V** in any menu for installation status. **U** on the home screen or in Tools checks available updates.

If an assistant is missing, choose **Tools → AI and review** and select **Codex CLI** or **Claude Code**. The assistant uses its usual sign-in and permissions. You can ask it to edit files and run tests. Launching it does not commit or push anything. Restart Chrinux to load menu edits.

### Set up agents on a new machine

1. Under **Tools → AI and review**, install Codex and Claude Code. Enable **My prompts** in **Tools → Local prompt settings**. Under **Skills → Development**, press **Space** to turn Ponytail or Codebase Memory MCP on or off. Both start on. **Enter** installs or updates the highlighted item. You can use agents with either or both off.
2. In **Skills → Superpowers**, choose **Superpowers** to install a checksum-verified snapshot of [obra/superpowers](https://github.com/obra/superpowers). Fireflies appear in the bamboo grove during setup. Chrinux installs the standalone skills for both clients without plugin hooks. The list expands for individual switches. Chrinux updates the pin through repository updates. Avoid enabling a second copy through a plugin marketplace.
3. In **Agents**, press **End** and move up to **Enable all starter roles**, or use Space on individual rows. Each role starts off. Start fresh sessions after applying settings. Turn off managed roles before disabling their shared prompt.
4. Ask for operator mode. The shared prompt assigns architecture, frontend and backend work, independent test design, test writing, test review, code review, security review and final verification according to the request. The client controls delegation, model availability and permissions.

Tools and Skills each use one scrolling list. Arrow keys skip headings, and Home and End go to the first and last items. Queued tools stay selected across categories until you leave Tools.

The dog's speech bubble explains the highlighted item and what the next key will do. In Tools, read each row from left to right.

- **[x]** means you queued an installer. **Space** adds or removes it. **Enter** runs the queue, or the highlighted installer if the queue is empty.
- **Setup** shows what Chrinux detected locally. Narrow terminals show this in the bubble. Press **V** for the full report.
- **For agents** shows whether agents may use the tool. **T** toggles it without changing your queue. For example, **Detected** with a red **(OFF)** means the tool is installed and agents should skip it. Green **(ON)** means agents may use it if available.

In **Skills**, **Agents**, **Local prompt settings** and on **Security rules**, press **Space** to toggle the highlighted setting. Switches stay on this machine. Both Codebase Memory entries share one switch. Ponytail review and audit have separate switches. Turning a tool off tells agents to skip it and excludes it from matching automatic updates. It leaves the software installed. External plugins, hooks and commands can still run independently. Required privacy checks still apply.

Chrinux disconnects its own disabled skill links and keeps downloaded files. Re-enabling a bundled skill restores its links if installed. Security rules still require explicit approval.

Under **Skills → Review → Plannotator review**, press **Space** to change when a browser review opens.

- **On request** waits until you ask the agent to open Plannotator.
- **Automatic** asks the main agent to open a review after checking a large or risky change while you're present. This needs the CLI and adds [chrinux-review](chrinux-review/SKILL.md) for both clients.
- **(OFF)** tells agents to skip Plannotator reviews.

Closing a review grants no approval. Chrinux adds no review hooks.

### Share agent definitions and keep machines in sync

[agents/](agents/) holds one Markdown file per role. Its first line describes when to use it. Keep shared rules in PROMPT.md. Use lowercase letters, digits and hyphens for names, starting with a letter. Chrinux generates Codex TOML and Claude Markdown under each client's agents directory. Changes to personal files, name collisions and edits to generated files require local review before replacement.

Open **Agents**, highlight a role and press **Enter**, or run `chrinux prompt agent test-writer` from any directory. The editor pulls GitHub main and checks write access before opening Nano. Exiting without changes publishes nothing. For an existing local Markdown file that Git has never tracked, review its full contents after editing. Declining first publication leaves the edits local.

**Saving a shared agent in Nano publishes it publicly on GitHub main**, like the two shared prompt editors. Enabled roles refresh for both clients. Start fresh sessions to use the changes. A crane flies over Mount Fuji on pull and maple leaves drift across the bridge on push. The editor checks remote access, isolates the selected change and leaves unrelated staged work alone. Deletion requires confirmation and reaches other machines on sync. Use Space to disable on one machine instead. D works offline for tracked changes. Review failed or unpublished edits in Git before retrying.

- **Update Chrinux + sync** pulls main and refreshes commands, enabled instructions and roles. **make sync** or `chrinux prompt pull` pulls and applies the shared settings without reinstalling commands. Neither overwrites private local ai prompts.
- **make agents** or `chrinux prompt apply` reapplies the current checkout without Git publication. Enabled Superpowers may need a download if the pinned files are missing. **V** checks for drift and **U** offers repairs and package updates.
- The switches in `~/.config/chrinux/profiles.json` and `enabled-prompts` stay on this machine and respect `XDG_CONFIG_HOME`. Sync keeps disabled roles off. A newly shared role appears for selection without enabling it. Check the selection on each machine.

### Confirming changes

Dialogs start with **No** selected. Use **Left/Right** or **Tab** to choose, then **Enter** to confirm. **y** accepts immediately. **n** and **Esc** choose No. Scroll long previews with the arrows or Page Up/Down. Prompt editors return directly to Prompts. After other installers, press Enter to return or type q and press Enter to quit.

**Overwrite existing commands?** appears when you run command setup. **No** installs missing commands only. **Yes** refreshes managed commands and tldr, and gives them priority over matching aliases and functions in new shells. Use Space on a switch under **Tools → Local prompt settings** to change a global prompt setting without installing commands.

For manual prompt publication, review the complete diff in the dialog. Confirming creates a public commit and pushes it to main. Declining leaves the edits local.

### GitHub access and privacy

Git uses your existing SSH configuration by default. From the home menu press **s**, select a public filename from `~/.ssh/*.pub` and confirm. Chrinux tests read access to the Chrinux repository before writing an SSH command to the checkout's local Git configuration. SSH handles authentication. The picker saves a path and does not copy key contents. **Keep current settings** cancels. **Use default SSH settings** removes the checkout's SSH command override after confirmation. A successful read check does not guarantee write permission.

The picker applies to an existing SSH checkout. For a first clone, use your normal GitHub SSH setup. The private AI helper uses a separate clone and may require a different SSH identity.

This repo is public. Review every diff and your Git author identity before publishing. GitHub provides a no-reply address in your account email settings. Publishing checks for common secret patterns, checks the destination, and requires local main to match the remote. It excludes unrelated staged work. Keep secrets out of scripts, prompts and commit messages. Pattern checks cannot catch every sensitive value.

### Security

- **Tools → Security** groups OSV-Scanner, Semgrep and Gitleaks. **A** selects these three scanners only.
- **Skills → Security** lists the five security skills. Use Space to toggle individual skills or Enter to install the bundle. This leaves the global rules unchanged.
- **Prompts → Security rules** controls the local instruction block for both clients. **D** previews the rules. Space switches them on or off after confirmation. Enter installs or refreshes the skills and enables the rules after confirmation.

| Choice | What it checks |
| --- | --- |
| [OSV-Scanner](https://google.github.io/osv-scanner/) | Compares project dependencies with known vulnerabilities. Setup checks the GitHub release digest before installing the x86-64 or ARM64 Linux binary. |
| [Semgrep](https://semgrep.dev/products/community-edition/) | Checks code for risky patterns. Setup uses an isolated Python environment or upgrades an existing uv tool installation. The workflow fetches public rules with metrics disabled. |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Looks for credentials and tokens in files or staged changes. Uses the same installer as the tools menu. |
| Agent security skills | Installs four upstream skills and the Chrinux security-checks workflow for Codex and Claude Code. The separate switch under Prompts controls the global rules. |
| Ponytail | Installs or refreshes the coding plugin for available agents. Install at least one agent CLI before choosing this row. |

In your project, start a new Codex or Claude Code session and ask **“Run security checks”**. Narrow the request to a feature or your changes if needed. The agent reviews the scope, runs applicable scanners and reports findings, fixes and coverage gaps in chat. Installation alone starts no scan, Git hook, background service or GitHub integration.

The workflow starts OSV [offline](https://google.github.io/osv-scanner/usage/offline-mode/) and can download public databases. Online queries can send package names, versions and file hashes. Offline checks have limited coverage of indirect Maven dependencies. The review distinguishes unsupported versions from known vulnerabilities and checks [CISA’s known exploited vulnerabilities](https://github.com/cisagov/kev-data) for priority. For ongoing security news, see [SANS NewsBites](https://www.sans.org/newsletters/newsbites) or enable [Dependabot email digests](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/configure-dependabot-notifications) on GitHub separately.

The rules ask agents to choose skills by task. [Sharp Edges](https://github.com/trailofbits/skills/tree/main/plugins/sharp-edges) accompanies Ponytail on coding tasks. [Insecure Defaults](https://github.com/trailofbits/skills/tree/9ea55c598763f7cb87ab56933d773d7dc34344a0/plugins/insecure-defaults) covers production settings. [OpenAI’s skills](https://github.com/openai/skills) cover secure Python, JavaScript/TypeScript and Go changes and threat modeling before features such as login, sharing, uploads or payments. For example, when adding team roles the agent should check who can grant access and test denied requests.

Setup verifies pinned GitHub archives, uses the last standalone Insecure Defaults skill and removes tool pre-approvals. It adapts the OpenAI instructions for feature work and chat reports. Chrinux links each agent directly to the verified bundle. **Personal skills** means at least one existing skill takes precedence for that agent. Check it before relying on the bundled workflow. Select **Agent security skills** again to refresh or restore missing managed files.

Switching off Security rules removes only the Chrinux security instructions. Skills, personal rules and scanners stay installed. **V** shows scanner versions and the managed rules state. **U** can install or update scanners after review and never enables agent security rules. Update an externally installed OSV-Scanner using its original installer.

### Optional tools

Press **v** in any menu to check installation status. Use **[** and **]** to switch sections and **Esc** to return. Reopen to refresh. This check installs nothing.

The report starts with Codex, Claude and ai prompts, then lists missing tools and available updates before other installed versions. **Needs refresh** means the enabled agent instructions differ from this checkout. The ai prompt can differ because of local edits. No prompt text is shown.

A waving 招き猫 (lucky cat) appears during the installation status check. A sushi conveyor appears during the **U** scan. Both animations stop when results are ready.

![The lucky cat waves during the V status check, then sushi plates roll by during the U update scan](docs/demos/status-scans.gif)

From the home menu or **Tools**, press **U** to run a fresh check and review one batch. This uses the scan independently of manual checkboxes. Press **Y** to proceed or **Esc** to cancel. It includes missing optional software, available updates, the Zsh toolkit, managed commands and enabled prompt repairs. Shell setup and ai prompt replacement have separate confirmations. A command refresh updates the managed bundle including tldr and preserves external commands. Use **Update Chrinux + sync** separately to pull a new checkout. Unknown releases, service failures, desktop preferences and disabled prompts never trigger new installs on their own.

The top line counts individual checks, including service and configuration checks. **Green [+]** means OK. **Orange [!]** flags available updates, differences or results that need review. **Red [x]** marks missing tools, failed checks or unreachable services. Missing optional tools only need attention if you want to use them. The symbols also work with `NO_COLOR=1`.

- Chrinux checks version commands and compares releases using public endpoints at GitHub, Microsoft, Google, npm and PyPI. The requests use fixed URLs and exclude prompts, local paths and installed version numbers. **Latest unknown** means the release could not be verified. System Nano and tldr use the local APT index where available, which can be stale.
- **Up to date** compares versions. Ollama server connectivity and Codebase Memory auto-index are checked separately. Cached Ponytail versions do not prove the plugin is enabled. The checks do not test account sign-in or launch graphical apps.
- Chrinux compares its commit to GitHub main, installed command files to the local checkout and both agents’ managed instructions to the current prompt. External commands take priority when they appear earlier on PATH.

The spaniel stays beside the tool list. After selection, a samurai appears against a neon moon. Press Enter to skip the animation or Esc to cancel setup. The animation ends before installers take over the terminal.

![Neon samurai with a windblown scarf and a glint on the blade](docs/demos/samurai-intro.gif)

Optional tools start unchecked. **Detected** means Chrinux found the tool on this machine. Press Enter to run the installer. Tools managed by another package manager may have a separate copy on PATH.

| Optional selection | Setup |
| --- | --- |
| [Visual Studio Code](https://code.visualstudio.com/docs/setup/linux) | Asks before installing the latest stable build or updating it. Uses an existing Snap, a Microsoft deb or rpm, or a per-user Linux archive. |
| Zsh + terminal toolkit | Install or refresh the complete terminal bundle. Changing your default shell is a separate choice. |
| [Google Chrome](https://support.google.com/chrome/answer/95346?hl=en) | After confirmation, installs or updates Chrome Stable system-wide using Google's x86-64 or ARM64 package with apt-get, dnf or zypper. Relaunch Chrome to use the update. |
| [Ollama](https://docs.ollama.com/linux) | Installs or updates the runtime with the official Linux installer. The bundled `ai` also offers installation on first use and asks which model to download. |
| [Codex CLI](https://developers.openai.com/codex/cli/) | Asks before installing or updating with the official standalone installer. |
| [Claude Code](https://code.claude.com/docs/en/setup) | Asks before running the native installer with the latest release target. |
| [RTK](https://github.com/rtk-ai/rtk) | Runs the upstream Linux installer and opens `rtk init -g` to choose agents and integrations. |
| [Ponytail](https://github.com/dietrichgebert/ponytail) | Adds or refreshes the marketplace and plugin for each available Codex and Claude Code CLI. Review the hooks in Codex with `/hooks` and start a fresh session. |
| [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp) | Each install or update enables automatic indexing on first connection to a project. Updates can stop the indexing daemon. To opt out afterward, run `codebase-memory-mcp config set auto_index false`. |
| Learning skills | Install [Anthropic Playground](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/playground) and [Jane Street Socratic Tutor](https://github.com/janestreet/agent_skills) for both agents from verified GitHub archives. Existing personal skills take precedence. |
| [Beautiful Mermaid](https://github.com/lukilabs/beautiful-mermaid) | Install Node.js and npm if missing. Render text and SVG diagrams locally using a separate module directory. |
| [Showboat](https://github.com/simonw/showboat) | Install the CLI in a dedicated Python environment for runnable examples with captured output. Verification reruns commands. Only verify examples you trust. |
| [Plannotator](https://docs.plannotator.ai/open-source/agents/codex) | Review Git changes in a browser. Install the Linux CLI for x86-64 or ARM64 and the manual Codex review skill. Keep existing settings, hooks and personal skills. |
| Shift+Win+S screenshot | Adds **Shift+Super+S** to GNOME’s screenshot picker. Super is the Windows key. Existing shortcuts such as Print Screen stay active. An existing binding shows **Enabled**. |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Select it in setup or accept the optional prompt during interactive `make install`. Chrinux checks the Linux archive against GitHub’s SHA-256 digest before installing to `~/.local/bin/gitleaks`. Run `gitleaks git --pre-commit --redact --staged` before committing. No hooks are installed. |
| [ast-grep](https://github.com/ast-grep/ast-grep) | Installs or upgrades `ast-grep-cli` in a dedicated Python environment and links `ast-grep` into `~/.local/bin`. |

RTK and Codebase Memory MCP use the latest installation scripts downloaded from their GitHub repositories with curl. Optional binaries use `~/.local/bin`. If needed, add `export PATH="$HOME/.local/bin:$PATH"` to your shell startup file. A failed selection is reported at the end so you can retry it individually.

Open a new terminal. Try `lsfolders ~`, `files .` or `tldr tar`. Run **`chrinux`** or `chrinux-setup` from any directory to reopen the menu after installing the commands. Keep the checkout in place. Start fresh agent sessions to load the global instructions.

### Terminal search and utilities

Base command setup installs [fzf](https://github.com/junegunn/fzf) and enables the same picker in interactive Bash and Zsh. On an existing machine, select **Update Chrinux + sync** and open a new terminal. Press **Ctrl+R** for command history, **Ctrl+T** to insert a file path or **Alt+C** to change directories. The Zsh toolkit is optional.

Under **Tools**, select any of the following with Space, then press Enter. Press **V** to check versions or **U** to review missing tools and updates.

| Tool | Try it |
| --- | --- |
| [Yazi](https://github.com/sxyazi/yazi) | Run `yazi`, use the arrows to browse, press Enter to open and `q` to quit. |
| [Delta](https://github.com/dandavison/delta) | Run `git diff \| delta` to highlight changes without changing Git settings. |
| [Lazygit](https://github.com/jesseduffield/lazygit) | Run `lazygit` inside a Git repository to review and stage changes. |
| [Lazydocker](https://github.com/jesseduffield/lazydocker) | Run `lazydocker` to view containers and logs. Requires access to an existing Docker daemon. |
| [Bandwhich](https://github.com/imsnif/bandwhich) | Run `bandwhich` to inspect traffic by process. Network capture can require extra permissions. Setup grants none. |

Chrinux verifies the Linux x86-64 or ARM64 release before installing the executable and linking it under `~/.local/bin`. Existing external commands stay with their original package managers. Yazi uses unzip during installation.

### Zsh + terminal toolkit

In `chrinux`, choose **Tools → Terminal and desktop → Zsh + terminal toolkit**. Press Space, Enter and review the confirmation. Rerun the same option to refresh packages and plugins. Open a new Zsh terminal afterward. If another shell is your login default, Chrinux separately offers to switch it with `chsh`. This defaults to **No**. Log out and back in after a switch. If Zsh is already your login shell, nothing changes there.

- **Tab** filters completions with [fzf-tab](https://github.com/Aloxaf/fzf-tab). **Ctrl+R** searches history, **Ctrl+T** inserts a file and **Alt+C** jumps to a folder using [fzf](https://github.com/junegunn/fzf).
- **Right Arrow** accepts a [history suggestion](https://github.com/zsh-users/zsh-autosuggestions). [Syntax highlighting](https://github.com/zsh-users/zsh-syntax-highlighting) colors the command as you type.
- Use `z project` to revisit a directory and `zi` to browse [zoxide](https://github.com/ajeetdsouza/zoxide) matches. Use `rg` for text search, `fd` for filenames, `bat` for highlighted files and `tmux` for persistent terminal sessions.
- Where available, `btop` shows system activity and `eza` provides file listings. The toolkit adds `ll` and `lt` for details and a two-level tree when those names are free. Your aliases, theme and existing plugins take priority. A plain Zsh prompt gets a colored path and success indicator.

Setup uses your distribution's package manager and may ask for sudo. It also upgrades a Homebrew-managed login Zsh using the adjacent Brew executable. The three linked plugins are downloaded from their upstream GitHub branches and run as your user. Chrinux tests a fresh copy before switching to it. It does not update third-party theme or framework checkouts. On a new machine it also runs the missing-command installer. Press **v** to check the login shell, startup hook and managed plugin files.

Chrinux appends a startup line to `~/.zshrc` (or `$ZDOTDIR/.zshrc`) and prints the path to its private backup under `~/.local/share/linux-custom-commands/zsh/`. To disable just the toolkit, remove the line containing `zsh/current/terminal.zsh` and restart Zsh. Keep the separate `shell.sh` line for your commands. If startup fails, use `zsh -f` to edit the file without loading it. Installed packages and the login shell are independent of this hook.

### Direct installation without the menu

Run `./install.sh` for the commands, then optionally `./setup-agents.sh` for agent instructions. Neither step selects external agent tools.

The installer copies executable files from `commands/` into `~/.local/share/linux-custom-commands/bin` and adds a single source line to Bash and Zsh startup files. It skips existing executables on PATH and previously installed copies. Existing interactive aliases and functions keep precedence. Check a name with `type -a myip`.

- Start with Bash and Git. The launcher checks for Python 3 before opening the menu. The installer uses sudo with apt-get, dnf or pacman for missing packages. On other distributions it lists packages to install manually. Base setup includes fzf, Nano, curl, lsof, Git, SSH, jq, XDG user directories, GDBus, tar and gzip. It installs Nautilus if none of the supported desktop file managers are present.
- A missing `tldr` gets its own Python environment using uv or Python venv and pip. On Debian or Ubuntu the venv package is `python3-venv`. Internet access is needed for downloads.
- Use `files` in a graphical desktop session. Select VS Code for `openrepo` if `code` is missing. Direct interactive installs also prompt when VS Code is missing. The global instructions option works independently of agent installations. Sign in to your selected agent after installation.
- The Linux version of `ai` needs access to the private helper repo on first use. See below.

### Optional local tutorial recording

Open `chrinux` → **Tools → Learning and video**. Highlight **Tutorial video tools** and press Enter. Review the download and choose Yes. Select it again to refresh the installation. This option also works without NVIDIA hardware.

- The installer downloads a private Node runtime, Playwright CLI and Chromium, Motion Canvas and esbuild for animated explanations, a Python 3.12 environment, Kokoro for English narration, WhisperX for word timing, OpenCV for zooms and FFmpeg with libass for subtitles. Allow several GB of disk space. Missing system packages may require sudo.
- On x86-64, setup tries the CUDA 12.8 build when NVIDIA reports a GPU. It tests a computation and falls back to CPU if the test fails. ARM64 uses CPU. No separate CUDA toolkit is required.
- To install or update Ubuntu's recommended GPU driver, choose **NVIDIA drivers** in the same menu. This separate confirmation allows system package changes, including switching driver branches. Save your work first. Reboot after a driver change, then refresh **Tutorial video tools**. Other distributions need their own driver manager.
- Press **V** to check versions. **U** can offer updates for an existing tutorial installation. It never installs drivers or selects the first video download. The installer uses compatible releases. The PyTorch stack, CUDA build and model weights follow the tested versions in Chrinux.
- From the checkout, `make tutorial-setup` installs the same tools. `make tutorial-drivers` only shows driver information and guidance.

Setup links the [record-tutorial skill](record-tutorial/SKILL.md) into Codex and Claude Code. Existing personal skills take precedence. Start a new agent session and ask it to record a tutorial or animate an explanation. You can also use `$record-tutorial` in Codex or `/record-tutorial` in Claude Code. For example, “Record a local demo of exporting a PDF. Animate the steps and add narration and captions.” For an earlier installation, refresh **Tutorial video tools** to add the skill.

For a recording, run these commands from a disposable working directory. Use a demo account and fictional data. Put one English scene per line in `script.txt`. The output directory must be new.

```bash
tools="$HOME/.local/share/linux-custom-commands/tutorial"
export PATH="$tools/node_modules/.bin:$tools/env/bin:$PATH"
export NODE_PATH="$tools/node_modules"
playwright-cli open
playwright-cli video-start demo.webm --cursor --size=1600x900
# Drive the local demo with Playwright, then stop the recording.
playwright-cli video-stop
"$tools/env/bin/python" "$tools/tutorial.py" script.txt narration
```

Each numbered WAV has a matching entry in `narration/timings.json`. Word times are seconds from the start of that scene. Add the scene's start time when creating captions, then use FFmpeg's `ass` filter to render styled subtitles. Recording actions, caption design and editing are project-specific. Keep captures and generated files outside the checkout.

### Update another machine

Use **Update Chrinux + sync** from the home menu to refresh managed commands.

![Neon KOUSHIN sign during a simulated Chrinux update](docs/demos/chrinux-update.gif)

To add missing commands only, run the following in your checkout.

~~~bash
cd ~/chrinux-linux-setup-cli
git pull --ff-only
./install.sh
~~~

This adds new commands. To refresh **all** copies, including tldr, and take precedence over same-name commands, use `./install.sh --overwrite` instead. It writes within the suite directory and clears matching aliases and functions when the shell hook runs. System binaries stay in place. Rerunning the default installer restores normal alias and function precedence. Start a new terminal after changing modes.

## Global Codex and Claude Code workflow

Open **Tools** and scroll to **Local prompt settings**. Switch each prompt independently with Space. These settings apply to new Codex and Claude Code sessions across projects.

- **Chrinux workflow** starts on. It tells agents where the checkout is, how to test and update the command repository, and when to ask permission and check privacy. It never grants automatic publishing permission.
- **My prompts** starts off. It adds your coding and communication preferences from PROMPT.md plus machine-only additions. It works independently of the Chrinux workflow.
  Agents review sensitive information before staging, committing and pushing in every repository. They also scan staged changes with [Gitleaks](https://github.com/gitleaks/gitleaks#pre-commit) when installed. Automatic checks for manual commits require a separate Git hook.

Chrinux remembers both settings in `~/.config/chrinux/enabled-prompts` (respects `XDG_CONFIG_HOME`). Older combined installations keep both enabled. Turning off an installed prompt asks for confirmation and preserves the templates and unrelated instructions. Run `chrinux prompt apply` to refresh the current selection after moving the checkout. Agents may also apply project rules and instruction limits.

| Agent | Global file |
| --- | --- |
| Codex | `~/.codex/AGENTS.md`, or an existing nonempty `AGENTS.override.md`. Respects `CODEX_HOME`. |
| Claude Code | `~/.claude/CLAUDE.md`. Respects `CLAUDE_CONFIG_DIR`. |

### Edit shared prompts

Press **P** and choose PROMPT.md or AI_PROMPT.md below Security rules. **Enter** pulls GitHub main with a fast-forward and checks write access before opening Nano. **D** reviews local changes for the highlighted file, even offline. **Esc** returns home.

| File | Terminal shortcut | Applied when the selected file changes on pull or push |
| --- | --- | --- |
| [PROMPT.md](PROMPT.md) | `chrinux prompt mine` | Refreshes enabled Codex and Claude preferences when **My prompts** is on. New agent sessions load them. |
| [AI_PROMPT.md](AI_PROMPT.md) | `chrinux prompt ai` | Updates the four local ai modes and backs up any previous prompt. |

Three animations with vertical neon signs follow prompt transfers. Use a font with Japanese characters to see the signs. A Tokyo night train runs during pulls, a Shibuya cassette spins during GitHub checks and an arcade rocket launches during pushes. Each scene shows the filename and current operation. Small terminals and redirected output use plain text.

![Tokyo night train, Shibuya cassette, and arcade rocket during a simulated prompt transfer](docs/demos/prompt-transfers.gif)

**Saving and exiting Nano automatically commits and pushes that file to public GitHub main.** Review your edits before saving. Exit without saving to leave Git unchanged. A GitHub no-reply email is required. Offline access, existing edits to that file, local commits ahead of GitHub or failed access checks block the editor. Automatic checks cannot detect every private detail.

If the push fails, your changes stay local. Check `git status` and `git log origin/main..HEAD` before retrying. Chrinux never force-pushes. Edits made outside these editors stay local until you explicitly publish them with `chrinux prompt push` or `chrinux prompt push-ai`. Use `chrinux prompt pull` to refresh enabled agent rules and `chrinux prompt apply-ai` to install the ai template manually. Project guidance remains available via `chrinux project`.

For machine-only rules, edit `~/.config/chrinux/preferences.md` in Nano (under `XDG_CONFIG_HOME` if set), then enable **My prompts** in setup or, if already enabled, run `chrinux prompt apply`. The existing `chrinux prompt` shortcut still opens that file and applies edits if **My prompts** is enabled. Both agents can read these rules. Chrinux excludes them from Git.

Global preferences ask agents to inspect each project's actual layout and test commands. The optional project preview uses local filename checks and works offline. It leaves your private additions out of project files. Keep credentials and sensitive infrastructure details out of all prompts. Each prompt push checks for common credential patterns and personal home paths. Review all shared text before saving.

### Automatic explanations

The first section of [PROMPT.md](PROMPT.md) gives your learning style priority over general style preferences, skill defaults and tool templates. If a short answer would leave out an essential step, the agent should explain that step.

Enable **My prompts** under **Tools → Local prompt settings** and start a fresh Codex or Claude Code session. Ask your question normally. The agent starts with a short answer and one consistent example. A standalone `$` still asks for the longer walkthrough. These preferences leave the separate Ollama `ai` modes unchanged.

For example, ask “Why does Chrinux sometimes back up my AI prompt?” The agent can follow one file through the code, draw the decision or run an isolated example. When changing a value helps, it can create an offline interactive page. Practice sessions can use one question at a time. Ordinary questions get a direct answer.

**Learning skills**, **Beautiful Mermaid** and **Showboat** are optional. The agent can still explain with plain text and examples when they are absent. **V** checks the skills against the pinned release. Select **Learning skills** again to refresh. **U** can install or update the renderer and Showboat after review. Learning skills require a separate selection.

### Review a large change with Plannotator

Select **Tools → AI and review → Plannotator**. Chrinux checks the CLI download against GitHub’s SHA-256 digest and verifies both files in the [pinned review skill](https://github.com/backnotprop/plannotator/tree/v0.29.51/apps/skills/core/plannotator-review). It leaves external installations alone. **V** checks the CLI version and skill presence. **U** can update a Chrinux-managed CLI once the skill is present. First installation requires a manual selection.

Start a fresh Codex session in the project and type `$plannotator-review`. Codex opens the review and waits. Add comments on individual lines, then choose **Send Feedback** once you finish. That ends the review and returns your comments to the waiting session. **Ask AI** opens a separate conversation. Run the skill again for another round.

For a standalone review, run `plannotator review` in a Git repository. Feedback returns to that terminal. Use `plannotator review --diff-type last-commit` to inspect the most recent commit.

### Verify the command workflow

From a different project, start a new session and ask **“Where would you save a personal Linux command? Just show me the path.”** It should identify this checkout's `commands/` folder.

Then try **“Create a personal Linux command called biggest that lists the ten largest files in a directory.”** The global instructions point to [AGENTS.md](AGENTS.md). Unless you already specified the scope, the agent should first ask whether to add it to Chrinux and publish it publicly or keep it local. Local-only commands stay outside the checkout. For approved additions the agent documents, tests and installs the command. Publishing requires your approval. The instructions require privacy checks on files, diffs, outgoing commits and author metadata. These are instructions for agents, not an automatic Git restriction. Project-specific scripts belong in their own project.

The agent needs filesystem access to the checkout, permission to run commands, and GitHub push access. Agent instructions guide each session. There is no background sync service. Pull on other machines as shown above.

For another agent with a global instructions setting, copy the marked block from `~/.claude/CLAUDE.md` there. For details see [Codex instructions](https://developers.openai.com/codex/guides/agents-md/) and [Claude Code memory](https://code.claude.com/docs/en/memory).

## Commands

| Example | What happens |
| --- | --- |
| `killport 8080` | Sends SIGTERM to visible TCP listeners on port 8080. Requires permission to signal the processes. |
| `files` | Opens the current directory in a graphical file manager. |
| `files ~/Documents ~/Downloads "My folder"` | Opens multiple folders. GNOME Files uses D-Bus tab actions and Dolphin gets a new-tab request. Other managers or missing tab support can produce separate windows. |
| `files README.md commands/ai` | Reveals files in their parent folders. You can mix files and folders. |
| `openrepo` | Offers a numbered list of up to 15 matches. |
| `openrepo linux-custom-comands` | Looks up a misspelled project name, opens VS Code and exits the interactive shell after success if there are no jobs. |
| `openrepo ./path/to/project` | Opens an exact directory directly. Use `command openrepo .` to keep the shell open. |
| `myip` | Prints the public IPv4 or IPv6 address seen by api64.ipify.org, including any VPN or proxy exit address. |
| `lsfolders ~/Documents` | Lists directories including hidden ones, one per line. Defaults to the current directory. |
| `lsfiles` | Lists regular files including hidden ones. Both listing commands follow symlinks and skip recursion. |
| `tldr tar` | Shows common command examples. |
| `ai how do I see disk usage` | Asks a local Ollama model. |

### Project search

Press Tab after `openrepo ` or a prefix in Bash or Zsh. Search includes immediate folders in home, Documents, Docs, docs and the configured XDG Documents directory, plus Git repositories up to four levels deep within each root. It skips hidden folders, common dependency and build trees, and the contents of discovered repositories. Existing paths win, then exact names, substrings and similar spellings. Ties prompt for a number. For deeper projects pass the path directly.

### Choose the model and prompts for ai

Command setup offers to choose the default model. To switch later, select **Choose local AI model** from the Chrinux home screen, run `ai --choose-model` or type `ai` alone in a terminal.

- The picker highlights your current model. Use **Up/Down** or **j/k** to move, **Enter** to select, or **Esc** or **q** to leave without changing it. **Home/End** jump to the first or last item. Numbered input remains available for scripts and basic terminals.
- Use **o** to open the Ollama menu and refresh the list on return. Use **d** to type a model tag. Enter reviews the download and Esc returns to the list. Downloads ask for confirmation. A failed download leaves the existing default intact.
- Normal questions keep using the saved model. If the model is missing, interactive questions offer the picker. Use `ai -m MODEL question` for a single request. Scripts should set a default first.
- The model stays in `~/.config/ai/config`. **Prompts → AI_PROMPT.md** changes the checkout template, never the model selection. Keep the four headings for normal, verbose, command and explanation mode. Text is quoted before installation so shell syntax stays literal.
- Fresh installs initialize `~/.config/ai/prompts` from AI_PROMPT.md. Saving a shared ai edit replaces the local prompt after publication. Backups are named `prompts.backup-*` in the same folder. Both files respect `XDG_CONFIG_HOME`. Never put personal data in a repo template.

### First use of ai

If `type -a ai` shows a pre-existing tool, use the overwrite option to activate this version. On Linux, running `ai` clones the full [local-lil-helper](https://github.com/Starttech-Labs/local-lil-helper) repository at revision `f03df2d` into the suite directory. The default SSH URL requires an authorized GitHub key. For a separate work SSH identity, use your configured host alias on the first run, for example

~~~bash
LIL_HELPER_URL=git@your-ssh-alias:Starttech-Labs/local-lil-helper.git ai
~~~

The menu ranks up to five downloads by closeness to 15% of system RAM, with a 30% ceiling. Approximate sizes come from the curated [Qwen 3.5](https://ollama.com/library/qwen3.5), [Qwen 3](https://ollama.com/library/qwen3) and [Gemma 4](https://ollama.com/library/gemma4) lists. Actual runtime memory depends on context size and hardware.

Base setup checks curl and jq. The model picker offers to install Ollama and can start the local server. A steaming cup appears while the terminal waits for the server to start. It uses the Ollama CLI’s configured server, so keep it aligned with the helper’s Ollama URL if you customize the connection.

![A pixel-art cup steams while the Ollama service starts in a simulated session](docs/demos/ollama-startup.gif)

~~~bash
ai -v explain Linux permissions
ai -c list listening sockets
ai -e 'du -sh .'
ai -m qwen3.5:2b explain swap
aiask show disk space
~~~

In helper mode the launcher forwards arguments to the upstream executable. `aic` and `aie` abbreviate command and explanation mode. `aiask` asks before executing the generated shell command. **`airn` executes model output immediately** with your shell privileges.

## Add a command by hand

Create one executable file. The filename becomes the command. Use letters, numbers, underscores, dots or hyphens, starting with a letter, number or underscore. The installer reserves `tldr`, `chrinux` and `chrinux-setup`. Add any runtime dependencies to the commands group in `dependencies.sh`, including package-name mappings and a missing-dependency test.

~~~bash
cd ~/chrinux-linux-setup-cli
cat > commands/today <<'EOF'
#!/usr/bin/env bash
date +%F
EOF
chmod +x commands/today
./commands/today
bash test.sh
./install.sh
~~~

Document it in the table, then commit and push the executable and README. The installer discovers the file automatically. For a command that needs to change or exit its parent shell, add integration in `shell.sh`.

## Checks and removal

`bash test.sh` uses a temporary home, checks repeated installs, collisions, global instruction preservation, shell hooks and command behavior. Set `LIL_HELPER_URL` to a trusted local clone of the upstream repository to include the first-run test with a simulated Ollama model list.

To uninstall, remove the source line mentioning `linux-custom-commands/shell.sh` from your Bash and Zsh startup files. Remove the marked `linux-custom-commands` block from each global agent file. After saving any local edits to the helper checkout, remove `~/.local/share/linux-custom-commands` and restart the shell. Remove the `~/.local/bin/ast-grep` link if it targets the suite. RTK, Ponytail, Codebase Memory MCP, Ollama models, AI settings and the source checkout are managed separately.
