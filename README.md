# Sheridan.Skills

Skills for GitHub workflow and Sheridan-specific Aspire/.NET development, as a Claude Code plugin marketplace.

## Official Aspire skills

General Aspire skills (project creation, orchestration, deployment, monitoring) are maintained by Microsoft in [microsoft/aspire-skills](https://github.com/microsoft/aspire-skills) and are **not** duplicated here. Install them alongside this plugin:

```
/plugin marketplace add microsoft/aspire-skills
/plugin install aspire@aspire-skills
```

On Aspire 17+, `aspire agent init` writes the same settings for you. The skills here cover what the official set does not: the Sheridan Pulumi/templates stack (`aspire-pulumi`, `aspire-templates`, `aspire-entra-auth`, `aspire-typespec-api`), integration testing (`aspire-testing`), instrumentation (`aspire-observability`), and the GitHub Actions pipeline (`aspire-deploy-ci`).

## Issues

- `triage-issues`: label every open issue with a type, priority, area and status, find duplicates and fixed issues, and say what to work on next.

`skills/triage-issues/SKILL.md` is the source. `.claude/skills/triage-issues` links to it here, and Sheridan.Aspire.Pulumi, Sheridan.Typespec.Aspnet and Sheridan.Aspire.Platform each keep a copy at `.claude/skills/triage-issues/SKILL.md`, so it works there without installing the plugin. Change it here first, then copy the file to those three.

## Pull requests

- `review-and-merge`: the standing rule for every pull request. Claude Opus reviews it, the findings are fixed, and it is merged without waiting for a human review. The other skills that open or handle pull requests finish with it.

## Architecture decisions

- `adr`: write and maintain Architecture Decision Records in [MADR](https://adr.github.io/madr/) format (`docs/decisions/`).

## Testing

- `regression-test`: run unit and/or integration tests and file a GitHub issue for every failure or error found (reports only; fixing is left to `work-on-issue`).
