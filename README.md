# Sheridan.Skills

Skills for Sheridan-specific Aspire/.NET development and for GitHub workflow, as a plugin marketplace with two plugins:

| Plugin | Skills | For |
| --- | --- | --- |
| `sheridan-aspire` | `aspire-deploy-ci`, `aspire-entra-auth`, `aspire-observability`, `aspire-pulumi`, `aspire-templates`, `aspire-testing`, `aspire-typespec-api`, `typespec-aspnet` (in [`plugins/sheridan-aspire/skills`](plugins/sheridan-aspire/skills)) | Apps built with the Sheridan templates and packages. This is what [Sheridan.Aspire.Platform](https://github.com/two4suited/Sheridan.Aspire.Platform) registers. |
| `sheridan-workflow` | `add-aspire-template`, `adr`, `create-issue`, `dependabot-triage`, `new-repo`, `pr-review-respond`, `protect-main-branch`, `regression-test`, `release`, `release-notes`, `repo-hygiene`, `review-and-merge`, `triage-issues`, `work-on-issue` (in [`skills`](skills)) | The owner's repositories. Its standing rule is that pull requests are reviewed by Claude and merged without waiting for a person, so don't install it where that isn't wanted. |

[Documentation site](https://brianpsheridan.com/Sheridan.Skills/): every skill, how to install them and what changed.

## Install

```bash
claude plugin marketplace add two4suited/Sheridan.Skills
claude plugin install sheridan-aspire@sheridan
claude plugin install sheridan-workflow@sheridan
```

The two were one plugin, `sheridan-skills`. In Claude Code, an install of it at user scope becomes `sheridan-aspire` when the marketplace updates. Elsewhere, change it yourself:

- Where a project's `.claude/settings.json` or `.github/copilot/settings.json` enables `sheridan-skills@sheridan`, change that to `sheridan-aspire@sheridan` when you move the `ref`.
- Copilot CLI: `copilot plugin uninstall sheridan-skills@sheridan`, then `copilot plugin install sheridan-aspire@sheridan`.

Until then the old plugin, with all its skills, can stay active. Install `sheridan-workflow` too to keep the other skills.

## Updates

The plugins have no `version` on purpose in `.claude-plugin/marketplace.json`. Claude Code then uses the commit as the version, so every merge to `main` is an update. With a fixed version, installed copies stay on the old skills until someone raises it. To get the latest skills, run this in a shell:

```bash
claude plugin marketplace update sheridan
claude plugin update sheridan-aspire@sheridan
claude plugin update sheridan-workflow@sheridan
```

Then restart Claude Code to load them.

Installs through [Sheridan.Aspire.Platform](https://github.com/two4suited/Sheridan.Aspire.Platform) don't follow `main`: it pins this repository to one commit, and a merge here reaches those users only when the pin moves.

Claude Code doesn't update plugins from this marketplace by itself unless you [turn on auto-update](https://code.claude.com/docs/en/plugins/host-marketplace#turn-on-auto-update) for it.

## Changing a skill

Write a skill's frontmatter `description` as a `>-` block: a one-line value with `: ` in it is not valid YAML. `python3 scripts/check-skills.py` (needs PyYAML) checks every skill and the plugin manifest. It runs on pull requests from others; the owner runs `scripts/check.sh` before merging instead. The upstream version workflow also runs it at its end.

Marked code samples are built too. Put `<!-- sample: KIND -->` on the line above a sample's fence and `python3 scripts/check-samples.py` builds it against the newest Sheridan packages; the script lists the kinds. It needs the .NET 11 SDK, npm and [actionlint](https://github.com/rhysd/actionlint). `scripts/check.sh` runs it when the branch changes a skill that has samples, and so do the two workflows.

After merging a change under `plugins/sheridan-aspire`, [move the skills pin](https://github.com/two4suited/Sheridan.Aspire.Platform#move-the-skills-pin) in Sheridan.Aspire.Platform with a pull request there.

The [documentation site](https://brianpsheridan.com/Sheridan.Skills/) in `docs/` is built from the skills, the marketplace manifest, this README and the git history (`docs/scripts/sync-skills.mjs`), and deploys on merge. `cd docs && npm ci && npm run dev` shows it locally.

## Official Aspire skills

General Aspire skills (project creation, orchestration, deployment, monitoring) are maintained by Microsoft in [microsoft/aspire-skills](https://github.com/microsoft/aspire-skills) and are **not** duplicated here. Install them alongside `sheridan-aspire`:

```
/plugin marketplace add microsoft/aspire-skills
/plugin install aspire@aspire-skills
```

On Aspire 17+, `aspire agent init` writes the same settings for you. The skills here cover what the official set does not: the Sheridan Pulumi/templates stack (`aspire-pulumi`, `aspire-templates`, `aspire-entra-auth`, `aspire-typespec-api`), integration testing (`aspire-testing`), instrumentation (`aspire-observability`), and the GitHub Actions pipeline (`aspire-deploy-ci`).

## Issues

- `triage-issues`: label every open issue with a type, priority, `now`/`next`/`later`, version, area and status, find duplicates and fixed issues, and say what to work on next.

`skills/triage-issues/SKILL.md` is the source. `.claude/skills/triage-issues` links to it here, and Sheridan.Aspire.Pulumi, Sheridan.Typespec.Aspnet, Sheridan.Aspire.Platform and Sheridan.Templates each keep a copy at `.claude/skills/triage-issues/SKILL.md`, so it works there without installing the plugin. Change it here first, then copy the file to those four.

- `work-on-issue`: take an issue from branch to merged pull request, commenting on the issue as the work goes.

Sheridan.Typespec.Aspnet also keeps copies of `typespec-aspnet`, `release`, `release-notes` and `protect-main-branch` in `.claude/skills`. Change them here first, then copy the file there. The last three also carry an "In this repository" note, which is the only allowed difference besides the `<!-- sample: ... -->` markers, which the copies leave out.

Sheridan.Typespec.Aspnet has its own version of `work-on-issue`, and Sheridan.Aspire.Pulumi, Sheridan.Templates and Sheridan.Aspire.Platform repeat the comment rule in their `CLAUDE.md`. When the rule changes here, change those too.

## Pull requests

- `review-and-merge`: the standing rule for every pull request. Claude Opus reviews it, the findings are fixed, and it is merged without waiting for a human review. The other skills that open or handle pull requests finish with it.

Sheridan.Templates keeps a copy at `.claude/skills/review-and-merge/SKILL.md`. Change it here first, then copy the file there.

## Architecture decisions

- `adr`: write and maintain Architecture Decision Records in [MADR](https://adr.github.io/madr/) format, in the repository's existing ADR folder or `docs/decisions/`.

## Testing

- `regression-test`: run unit and/or integration tests and file a GitHub issue for every failure or error found (reports only; fixing is left to `work-on-issue`).
