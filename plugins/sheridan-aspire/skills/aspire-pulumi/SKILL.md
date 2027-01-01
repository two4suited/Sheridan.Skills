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
- Aspire CLI. `aspire publish` needs nothing more: it only writes files.
- To deploy: the Pulumi CLI (`pulumi login` done, or a local backend; see below), the Azure CLI signed in (`az login`; deploy runs `az acr login`, and `az` again for AKS), Docker or Podman to build and push images, and an Azure subscription.

## Core pattern

Packages are on nuget.org, so no extra feed is needed. The package id equals the folder name under `src/` in the repo. Install the core plus one package per resource type:

```bash
dotnet add package Sheridan.Aspire.Pulumi.Azure.AppContainers
dotnet add package Sheridan.Aspire.Pulumi.Azure.CosmosDB
dotnet add package Aspire.Hosting.Dotnet   # AddDotnetProject
```

<!-- sample: apphost -->
```csharp
using Sheridan.Aspire.Pulumi;              // AddPulumiStack
using Sheridan.Aspire.Pulumi.Azure.Base;   // AddPulumiAzureResourceGroup

var builder = DistributedApplication.CreateBuilder(args);

builder.AddPulumiStack("my-app").WithOrganization("my-org");

var rg = builder.AddPulumiAzureResourceGroup("shared");
var acaEnv = builder.AddPulumiAzureContainerAppEnvironment("aca-env", rg);
var cosmos = builder.AddPulumiCosmosDB("cosmos", rg).RunAsEmulator();   // the emulator is for `aspire run`
cosmos.AddCosmosDatabase("appdb").AddContainer("items", "/id");

builder.AddDotnetProject("api", "../MyApi/MyApi.csproj")   // Aspire.Hosting.Dotnet, path relative to the AppHost
    .WithExternalHttpEndpoints()
    .WithComputeEnvironment(acaEnv)
    .WithReference(cosmos);

builder.Build().Run();
```

Rules of thumb:

- **Resource groups (v4):** every `AddPulumiX` that provisions an Azure resource takes its group right after the name, and no package creates one. Declare it with `AddPulumiAzureResourceGroup("shared")`; for a group that already exists add `.AsExisting("name")`, which only refers to it. A group that Pulumi provisions is in the same stack as its resources. Entra registrations and the stack take no group. Check the package version first: before v4 there is no such argument, so use `.WithResourceGroup(rg)`, without which each resource creates its own `<name>-rg`.
- **Usings:** `AddPulumiX` is in `Aspire.Hosting`, which the AppHost already imports, only for the AppContainers, AppService, ContainerRegistry, CosmosDB, KeyVault, Kubernetes, PostgreSQL, Redis and Sql packages. For every other package (Storage, ServiceBus, Network, EntraId and so on) add `using <package id>;`. `AddPulumiStack` needs `using Sheridan.Aspire.Pulumi;`, and `AddPulumiAzureResourceGroup`, `WithPulumiStack` on an Azure resource and `AddPulumiAzureUserAssignedIdentity` need `using Sheridan.Aspire.Pulumi.Azure.Base;`. `ConfigureInfrastructure` needs the resource package's namespace.
- **Don't pin the stack name in a single-stack app.** With `AddPulumiStack("my-app")` the stack is the lower-cased environment. A second argument, as in `AddPulumiStack("my-app", "dev")`, pins it, and then `aspire deploy -e prod` still deploys to `dev`.
- **Drop-in swap:** `AddPulumiX` replaces `AddAzureX`, with the same `WithX` calls as the official `Aspire.Hosting.Azure.*` integration. When migrating, change the package and the `Add…` call, and pass the resource group; keep the rest.
- `AddProject<Projects.X>` is obsolete in Aspire 17; use `AddDotnetProject` from `Aspire.Hosting.Dotnet`.
- Prefer `Sheridan.Aspire.Pulumi.Azure.EntraId` (`AddPulumiEntraId`) over the lower-level `Sheridan.Aspire.Pulumi.Entra` (`AddPulumiAzureAdAppRegistration`).
- For an Azure resource with no package, `AddPulumiInfrastructure` declares it and `GetOutput` reads its outputs (v5.0.0).
- Look up the exact package and entry point in the repo's root README package table (Compute, Data, Messaging, AI, Config & security, Networking, Monitoring). Each package has its own `src/<Package>/README.md` with the real signatures; read it before writing code rather than guessing method names.

