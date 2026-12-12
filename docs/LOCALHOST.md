# Localhost Provisioning

## Start locally

From the repository root in PowerShell:

```powershell
.\scripts\run_local.ps1
```

The script uses local SQLite by default, creates ignored `backend\.env` and
`frontend\.env` files from their examples, generates development-only signing and
encryption secrets, runs migrations, prompts for the initial super-admin account, and
launches the API and PySide6 desktop application. The backend is bound to loopback:

- API and Swagger UI: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Desktop API URL: `http://localhost:8000`

The default database is `backend\email_generator_app.db`; backend tests use a separate
ignored `backend\tests\test_suite.db`.

Stop the backend from its console with Ctrl+C. If port 8000 is occupied, stop that
specific existing local API and rerun the launcher. SQLite needs no separate database
service.
For local PostgreSQL instead, start PostgreSQL yourself and set `DATABASE_URL` in
`backend\.env` before running the launcher.

## Configure real provider credentials

Edit `backend\.env` and set only the credentials for the provider you administer.
Restart the backend after changes so the process reloads the environment. The local API
uses HTTP on loopback; provider calls themselves use the providers' HTTPS APIs.

For Google Workspace, set:

```text
GOOGLE_SERVICE_ACCOUNT_JSON=C:/path/to/service-account.json
GOOGLE_DELEGATED_ADMIN_EMAIL=admin@your-authorized-domain.example
GOOGLE_WORKSPACE_DOMAIN=your-authorized-domain.example
```

Alternatively, `GOOGLE_SERVICE_ACCOUNT_JSON` may contain a single-line service-account
JSON object. Authorize domain-wide delegation for the Directory API user scopes listed
in [PROVIDER_SETUP.md](./PROVIDER_SETUP.md). Do not use consumer Gmail signup.

For Microsoft 365 / Entra ID, set:

```text
MS_TENANT_ID=your-tenant-id
MS_CLIENT_ID=your-application-client-id
MS_CLIENT_SECRET=your-application-client-secret
MS_DOMAIN=your-verified-tenant-domain.example
```

Optional Microsoft configuration:

```text
MS_USAGE_LOCATION=US
MS_LICENSE_SKU_IDS=sku-guid-1,sku-guid-2
MS_GROUP_IDS=group-guid-1,group-guid-2
```

Optional Google post-create assignment variables are `GOOGLE_GROUP_IDS`,
`GOOGLE_LICENSE_PRODUCT_ID`, and `GOOGLE_LICENSE_SKU_ID`. Assignment failures do not
hide provider-confirmed user creation; they are returned as warnings and recorded in
provisioning logs.

The compatibility names `GOOGLE_WORKSPACE_CREDENTIAL_FILE`,
`GOOGLE_WORKSPACE_ADMIN_EMAIL`, `MICROSOFT_TENANT_ID`, `MICROSOFT_CLIENT_ID`, and
`MICROSOFT_CLIENT_SECRET` are still accepted. Do not put credentials in the provider
configuration JSON or commit `.env` files.

## Register a provider and provision one account

The PySide6 UI can select and provision accounts, but provider records are currently
created through the authenticated API. Use Swagger at `http://127.0.0.1:8000/docs`:

1. Call `POST /api/v1/auth/login` using the local super-admin username and password
   created by the launcher.
2. Click **Authorize** and enter `Bearer <access_token>`.
3. Call `POST /api/v1/providers`. For Google Workspace use this shape (replace the
   example domain and administrator with your own authorized tenant):

```json
{
  "provider_key": "google_workspace",
  "display_name": "Google Workspace",
  "credential_reference": "GOOGLE_SERVICE_ACCOUNT_JSON",
  "configuration": {
    "domain": "your-authorized-domain.example",
    "admin_email": "admin@your-authorized-domain.example"
  },
  "is_active": true
}
```

For Microsoft 365 use `provider_key: "microsoft365"`, `credential_reference:
"MS_CLIENT_SECRET"`, and configuration containing the verified `domain`. Optional
`usage_location`, `license_sku_ids`, and `group_ids` can also be supplied as safe
configuration values. Secret values themselves must remain in `backend\.env`.

4. In the desktop app, sign in, open **Batch Provisioning**, generate one identity for
   the verified domain, select the provider, enter an initial password, select the row,
   and click **Provision Selected**. Use **Start Batch Job** only when you intend to
   provision the displayed batch.
5. Confirm the UI says the provider confirmed the account. A license/group warning means
   the mailbox was created but the optional follow-up assignment needs attention.

To make a one-account verification request from PowerShell instead of the UI, after
registering the provider in Swagger:

```powershell
$api = "http://127.0.0.1:8000"
$adminUsername = Read-Host "Local admin username"
$adminPassword = [System.Net.NetworkCredential]::new(
    "",
    (Read-Host "Local admin password" -AsSecureString)
).Password
$login = Invoke-RestMethod `
    -Uri "$api/api/v1/auth/login" `
    -Method Post `
    -ContentType "application/json" `
    -Body (@{ username = $adminUsername; password = $adminPassword } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($login.access_token)" }
$providerKey = Read-Host "Provider key (google_workspace or microsoft365)"
$provider = Invoke-RestMethod `
    -Uri "$api/api/v1/providers" `
    -Headers $headers |
    Where-Object { $_.provider_key -eq $providerKey } |
    Select-Object -First 1
if (-not $provider) { throw "Register and activate this provider first." }

$email = Read-Host "New address on your authorized domain"
$firstName = Read-Host "First name"
$lastName = Read-Host "Last name"
$initialPassword = [System.Net.NetworkCredential]::new(
    "",
    (Read-Host "Initial mailbox password" -AsSecureString)
).Password
$request = @{
    provider_id = $provider.id
    email_address = $email
    first_name = $firstName
    last_name = $lastName
    display_name = "$firstName $lastName"
    initial_password = $initialPassword
} | ConvertTo-Json
Invoke-RestMethod `
    -Uri "$api/api/v1/providers/provision" `
    -Method Post `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $request
Remove-Variable adminPassword, initialPassword
```

Use an address that is not already present at the provider and a password that meets
the provider's policy. A successful response includes `provider_confirmed: true` and an
external account ID; otherwise inspect the returned provider error. Never use generated
names to misrepresent a real person's identity.
