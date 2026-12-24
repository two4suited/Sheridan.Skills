# Sheridan.Skills

Skills for GitHub workflow and Sheridan Aspire/.NET development. See [README.md](README.md).

## Checks

Brian's pull requests, including those from his Claude sessions, skip the GitHub Actions checks. Before merging, run `scripts/check.sh`, and say on the pull request that it passed. Pull requests from anyone else still run on Actions.

## After a merge

A change under `plugins/sheridan-aspire` reaches Sheridan.Aspire.Platform users only when its pin moves: open a pull request there that sets `skillSources.sheridan.ref` to the new commit on `main` ([steps](https://github.com/two4suited/Sheridan.Aspire.Platform#move-the-skills-pin)). If the skill has a copy in another repository (README.md lists them), update the copy too.

## Working on issues

Follow [`work-on-issue`](skills/work-on-issue/SKILL.md), including its progress comments on the issue.
