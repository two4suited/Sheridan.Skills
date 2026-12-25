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

## Shared files

Each template is a complete copy of an app, because `aspire new` fetches only that template's folder. Files that templates have in common (`ServiceDefaults`, most of `Web`, `.template.config` helpers and so on) have a master copy in `shared/`, at the same path as in a template.

- Change the file in `shared/`, then run `scripts/sync-shared.sh`, which copies it into every template that has a file at that path.
- A template that needs its own version is listed in `shared/own-files.txt` as `<template>/<path>`.
- A new template gets a shared file by copying it from `shared/`. A test fails when a copy differs.
- After a Dependabot update of a shared file, run `scripts/sync-shared.sh aspire-azure-pulumi-starter`, or `scripts/sync-shared.sh aspire-typespec-pulumi-starter` for the files that only the TypeSpec templates have. Don't run it without the name then: that restores the old versions.

## Conventions

- Easiest start: copy the closest existing template (`aspire-azure-pulumi-starter` is the base) and give the copy a new `name`/`shortName`, `identity`, `groupIdentity` and fresh GUIDs. `aspire-entra-pulumi-starter` differs most: it has no `TestFx` and no test project.
- Target `net11.0` (the `Framework` choice replaces `net11.0`); Aspire packages use the `AspirePackagesVersion` parameter (default `17.0.2`), replaced in `Version="..."` attributes only. When Aspire is updated, change it in every `template.json` too (a test fails until they match). All templates reference one version of the `Sheridan.Aspire.Pulumi*` packages (a test checks it).
- Each template has a `.gitignore`; those with the `TestFx` option also have a `global.json`.
- Each template has the shared `.github/workflows/deploy.yml`.
- The `set-startup-project` post action in `template.json` has `projects` set to the index of the AppHost in `primaryOutputs` (1 where the `.slnx` comes first, 0 in `aspire-entra-pulumi-starter`; a test checks it).
- Aspire resource names must be unique and the Pulumi stack is named after the app, so name resources so that an app is unlikely to be called the same.
- AppHost uses `AddPulumiStack(...)`, `AddPulumiX` resources and `AddDotnetProject` (not `AddProject<Projects.X>`, obsolete). Optional features use `#if <Symbol>` preprocessor guards tied to template parameters.
- Gate Azure-only infrastructure behind `!builder.ExecutionContext.IsRunMode` so local runs need no Azure credentials or Pulumi CLI.
- Exclude generated/build output in `sources.exclude` (`bin`, `obj`, `node_modules`, generated `.cs`), and conditionally exclude the Tests project when `TestFx == None` (and `global.json` unless the test framework is MSTest or xUnit.net `v3mtp`).
- Keep generated-code or lockfiles consistent (e.g. `package-lock.json` is `copyOnly`).
- Add the template to the repo root README list, and give it its own `README.md` (prerequisites, run, deploy, change the region).

## Test

`tests/Aspire.Templates.Tests` has:

- **Run tests**, automatic for every folder under `templates/`: create the app, check that the `.slnx` lists all projects, `aspire run` until every resource is healthy with no logged errors, and open its pages. The tests of the Redis option name their templates. A template whose pages differ (no "Hello, world!" at `/`, no table at `/weather`) needs a case of its own in the run test.
- **Publish tests** and **`dotnet test` tests**, written by hand in `TemplatePublishTests.cs`: a new template or option has none until you add them.

The suite takes about ten minutes and has to stay usable before every merge. A new template gets its run test and needs one publish test with its defaults; test an option only where it changes something no other template covers.

```bash
dotnet test --project tests/Aspire.Templates.Tests
```

Needs the Aspire CLI (or `ASPIRE_CLI_PATH`), .NET 11 SDK, a trusted dev cert, and Node.js 22+ for the TypeSpec and React templates (22.12+). Tune startup with `ASPIRE_TEMPLATE_TESTS_STARTUP_TIMEOUT_SECONDS` (default 300). Run it before opening the PR and report failures verbatim.

Before merging, run `scripts/check.sh`: it trusts the certificate on Linux and also needs Docker, without which a plain `dotnet test` skips the tests that need containers (Redis, the databases, Service Bus, the storage emulator).
