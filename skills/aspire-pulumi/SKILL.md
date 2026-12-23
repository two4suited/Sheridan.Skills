---
name: aspire-pulumi
description: Use the Sheridan.Aspire.Pulumi NuGet packages to provision Azure infrastructure from a .NET Aspire AppHost with Pulumi instead of Bicep (AddPulumiStack, AddPulumiX, aspire publish/deploy/destroy, ESC, multiple stacks, local backend, ConfigureInfrastructure). Use when asked to add, wire up, deploy, migrate to, or troubleshoot Pulumi-based Aspire infrastructure, or to swap AddAzureX for AddPulumiX.
---

# Using Sheridan.Aspire.Pulumi

Aspire hosting integrations that provision Azure with [Pulumi](https://www.pulumi.com) instead of Bicep/ARM. Source: `github.com/two4suited/Sheridan.Aspire.Pulumi`. Docs: https://brianpsheridan.com/Sheridan.Aspire.Pulumi/

There is **no separate Pulumi project**. The AppHost declares a stack; the Aspire pipeline generates `Pulumi.yaml` and `Pulumi.<stack>.yaml` and runs the Pulumi CLI.

This skill is for **consuming** the packages. To add a new `AddPulumiX` package to the library itself, work in that repo and follow its `CLAUDE.md`.

## Prerequisites

- .NET 11 SDK. The packages target `net11.0`, so the AppHost must too.
- Aspire CLI and Pulumi CLI (`pulumi login` done, or a local backend; see below).
- An Azure subscription and credentials.

## Core pattern

Packages are on nuget.org, so no extra feed is needed. The package id equals the folder name under `src/` in the repo. Install the core plus one package per resource type:

```bash
dotnet add package Sheridan.Aspire.Pulumi.Azure.AppContainers
dotnet add package Sheridan.Aspire.Pulumi.Azure.CosmosDB
dotnet add package Aspire.Hosting.Dotnet   # AddDotnetProject
```

```csharp
using Sheridan.Aspire.Pulumi;   // AddPulumiStack

var builder = DistributedApplication.CreateBuilder(args);

builder.AddPulumiStack("my-app").WithOrganization("my-org");

var acaEnv = builder.AddPulumiAzureContainerAppEnvironment("aca-env");
var cosmos = builder.AddPulumiCosmosDB("cosmos").RunAsEmulator();   // the emulator is for `aspire run`
cosmos.AddCosmosDatabase("appdb").AddContainer("items", "/id");

builder.AddDotnetProject("api", "../MyApi/MyApi.csproj")   // Aspire.Hosting.Dotnet, path relative to the AppHost
    .WithExternalHttpEndpoints()
    .WithComputeEnvironment(acaEnv)
    .WithReference(cosmos);

builder.Build().Run();
```

Rules of thumb:

- **Usings:** `AddPulumiX` is in `Aspire.Hosting`, which the AppHost already imports, only for the AppContainers, AppService, ContainerRegistry, CosmosDB, KeyVault, Kubernetes, PostgreSQL, Redis and Sql packages. For every other package (Storage, ServiceBus, Network, EntraId and so on) add `using <package id>;`. `AddPulumiStack` needs `using Sheridan.Aspire.Pulumi;`, and `WithPulumiStack` on an Azure resource and `AddPulumiAzureUserAssignedIdentity` need `using Sheridan.Aspire.Pulumi.Azure.Base;`. `ConfigureInfrastructure` needs the resource package's namespace.
- **Don't pin the stack name in a single-stack app.** With `AddPulumiStack("my-app")` the stack is the lower-cased environment. A second argument, as in `AddPulumiStack("my-app", "dev")`, pins it, and then `aspire deploy -e prod` still deploys to `dev`.
- **Drop-in swap:** `AddPulumiX` replaces `AddAzureX`, with the same `WithX` calls as the official `Aspire.Hosting.Azure.*` integration. When migrating, change the package and the `Add…` call; keep the rest.
- `AddProject<Projects.X>` is obsolete in Aspire 17; use `AddDotnetProject` from `Aspire.Hosting.Dotnet`.
- Prefer `Sheridan.Aspire.Pulumi.Azure.EntraId` (`AddPulumiEntraId`) over the lower-level `Sheridan.Aspire.Pulumi.Entra` (`AddPulumiAzureAdAppRegistration`).
- Look up the exact package and entry point in the repo's root README package table (Compute, Data, Messaging, AI, Config & security, Networking, Monitoring). Each package has its own `src/<Package>/README.md` with the real signatures; read it before writing code rather than guessing method names.

## Commands

| Goal | Command |
| --- | --- |
| Generate the Pulumi program only | `aspire publish` (writes to `<output>/<name>/pulumi/`) |
| Deploy | `aspire deploy` (checks `pulumi whoami`, creates ESC env and stack if missing, runs `pulumi up`) |
| Deploy another environment/stack | `aspire deploy -e prod`. This selects the stack (`prod`) only when `AddPulumiStack` has no second argument and nothing below overrides it |
| Override stack/ESC | `aspire deploy -- --Pulumi:Stack=qa --Pulumi:Esc=shared/qa,myproj/qa` (or `Pulumi__Stack` / `Pulumi__Esc` env vars). `Pulumi:Stack` renames every stack, and wins over a pinned name. It doesn't change an explicit `WithEscEnvironment` |
| Override one of several stacks | `aspire deploy -- --Pulumi:Stacks:my-app=azure-qa`, with the first argument of `AddPulumiStack` as the key. It wins over `Pulumi:Stack` (since v3.7.0) |
| Tear down | `aspire destroy` or `aspire do pulumi-destroy-<name>` |

Run `aspire publish` first when changing infrastructure and read the generated `Pulumi.yaml` to confirm it looks right.

## Stack configuration

- `.WithOrganization("org")`: Pulumi org (ignored for non-Cloud backends).
- `.WithProjectName("proj")`: Pulumi project; defaults to the Aspire resource name.
- `.WithEscEnvironment("project/env1", "project/env2")`: import existing ESC environments (later override earlier). Default is `<project>/<stack>`, created on deploy if missing.
- `.WithConfig(key, value)` / `.WithConfig(key, value, secret: true)` / `.WithProviderConfig(provider, key, value)`: plain config goes in the stack file; secrets are never written to it and are set with `pulumi config set --secret` during deploy/destroy. Since v3.5.1 the same holds for secret parameters used as environment variables and for secret stack outputs: they are set as encrypted stack config, never written to `Pulumi.yaml`. Earlier versions wrote them in plain text, so rotate any that were in a committed or shared `Pulumi.yaml`.
- **Local backend (no Pulumi Cloud/ESC):** `.WithLocalBackend("/path/to/state")`, or set `PULUMI_BACKEND_URL` / `pulumi login file://...`. `whoami` and ESC are skipped. Set `PULUMI_CONFIG_PASSPHRASE` (empty string for none) for the passphrase secrets provider; deploying with secrets needs the stack's secrets provider, so this is required with a local backend. If you run `pulumi up` by hand on an `aspire publish` project, first set each `aspireSecret…` key with `pulumi config set --secret` (publish sets no config).

## Multiple stacks

Add several `AddPulumiStack` calls and bind each resource explicitly:

```csharp
using Sheridan.Aspire.Pulumi;              // AddPulumiStack
using Sheridan.Aspire.Pulumi.Azure.Base;   // WithPulumiStack on Azure resources
using Sheridan.Aspire.Pulumi.Entra;        // AddPulumiAzureAdAppRegistration

var builder = DistributedApplication.CreateBuilder(args);

var identityStack = builder.AddPulumiStack("my-app-identity", "identity-dev")
    .WithProjectName("my-app").WithOrganization("my-org").WithEscEnvironment("identity/dev");

var azureStack = builder.AddPulumiStack("my-app", "azure-dev")
    .WithProjectName("my-app").WithOrganization("my-org").WithEscEnvironment("azure/dev")
    .DependsOnStack(identityStack);

builder.AddPulumiAzureAdAppRegistration("app-registration").WithPulumiStack(identityStack);
var acaEnv = builder.AddPulumiAzureContainerAppEnvironment("aca-env").WithPulumiStack(azureStack);

builder.Build().Run();
```

- With more than one stack, **every** stack-bound resource needs `.WithPulumiStack(...)`.
- Stacks sharing a project name must have different stack names.
- These names are pinned, so `-e prod` does not change them. `--Pulumi:Stacks:<name>=...` renames one stack, but **an explicit `WithEscEnvironment` stays as written**, so a renamed `prod` stack would still get the `dev` secrets and config here. `--Pulumi:Esc` replaces the list on every stack. In an app with several environments, build both names from `builder.Environment.EnvironmentName`, or leave out `WithEscEnvironment` so that it defaults to `<project>/<stack>`.
- `DependsOnStack` only orders deploy steps (not `publish`). Cross-stack references already order automatically; use it only for dependencies Aspire can't see.

## Naming

Azure names derive from project name + Aspire resource name + stack name, shortened deterministically to fit each type's limits. Pin one with `WithAzureName(AzureNameKind.X, "name")`. See the naming concept page.

## Customizing generated resources

`ConfigureInfrastructure` is available on supported resources, but it edits a property bag of the generated YAML, **not** typed Azure.Provisioning objects:

```csharp
using Sheridan.Aspire.Pulumi.Azure.KeyVault;   // ConfigureInfrastructure; each resource type has its own namespace

var kv = builder.AddPulumiAzureKeyVault("kv");

kv.ConfigureInfrastructure(infra =>
{
    infra.KeyVaultService.Set("properties.enableSoftDelete", true);
});
```

- Paths follow the `azure-native` schema (`pulumi package get-schema azure-native`); the first segment is the resource's input property (a Vault's settings sit under `properties.`).
- Values may be literals, `PulumiExpr` results or `${res.prop}` strings. Pulumi YAML has no operators or ternaries; resolve conditions in C# at generation time.
- Which resources have an overlay, and their root properties, is documented per service under `reference/overlays` in the docs site.