## Commands

| Goal | Command |
| --- | --- |
| Generate the Pulumi program only | `aspire publish` (writes to `<output>/<name>/pulumi/`) |
| Deploy | `aspire deploy` (checks `pulumi whoami`, creates ESC env and stack if missing, runs `pulumi up`) |
| Deploy another environment/stack | `aspire deploy -e prod`. This selects the stack (`prod`) only when `AddPulumiStack` has no second argument and nothing below overrides it |
| Override stack/ESC | `aspire deploy -- --Pulumi:Stack=qa --Pulumi:Esc=shared/qa,myproj/qa` (or `Pulumi__Stack` / `Pulumi__Esc` env vars). `Pulumi:Stack` renames every stack, and wins over a pinned name. It doesn't change an explicit `WithEscEnvironment` |
| Override one of several stacks | `aspire deploy -- --Pulumi:Stacks:my-app=azure-qa`, with the first argument of `AddPulumiStack` as the key. It wins over `Pulumi:Stack` (since v3.7.0) |
| Tear down | `aspire destroy` or `aspire do pulumi-destroy-<name>`. `aspire destroy` takes no arguments after `--` (Aspire CLI 17.0.1), so choose a stack with `Pulumi__Stack` / `Pulumi__Esc`, or use `aspire do pulumi-destroy-<name> -- --Pulumi:Stack=qa` |

Run `aspire publish` first when changing infrastructure and read the generated `Pulumi.yaml` to confirm it looks right.

Since v5.0.0 there is also a preview step: `aspire do pulumi-preview-<name>` (the name given to `AddPulumiStack`) runs `pulumi preview` for a stack without deploying. Run it before deploying after an upgrade, with every override the deploy uses, such as `aspire do pulumi-preview-my-app -- --Pulumi:Stack=prod`. A stack that doesn't exist is previewed as all new, so that on a deployed app means the wrong stack or backend. Each app that is built always shows an image change.

## Stack configuration

- `.WithOrganization("org")`: Pulumi org (ignored for non-Cloud backends).
- `.WithProjectName("proj")`: Pulumi project; defaults to the Aspire resource name.
- `.WithEscEnvironment("project/env1", "project/env2")`: import existing ESC environments (later override earlier). Default is `<project>/<stack>`, created on deploy if missing.
- `.WithConfig(key, value)` / `.WithConfig(key, value, secret: true)` / `.WithProviderConfig(provider, key, value)`: plain config goes in the stack file; secrets are never written to it and are set with `pulumi config set --secret` during deploy/destroy. Since v3.5.1 the same holds for secret parameters used as environment variables and for secret stack outputs: they are set as encrypted stack config, never written to `Pulumi.yaml`. Earlier versions wrote them in plain text, so rotate any that were in a committed or shared `Pulumi.yaml`.
- **Local backend (no Pulumi Cloud/ESC):** `.WithLocalBackend("/path/to/state")`, or set `PULUMI_BACKEND_URL` / `pulumi login file://...`. `whoami` and ESC are skipped. Deploying with secrets needs the stack's secrets provider. With the default passphrase provider set `PULUMI_CONFIG_PASSPHRASE` (empty string for none); a stack created with a key instead, such as `.WithSecretsProvider("azurekeyvault://my-vault.vault.azure.net/keys/pulumi")` (v5.0.0), doesn't need it. If you run `pulumi up` by hand on an `aspire publish` project, first set each `aspireSecret…` key with `pulumi config set --secret` (publish sets no config).

