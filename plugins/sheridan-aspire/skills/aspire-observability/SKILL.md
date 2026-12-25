---
name: aspire-observability
description: >-
  Instrument a .NET Aspire app: ServiceDefaults, OpenTelemetry setup, custom ActivitySource and Meter, health endpoints, structured logging conventions, and exporting to Azure Monitor/Application Insights or another OTLP backend in deployment. Use when asked to add logging, tracing, metrics, health checks or telemetry, or to send telemetry to Azure. For inspecting running resources, logs, traces and the dashboard, use the official `aspire-monitoring` skill.
---

# Observability in Aspire

This skill covers **instrumenting** an app. For **inspecting** a running AppHost (resource state, logs, traces, metrics, dashboard), use the official `aspire-monitoring` skill from `microsoft/aspire-skills` (see the repo README for install).

Aspire apps get telemetry from the **ServiceDefaults** project, which every service references. Check what the repo already has (templates from `aspire-templates` include it) before adding anything; extend the existing `Extensions.cs` rather than configuring OpenTelemetry in each service.

## ServiceDefaults wiring

Each service's `Program.cs`:

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.AddServiceDefaults();      // OpenTelemetry, health checks, service discovery, HTTP resilience
// ...
var app = builder.Build();
app.MapDefaultEndpoints();         // /health (readiness) and /alive (liveness)
```

`AddServiceDefaults` typically calls `ConfigureOpenTelemetry()`, which:

- sends **logs** (with formatted message and scopes), **metrics** (ASP.NET Core, HttpClient, runtime) and **traces** (ASP.NET Core, HttpClient) via OTLP when `OTEL_EXPORTER_OTLP_ENDPOINT` is set (Aspire sets it automatically in run mode and in deployment targets that provide a collector);
- excludes health-check endpoints from tracing so they don't drown real requests.

Pay attention to `MapDefaultEndpoints`: it only maps the health endpoints in Development by default. Production exposure is a deliberate choice (internal probes only, never public).

## Custom traces and metrics

Register your own sources once in ServiceDefaults, then use them in code:

```csharp
// ServiceDefaults
.WithTracing(t => t.AddSource(Telemetry.ActivitySourceName))
.WithMetrics(m => m.AddMeter(Telemetry.MeterName));

// App code
public static class Telemetry
{
    public const string ActivitySourceName = "MyApp.Orders";
    public const string MeterName = "MyApp.Orders";
    public static readonly ActivitySource Source = new(ActivitySourceName);
    public static readonly Meter Meter = new(MeterName);
    public static readonly Counter<long> OrdersPlaced = Meter.CreateCounter<long>("orders.placed");
}

using var activity = Telemetry.Source.StartActivity("PlaceOrder");
activity?.SetTag("order.items", items.Count);
Telemetry.OrdersPlaced.Add(1, new KeyValuePair<string, object?>("channel", "web"));
```

- A source/meter that isn't `AddSource`/`AddMeter`-ed produces nothing: the first thing to check when telemetry is missing.
- Use metric tags with **low cardinality** (channel, result), never user ids or order ids. Put high-cardinality data on span tags or logs.
- Prefer `IMeterFactory` injection for testable meters in larger apps.

## Logging conventions

- Use `ILogger<T>` with **message templates**, not string interpolation: `logger.LogInformation("Order {OrderId} placed for {CustomerId}", id, customerId)`. The named holes become structured, searchable attributes.
- Use `[LoggerMessage]` source generation for hot paths.
- Levels: `Information` for business events, `Warning` for recoverable problems, `Error` with the exception object (`LogError(ex, ...)`), `Debug`/`Trace` off by default in production.
- Never log secrets, tokens, connection strings or personal data. Redact at the source.
- Log once at the boundary that handles an error; don't log-and-rethrow at every layer.
- Correlation is automatic: logs inside a request carry the trace and span id, so don't invent your own correlation ids.

## The dashboard

Use the official `aspire-monitoring` skill to read logs, traces and metrics from the dashboard and CLI. Local-only settings worth knowing: `ASPIRE_ALLOW_UNSECURED_TRANSPORT=true`, and a standalone dashboard for non-Aspire apps is the `mcr.microsoft.com/dotnet/aspire-dashboard` container.

## Health checks

Register checks in ServiceDefaults (`builder.Services.AddHealthChecks()`), tag them `ready` or `live`, and add per-dependency checks via the integration packages (Redis, SQL, Cosmos register their own). In the AppHost use `.WithHttpHealthCheck("/health")` so `WaitFor(...)` and `aspire-testing`'s `WaitForResourceHealthyAsync` mean "actually ready". Liveness must not check dependencies, or an outage restarts every pod.

## Deployed telemetry

Run-mode OTLP goes to the local dashboard. Deployed, it depends on the environment. `AddPulumiAzureContainerAppEnvironment` and `AddPulumiAzureAppServiceEnvironment` deploy the Aspire dashboard by default (`WithDashboard(false)` turns it off), so every Sheridan template except the AKS one and the App Service one (which turns it off) has it. That dashboard keeps telemetry in memory only, so for production add a backend:

- **Azure Monitor / Application Insights:** add `Azure.Monitor.OpenTelemetry.AspNetCore` to ServiceDefaults and call `builder.Services.AddOpenTelemetry().UseAzureMonitor()` when `APPLICATIONINSIGHTS_CONNECTION_STRING` is set, so local runs without it keep using OTLP. Provision with `AddPulumiApplicationInsights` (package `Sheridan.Aspire.Pulumi.Azure.ApplicationInsights`; `.WithLogAnalyticsWorkspace(...)` takes an `AddPulumiLogAnalyticsWorkspace` from `.OperationalInsights`) and give it to each service with `.WithReference(insights)`, which sets that variable since v3.9.4. Earlier versions set `ConnectionStrings__<name>` instead, so upgrade, or nothing is sent and no error is logged.
- **Azure Container Apps:** the environment can forward OpenTelemetry to a collector or Application Insights; AKS needs a collector/agent or the in-process exporter above.
- **Any OTLP backend** (Grafana, Honeycomb, etc.): set `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_EXPORTER_OTLP_HEADERS` (auth) as deployment secrets.
- Set `OTEL_SERVICE_NAME` / `service.name` and a `deployment.environment` resource attribute so environments stay separate.
- Sampling: keep 100% in dev; for production high-volume services, configure a ratio sampler or tail sampling rather than dropping signals blindly.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No telemetry from a service | `AddServiceDefaults()` called? `OTEL_EXPORTER_OTLP_ENDPOINT` present (see resource env vars in the dashboard)? |
| Custom spans/metrics missing | `AddSource`/`AddMeter` names match exactly, and an `ActivityListener` exists (it does once tracing is configured) |
| Traces break between services | Calls use `HttpClient` from DI/service discovery, not a hand-made client, and messaging propagates `traceparent` |
| Resource stuck "Starting" | Health endpoint missing or unhealthy; read console logs for the resource |
| Works locally, nothing in Azure | Looking in Application Insights without an exporter or without `APPLICATIONINSIGHTS_CONNECTION_STRING` on the app (see above). On Container Apps and App Service, check the deployed Aspire dashboard too, unless it is turned off |
