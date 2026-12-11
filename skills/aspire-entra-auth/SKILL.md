---
name: aspire-entra-auth
description: Work on an app created from the aspire-entra-pulumi-starter template: Microsoft Entra ID sign-in for the Blazor frontend and JWT-protected API, with app registrations provisioned by Pulumi (AddPulumiEntraId, WithScope, WithApiPermissions, redirect URIs, federated managed identity). Use when asked to add scopes or permissions, change redirect URIs, run sign-in locally, or debug Entra auth in a Sheridan Aspire app.
---

# Entra ID auth in the Aspire starter

The `aspire-entra-pulumi-starter` template (Sheridan.Templates) is the Azure Container Apps starter secured with Entra ID: users sign in to the Blazor frontend, which calls the API with a JWT access token. Registrations are created by Pulumi **on deploy** via `Sheridan.Aspire.Pulumi.Azure.EntraId`. Prefer `AddPulumiEntraId` over the lower-level `Sheridan.Aspire.Pulumi.Entra` (see `aspire-pulumi`).

## AppHost shape

- `apiEntra = builder.AddPulumiEntraId("apiservice-entra").HideInRunMode().WithScope("access_as_user", "<description>")` exposes a delegated scope.
- `webEntra = builder.AddPulumiEntraId("webfrontend-entra").HideInRunMode().WithApiPermissions(apiEntra, "access_as_user")` plus Microsoft Graph via `.WithApiPermissions(EntraIdApi.MicrosoftGraph, EntraIdApiPermission.Delegated("User.Read"))`, and `.PublishWithFederatedManagedIdentityCredential(...)` so the deployed frontend authenticates with a managed identity instead of a secret.
- `WithReference(apiEntra)` / `WithReference(webEntra)` on the projects happens only when `!builder.ExecutionContext.IsRunMode`.
- `webEntra.WithRedirectUris("https://localhost:7000/signin-oidc", "https://localhost:7000/signout-callback-oidc")`.

## Common tasks

- **Add a scope:** `.WithScope(name, description)` on the API registration; grant it to callers with `WithApiPermissions(apiEntra, name)`; require it in the API's authorization policy.
- **Add Graph/other permissions:** `WithApiPermissions(EntraIdApi.MicrosoftGraph, EntraIdApiPermission.Delegated("..."))`. Delegated vs application permissions differ; application permissions need admin consent, so tell the user.
- **Deployed redirect URI:** add `https://<deployed-host>/signin-oidc` (and `signout-callback-oidc`) to `WithRedirectUris` once the frontend address is known, then redeploy.
- **Run locally:** registrations don't exist in run mode, so each service's `appsettings.Development.json` holds placeholder `AzureAd` settings. Replace them with a real dev registration's tenant/client IDs to actually sign in. Put real values in user-secrets or env vars; never commit secrets or non-placeholder IDs the user hasn't approved.
- **401/consent errors:** check the audience/scope string matches `access_as_user` (or your scope), the redirect URI matches exactly, and admin consent was granted where required.

Deploying creates Entra and Azure resources; confirm with the user before `aspire deploy`.