## Multiple stacks

Add several `AddPulumiStack` calls and bind each resource explicitly:

<!-- sample: apphost -->
```csharp
using Sheridan.Aspire.Pulumi;              // AddPulumiStack
using Sheridan.Aspire.Pulumi.Azure.Base;   // AddPulumiAzureResourceGroup, WithPulumiStack
using Sheridan.Aspire.Pulumi.Entra;        // AddPulumiAzureAdAppRegistration

var builder = DistributedApplication.CreateBuilder(args);

var identityStack = builder.AddPulumiStack("my-app-identity", "identity-dev")
    .WithProjectName("my-app").WithOrganization("my-org").WithEscEnvironment("identity/dev");

var azureStack = builder.AddPulumiStack("my-app", "azure-dev")
    .WithProjectName("my-app").WithOrganization("my-org").WithEscEnvironment("azure/dev")
    .DependsOnStack(identityStack);

builder.AddPulumiAzureAdAppRegistration("app-registration").WithPulumiStack(identityStack);
var rg = builder.AddPulumiAzureResourceGroup("shared").WithPulumiStack(azureStack);
var acaEnv = builder.AddPulumiAzureContainerAppEnvironment("aca-env", rg).WithPulumiStack(azureStack);

builder.Build().Run();
```

- With more than one stack, **every** stack-bound resource needs `.WithPulumiStack(...)`; generation fails and names the resource that lacks it. With a single stack, unbound resources (and their output references) belong to it without the call.
- Stacks sharing a project name must have different stack names. Since v3.7.0, two stacks that resolve to the same backend, organization, project and stack name (in code or through a `Pulumi:Stack` override) make `aspire publish`, `deploy` and `destroy` fail before Pulumi runs, because each would delete the other's resources. `Pulumi:Stack` renames every stack, so with stacks that share a project use `Pulumi:Stacks:<name>` for each. A renamed stack starts empty, so its first deploy creates its resources again.
- These names are pinned, so `-e prod` does not change them. `--Pulumi:Stacks:<name>=...` renames one stack, but **an explicit `WithEscEnvironment` stays as written**, so a renamed `prod` stack would still get the `dev` secrets and config here. `--Pulumi:Esc` replaces the list on every stack. In an app with several environments, build both names from `builder.Environment.EnvironmentName`, or leave out `WithEscEnvironment` so that it defaults to `<project>/<stack>`.
- `DependsOnStack` makes `aspire deploy` fully deploy the other stack first. Since v3.11.0 it also links the two at publish: publishing either one runs the other's resources too, and fails if they fail. References between resources in different stacks order them automatically; use the call for dependencies Aspire can't see.
- Since v3.11.0 a compute environment's identity can get role assignments on resources in another stack, and an environment can use a delegated subnet of a network in another stack. Both stacks need the same Pulumi backend and Azure subscription.
- Anything else that reads another stack's resources (Azure SQL database users, a Front Door origin for an app) has to be in one stack; `aspire publish` fails and names what to move.

## Naming

Azure names derive from project name + Aspire resource name + stack name, shortened deterministically to fit each type's limits. Pin one with `WithAzureName(AzureNameKind.X, "name")`; since v3.8.0 generation fails, and lists what the resource supports, when nothing uses a pinned name (for example a wrong suffix). `WithAzureName(AzureNameKind.ResourceGroup, ...)` without a suffix, on a group added with `AddPulumiAzureResourceGroup`, pins its name. Pulumi ids are the Aspire resource names without separators (`ab-c` becomes `abC`); two resources with the same id fail generation, so rename one. See the naming concept page.

Storage accounts, registries, Cosmos DB, Key Vaults, database servers, messaging namespaces and web apps share one name space across all Azure customers, so common names can be taken. Since v3.10.0, `AddPulumiStack(...).WithUniqueNames("contoso")` adds a hash of your value to those names. Set it before the first deploy: adding or changing it later **replaces** the resources.

