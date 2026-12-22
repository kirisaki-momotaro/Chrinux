---
name: security-checks
description: Run a defensive security review when asked to run security checks or review the security of a project, feature or diff. Respect narrower requests. Skip routine coding and questions about setup.
---

# Security checks

Review the requested scope, defaulting to the current project. Follow its instructions and inspect its manifests, lockfiles, runtime versions and tests. Keep the review read-only. Report in chat unless asked for a file. Never run untrusted project scripts, probe deployed services, publish data or apply upgrades as part of a check.

## Review the feature

Use the relevant installed skills. Check interface design with sharp-edges and production settings with insecure-defaults. Apply security-best-practices to Python, JavaScript/TypeScript and Go. Use security-threat-model for changes to access, integrations and sensitive data. Consult official framework guidance and OWASP ASVS or Cheat Sheets where relevant, including for Java and Spring. Check that tests cover denied access and invalid input.

## Check the project

Run applicable tools from the project directory. Limit file targets to the requested scope. For a diff, distinguish new findings from existing ones. Filter the output locally and never include secrets or raw scanner output in the report.

- Run `gitleaks dir --redact .` for files or `gitleaks git --pre-commit --redact --staged` for staged changes. Stop on a possible leak and give only its location and type.
- Run `semgrep scan --oss-only --config p/security-audit --disable-version-check --metrics=off --json .` with public registry rules. Use trusted local rules for offline work. Check which rules and files actually ran.
- Run `osv-scanner scan source --offline --format json -r .` for dependencies. When network access is allowed, add `--download-offline-databases` to refresh public databases. Offline mode limits indirect Maven coverage. Online queries can send package names, versions and file hashes. Only use them for public metadata or with explicit permission. Never silently retry online.
- Check upstream advisories and vendor support dates. Use endoflife.date for discovery and CISA KEV to prioritize known exploitation. Separate ordinary updates from unsupported versions and known vulnerabilities. Only read existing Dependabot alerts when authorized.

## Report

Verify the results against the actual code and configuration. Give priority, location or affected version, impact, recommended change, fixed version when known and source. Mark partial coverage, failed scans, stale data and skipped checks explicitly. Never count them as a pass.
