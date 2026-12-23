---
name: aspire-typespec-api
description: >-
  Work on an app created from the aspire-typespec-pulumi-starter template: change the TypeSpec API (main.tsp), regenerate the C# server contracts and client, implement the generated service interfaces, and switch between minimal and controllers API style. Use when asked to add or change an API endpoint, model, or operation in a TypeSpec-first Aspire project, or to fix build errors after editing .tsp files.
---

# TypeSpec-first API in the Aspire starter

The `aspire-typespec-pulumi-starter` template (Sheridan.Templates) keeps the API contract in TypeSpec and generates the C# from it. Server code comes from `Sheridan.Typespec.Aspnet` (docs: https://brianpsheridan.com/Sheridan.Typespec.Aspnet/); the client from `@typespec/http-client-csharp` (a prerelease). Needs Node.js 22+ and npm registry access on first build.

## Projects

| Project | Role |
| --- | --- |
| `*.Spec` | TypeSpec files (`main.tsp`, `client.tsp`, `tspconfig.yaml`, `package.json`). Building it runs the generators. |
| `*.Contracts` | **Generated** server models, service interfaces, routes, validation. |
| `*.ApiService` | API host; your implementations live in `Services/`. |
| `*.Client` | **Generated** C# client, used by the Blazor `Web` project. |
| `*.Web`, `*.AppHost`, `*.ServiceDefaults` | Frontend, Aspire orchestration + Pulumi, shared defaults. |

## Change the API

1. Edit `<App>.Spec/main.tsp`.
2. Build (`dotnet build` on the solution or a project, or `aspire run`). Generation reruns when `.tsp` files change.
3. Fix what no longer compiles. A new operation adds a method to its service interface: implement it in `ApiService/Services`. A **new interface** also needs registering in `ApiService/Program.cs`.
4. Update `Web` call sites to the regenerated client (its types live in `<AppName>.Client`, where `<AppName>` is the app name in PascalCase, so `my-app` gives `MyApp.Client`; set in `Spec/client.tsp`).

## Rules

- **Never hand-edit or add files in `Contracts` or `Client`.** Their `.cs` output is git-ignored (only the project file is tracked); changes are lost on regeneration. Change the spec instead.
- API style is `style: minimal | controllers` in `Spec/tspconfig.yaml`; changing it changes the generated shape, so rebuild and fix implementations.
- Generator versions are pinned in `Spec/package.json` and `package-lock.json`; commit lockfile changes. After bumping the client generator you may need a newer `System.ClientModel` in `Client`.
- The sample API is anonymous (`@useAuth(NoAuth)`) and stores data in memory (lost on restart, not shared across replicas). Flag this before production; swap in a real store and auth.
- **Add bearer auth:** in `Spec/main.tsp` replace `@useAuth(NoAuth)` with `@useAuth(BearerAuth)` and remove the comment and `#suppress` line above it; set `Authentication:Schemes:BearerAuth` (`Authority`, `ValidAudiences`) in `ApiService/appsettings.json` (the API won't start without it; locally `dotnet user-jwts create --project <ApiService> --scheme BearerAuth --output token` sets it up). The generated client then asks for a credential, so in `Web/Program.cs` add `using System.ClientModel;` and return `new TodoApiClient(endpoint, new ApiKeyCredential(token), options).GetTodosClient()`, with the token from `TodoApi:Token` (locally `dotnet user-secrets init --project <Web>`, then `dotnet user-secrets set`; `TodoApi__Token` from a secret parameter in the AppHost when deployed). That sends one token for every user; to call as the signed-in user, sign users in (see `aspire-entra-auth`).
- If generation looks stale, check `node_modules` was restored and rebuild the Spec project before suspecting the generator.