## Customizing generated resources

`ConfigureInfrastructure` is available on supported resources, but it edits a property bag of the generated YAML, **not** typed Azure.Provisioning objects:

<!-- sample: apphost-fragment -->
```csharp
using Sheridan.Aspire.Pulumi.Azure.KeyVault;   // ConfigureInfrastructure; each resource type has its own namespace

var kv = builder.AddPulumiAzureKeyVault("kv", rg);

kv.ConfigureInfrastructure(infra =>
{
    infra.KeyVaultService.Set("properties.enableSoftDelete", true);
});
```

- Paths follow the `azure-native` schema (`pulumi package get-schema azure-native`); the first segment is the resource's input property (a Vault's settings sit under `properties.`).
- Values may be literals, `PulumiExpr` results or `${res.prop}` strings. Pulumi YAML has no operators or ternaries; resolve conditions in C# at generation time.
- Which resources have an overlay, and their root properties, is documented per service under `reference/overlays` in the docs site.
- Since v3.9.1, collections such as `Databases`, `Secrets` and `SecurityRules` hold only the children declared on that resource, not other resources' children or most resources added with `AddResource`; use `GetResources(type)` for those. In custom code, assigning a different definition to an existing id in `PulumiProgram.Variables`, `Resources` or `Outputs` throws (use `Replace(id, definition)`), and so does `AddResource` with an existing id (change it with `GetResource(id)`).

## Federated credentials on user-assigned identities

Since v3.6.0, `AddPulumiAzureUserAssignedIdentity("id", rg)` takes `.WithFederatedCredential(name, issuer, subject, audience)`, as Aspire's own method does, so that a CI workflow or another issuer signs in as the identity without a secret:

<!-- sample: apphost-fragment -->
```csharp
using Sheridan.Aspire.Pulumi.Azure.Base;   // AddPulumiAzureUserAssignedIdentity

builder.AddPulumiAzureUserAssignedIdentity("release-identity", rg)
    .WithFederatedCredential("github", "https://token.actions.githubusercontent.com", "repo:my-org/my-repo:ref:refs/heads/main");
```

- A GitHub repository created, renamed or transferred since 2026-07-15 sends the ids in the subject: `repo:my-org@<owner id>/my-repo@<repo id>:ref:refs/heads/main` (`gh api repos/my-org/my-repo --jq '.owner.id, .id'`).

- `issuer` and `subject` are both strings, both parameters, or both `ReferenceExpression`s (which may read outputs of the same stack only). Secret parameters are stored as encrypted stack config.
- `name` is 3-120 characters and unique on the identity. Several credentials are created one after another; Azure allows 20.
- `audience` defaults to `api://AzureADTokenExchange` (or the US Government/China one when `azure-native:environment`, `ARM_ENVIRONMENT` or `AZURE_ENVIRONMENT` says so). Pass it when the cloud is chosen only by the Azure CLI, a metadata host or ESC.
- `AsExisting("name", "resource-group")` (or `PublishAsExisting`) uses an existing identity, which is looked up and never changed or deleted; credentials are added to it.

## Container App scaling

On Azure Container Apps, set scale per compute resource (the Pulumi counterpart of `PublishAsAzureContainerApp((infra, app) => app.Template.Scale...)`). Ignored for resources published as jobs:

<!-- sample: apphost-fragment -->
```csharp
builder.AddDotnetProject("api", "../MyApi/MyApi.csproj")
    .WithExternalHttpEndpoints()
    .WithPulumiContainerAppScale(minReplicas: 1, maxReplicas: 10, cooldownPeriod: 30)
    .WithPulumiHttpScaleRule("http-concurrency", concurrentRequests: 10)
    .WithPulumiCpuScaleRule("cpu", utilizationPercentage: 70);
```

