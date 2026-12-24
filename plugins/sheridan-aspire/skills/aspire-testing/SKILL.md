---
name: aspire-testing
description: >-
  Write integration and end-to-end tests for a .NET Aspire app using Aspire.Hosting.Testing (DistributedApplicationTestingBuilder), xUnit/MSTest/NUnit, and Playwright against the AppHost: starting the app in a test, waiting for resources, calling services, overriding config, and running in CI. Use when asked to add, write, fix, or run tests for an Aspire AppHost, or to test the frontend/API end to end.
---

# Testing an Aspire app

`Aspire.Hosting.Testing` starts your real AppHost (all resources, containers included) inside a test process, so tests exercise the same wiring as `aspire run`. Use it for integration and E2E tests; keep plain unit tests for logic that doesn't need the app.

The samples here are xUnit v3. First check what exists: the `aspire-azure-pulumi-starter` template can scaffold a test project (`TestFx`: MSTest, NUnit or xUnit.net), so match the repo's framework and layout (see `aspire-templates`) rather than adding a second one. Read the AppHost's `Program.cs` for resource names; tests refer to them by name.

## Setup

```bash
dotnet new install xunit.v3.templates   # `dotnet new xunit` gives xUnit v2
dotnet new xunit3 -n MyApp.Tests -f net11.0 --test-runner vstest   # or the framework the repo already uses
dotnet add MyApp.Tests package Aspire.Hosting.Testing
dotnet add MyApp.Tests reference MyApp.AppHost/MyApp.AppHost.csproj
```

