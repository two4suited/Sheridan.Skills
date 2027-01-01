---
name: aspire-templates
description: >-
  Create a new .NET Aspire app from the Sheridan.Templates repo (aspire-*-pulumi-starter and aspire-pulumi-empty),
  choosing the right template, scaffolding it with `aspire new --template-repository`, running it, and deploying with
  Pulumi. Use when asked to start, scaffold, or bootstrap a new Aspire app (Blazor, React, API, AI chat, database,
  messaging) on Azure Container Apps, App Service or AKS, or an empty AppHost with Pulumi, or to use the Sheridan
  templates.
---

# Scaffold an Aspire app from Sheridan.Templates

Source: `github.com/two4suited/Sheridan.Templates`. Every template provisions Azure with Pulumi through `Sheridan.Aspire.Pulumi` (see the `aspire-pulumi` skill) instead of Bicep, targets `net11.0`, and creates a `.slnx` solution. Local runs need no Azure credentials. The templates currently use Aspire 17.0.2 and `Sheridan.Aspire.Pulumi` packages 5.1.1; the repo has no releases or tags (`main` is live).

## Pick a template

| Template | Use when |
| --- | --- |
| `aspire-azure-pulumi-starter` | Default. Blazor frontend + ASP.NET Core API on Azure Container Apps; optional Azure Managed Redis and test project. |
| `aspire-pulumi-empty` | No sample app: an AppHost with a Pulumi stack and a Container Apps environment, for the user's own projects. |
| `aspire-appservice-pulumi-starter` | The Azure starter on Azure App Service instead of Container Apps. |
| `aspire-postgres-pulumi-starter` | API data in Azure Database for PostgreSQL through EF Core, with managed identity sign-in (a container locally). |
| `aspire-servicebus-pulumi-starter` | A background worker too: orders go through Azure Service Bus queues (emulator locally). |
| `aspire-cosmos-pulumi-starter` | A to-do API on Azure Cosmos DB (emulator locally). |
| `aspire-multistack-pulumi-starter` | Data (Azure Blob Storage, Azurite locally) and app in separate Pulumi stacks, deployed and destroyed apart. |
| `aspire-private-network-pulumi-starter` | The PostgreSQL starter with the apps in a virtual network, and the database and a Key Vault behind private endpoints. |
| `aspire-aks-pulumi-starter` | The Azure starter on AKS with a VNet, Application Gateway for Containers and Let's Encrypt TLS. Azure infra is declared only in publish/deploy mode. |
| `aspire-entra-pulumi-starter` | Users must sign in with Microsoft Entra ID; the frontend calls the API with a JWT. See `aspire-entra-auth`. |
| `aspire-typespec-pulumi-starter` | API defined first in TypeSpec, with generated server code and a generated C# client; optional Azure API Management. See `aspire-typespec-api`. |
| `aspire-typespec-entra-pulumi-starter` | The TypeSpec starter secured with Entra ID. |
| `aspire-react-pulumi-starter` | React (Vite, TypeScript 7) frontend instead of Blazor, with an ASP.NET Core API; typescript-eslint does not support TypeScript 7 yet (see its README). |
| `aspire-ai-chat-pulumi-starter` | Blazor chat on a model on Microsoft Foundry or Azure OpenAI. Local runs start without a model. |

If the user hasn't said which, ask only when another row's need might apply (sign-in, hosting, data, messaging, network, existing projects, TypeSpec, React, AI); otherwise use the Azure starter.

## Prerequisites

.NET 11 SDK, the Aspire CLI, a trusted dev cert (`dotnet dev-certs https --trust`), a container runtime for the PostgreSQL, Service Bus, Cosmos DB, multi-stack and private network templates or if Redis is on, Node.js 22.12+ for the TypeSpec and React templates, and to deploy the Pulumi CLI (`pulumi login`), the Azure CLI (`az login`), Docker or Podman, and an account that can create role assignments (AKS also needs `kubectl`; the Entra templates need rights to create app registrations; AI chat needs model quota). `aspire publish` needs neither Pulumi nor Azure.

## Create and run

```bash
aspire new --template-repository https://github.com/two4suited/Sheridan.Templates --template-path templates/<template> --name MyApp --output ./MyApp
cd MyApp
aspire run
```

Aspire 17 asks you to trust the repository first, so run `aspire new` in an interactive terminal. For a local checkout, pass `--template-path <templates-repo>/templates/<template>` without `--template-repository`.