- Also available: `WithPulumiMemoryScaleRule`, `WithPulumiCustomScaleRule(name, kedaType, metadata, useEnvironmentIdentity)` and `PublishAsPulumiContainerApp(scale => ...)` for the full `PulumiContainerAppScale`.
- The default is a single fixed replica; `MaxReplicas` is 1, or 10 once a rule is added. Scale to zero (`minReplicas: 0`) needs an HTTP or event-driven rule; CPU and memory rules cannot scale to zero.
- Jobs that events start (v5.1.0): `.PublishAsEventTriggeredPulumiContainerAppJob(scale => scale.AddRule(name, kedaType, metadata, useEnvironmentIdentity))`, with at least one rule.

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

## Deploy-time checks and behaviour

- **Unresolved settings fail the deploy (since v3.8.0).** In `aspire publish` and the first pass, stack outputs don't exist, so variables that read one are left out. When `pulumi-deploy` regenerates the program, a variable that still has no value fails the step before anything is deployed, naming the variable and the resource (a misspelled output, a missing `PULUMI_CONFIG_PASSPHRASE`, a slow backend). Only an output that depends on an app not deployed yet, or an endpoint in another environment, is a warning.
- **Prebuilt images (since v3.7.0)** (`AddContainer("cache", "docker.io/library/redis", "7.4")`) run that image as is on Container Apps and AKS, with `WithEntrypoint`/`WithArgs` as command and arguments. App Service runs the image too, but ignores the entrypoint and arguments, with a warning. Remove workarounds added with `ConfigureInfrastructure`.
- **Probes, replicas and ports (since v3.8.0):** `WithHttpProbe` is applied on Container Apps, AKS and App Service (as the health check path), and Container Apps uses `WithReplicas`. On Container Apps and AKS, `HTTP_PORTS` lists all HTTP endpoint ports; Container Apps and App Service don't set `HTTPS_PORTS`.
- **AKS (since v3.7.0):** workloads get the addresses of the workloads they reference (`http://<name>-service:<port>`); don't set `services__...` by hand. `WithHelmValue` is parsed like `helm --set` since v3.9.0 (double backslashes; `\{` and `\,` for a literal value that starts with `{` or holds commas). `WithTls(issuer)` creates a temporary self-signed certificate secret before deploy, which needs `az` and `kubectl` on the deploying machine. `WithSystemNodePool(minCount: 0)` throws. Workloads are pinned to the first pool added with `AddNodePool`.
- **Functions:** `WithReference` to Storage, Service Bus, Event Hubs and Cosmos DB sets trigger settings (`{name}__...`) instead of `ConnectionStrings__{name}`.
- **Key Vault `AddSecret`** writes the parameter's value to the vault (v3.9.0); publishing declares an `aspireSecret…` config key for it, so set it with `pulumi config set --secret` before running `pulumi up` by hand.
- **Cancelling** a step (Ctrl+C) interrupts `pulumi` and releases the stack lock; a killed update can leave the stack locked, so run `pulumi cancel`.

## Upgrading

