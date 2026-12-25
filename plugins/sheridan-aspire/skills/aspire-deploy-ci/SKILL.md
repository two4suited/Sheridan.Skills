---
name: aspire-deploy-ci
description: >-
  Build GitHub Actions CI/CD (the pipeline around the official `aspire-deployment` skill) for a .NET Aspire app: build and test on PRs, then deploy to Azure on release tags using Pulumi (aspire deploy) or azd, with OIDC federated credentials, environments with approvals, and no stored cloud secrets. Use when asked to set up, fix, or review CI/CD, deploy pipelines, or GitHub Actions for an Aspire app, or to connect aspire-pulumi to the release workflow.
---

# CI/CD for an Aspire app

For what `aspire publish`/`deploy`/`destroy` do and the supported targets, use the official `aspire-deployment` skill from `microsoft/aspire-skills` (see the repo README for install). This skill covers only the **GitHub Actions pipeline** around it, and the Sheridan Pulumi flow.

`release`, `release-notes`, `new-repo`, `protect-main-branch` and `work-on-issue`, named below, are in the `sheridan-workflow` plugin of the same marketplace; without it, do those steps directly.

Ties together `aspire-pulumi` (what gets deployed), `release` (tag pushes trigger deploys) and `aspire-testing` (what gates them). Apps use calendar-versioned tags (`vYYYY.MM.DD`), so deploy on those tags. Check `.github/workflows/` first and extend what's there; `new-repo` leaves a failing-safe release stub to replace.

Deploying creates or changes billable Azure resources. Get the user's go-ahead before the first real deploy and before wiring production, and never put cloud credentials in the repo or workflow files.

## Pipeline shape

1. **ci.yml** (`pull_request` and `push` to `main`): restore, build, unit and integration tests (`aspire-testing`; `ubuntu-latest` has Docker), plus `aspire publish` to prove the Pulumi program still generates. No cloud login needed. Keep the job name stable (e.g. `build`); it is the required status check in `protect-main-branch`.
2. **release.yml** (`on: push: tags: ['v[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9]*']`): re-run build and tests, deploy to staging, then production behind an approval, then create the GitHub Release. The workflow creates the Release; never create it by hand (see `release`).

## Authentication: OIDC, no secrets

**Azure:** create a Microsoft Entra app registration (or user-assigned managed identity) with a **federated credential** for the repo and environment (subject `repo:two4suited@<owner id>/<repo>@<repo id>:environment:production` for a repository created, renamed or transferred since 2026-07-15, `repo:two4suited/<repo>:environment:production` for an older one; `gh api repos/two4suited/<repo> --jq '.owner.id, .id'` shows the ids, and a failed sign-in shows the subject GitHub sent), grant it the roles it needs on the target subscription/resource group (least privilege; `Contributor` plus `User Access Administrator` only if the stack assigns roles; an app using `AddPulumiEntraId` also needs the Microsoft Graph application permission `Application.ReadWrite.All` with admin consent), and store only the non-secret IDs as repo/environment **variables**: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`. Creating that identity and granting roles is the user's decision; give them the exact commands rather than running them against their tenant unasked.

**Pulumi Cloud:** use OIDC token exchange via `pulumi/auth-actions` (configure a trusted OIDC issuer for the repo in Pulumi Cloud), or a `PULUMI_ACCESS_TOKEN` environment secret if OIDC isn't set up. With a local/self-managed backend, point `PULUMI_BACKEND_URL` at storage the identity can reach and set `PULUMI_CONFIG_PASSPHRASE` as an environment secret.

Workflow permissions must include `id-token: write` and `contents: read` (plus `contents: write` only in the job that creates the Release).

## Pulumi path (`aspire deploy`)

<!-- sample: workflow -->
```yaml
name: release
on:
  push:
    tags: ['v[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9]*']

permissions:
  contents: read
  id-token: write