## Container App scaling

On Azure Container Apps, set scale per compute resource (the Pulumi counterpart of `PublishAsAzureContainerApp((infra, app) => app.Template.Scale...)`). Ignored for resources published as jobs:

```csharp
builder.AddDotnetProject("api", "../MyApi/MyApi.csproj")
    .WithExternalHttpEndpoints()
    .WithPulumiContainerAppScale(minReplicas: 1, maxReplicas: 10, cooldownPeriod: 30)
    .WithPulumiHttpScaleRule("http-concurrency", concurrentRequests: 10)
    .WithPulumiCpuScaleRule("cpu", utilizationPercentage: 70);
```

- Also available: `WithPulumiMemoryScaleRule`, `WithPulumiCustomScaleRule(name, kedaType, metadata, useEnvironmentIdentity)` and `PublishAsPulumiContainerApp(scale => ...)` for the full `PulumiContainerAppScale`.
- The default is a single fixed replica; `MaxReplicas` is 1, or 10 once a rule is added. Scale to zero (`minReplicas: 0`) needs an HTTP or event-driven rule; CPU and memory rules cannot scale to zero.

## How deploy is ordered

Each stack runs `pulumi-publish` → `pulumi-provision` → `pulumi-deploy`. Provision creates infrastructure (so registries, endpoints and hosts exist), images are built and pushed, then deploy regenerates the program and creates the app resources (container apps, web apps, Kubernetes workloads). Anything that depends on an app (e.g. an API Management backend pointing at a container app FQDN) is created in the deploy step with the app.