To have `aspire new`, `aspire add` and `aspire agent init` offer the Sheridan templates, packages and skills without these paths, set `ASPIRE_INIT_SOURCE_URL` to `https://github.com/two4suited/Sheridan.Aspire.Platform.git` first; its [README](https://github.com/two4suited/Sheridan.Aspire.Platform#readme) covers new and existing apps.

`aspire new` asks for the template options and takes no arguments for them, and doesn't offer all of them. To set them on the command line, install the template from a local checkout (`dotnet new install <templates-repo>/templates/<template>`) and run `dotnet new <template> --name MyApp --output MyApp ...`. Options (defaults first): `--use-redis-cache` (Azure, App Service, AKS, PostgreSQL, private network, Service Bus, Cosmos DB), `--test-framework`/`-t` `None|MSTest|NUnit|xUnit.net` (all but empty and `aspire-entra-pulumi-starter`), `--xunit-version` `v2|v3|v3mtp` with xUnit.net, `--api-style` `minimal|controllers` (both TypeSpec), `--use-api-management` (`aspire-typespec-pulumi-starter`: publish the API through Azure API Management, Consumption), `--ai-service` `foundry|azure-openai` (AI chat), `--no-https` (all but the two Entra templates) and `--localhost-tld` (all). The exact names and choices are in the template's `.template.config/template.json`. The generated `aspire.config.json` registers `Sheridan.Aspire.Pulumi.*` as an integration source, so `aspire add` offers those packages.

## After scaffolding

- The stack name is already set from the app name: `my-app` or `My.App` gives `AddPulumiStack("my-app")`, and `MyApp` gives `myapp`. Keep it. To deploy under a Pulumi organization, add `.WithOrganization("<org>")` (see the `aspire-pulumi` skill).
- Replace the sample with the real domain: the weather API and page in most starters (PostgreSQL and private network: also the model and migrations in `ApiService/Data`); the todos in the Cosmos DB and TypeSpec starters (TypeSpec: `Spec/main.tsp`, `ApiService/Services/TodosService.cs`, `Web/Components/Pages/TodoList.razor`); the orders, or the chat, in the Service Bus and AI chat ones.
- `aspire publish` generates the Pulumi program, `aspire deploy` runs `pulumi up`, `aspire destroy` tears it down. Deploying creates billable Azure resources, so confirm with the user first.
- With `--use-api-management`: before publishing or deploying, set `Parameters__publisherEmail` and `Parameters__publisherName` (or in the AppHost `appsettings.json`; user secrets are not read). The gateway makes the API public and anonymous.
- AKS only: before publishing or deploying, set `Parameters__hostname` (the app's public DNS name) and `Parameters__acme_email` (a real address); the app's README, "DNS and TLS", covers the DNS record. Set `Azure:AKS:VmSize` / `Parameters:acme-server` in the AppHost `appsettings.json`, and register the AGC preview features (`ManagedGatewayAPIPreview`, `ApplicationLoadBalancerPreview`).
- Every `AddPulumiX` for an Azure resource takes a resource group as its second argument (required since `Sheridan.Aspire.Pulumi` v4). The templates declare one, `AddPulumiAzureResourceGroup("shared")`, deployed as `<stack name>-shared-<environment>`; multi-stack declares `datarg` and `apprg`, one per stack.
- With the TypeSpec templates, don't use `TodoItem` (the model in the spec) as the app's name or a part of a dotted name, in any casing: the generated server code then calls the model `TodoItemModel` and the app doesn't build.
- Each app has a `.github/workflows/deploy.yml` that you start by hand (Actions > Deploy > Run workflow) to run `aspire deploy`; the comments at its top list the setup (OIDC identity, Pulumi state backend, `AZURE_*` variables, a `Parameters__<name>` variable per AppHost parameter). See `aspire-deploy-ci`.
- Every template's README has "Change the region": resources are created in `eastus`; set `.WithConfig("location", "westeurope")` on `AddPulumiStack` (both stacks in multi-stack) before the first deploy (the AKS region needs Application Gateway for Containers, and the AI chat region must offer the model; changing it later replaces the resources).
- AKS: the gateway answers only for the `hostname` parameter, and the README's "DNS and TLS" steps create the CNAME; `aspire deploy` creates a temporary self-signed `web-tls` certificate for cert-manager to replace, which needs `az` and `kubectl`. `aspire destroy` can time out while Azure deletes the gateway; run it again.
- New repo? Use `new-repo` (in the `sheridan-workflow` plugin) next to create and protect it.
