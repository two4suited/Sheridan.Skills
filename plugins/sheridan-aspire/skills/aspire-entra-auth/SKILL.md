---
name: aspire-entra-auth
description: >-
  Work on an app created from the aspire-entra-pulumi-starter template: Microsoft Entra ID sign-in for the Blazor frontend and JWT-protected API, with app registrations provisioned by Pulumi (AddPulumiEntraId, WithScope, WithApiPermissions, redirect URIs, federated managed identity). Use when asked to add scopes or permissions, change redirect URIs, run sign-in locally, or debug Entra auth in a Sheridan Aspire app.
---

# Entra ID auth in the Aspire starter

The `aspire-entra-pulumi-starter` template (Sheridan.Templates) is the Azure Container Apps starter secured with Entra ID: users sign in to the Blazor frontend, which calls the API with a JWT access token. Registrations are created by Pulumi **on deploy** via `Sheridan.Aspire.Pulumi.Azure.EntraId`. Prefer `AddPulumiEntraId` over the lower-level `Sheridan.Aspire.Pulumi.Entra` (see `aspire-pulumi`).

## AppHost shape

- `group = builder.AddPulumiAzureResourceGroup("shared")` is the resource group that the Azure resources (the Container Apps environment, the identity) take as their argument; the Entra registrations take none.
- `apiEntra = builder.AddPulumiEntraId("apiservice-entra").WithApplicationIdUri().WithScope("access_as_user", "<description>")` exposes a delegated scope.
- `webEntra = builder.AddPulumiEntraId("webfrontend-entra").WithApiPermissions(apiEntra, "access_as_user")` plus Microsoft Graph via `.WithApiPermissions(EntraIdApi.MicrosoftGraph, EntraIdApiPermission.Delegated("User.Read"))`, and `.PublishWithFederatedManagedIdentityCredential(webIdentity)`, where `webIdentity = builder.AddPulumiAzureUserAssignedIdentity("webfrontend-identity", group).HideInRunMode()` is an identity for the frontend alone (the API and other apps in the environment can't get tokens as the frontend). The deployed frontend authenticates with it instead of a secret: the AppHost's own `IdentityCredentialExtensions.WithPulumiIdentityCredential(webIdentity)` attaches it to the container app and sets `AzureAd__ClientCredentials__0__SourceType` / `ManagedIdentityClientId`.
- The projects take `WithReference(apiEntra)` / `WithReference(webEntra)` in both modes. Run mode provisions nothing.
- `webEntra.WithRedirectUris(webFrontend.GetEndpoint("https"), "/signin-oidc", "/signout-callback-oidc")` covers the deployed frontend, and a second `WithRedirectUris("https://localhost:<port>/signin-oidc", "https://localhost:<port>/signout-callback-oidc")` the local one.
- The API (`ApiService/Program.cs`) requires an authenticated user with the `access_as_user` scope as both the default and the fallback policy: `401` without a valid token, `403` without the scope. The OpenAPI document is anonymous in development. To require another scope on one endpoint, give it its own policy: `.RequireAuthorization(policy => policy.RequireAuthenticatedUser().RequireScope("reports.read"))`. That replaces the default policy, so `access_as_user` is no longer required there, and `.RequireScope(...)` or `[RequiredScope]` alone is not enforced.
- The frontend reads `DownstreamApis:apiservice-entra` (the registration's resource name, not `apiservice`).

An app created by an older version of the template may differ; follow its `AppHost.cs` and package versions.

## Common tasks

- **Add a scope:** `.WithScope(name, description)` on the API registration, `WithApiPermissions(apiEntra, name)` on each caller, and require it in the API's authorization policy. Locally, also request it in the AppHost's `IsRunMode` block, which sets only `DownstreamApis__apiservice-entra__Scopes__0` (when the API's `ClientId` is in the user secrets): add `...__Scopes__1` and so on, or sign-in works when deployed but the new scope is never requested in run mode.
- **Request vs. grant:** `WithApiPermissions` only requests a permission. It is granted when each user consents at sign-in, when an administrator consents in the Entra admin center, or by `.WithAdminConsent()` on the caller, which grants everything that registration requests for the whole tenant. `apiEntra.WithPreAuthorizedApplication(webEntra, name)` instead skips the consent prompt for this API's scopes only.
- **What `WithAdminConsent()` needs:** the deploying principal must have `Application.Read.All` and `DelegatedPermissionGrant.ReadWrite.All` (delegated permissions) or `AppRoleAssignment.ReadWrite.All` (application permissions). Removing the call does not revoke the grant. Tell the user before adding it.
- **Add Graph/other permissions:** `WithApiPermissions(EntraIdApi.MicrosoftGraph, EntraIdApiPermission.Delegated("..."))`. Application permissions (`EntraIdApiPermission.Application("...")`) always need admin consent, and so do some delegated ones (for example `User.Read.All`).
- **Redirect URIs:** add paths to the endpoint overload for the deployed frontend; its host is worked out in the same deploy, so don't hard-code it or deploy twice. The frontend must be a container app with an external HTTP endpoint in the same Pulumi stack. For App Service or a host outside the stack, pass the full URI to the string overload.
- **Run locally:** the registrations only exist after a deploy, preferably to a development environment (`aspire deploy --environment dev`). Then create a client secret for the frontend registration and set, in the **AppHost** project's user secrets, `Entra:apiservice-entra:TenantId` and `:ClientId`, and `Entra:webfrontend-entra:TenantId`, `:ClientId` and `:ClientSecret`. The AppHost passes them to the services, so leave the placeholder `AzureAd` settings in `appsettings.Development.json`. The app's README lists the steps. Ask before creating a secret, and never commit it. Services start without this setup, but the frontend redirects to a sign-in page that cannot work until it is done. Open the frontend at its local `https://localhost:<port>` address, which is the registered one; the port is chosen when the app is created (see the second `WithRedirectUris` in `AppHost.cs`).
- **401/consent errors:** check that the audience/scope string matches `access_as_user` (or your scope), the redirect URI matches exactly, and the permission was consented to (see "Request vs. grant").
- **`aspire destroy`** retries by itself (v5.1.1) when Entra ID refuses a delete for a moment (`Directory_ConcurrencyViolation`, `Request_ResourceNotFound`), up to 5 times. If it still fails, run it again.
- **New app role not in the token:** a role assigned to a managed identity that already has a token for the API can take hours to show in its tokens, because Azure caches managed identity tokens.
- **Sign-in scope:** the Entra templates' frontends sign in with the API's `.default` scope taken from `DownstreamApis:apiservice-entra:Scopes`, not the frontend's own `<client ID>/.default`, which its registration does not list (AADSTS650057).

Deploying creates Entra and Azure resources; confirm with the user before `aspire deploy`. The deploying account needs rights to create role assignments and app registrations in the tenant.