The AppHost project reference gives you the generated `Projects.MyApp_AppHost` type. If the AppHost doesn't expose it (newer Aspire versions that use `AddDotnetProject` and file-based apps), follow how the template's test project references the AppHost instead of guessing. The test project targets the same framework as the AppHost (`net11.0`; the template's default is older).

If the repo's `global.json` sets `"test": {"runner": "Microsoft.Testing.Platform"}`, create the project with `--test-runner mtp-v2` instead and delete the `global.json` the template writes inside the test project, which would hide the repo's file when run from that folder (see "Running").

## Core pattern (xUnit)

<!-- sample: test -->
```csharp
using System.Net;
using Aspire.Hosting.Testing;

public class ApiTests
{
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(60);

    [Fact]
    public async Task Api_returns_forecasts()
    {
        var ct = TestContext.Current.CancellationToken;   // xUnit v3 only

        var builder = await DistributedApplicationTestingBuilder
            .CreateAsync<Projects.MyApp_AppHost>(ct);

        await using var app = await builder.BuildAsync(ct);
        await app.StartAsync(ct);

        await app.ResourceNotifications
            .WaitForResourceHealthyAsync("api", ct)
            .WaitAsync(Timeout, ct);

        using var http = app.CreateHttpClient("api");
        var response = await http.GetAsync("/weatherforecast", ct);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
    }
}
```

- **Waiting:** always wait for the resource before calling it (`WaitForResourceHealthyAsync`, or `WaitForResourceAsync(name, KnownResourceStates.Running)`). Put a timeout on every wait so a hung container fails the test instead of the CI job. If your Aspire version lacks one of these helpers, use `app.Services.GetRequiredService<ResourceNotificationService>()`, which has the same methods.
- **Endpoints and connection strings:** `app.CreateHttpClient("api")`, `app.GetEndpoint("api")`, `await app.GetConnectionStringAsync("db")`.
- **Names** must match the `AddX("name")` calls in the AppHost.

## Share one app across tests

Starting the app is slow (containers, builds). Start it once per class/collection with a fixture (`IAsyncLifetime` / `IClassFixture<T>`, or `[ClassInitialize]` / `[OneTimeSetUp]`) and share the `DistributedApplication`. Tests sharing state must not depend on order; reset data between tests or use unique keys.

## Overriding config for tests

Before `BuildAsync`:

<!-- sample: test-setup -->
```csharp
using Microsoft.Extensions.DependencyInjection;   // ConfigureHttpClientDefaults

var builder = await DistributedApplicationTestingBuilder.CreateAsync<Projects.MyApp_AppHost>(
    args: ["Parameters:db-password=test-only-secret"], cancellationToken: ct);

builder.Services.ConfigureHttpClientDefaults(c => c.AddStandardResilienceHandler());
```

- Pass `--Section:Key=value` style args, or set env vars, to override parameters.
- Use test-only secrets; never real ones.
- Remove or replace resources you don't want in tests (e.g. a Pulumi stack or a cloud-only resource): the AppHost already hides deploy-only resources in run mode (see `aspire-pulumi`), and tests run in that mode, so no Azure credentials or Pulumi login are needed.
- Pin container ports or data volumes only if the test needs them; the default random ports avoid collisions on shared CI agents.

## Playwright E2E against the frontend

For driving a *running* web resource ad hoc, the official companion `playwright-cli` skill (listed on aspire.dev) fits; the below is for repeatable tests in the test project.

```bash
dotnet add MyApp.Tests package Microsoft.Playwright.Xunit.v3   # Microsoft.Playwright.Xunit is for xUnit v2 only; or .NUnit / .MSTest
dotnet build
pwsh MyApp.Tests/bin/Debug/net11.0/playwright.ps1 install --with-deps chromium
```

<!-- sample: test-fragment -->
```csharp
using Microsoft.Playwright;
using static Microsoft.Playwright.Assertions;   // for Expect(...)

// inside a test, after the app has started
var url = app.GetEndpoint("webfrontend", "https");   // or "http"
using var playwright = await Playwright.CreateAsync();
await using var browser = await playwright.Chromium.LaunchAsync();
var context = await browser.NewContextAsync(new() { IgnoreHTTPSErrors = true });  // dev cert
var page = await context.NewPageAsync();
await page.GotoAsync(url.ToString());
await Expect(page.GetByRole(AriaRole.Heading, new() { Name = "Hello, world!" })).ToBeVisibleAsync();
```

- Wait for the frontend resource to be healthy first.
- Prefer role/label/test-id locators over CSS paths, and Playwright's auto-waiting assertions over `Task.Delay`.
- Entra-protected apps (`aspire-entra-auth`): don't automate real sign-in in CI. Use a test auth handler or a test tenant with a dedicated test user and secrets from CI, kept out of the repo.
- On failure, capture a screenshot and trace as test output or CI artifacts.

## Running

```bash
dotnet test                         # all
dotnet test --filter "FullyQualifiedName~ApiTests"
```

The options for a result file depend on the runner, so check `global.json` first:

| `global.json` | Write a `.trx` file |
|---|---|
| no `test.runner` (VSTest) | `dotnet test --logger "trx;LogFileName=test.trx"` |
| `"runner": "Microsoft.Testing.Platform"` | `dotnet test --report-trx --report-trx-filename test.trx` |

Microsoft.Testing.Platform refuses `--logger`. Its `--report-trx` needs the `Microsoft.Testing.Extensions.TrxReport` package in xUnit v3 projects (MSTest includes it).

- Needs a container runtime (Docker/Podman) for resources that run as containers (Redis, SQL, Postgres) and a trusted dev cert for HTTPS endpoints.
- **CI** (GitHub-hosted `ubuntu-latest` has Docker): `actions/setup-dotnet`, `dotnet test` with the result-file option above, upload the `.trx` and any Playwright traces with `actions/upload-artifact` on failure. Put these tests in their own job or mark them with a trait/category so fast unit tests still gate PRs quickly. See `aspire-deploy-ci` for the full pipeline.
- Slow or flaky? Raise the wait timeout on cold CI first, check the `app` logs (`app.Services.GetRequiredService<ResourceLoggerService>()` or the dashboard), and confirm health checks are defined on the resources you wait for.

## Gotchas

- `StartAsync` returning doesn't mean resources are ready; always wait.
- Leaked containers after a crashed run: `docker ps` and remove them; Aspire labels its containers.
- Don't point tests at deployed/shared environments or Pulumi stacks; tests should only touch resources they started.
- When adding tests with `work-on-issue` (in the `sheridan-workflow` plugin), put them in the existing test project and update its README/docs.
