# Authorized Provider Setup

This application does not create accounts or bypass provider verification.
Provider setup must be performed through the provider's administrative console.
Use only a Workspace or Microsoft 365 tenant/domain that you administer and are
authorized to provision.

## Google Workspace

1. Create or use an approved Google Cloud project.
2. Enable the Google Workspace Admin SDK / Directory API.
3. Create service account credentials and grant domain-wide delegation only for required scopes.
4. In Workspace Admin Console, authorize the service-account client ID for:
   - `https://www.googleapis.com/auth/admin.directory.user`
   - `https://www.googleapis.com/auth/admin.directory.user.security`
   - If assigning groups: `https://www.googleapis.com/auth/admin.directory.group.member`
   - If assigning licenses: `https://www.googleapis.com/auth/apps.licensing`
5. Set `GOOGLE_SERVICE_ACCOUNT_JSON` in `backend\.env` to the JSON file path or a
   single-line JSON object. The legacy `GOOGLE_WORKSPACE_CREDENTIAL_FILE` path variable
   is also accepted.
6. Set `GOOGLE_DELEGATED_ADMIN_EMAIL` and `GOOGLE_WORKSPACE_DOMAIN`. The legacy
   `GOOGLE_WORKSPACE_ADMIN_EMAIL` variable remains supported.
7. Optional group assignment uses comma-separated `GOOGLE_GROUP_IDS`. Optional license
   assignment requires both `GOOGLE_LICENSE_PRODUCT_ID` and `GOOGLE_LICENSE_SKU_ID`.

Consumer Gmail account creation is not supported. Do not use CAPTCHA, phone verification,
browser automation, or anti-abuse bypass mechanisms.

## Microsoft 365

1. Register an application in Microsoft Entra.
2. Grant admin-consented application permissions:
   - `User.ReadWrite.All` for user creation.
   - `GroupMember.ReadWrite.All` when assigning groups.
   - `LicenseAssignment.ReadWrite.All` when assigning licenses.
3. Require administrator consent.
4. Set `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET`, and `MS_DOMAIN` in
   `backend\.env`.
5. Optional post-create licensing uses comma-separated `MS_LICENSE_SKU_IDS` and requires
   `MS_USAGE_LOCATION` (a two-letter country/region code). Optional group membership uses
   comma-separated `MS_GROUP_IDS`.

Provider records are registered through the authenticated `POST /api/v1/providers`
endpoint in `http://localhost:8000/docs`. Store only environment-variable names in
`credential_reference`, never secret values. For Google, use
`GOOGLE_SERVICE_ACCOUNT_JSON`; for Microsoft, use `MS_CLIENT_SECRET`. Set the provider
configuration's `domain` to the authorized domain; Google also needs `admin_email`.
Microsoft may set `usage_location`, `license_sku_ids`, and `group_ids` in provider
configuration instead of the corresponding environment values.

The desktop frontend does not currently have a provider-configuration screen; use the
authenticated API docs to create or update provider records, then select the active
provider in the desktop provisioning screen.

Local desktop-to-backend traffic uses HTTP on loopback and does not require production
TLS. Calls from the backend to Google and Microsoft remain HTTPS as required by those
provider APIs.

No account is successful until the provider API returns a confirmed external account identifier.
An account can be provider-confirmed even if an optional license or group assignment
fails; those partial-assignment warnings are shown in the UI and stored in provisioning
logs.
