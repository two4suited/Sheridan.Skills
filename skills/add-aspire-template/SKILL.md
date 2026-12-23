---
name: add-aspire-template
description: Add or modify a template in the two4suited/Sheridan.Templates repo (dotnet new / aspire new template under templates/), including template.json, aspire.config.json, README, and the Aspire.Templates.Tests coverage. Use when asked to create a new Sheridan Aspire template, change an existing template's parameters or files, or fix the template tests.
---

# Contributing to Sheridan.Templates

Work in a clone of `two4suited/Sheridan.Templates` and follow its `CLAUDE.md`. Changes go through a PR (see `work-on-issue`), reviewed with `review-and-merge`. A merge to `main` reaches users at once, because there are no releases. Brian's PRs skip the Actions checks: run `scripts/check.sh` on the commit before merging and say on the PR that it passed. PRs from anyone else, Dependabot included, run the Tests workflow, which must pass first. When a change affects the root README or a template's README, update it in the same PR.

## Layout of a template

`templates/<name>/` contains:

- `.template.config/` with `template.json` (plus `aspirecli.host.json`, `dotnetcli.host.json`, `ide.host.json`, `localize/templatestrings.en.json`, icon).
- Projects named `Aspire-StarterApplication.1.*` (`sourceName` in `template.json`, replaced by the user's name): `AppHost`, `ApiService`, `Web`, `ServiceDefaults`, optional `Tests`, plus `Aspire-StarterApplication.1.slnx`.
- `aspire.config.json` with the `sheridan` integration source (`Sheridan.Aspire.Pulumi.*` from nuget.org).
- A `README.md` covering create/run, deployment model, and pre-production caveats.

## Conventions

- Easiest start: copy the closest existing template (`aspire-azure-pulumi-starter` is the base) and edit; give the copy a new `name`/`shortName`, `identity`, `groupIdentity` and fresh GUIDs.
- Target `net11.0` (the `Framework` choice replaces `net11.0`); Aspire packages use the `AspirePackagesVersion` parameter (default `17.0.2`), replaced in `Version="..."` attributes only. When Dependabot updates Aspire, change `AspirePackagesVersion` in each `template.json` too; a test fails until both match. Each template has a `.gitignore` and a `global.json` (the latter is excluded unless the app uses MSTest or xUnit v3 on Microsoft.Testing.Platform).
- AppHost uses `AddPulumiStack(...)`, `AddPulumiX` resources and `AddDotnetProject` (not `AddProject<Projects.X>`, obsolete). Optional features use `#if <Symbol>` preprocessor guards tied to template parameters.
- Gate Azure-only infrastructure behind `!builder.ExecutionContext.IsRunMode` so local runs need no Azure credentials or Pulumi CLI.
- Exclude generated/build output in `sources.exclude` (`bin`, `obj`, `node_modules`, generated `.cs`), and conditionally exclude the Tests project when `TestFx == None`.
- Keep generated-code or lockfiles consistent (e.g. `package-lock.json` is `copyOnly`).
- Add the template to the repo root README list, and give it its own `README.md` (prerequisites, run, deploy, change the region).

## Test

`tests/Aspire.Templates.Tests` verifies every template under `templates/`: **run** (`aspire new --template-path`, the `.slnx` lists all projects, `aspire run` brings all resources to running/healthy with no logged errors, and the pages open), **publish** (`dotnet new` with the template's options and different names, built with warnings as errors, and the Pulumi program from `aspire publish` is checked; nothing is deployed) and **test projects** (`dotnet test` for each test framework). A new template is covered automatically.

```bash
dotnet test --project tests/Aspire.Templates.Tests
```

`scripts/check.sh` trusts the certificate on Linux and runs the tests. Needs the Aspire CLI (or `ASPIRE_CLI_PATH`), .NET 11 SDK, a trusted dev cert, Node.js 22+ for TypeSpec, and Docker for the Redis apps (those tests are skipped without it). Tune startup with `ASPIRE_TEMPLATE_TESTS_STARTUP_TIMEOUT_SECONDS` (default 300). Run it before opening the PR and report failures verbatim.
