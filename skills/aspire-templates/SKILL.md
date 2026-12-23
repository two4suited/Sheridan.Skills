---
name: aspire-templates
description: Create a new .NET Aspire app from the Sheridan.Templates repo (aspire-pulumi-empty, aspire-azure-pulumi-starter, aspire-postgres-pulumi-starter, aspire-aks-pulumi-starter, aspire-entra-pulumi-starter, aspire-typespec-pulumi-starter), choosing the right template, scaffolding it with `aspire new --template-repository`, running it, and deploying with Pulumi. Use when asked to start, scaffold, or bootstrap a new Aspire/Blazor/API app on Azure Container Apps or AKS, or an empty AppHost or PostgreSQL app with Pulumi, or to use the Sheridan templates.
---

# Scaffold an Aspire app from Sheridan.Templates

Source: `github.com/two4suited/Sheridan.Templates`. Every template provisions Azure with Pulumi through `Sheridan.Aspire.Pulumi` (see the `aspire-pulumi` skill) instead of Bicep, targets `net11.0`, and creates a `.slnx` solution. Local runs need no Azure credentials.

## Pick a template

| Template | Use when |
| --- | --- |
| `aspire-azure-pulumi-starter` | Default. Blazor frontend + ASP.NET Core API on Azure Container Apps; optional Azure Managed Redis (`UseRedisCache`); optional test project (`TestFx`: MSTest, NUnit, xUnit.net). |
| `aspire-pulumi-empty` | No sample app: an AppHost with a Pulumi stack and a Container Apps environment, for the user's own projects. |
| `aspire-postgres-pulumi-starter` | The Azure starter with the API's data in Azure Database for PostgreSQL through EF Core (the API signs in to the database with its managed identity, so there is no password; a container locally); same `UseRedisCache` and `TestFx` options. |
| `aspire-aks-pulumi-starter` | Same app on AKS with a VNet, Application Gateway for Containers and Let's Encrypt TLS. Azure infra is declared only in publish/deploy mode. |
| `aspire-entra-pulumi-starter` | Users must sign in with Microsoft Entra ID; the frontend calls the API with a JWT. See `aspire-entra-auth`. |
| `aspire-typespec-pulumi-starter` | API defined first in TypeSpec, with generated server code and a generated C# client. See `aspire-typespec-api`. |

If the user hasn't said which, ask only when sign-in, AKS, a database, existing projects, or a TypeSpec-first API might apply; otherwise use the Azure starter.

## Prerequisites

.NET 11 SDK, the Aspire CLI, a trusted dev cert (`dotnet dev-certs https --trust`), a container runtime for PostgreSQL or if Redis is on, Node.js 22+ for the TypeSpec template, and the Pulumi CLI (`pulumi login`) only to publish/deploy.

## Create and run

```bash
aspire new --template-repository https://github.com/two4suited/Sheridan.Templates --template-path templates/<template> --name MyApp --output ./MyApp
cd MyApp
aspire run
```

Aspire 17 asks you to trust the repository first, so run `aspire new` in an interactive terminal. For a local checkout, pass `--template-path <templates-repo>/templates/<template>` without `--template-repository`.

To have `aspire new`, `aspire add` and `aspire agent init` offer the Sheridan templates, packages and skills without these paths, set `ASPIRE_INIT_SOURCE_URL` to `https://github.com/two4suited/Sheridan.Aspire.Platform.git` first; its [README](https://github.com/two4suited/Sheridan.Aspire.Platform#readme) covers new and existing apps.

`aspire new` asks for the template options (e.g. `UseRedisCache`, `TestFx`, `ApiStyle`) and takes no arguments for them. To set them on the command line, use `dotnet new` with a local checkout; the exact names and choices are in the template's `.template.config/template.json`. The generated `aspire.config.json` registers `Sheridan.Aspire.Pulumi.*` as an integration source, so `aspire add` offers those packages.

## After scaffolding

- The stack name is already set from the app name: `my-app` or `My.App` gives `AddPulumiStack("my-app")`, and `MyApp` gives `myapp`. Keep it. To deploy under a Pulumi organization, add `.WithOrganization("<org>")` (see the `aspire-pulumi` skill).
- Replace the sample with the real domain: the "weather" API and page in the Azure, PostgreSQL, AKS and Entra starters (PostgreSQL: the model and migrations in `ApiService/Data`); the todos in the TypeSpec starter (`Spec/main.tsp`, `ApiService/Services/TodosService.cs`, `Web/Components/Pages/TodoList.razor`).
- `aspire publish` generates the Pulumi program, `aspire deploy` runs `pulumi up`, `aspire destroy` tears it down. Deploying creates billable Azure resources, so confirm with the user first.
- AKS only: before publishing or deploying, set `Parameters__hostname` (the app's public DNS name) and `Parameters__acme_email` (a real address); the app's README, "DNS and TLS", covers the DNS record. Set `Azure:AKS:VmSize` / `Parameters:acme-server` in the AppHost `appsettings.json`, and register the AGC preview features (`ManagedGatewayAPIPreview`, `ApplicationLoadBalancerPreview`).
- New repo? Use `new-repo` next to create and protect it.