**From v3 to v4: read [the resource groups page](https://brianpsheridan.com/Sheridan.Aspire.Pulumi/concepts/resource-groups/) before touching a deployed app.** Moving a resource to another group replaces it and loses its data. Keep each old per-resource group by declaring it as `AddPulumiAzureResourceGroup("<resource name>-rg")` and passing that, with the resource's `.WithLocation(...)` repeated on the group if it has one (a group whose location changes is replaced with everything in it). The page lists the cases that need more (networking, private Azure SQL, an existing Container Apps environment or AKS cluster, Functions host storage, pinned or shortened names). Never keep an old group by marking it `AsExisting`: Pulumi would delete it. `WithExistingResourceGroup` is gone. The `pulumi preview` must show no replacement or deletion beyond those the page lists.

**From v4 to v5:** update the packages, run `aspire do pulumi-preview-<name>` and read the points that apply (a clean preview is not an all-clear, since it compares only the Pulumi program). Details are in the [release notes](https://brianpsheridan.com/Sheridan.Aspire.Pulumi/reference/release-notes/).

- `AsExisting` and `PublishAsExisting` are one shared set of methods in the `Aspire.Hosting` namespace (resource groups and connector connections and MCP configs keep their own): add `using Aspire.Hosting;` if a file lacks it, recompile libraries built against 4.x, and edit static calls such as `AzureStorageExtensions.AsExisting(...)`.
- Connector namespace: the first deploy over an existing one fails with "cannot create already existing resource". If the stack created the gateway, delete it, then deploy. If the gateway is `AsExisting`, **keep it** and delete only the connections and MCP server configs declared without `AsExisting` (deleting a gateway deletes everything on it). Connections need consent again, and a recreated gateway has a new principal ID, so grant roles assigned outside the stack again. `Deployment` and `TemplateResources` are gone from `ConfigureInfrastructure`, and `Gateway` is a `PulumiResourceNode`.
- Sandboxes: new ones can no longer sign in as the group's system-assigned or image-pull identity, or another workload's identity they did not name with `WithSandboxIdentity`; running ones keep the old access until the next deploy.
- AKS `WithContainerInsights` uses managed identity authentication and logs go to `ContainerLogV2` (move queries and alerts); the deployer must be able to create a data collection rule and association. If you moved the cluster to managed identity by hand, remove its `ContainerInsightsExtension` association first. AKS ingress TLS now covers the hosts of `WithPath(host, ...)`.
- App Service with the dashboard on (default): web apps move to site containers with a telemetry sidecar and restart; the deployer needs to assign `Website Contributor`, and a failed upgrade can leave an app down until a deploy succeeds. `WithDashboard(false)` avoids the switch.
- Container Apps private endpoints: a private DNS zone named for the wrong region is replaced. If you made the right zone by hand, remove it and its link first, or keep the old zone with `ConfigureInfrastructure` (AppContainers package README).

**v5.1.0:**

- Adds event-triggered Container Apps jobs (see "Container App scaling").
- App Service: Azure refuses a hyphen in an app setting's name. A connection string `my-db` is set only as `ConnectionStrings__my_db` (read `my_db` in your own code). Any other such setting, such as one from `WithReference` to an app named `api-service`, fails at publish and names the setting: name the app without hyphens or pass the value with `WithEnvironment`.
- Sandbox cleanup also deletes suspended sandboxes.
- A network security perimeter taken with `AsExisting` gets a profile of its own instead of `defaultProfile`. If 5.0.0 created `defaultProfile` for your stack, the next deploy replaces it: rules are missing in between, and Azure may refuse to delete a profile in use (untried). To keep it, add `.ConfigureInfrastructure(infra => infra.Profile.Set("profileName", "defaultProfile"))` to the perimeter before the first 5.1.0 deploy, leave it there, and check `pulumi preview`.

**v5.1.1:**

- `aspire destroy` runs `pulumi destroy` again (up to 5 times, 15 seconds apart) when Entra ID refuses a delete with `Directory_ConcurrencyViolation` or `Request_ResourceNotFound`.
- Foundry `AddBingGroundingConnection` was made on the account, where every call using it failed. It is now a project connection. If a stack already has the account connection, the next deploy fails with `cannot create already existing resource`: delete that connection from the account, then deploy again. The secret parameter's value is passed as encrypted stack config and wins over a secret config entry named after the parameter (up to 5.1.0 only the config entry was read).
- Connector namespace: Azure does not let a connection change its connector (`ConnectorNamespaceConnectionConnectorNameChangeNotAllowed`). Give the connection a new Azure name in the same change: `AddConnection("office", "outlook", new() { ConnectionName = "office-outlook" })`. The OAuth connection has to be consented again.
- Foundry Local: a deployment is requested as its model name or `LocalModelId`; use the full model id the service lists.

Run `pulumi preview` on an existing stack first, since v3.7.0 to v3.10.0 fixed many ignored settings and the first preview can show changes. Each release's "Before you upgrade" list is on the docs site's release notes page. Highlights:

- v3.9.4: `WithReference` on Application Insights sets `APPLICATIONINSIGHTS_CONNECTION_STRING`, not `ConnectionStrings__<name>`, so `GetConnectionString("<name>")` stops working. A `${...}` in a Container Apps or App Service environment value is now literal text.
- v3.10.0: generated programs name the provider versions, so an existing stack moves to them, even from newer ones (`WithProviderVersion` chooses another). Adding a private endpoint to a deployed Azure SQL server needs manual steps first, and a Service Bus private endpoint needs the Premium SKU.
- Replace secrets earlier versions exposed: API Management secret named values were in `Pulumi.yaml` as text (v3.7.0), and Cosmos DB and Redis access keys written to Key Vault were not marked secret.
- New role assignments now apply without a reference (App Configuration, Key Vault, Event Hubs, Service Bus, Search, SignalR, Web PubSub, OpenAI, Foundry, AKS node subnet). Remove the same role if you granted it by hand, because Azure refuses a duplicate.
- A resource group pinned with `WithAzureName(AzureNameKind.ResourceGroup, ...)` now applies and replaces the group on an existing stack (v3.8.0). PostgreSQL with `WithPasswordAuthentication` uses the parameters' values; check the login before deploying, or the server is replaced.
- Event Hubs namespace connection strings are the bare endpoint. Service Bus rules default to `CorrelationFilter`. Web PubSub handlers with no pattern receive all user events. Network security group priorities step by 100.
- Front Door Private Link to Container Apps asks for the endpoint in the environment's region (v3.9.1); one private DNS zone serves several networks (v3.9.0), and from v3.9.3 its link ids are `<zone><network>VnetLink` (the first is aliased, not replaced).

## Run mode

Under `aspire start`/F5, deploy-only resources (stack, resource groups, registry, ACA environment, Entra registrations, AKS, network) are hidden from the dashboard. Ones that run locally stay visible: `RunAsEmulator` (Cosmos DB, Storage via Azurite, Service Bus, App Configuration, and since v5.0.0 Event Hubs, SignalR in Serverless mode and Web PubSub), `RunAsContainer` (PostgreSQL, Redis, and since v5.0.0 Azure SQL) and `RunAsExisting` (Storage and Service Bus; most other resources since v5.0.0; see the existing-resources concept page). Call `HideInRunMode()` on your own deploy-only resource builders to match.

## Troubleshooting

- *Build errors about target framework:* the AppHost must target `net11.0`.
- *`whoami` fails:* run `pulumi login`, or configure a local backend.
- *"every resource must call WithPulumiStack":* more than one stack exists; bind them all.
- *Pulumi says a resource "will be destroyed but was not specified in --target list":* usually handled by the provision step; re-run `aspire deploy` and report it as a bug with the generated `Pulumi.yaml` if it persists.
- *Stack locked after an interrupted `aspire deploy`:* run `pulumi cancel`.
- *Deploy fails on an unresolved variable:* see "Deploy-time checks and behaviour".
- *Entra ID breaking change:* a scope of an existing application passed to `WithApiPermissions` needs its real ID (`EntraIdScope.Id`), or it throws (v3.8.0). `WithReference(entra, connectionName)` on a container or other non-.NET resource uses `connectionName` as the variable prefix (v3.9.2; pass `null` for the old names). Also: `WithRedirectUris`, `WithApplicationOwners`, `WithServicePrincipalOwners`, `WithOwners`, `WithIdTokenIssuance` now throw `InvalidOperationException` on existing applications, and `AsExistingApplication` throws if such settings were applied first.
- Unsure of an API or resource token: read the package README, the docs site, or the repo source rather than guessing.
