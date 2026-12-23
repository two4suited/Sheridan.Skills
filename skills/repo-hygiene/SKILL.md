---
name: repo-hygiene
description: >-
  Add or audit the standard repository hygiene files in a repo: CODEOWNERS, issue and PR templates, .editorconfig, Directory.Build.props, Directory.Packages.props, global.json, dependabot.yml, SECURITY.md, and .gitattributes. Use when asked to tidy up, standardize, harden, or audit a repo, to add one of these files, or to bring an existing repo up to the new-repo baseline.
---

# Repo hygiene

Extends `new-repo`: that skill scaffolds the README, license, CI and release stub; this one adds or audits the supporting files, on new **and existing** repos. Never overwrite a file that already exists without showing the diff; merge into it instead.

## 0. Audit first

List what's present and what's missing, and detect the stack (`*.sln`/`*.slnx`/`*.csproj` for .NET, `package.json`, `pyproject.toml`). Tell the user the gaps and what you plan to add. Skip files that don't apply (no `Directory.Build.props` in a non-.NET repo).

Existing repo on a protected `main`: do the work on a branch and open a PR (see `work-on-issue`). Brand-new repo before protection: commit to `main` as `new-repo` allows.

## 1. Files

### CODEOWNERS: `.github/CODEOWNERS`

```
* @two4suited
```

Add narrower rules only for real ownership differences (e.g. `/.github/ @two4suited`). Use a real user or team; a bad handle silently disables the file. If branch protection requires code-owner review, a sole owner can't approve their own PR, so confirm with the user before enabling that (see `protect-main-branch`).

### Issue and PR templates

- `.github/ISSUE_TEMPLATE/bug_report.md`, `feature_request.md` (with front matter `name`, `about`, `labels`), and optionally `config.yml` with `blank_issues_enabled: false`.
- `.github/pull_request_template.md`: summary, `Closes #`, tests, README/docs updated.
- Keep them consistent with `create-issue` and `work-on-issue` (acceptance criteria, `Closes #<n>`).

### .editorconfig

Start with `root = true`, UTF-8, LF, final newline, trim trailing whitespace, and indent 4 for C# / 2 for JSON, YAML, csproj, md. For .NET add the preferred style and naming rules, and set analyzer severities deliberately. Generate a baseline with `dotnet new editorconfig` and trim it. Run `dotnet format --verify-no-changes` before committing so the new rules don't break CI; if they do, apply formatting in a separate commit.

### Directory.Build.props (.NET)

Shared settings at the repo root:

```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <LangVersion>latest</LangVersion>
    <TreatWarningsAsErrors Condition="'$(CI)' == 'true'">true</TreatWarningsAsErrors>
    <EnforceCodeStyleInBuild>true</EnforceCodeStyleInBuild>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <Deterministic>true</Deterministic>
    <ContinuousIntegrationBuild Condition="'$(CI)' == 'true'">true</ContinuousIntegrationBuild>
  </PropertyGroup>
</Project>
```

Match the repo's actual target framework. For packable libraries add `Authors`, `RepositoryUrl`, `PackageLicenseExpression`, `PublishRepositoryUrl`, `IncludeSymbols` and `SymbolPackageFormat=snupkg`. Remove duplicated properties from individual `.csproj` files only after confirming the build still passes.

### Directory.Packages.props (.NET, optional)

Central package management: `<ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>` and one `<PackageVersion>` per package; drop `Version=` from `PackageReference`s. It also makes dependency PRs a one-file diff (`dependabot-triage`). Offer it, don't force it on repos with many project files without asking.

### global.json (.NET)

Pin the SDK with `rollForward: latestFeature`; match what CI installs (`global-json-file` in `actions/setup-dotnet`).

### .github/dependabot.yml

Ecosystems actually in use (`nuget`, `github-actions`, `npm`, `docker`), weekly schedule, and `groups:` for families (`Microsoft.Extensions.*`, `Aspire.*`, `xunit*`, `OpenTelemetry*`).

### SECURITY.md

How to report a vulnerability privately (GitHub private vulnerability reporting: enable it with the user's OK) and supported versions. Only include contact details the user gives you.

### .gitattributes

`* text=auto eol=lf` plus `*.sln`/`*.slnx` handling and binary markers as needed, so Windows and macOS contributors don't produce line-ending churn.

## 2. Verify

Run the repo's build, tests and `dotnet format --verify-no-changes` (or the stack's linter). Make sure workflows still pass YAML parsing (`gh workflow list`, or push and watch CI). Validate CODEOWNERS: GitHub shows errors on the file's page, or `gh api repos/{owner}/{repo}/codeowners/errors`.

## 3. Report

List files added, merged or left alone, and why. Mention follow-ups only the user can do: enabling private vulnerability reporting, requiring code-owner review, or Dependabot security updates in repo settings.