## Network security perimeters and upgrades

- `WithNetworkSecurityPerimeter` (Enforced mode, the default) now accepts Key Vault, Storage, Cosmos DB, Event Hubs, Service Bus and SQL Server, and sets `publicNetworkAccess: SecuredByPerimeter` on them (Key Vault: `properties.publicNetworkAccess`). Only the perimeter's access rules then allow public traffic, so add inbound rules for your apps and for the SQL database role script (the deployment fails without one). Learning mode and existing resources are untouched; `ConfigureInfrastructure` can set another value.
- `IPulumiAzureResourceWithId` moved to the Base package: upgrade the Network package together with the Base and resource packages, or the build fails.
- FrontDoor now emits a `{frontdoor}Id` stack output, exposed as `AzureFrontDoorResource.IdOutputReference`.
- WebPubSub hubs deploy after the apps their event handlers point at.

## Stack outputs and Web PubSub handlers

- A `PulumiOutputReference` (e.g. `kv.Resource.VaultUri`, Front Door `IdOutputReference`) can be used as a resource property, option, variable or stack output in the **same stack**; it becomes the `${...}` expression behind that output. A reference to another stack's output fails at generation (`aspire publish`/`deploy`), not at `pulumi up`.
- Stack outputs can only be read after `aspire deploy` has created the stack. Under `aspire run` a resource given one fails to start, so pass them only in publish mode (`if (builder.ExecutionContext.IsPublishMode)`), e.g. the Entra `ClientId`, and supply your own value (user secrets) for local runs. `IdOutputReference` needs the Front Door bound with `.WithPulumiStack(stack)`.
- `hub.AddEventHandler(...)` takes a literal URL or a `ReferenceExpression`. An endpoint of an app in a Container Apps or App Service environment of the same stack resolves to its deployed URL (Container Apps need `WithExternalHttpEndpoints()`); a `PulumiOutputReference` (e.g. a Front Door URL) works too. Bind the service with `.WithPulumiStack(...)`. Customize each hub on its own builder (`hub.ConfigureInfrastructure(infra => infra.Hub.Set(...))`); `WebPubSubService.Hubs` is obsolete.

## Run mode

Under `aspire start`/F5, deploy-only resources (stack, resource groups, registry, ACA environment, Entra registrations, AKS, network) are hidden from the dashboard. Emulator-backed ones (Cosmos DB, Storage via Azurite, Service Bus) stay visible. Call `HideInRunMode()` on your own deploy-only resource builders to match.

## Troubleshooting

- *Build errors about target framework:* the AppHost must target `net11.0`.
- *`whoami` fails:* run `pulumi login`, or configure a local backend.
- *"every resource must call WithPulumiStack":* more than one stack exists; bind them all.
- *Pulumi says a resource "will be destroyed but was not specified in --target list":* usually handled by the provision step; re-run `aspire deploy` and report it as a bug with the generated `Pulumi.yaml` if it persists.
- *Entra ID breaking change:* `WithRedirectUris`, `WithApplicationOwners`, `WithServicePrincipalOwners`, `WithOwners`, `WithIdTokenIssuance` now throw `InvalidOperationException` on existing applications, and `AsExistingApplication` throws if such settings were applied first.
- Unsure of an API or resource token: read the package README, the docs site, or the repo source rather than guessing.
