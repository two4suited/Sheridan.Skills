---
name: add-aspire-template
description: Add or modify a template in the two4suited/Sheridan.Templates repo (dotnet new / aspire new template under templates/), including template.json, aspire.config.json, README, and the Aspire.Templates.Tests coverage. Use when asked to create a new Sheridan Aspire template, change an existing template's parameters or files, or fix the template tests.
---

# Contributing to Sheridan.Templates

Work in a clone of `two4suited/Sheridan.Templates` and follow its `CLAUDE.md` if present. Changes go through a PR (see `work-on-issue`).

## Layout of a template

`templates/<name>/` contains:

- `.template.config/` with `template.json` (plus `aspirecli.host.json`, `dotnetcli.host.json`, `ide.host.json`, `localize/templatestrings.en.json`, icon).
- Projects named `Aspire-StarterApplication.1.*` (`sourceName` in `template.json`, replaced by the user's name): `AppHost`, `ApiService`, `Web`, `ServiceDefaults`, optional `Tests`, plus `Aspire-StarterApplication.1.slnx`.
- `aspire.config.json` with the `sheridan` integration source (`Sheridan.Aspire.Pulumi.*` from nuget.org).
- A `README.md` covering create/run, deployment model, and pre-production caveats.

## Conventions

- Easiest start: copy the closest existing template (`aspire-azure-pulumi-starter` is the base) and edit; give the copy a new `name`/`shortName`, `identity`, `groupIdentity` and fresh GUIDs.
- Target `net11.0` (the `Framework` choice replaces `net10.0`); Aspire packages use the `AspirePackagesVersion` parameter, replaced in `Version="..."` attributes only.
- AppHost uses `AddPulumiStack(...)`, `AddPulumiX` resources and `AddDotnetProject` (not `AddProject<Projects.X>`, obsolete). Optional features use `#if <Symbol>` preprocessor guards tied to template parameters.
- Gate Azure-only infrastructure behind `!builder.ExecutionContext.IsRunMode` so local runs need no Azure credentials or Pulumi CLI.
- Exclude generated/build output in `sources.exclude` (`bin`, `obj`, `node_modules`, generated `.cs`), and conditionally exclude the Tests project when `TestFx == None`.
- Keep generated-code or lockfiles consistent (e.g. `package-lock.json` is `copyOnly`).
- Add the template to the repo root README list.

## Test

`tests/Aspire.Templates.Tests` verifies every template under `templates/`: `aspire new --template-path`, the `.slnx` lists all projects, `aspire run` brings all resources to running/healthy with no logged errors. A new template is covered automatically.

```bash
dotnet test --project tests/Aspire.Templates.Tests
```

Needs the Aspire CLI (or `ASPIRE_CLI_PATH`), .NET 11 SDK, a trusted dev cert, and Node.js 22+ for TypeSpec. Tune startup with `ASPIRE_TEMPLATE_TESTS_STARTUP_TIMEOUT_SECONDS` (default 300). Run it before opening the PR and report failures verbatim.
