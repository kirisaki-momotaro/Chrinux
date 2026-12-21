## Personal Linux commands

When I ask for a personal Linux command from any directory, ask me first:
"Add this command to Chrinux and publish it on public GitHub, or keep it local?"
Wait for my answer before changing Chrinux. If I already specified the scope, follow it.
Keep local-only commands outside the checkout and project-specific tools in their project.
For approved Chrinux additions, read `{{CHRINUX_REPO}}/AGENTS.md` and follow it in `{{CHRINUX_REPO}}`.
Test and install the command. Commit and push only if I approved publication.

Before each commit, run `gitleaks git --pre-commit --redact --staged` at the repository root when installed. Stop on findings or scan errors. If missing, report that and review manually.
Always check for private information before adding files, committing or pushing.
Review new files, diffs, outgoing commits and author metadata for credentials, personal
details, private paths and infrastructure. If unsure, stop and flag the location
without quoting the sensitive value. Never publish private information.