concurrency:
  group: deploy-${{ github.workflow }}
  cancel-in-progress: false      # never cancel a deploy midway

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with: { dotnet-version: 11.0.x }
      - run: dotnet test --configuration Release

  deploy:
    needs: test
    runs-on: ubuntu-latest
    environment: production        # required reviewers configured on this environment
    env:
      # The Pulumi Azure providers sign in themselves; they don't use the azure/login session.
      ARM_USE_OIDC: 'true'
      ARM_CLIENT_ID: ${{ vars.AZURE_CLIENT_ID }}
      ARM_TENANT_ID: ${{ vars.AZURE_TENANT_ID }}
      ARM_SUBSCRIPTION_ID: ${{ vars.AZURE_SUBSCRIPTION_ID }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with: { dotnet-version: 11.0.x }
      - uses: azure/login@v2             # for the Azure CLI: `aspire deploy` runs `az acr login`
        with:
          client-id: ${{ vars.AZURE_CLIENT_ID }}
          tenant-id: ${{ vars.AZURE_TENANT_ID }}
          subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
      # That sign-in can only get new tokens for a few minutes, and images are pushed after provisioning: get the registry's now.
      # With an azblob:// backend, also run: az account get-access-token --resource https://storage.azure.com --output none
      - run: az account get-access-token --resource https://containerregistry.azure.net --output none
      - uses: pulumi/actions@v6          # installs the Pulumi CLI (no `up` run)
      - uses: pulumi/auth-actions@v1
        with:
          organization: my-org
          requested-token-type: urn:pulumi:token-type:access_token:organization
      - run: dotnet tool install --global Aspire.Cli   # add --version to match the AppHost's Aspire packages
      - run: aspire deploy -e prod -- --Pulumi:Stack=prod
```

- **SDK version:** the sample names it, because most apps have no `global.json`, or one without `sdk.version` (which makes `setup-dotnet` fall back to the latest LTS). If the repo pins `sdk.version` there, use `global-json-file: global.json` instead.
- Pin to the major tags above, but verify the current majors and inputs of `azure/login`, `pulumi/actions`, `pulumi/auth-actions` and `actions/*` when you write the file, and prefer pinning third-party actions by commit SHA if the repo does that elsewhere.
- **Name the stack in every deploy job.** `-e prod` selects the stack `prod` only when the AppHost doesn't pin one: with `AddPulumiStack("my-app", "dev")`, `aspire deploy -e prod` deploys to `dev`. `--Pulumi:Stack=prod` wins over a pinned name. With several stacks in the AppHost, pass one `--Pulumi:Stacks:<name>=...` for each instead. Neither changes an explicit `WithEscEnvironment`: check that the AppHost doesn't give production another environment's ESC list (see "Multiple stacks" in `aspire-pulumi`).
- **Both sign-ins are needed.** With `ARM_USE_OIDC` the Pulumi `azure-native` provider requests its own GitHub token and fails without `ARM_CLIENT_ID`, `ARM_TENANT_ID` and `ARM_SUBSCRIPTION_ID`; it doesn't fall back to the Azure CLI session. This comes from the provider's source; the workflow has not been run against Azure from here, so check the first staging deploy.
- Plain-text config is generated; secrets come from ESC or `pulumi config set --secret`, never from the workflow file.
- Run `aspire publish` first in a PR job and upload the generated `Pulumi.yaml`/stack output as an artifact so reviewers can see what changes. For infra previews on PRs, run a `pulumi preview` equivalent only if the stack is safe to read from CI.
- Staging first: a `deploy-staging` job (`environment: staging`) then `deploy-production` with `needs:`. Each environment has its own federated credential subject and variables.
- Containers: `aspire deploy` builds and pushes images to the registry it provisions; the identity needs push rights (AcrPush) there.

## azd path (alternative)

If the repo already uses Azure Developer CLI and Bicep rather than Pulumi: `Azure/setup-azd`, `azd auth login --client-id ... --federated-credential-provider github --tenant-id ...`, then `azd provision --no-prompt` / `azd deploy --no-prompt` (or `azd up`) with `AZURE_ENV_NAME`, `AZURE_LOCATION` and `AZURE_SUBSCRIPTION_ID` as environment variables. Don't mix azd and Pulumi in one app.

## GitHub Release

A final job `needs: deploy`, with `permissions: contents: write`:

```yaml
- run: gh release create "$GITHUB_REF_NAME" --generate-notes
  env: { GH_TOKEN: '${{ github.token }}' }
```

Only after a successful production deploy, so a failed deploy leaves no Release. If you want `release-notes` content instead of auto-generated notes, pass `--notes-file`.

## Safety checklist

- [ ] No cloud credentials in the repo; only IDs as variables, tokens as environment secrets
- [ ] `production` environment has required reviewers and is restricted to tags/`main`
- [ ] `concurrency` prevents overlapping deploys; `cancel-in-progress: false`
- [ ] Third-party actions pinned; `permissions` minimal at workflow and job level
- [ ] Workflows don't run deploy on `pull_request` from forks, and don't use `pull_request_target` with checkout of PR code
- [ ] Teardown (`aspire destroy`) is **not** automated on any trigger a contributor can fire
- [ ] CI job name matches the required check in branch protection

## Verify and report

Lint the YAML (`actionlint` if available), open the change as a PR (`work-on-issue`) and confirm CI passes. A first deploy dry run: trigger on a pre-release tag or `workflow_dispatch` against staging only, with the user's OK, and watch it (`gh run watch --exit-status`; on failure `gh run view --log-failed`). Report what was created, which variables/secrets/environments the user must still configure, and the Azure and Pulumi setup commands they need to run.
