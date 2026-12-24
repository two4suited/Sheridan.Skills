---
name: new-repo
description: >-
  Create and bootstrap a new GitHub repository under two4suited: README, .gitignore, LICENSE, CLAUDE.md, CI workflow, issue/PR templates, a tag-triggered release workflow stub, then branch protection on main. Use when asked to create, start, scaffold, or set up a new repo or project.
---

# Create a new repo

Order matters: the initial scaffolding goes straight to `main` **before** protection is applied. After that, every change goes through a PR (see `work-on-issue`).

## 1. Gather inputs

Ask only for what you can't infer:

- **Name** and a one-line description.
- **Kind:** *package* (published to NuGet/npm/PyPI, semver) or *app* (deployed, calendar versioning). This drives the release workflow stub (see the `release` skill).
- **Language/stack** (e.g. .NET, Node, Python), for `.gitignore`, CI and `CLAUDE.md`.
- **License:** ask which (MIT is a common default); don't assume.
- **Visibility:** private by default; public only if the user says so.

Owner is `two4suited` unless told otherwise. Confirm name, owner and visibility with the user before creating; a new repo is outward-facing and the name is awkward to change.

## 2. Create and clone

Check the name is free: `gh api repos/two4suited/<name>` should answer 404. Then:

```bash
gh repo create two4suited/<name> --private --description "<desc>" --clone
cd <name>
```

(Use `--public` only when requested.)

A Claude Code cloud session refuses `gh repo create`, and it answers 403, not 404, for every repository it hasn't attached, free name or not. There, look for the name with `gh api -X GET search/repositories -f q='<name> in:name user:two4suited' --jq '.items[].full_name'` (creating also fails if the name is taken), then:

```bash
gh api user/repos -f name=<name> -F private=true -f description='<desc>'
```

Attach the new repository to the session with push access (`add_repo` with `access: "push"`) and clone it. A cloud session can create only private repositories, so for a public one give the user the `gh repo create` command to run.

Work in the clone. The default branch is `main` (see step 4).

## 3. Scaffold files

Create these, tailored to the stack and kind. Keep each short and real, with no placeholder TODO text left behind.

- **README.md:** name, description, what it is, how to build/test, and how it's released (tag-driven; semver for packages, CalVer for apps). For packages, include install and usage snippets once they exist.
- **.gitignore:** for the stack (e.g. `dotnet new gitignore`, or GitHub's template from `https://raw.githubusercontent.com/github/gitignore/main/<Name>.gitignore`).
- **LICENSE:** the chosen license, with the current year and `Brian Sheridan` as holder unless told otherwise. The text is below the front matter in `https://raw.githubusercontent.com/github/choosealicense.com/gh-pages/_licenses/<key>.txt` (`<key>` in lower case, such as `mit`).
- **CLAUDE.md:** the exact build and test commands, repo layout, where READMEs/docs live, and the versioning scheme, so `work-on-issue` and `release` can read their conventions here. Also say there to comment on issues while working on them, with the list under "Comment on the issue as you go" in `work-on-issue` copied in.
- **.github/workflows/ci.yml:** on `pull_request` and `push` to `main`: restore/build/test for the stack. Name the job clearly (e.g. `build`); that name becomes the required check.
- **.github/ISSUE_TEMPLATE/** (`bug_report.md`, `feature_request.md`) and **.github/pull_request_template.md** (summary, `Closes #`, README/docs updated, tests).
- **.claude/skills/triage-issues/SKILL.md:** a copy of `triage-issues` from Sheridan.Skills, so issues can be triaged in the repo without installing the plugin. If the new repo is public, also open a PR in Sheridan.Skills that adds it to the list of copies in the README. Never name a private repo there.
- **Release workflow stub**, `.github/workflows/release.yml`, triggered by `on: push: tags:`:
  - Package: tag pattern `v[0-9]+.[0-9]+.[0-9]+`; pack and publish to the registry, preferably with trusted publishing (OIDC) instead of stored API keys; then create the GitHub Release.
  - App: tag pattern `v[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9]*`; build and deploy; then create the GitHub Release.
  - The **workflow** creates the GitHub Release (e.g. `gh release create "$GITHUB_REF_NAME" --generate-notes`, with `permissions: contents: write`). Never create it by hand when releasing.
  - If the publish/deploy target isn't known yet, leave the publish step as a clearly marked, failing-safe stub (`echo "configure publish target" && exit 1`) so a stray tag doesn't claim success. Tell the user what's left to configure.

For .NET repos (and anything needing CODEOWNERS, `.editorconfig`, `Directory.Build.props`, `dependabot.yml`, `SECURITY.md`), also apply the `repo-hygiene` skill before the first commit. For Aspire apps, `aspire-deploy-ci` replaces the release stub.

## 4. Initial commit to main

```bash
git add -A && git commit -m "Initial scaffold"
git branch -M main
git push -u origin main
```

The clone of an empty repo gets git's configured default branch, which may be `master`; `git branch -M main` renames it before the first push.

Pushing directly to `main` is correct **only** here, before protection exists.

## 5. Confirm CI is green

`gh run watch` the first CI run. Fix failures with a normal commit now (protection isn't on yet). Don't protect `main` until the CI job name is real and passing.

## 6. Protect main

Run the `protect-main-branch` skill, adding the CI job name as a required status check. Note: private repos on a free GitHub plan can't enforce rulesets; surface that to the user rather than skipping silently.

## 7. Report

Give the user the repo URL, what was scaffolded, the protection state, and what still needs configuring (publish target, secrets/variables like registry trusted-publisher setup, license choice if provisional).
