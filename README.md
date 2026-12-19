# Linux custom commands

A portable Bash and Zsh toolkit for opening projects, managing ports and files, and asking a local AI. Add commands from anywhere with Codex or Claude Code.

## Install on a Linux machine

Run as your regular user with Git and Bash installed. Use a permanent checkout so agents can find it later.

~~~bash
git clone git@github.com:kirisaki-momotaro/linux-custom-commands.git ~/linux-custom-commands
cd ~/linux-custom-commands
./install.sh
./setup-agents.sh
~~~

Open a new terminal. Try `lsfolders ~`, `files .` or `tldr tar`. Start fresh agent sessions to load the global instructions. The last setup step is optional for machines where you only want the commands.

The installer copies executable files from `commands/` into `~/.local/share/linux-custom-commands/bin` and adds a single source line to Bash and Zsh startup files. It skips existing executables on PATH and previously installed copies. Existing interactive aliases and functions keep precedence. Check a name with `type -a myip`.

- Bash, Python 3, curl and lsof cover the base commands. The installer uses sudo with apt-get, dnf or pacman for missing packages. On other distributions install those packages manually.
- A missing `tldr` gets its own Python environment using uv or Python venv and pip. On Debian or Ubuntu the venv package is `python3-venv`. Internet access is needed for downloads.
- Install a desktop file manager for `files` and make VS Code's `code` executable available on PATH for `openrepo`.
- Only the first use of the bundled `ai` needs access to the private helper repo. See below.

### Update another machine

~~~bash
cd ~/linux-custom-commands
git pull --ff-only
./install.sh
~~~

This adds new commands. To refresh **all** copies, including tldr, and take precedence over same-name commands, use `./install.sh --overwrite` instead. It writes within the suite directory and clears matching aliases and functions when the shell hook runs. System binaries stay in place. Rerunning the default installer restores normal alias and function precedence. Start a new terminal after changing modes.

## Global Codex and Claude Code workflow

Run `./setup-agents.sh` once per machine, or again after moving the checkout. It writes a marked block containing the checkout's absolute path into both global instruction files. Existing instructions outside the block are preserved.

| Agent | Global file |
| --- | --- |
| Codex | `~/.codex/AGENTS.md`, or an existing nonempty `AGENTS.override.md`. Respects `CODEX_HOME`. |
| Claude Code | `~/.claude/CLAUDE.md`. Respects `CLAUDE_CONFIG_DIR`. |

From a different project, start a new session and ask **“Where would you save a personal Linux command? Just show me the path.”** It should identify this checkout's `commands/` folder.

Then try **“Create a personal Linux command called biggest that lists the ten largest files in a directory.”** The global instructions point to [AGENTS.md](AGENTS.md). They tell the agent to update this checkout, add the executable, document it, test it, install it, commit the requested files and push to main. Say “keep it local” to skip publication. Project-specific scripts belong in their own project.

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

### First use of ai

If `type -a ai` shows a pre-existing tool, use the overwrite option to activate this version. Running `ai` clones the full [local-lil-helper](https://github.com/Starttech-Labs/local-lil-helper) repository at revision `f03df2d` into the suite directory. The default SSH URL requires an authorized GitHub key. For a separate work SSH identity, use your configured host alias on the first run, for example

~~~bash
LIL_HELPER_URL=git@github-work:Starttech-Labs/local-lil-helper.git ai
~~~

Choose a model by number or press Enter for the first suggestion. The menu ranks up to five downloads by closeness to 15% of system RAM, with a 30% ceiling. Approximate sizes come from the curated [Qwen 3.5](https://ollama.com/library/qwen3.5), [Qwen 3](https://ollama.com/library/qwen3) and [Gemma 4](https://ollama.com/library/gemma4) lists. Actual runtime memory depends on context size and hardware.

Setup checks curl and jq, offers to install Ollama via its official installer, starts a local server if needed, and pulls the selected model. Retry with `ai` after a setup failure. If the server stops later, run `ollama serve`. The chosen model is appended to `~/.config/ai/config` and existing prompts are preserved. Both files respect `XDG_CONFIG_HOME`. Edit the last `AI_MODEL` setting to change defaults after downloading another model with `ollama pull`.

~~~bash
ai -v explain Linux permissions
ai -c list listening sockets
ai -e 'du -sh .'
ai -m qwen3.5:2b explain swap
aiask show disk space
~~~

The launcher forwards arguments to the upstream executable. `aic` and `aie` abbreviate command and explanation mode. `aiask` asks before executing the generated shell command. **`airn` executes model output immediately** with your shell privileges.

## Add a command by hand

Create one executable file. The filename becomes the command. Use letters, numbers, underscores, dots or hyphens, starting with a letter, number or underscore. The installer reserves `tldr`.

~~~bash
cd ~/linux-custom-commands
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

`bash test.sh` uses a temporary home, checks repeated installs, collisions, global instruction preservation, shell hooks and command behavior. Set `LIL_HELPER_URL` to a trusted local clone of the upstream repository to include the first-run test with a simulated Ollama pull.

To uninstall, remove the source line mentioning `linux-custom-commands/shell.sh` from your Bash and Zsh startup files. Remove the marked `linux-custom-commands` block from each global agent file. After saving any local edits to the helper checkout, remove `~/.local/share/linux-custom-commands` and restart the shell. Ollama models, AI settings and the source checkout are managed separately.
