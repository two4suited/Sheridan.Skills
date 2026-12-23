---
name: aspire-templates
description: Create a new .NET Aspire app from the Sheridan.Templates repo (aspire-azure-pulumi-starter, aspire-aks-pulumi-starter, aspire-entra-pulumi-starter, aspire-typespec-pulumi-starter), choosing the right template, scaffolding it with `aspire new --template-repository`, running it, and deploying with Pulumi. Use when asked to start, scaffold, or bootstrap a new Aspire/Blazor/API app on Azure Container Apps or AKS, or to use the Sheridan templates.
---

# Scaffold an Aspire app from Sheridan.Templates

Source: `github.com/two4suited/Sheridan.Templates`. Every template provisions Azure with Pulumi through `Sheridan.Aspire.Pulumi` (see the `aspire-pulumi` skill) instead of Bicep, targets `net11.0`, and creates a `.slnx` solution. Local runs need no Azure credentials.

## Pick a template

| Template | Use when |
| --- | --- |
| `aspire-azure-pulumi-starter` | Default. Blazor frontend + ASP.NET Core API on Azure Container Apps; optional Azure Managed Redis (`UseRedisCache`); optional test project (`TestFx`: MSTest, NUnit, xUnit.net). |
| `aspire-aks-pulumi-starter` | Same app on AKS with a VNet, Application Gateway for Containers and Let's Encrypt TLS. Azure infra is declared only in publish/deploy mode. |
| `aspire-entra-pulumi-starter` | Users must sign in with Microsoft Entra ID; the frontend calls the API with a JWT. See `aspire-entra-auth`. |
| `aspire-typespec-pulumi-starter` | API defined first in TypeSpec, with generated server code and a generated C# client. See `aspire-typespec-api`. |

If the user hasn't said which, ask only when sign-in, AKS, or a TypeSpec-first API might apply; otherwise use the Azure starter.

## Prerequisites

.NET 11 SDK, the Aspire CLI, a trusted dev cert (`dotnet dev-certs https --trust`), a container runtime if Redis is on, Node.js 22+ for the TypeSpec template, and the Pulumi CLI (`pulumi login`) only to publish/deploy.

## Create and run

```bash
aspire new --template-repository https://github.com/two4suited/Sheridan.Templates --template-path templates/<template> --name MyApp --output ./MyApp
cd MyApp
aspire run
```

Aspire 17 asks you to trust the repository first, so run `aspire new` in an interactive terminal. For a local checkout, pass `--template-path <templates-repo>/templates/<template>` without `--template-repository`.

To have `aspire new`, `aspire add` and `aspire agent init` offer the Sheridan templates, packages and skills without these paths, set up the configuration source in [Sheridan.Aspire.Platform](https://github.com/two4suited/Sheridan.Aspire.Platform#readme).

Template options (e.g. `UseRedisCache`, `TestFx`, `ApiStyle`) are template parameters; check the template's `.template.config/template.json` for the exact names and choices before passing them. The generated `aspire.config.json` registers `Sheridan.Aspire.Pulumi.*` as an integration source, so `aspire add` offers those packages.

## After scaffolding

- Replace the placeholder stack name: the AppHost calls `AddPulumiStack("<name>")`. Set the right organization/stack per the `aspire-pulumi` skill.
- Rename the sample "weather" API/pages to the real domain.
- `aspire publish` generates the Pulumi program, `aspire deploy` runs `pulumi up`, `aspire destroy` tears it down. Deploying creates billable Azure resources, so confirm with the user first.
- AKS only: set `Parameters__acme_email` to a real address, set `Azure:AKS:VmSize` / `Parameters:acme-server` in the AppHost `appsettings.json`, and register the AGC preview features (`ManagedGatewayAPIPreview`, `ApplicationLoadBalancerPreview`).
- New repo? Use `new-repo` next to create and protect it.
