# Sheridan.Skills

Skills for GitHub workflow and Sheridan-specific Aspire/.NET development, as a Claude Code plugin marketplace.

## Updates

The plugin has no `version` on purpose, in both `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. Claude Code then uses the commit as the version, so every merge to `main` is an update. With a fixed version, installed copies stay on the old skills until someone raises it. To get the latest skills, run this in a shell:

```bash
claude plugin marketplace update sheridan
claude plugin update sheridan-skills@sheridan
```

Then restart Claude Code to load them.

Claude Code doesn't update plugins from this marketplace by itself unless you [turn on auto-update](https://code.claude.com/docs/en/plugins/host-marketplace#turn-on-auto-update) for it.

## Changing a skill

Write a skill's frontmatter `description` as a `>-` block: a one-line value with `: ` in it is not valid YAML. `python3 scripts/check-skills.py` (needs PyYAML) checks every skill. It runs on pull requests from others; the owner runs `scripts/check.sh` before merging instead. The upstream version workflow also runs it at its end.

## Official Aspire skills

General Aspire skills (project creation, orchestration, deployment, monitoring) are maintained by Microsoft in [microsoft/aspire-skills](https://github.com/microsoft/aspire-skills) and are **not** duplicated here. Install them alongside this plugin:

```
/plugin marketplace add microsoft/aspire-skills
/plugin install aspire@aspire-skills
```

On Aspire 17+, `aspire agent init` writes the same settings for you. The skills here cover what the official set does not: the Sheridan Pulumi/templates stack (`aspire-pulumi`, `aspire-templates`, `aspire-entra-auth`, `aspire-typespec-api`), integration testing (`aspire-testing`), instrumentation (`aspire-observability`), and the GitHub Actions pipeline (`aspire-deploy-ci`).

## Issues

- `triage-issues`: label every open issue with a type, priority, `now`/`next`/`later`, version, area and status, find duplicates and fixed issues, and say what to work on next.

`skills/triage-issues/SKILL.md` is the source. `.claude/skills/triage-issues` links to it here, and Sheridan.Aspire.Pulumi, Sheridan.Typespec.Aspnet, Sheridan.Aspire.Platform and Sheridan.Templates each keep a copy at `.claude/skills/triage-issues/SKILL.md`, so it works there without installing the plugin. Change it here first, then copy the file to those four.

- `work-on-issue`: take an issue from branch to merged pull request, commenting on the issue as the work goes.

Sheridan.Typespec.Aspnet has its own version of `work-on-issue`, and Sheridan.Aspire.Pulumi, Sheridan.Templates and Sheridan.Aspire.Platform repeat the comment rule in their `CLAUDE.md`. When the rule changes here, change those too.

## Pull requests

- `review-and-merge`: the standing rule for every pull request. Claude Opus reviews it, the findings are fixed, and it is merged without waiting for a human review. The other skills that open or handle pull requests finish with it.

Sheridan.Templates keeps a copy at `.claude/skills/review-and-merge/SKILL.md`. Change it here first, then copy the file there.

## Architecture decisions

- `adr`: write and maintain Architecture Decision Records in [MADR](https://adr.github.io/madr/) format, in the repository's existing ADR folder or `docs/decisions/`.

## Testing

- `regression-test`: run unit and/or integration tests and file a GitHub issue for every failure or error found (reports only; fixing is left to `work-on-issue`).
