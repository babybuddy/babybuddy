# OpenID Connect (OIDC)

Baby Buddy supports optional OpenID Connect (OIDC) Single Sign-On (SSO) login
via `mozilla-django-oidc`, compatible with [Authelia](https://www.authelia.com/)
and other standard OIDC providers.

!!! note "Disabled by default"

    OIDC authentication is disabled by default (`OIDC_ENABLED=False`). Local
    Django login, REST API token authentication, and `REVERSE_PROXY_AUTH` remain
    unchanged unless you explicitly configure OIDC.

## Environment Variables

| Variable                         | Default                | Required when enabled | Description                                                                                                                 |
| -------------------------------- | ---------------------- | --------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `OIDC_ENABLED`                   | `False`                | Yes                   | Enables OIDC authentication and mounts `/oidc/` routes.                                                                     |
| `OIDC_PROVIDER_NAME`             | `Authelia`             | No                    | Label shown on the login page button (`Sign in with <provider>`).                                                           |
| `OIDC_OP_AUTHORIZATION_ENDPOINT` | _(empty)_              | Yes                   | Provider authorization endpoint from `.well-known/openid-configuration`.                                                    |
| `OIDC_OP_TOKEN_ENDPOINT`         | _(empty)_              | Yes                   | Provider token endpoint from `.well-known/openid-configuration`.                                                            |
| `OIDC_OP_USER_ENDPOINT`          | _(empty)_              | Yes                   | Provider userinfo endpoint from `.well-known/openid-configuration`.                                                         |
| `OIDC_OP_JWKS_ENDPOINT`          | _(empty)_              | Yes                   | Provider JWKS endpoint from `.well-known/openid-configuration`.                                                             |
| `OIDC_OP_ISSUER`                 | _(empty)_              | No                    | Expected `iss` claim in the ID token. Recommended to set explicitly; if omitted, `iss` is read from the verified ID token.  |
| `OIDC_RP_CLIENT_ID`              | _(empty)_              | Yes                   | Client ID registered with the OIDC provider.                                                                                |
| `OIDC_RP_CLIENT_SECRET`          | _(empty)_              | Yes                   | Client secret registered with the OIDC provider.                                                                            |
| `OIDC_RP_SIGN_ALGO`              | `RS256`                | No                    | ID token signing algorithm (e.g., `RS256`).                                                                                 |
| `OIDC_RP_SCOPES`                 | `openid profile email` | No                    | Space-separated OIDC scopes. Add `groups` when using group-to-role mapping.                                                 |
| `OIDC_CREATE_USER`               | `True`                 | No                    | Automatically create a Baby Buddy user on first OIDC login.                                                                 |
| `OIDC_VERIFY_SSL`                | `True`                 | No                    | Verify TLS certificates when talking to the OIDC provider. Keep `True` in production.                                       |
| `OIDC_TOKEN_USE_BASIC_AUTH`      | `True`                 | No                    | Send client credentials via HTTP Basic Auth (`client_secret_basic`). Set to `False` for `client_secret_post`.               |
| `OIDC_USE_PKCE`                  | `True`                 | No                    | Use PKCE (`S256`) during the authorization code flow.                                                                       |
| `OIDC_DISABLE_LOCAL_LOGIN`       | `False`                | No                    | Hide the local username/password form and password reset link, redirect `/login/` to OIDC, and reject local password POSTs. |
| `OIDC_OP_LOGOUT_ENDPOINT`        | _(empty)_              | No                    | Optional provider `end_session_endpoint` to redirect to after local Baby Buddy logout.                                      |
| `OIDC_GROUP_CLAIM`               | `groups`               | No                    | Claim name containing the user's groups.                                                                                    |
| `OIDC_SUPERUSER_GROUPS`          | _(empty)_              | No                    | Comma-separated provider groups granted full admin access (`is_staff=True`, `is_superuser=True`).                           |
| `OIDC_STAFF_GROUPS`              | _(empty)_              | No                    | Comma-separated provider groups granted Staff access (`is_staff=True`, `is_superuser=True`).                                |
| `OIDC_STANDARD_GROUPS`           | _(empty)_              | No                    | Comma-separated provider groups granted Standard Baby Buddy access (`is_staff=False`, `is_superuser=True`).                 |
| `OIDC_CAREGIVER_GROUPS`          | _(empty)_              | No                    | Comma-separated provider groups assigned to Baby Buddy's `caregiver` group.                                                 |
| `OIDC_READ_ONLY_GROUPS`          | _(empty)_              | No                    | Comma-separated provider groups assigned to Baby Buddy's `read_only` group.                                                 |

When `OIDC_ENABLED=True`, missing required variables cause Baby Buddy to fail
fast at startup with an `ImproperlyConfigured` error.

## Authelia Configuration Example

Verify the exact syntax against your installed Authelia version, and take the
endpoint URLs from `https://auth.example.com/.well-known/openid-configuration`.

### Authelia Client

```yaml
identity_providers:
  oidc:
    clients:
      - client_id: babybuddy
        client_name: Baby Buddy
        client_secret: "<hashed-or-configured-secret>"
        public: false
        authorization_policy: two_factor
        require_pkce: true
        pkce_challenge_method: S256
        redirect_uris:
          - https://babybuddy.example.com/oidc/callback/
        post_logout_redirect_uris:
          - https://babybuddy.example.com/login/
        scopes:
          - openid
          - profile
          - email
          - groups
        response_types:
          - code
        grant_types:
          - authorization_code
        token_endpoint_auth_method: client_secret_basic
```

### Baby Buddy Environment

```env
OIDC_ENABLED=True
OIDC_PROVIDER_NAME=Authelia
OIDC_OP_ISSUER=https://auth.example.com
OIDC_OP_AUTHORIZATION_ENDPOINT=https://auth.example.com/api/oidc/authorization
OIDC_OP_TOKEN_ENDPOINT=https://auth.example.com/api/oidc/token
OIDC_OP_USER_ENDPOINT=https://auth.example.com/api/oidc/userinfo
OIDC_OP_JWKS_ENDPOINT=https://auth.example.com/jwks.json
OIDC_OP_LOGOUT_ENDPOINT=https://auth.example.com/api/oidc/end-session
OIDC_RP_CLIENT_ID=babybuddy
OIDC_RP_CLIENT_SECRET=<client-secret>
OIDC_RP_SIGN_ALGO=RS256
OIDC_RP_SCOPES=openid profile email groups
OIDC_CREATE_USER=True
OIDC_VERIFY_SSL=True
OIDC_USE_PKCE=True
```

## Redirect URIs

Register the exact callback URL with your OIDC provider:

```text
https://babybuddy.example.com/oidc/callback/
```

If Baby Buddy is served under a subdirectory (`SUB_PATH=/babybuddy`), include
the subdirectory prefix in both the callback URI and any post-logout redirect
URI:

```text
https://example.com/babybuddy/oidc/callback/
```

When running behind a reverse proxy, make sure `ALLOWED_HOSTS`,
`CSRF_TRUSTED_ORIGINS`, and `SECURE_PROXY_SSL_HEADER=True` are configured so
Django builds `https://` redirect URIs accurately.

## Identity Linking and Claim Mapping

Baby Buddy links OIDC users via the `OIDCIdentity` model keyed on
`(issuer, subject)` (`iss` + `sub`):

- **`sub` is required.** Logins missing `sub` are rejected.
- **No automatic linking to existing local accounts.** Existing local users are
  never matched by `email` or `preferred_username` to prevent account takeover
  if an email address or username is reassigned.
- **New user provisioning (`OIDC_CREATE_USER=True`):**
  - `username` is derived from `preferred_username` (sanitized to Django's
    username rules), falling back to the local part of `email` or `oidc-<sub>`.
    If the username is already taken, a numeric suffix (`-2`, `-3`, …) is
    appended.
  - `email`, `first_name`, and `last_name` are populated from `email`,
    `given_name`, `family_name`, or `name` and updated on subsequent logins.
  - New OIDC users receive an unusable local password (`set_unusable_password`).
  - Account status checks still apply: users with `is_active=False` or an
    expired `access_expires` timestamp are denied login.

## Role and Group Mapping

### Default (No Group Mapping Configured)

When none of the `OIDC_*_GROUPS` variables are set:

- Newly created OIDC users receive **no privileges** (`is_staff=False`,
  `is_superuser=False`, no groups).
- A Baby Buddy staff administrator assigns the desired role (Standard,
  Caregiver, Read-only, or Staff) in Baby Buddy.
- Existing roles and group memberships are not modified on subsequent logins.

### Optional Group Mapping

When one or more of `OIDC_SUPERUSER_GROUPS`, `OIDC_STAFF_GROUPS`,
`OIDC_STANDARD_GROUPS`, `OIDC_CAREGIVER_GROUPS`, or `OIDC_READ_ONLY_GROUPS` are
configured, Baby Buddy reads the claim named by `OIDC_GROUP_CLAIM` (default:
`groups`) and synchronizes the user's managed role on **every login** using the
following precedence (matching Baby Buddy's mutually exclusive role rules):

1. `OIDC_SUPERUSER_GROUPS` → `is_staff=True`, `is_superuser=True` (no restricted groups)
2. `OIDC_STAFF_GROUPS` → `is_staff=True`, `is_superuser=True` (no restricted groups)
3. `OIDC_STANDARD_GROUPS` → `is_staff=False`, `is_superuser=True` (no restricted groups)
4. `OIDC_CAREGIVER_GROUPS` → `is_staff=False`, `is_superuser=False`, `caregiver` group
5. `OIDC_READ_ONLY_GROUPS` → `is_staff=False`, `is_superuser=False`, `read_only` group
6. None of the above → `is_staff=False`, `is_superuser=False`, removed from `caregiver` and `read_only`

!!! warning "Managed roles are overwritten on login"

    While group mapping is configured, `is_staff`, `is_superuser`, and
    membership in Baby Buddy's `caregiver` and `read_only` groups are
    synchronized from the OIDC claim on every login. Any unrelated custom
    groups or individual permissions are left untouched.

## Coexistence with Local Login and API Tokens

- **Local login** continues to work alongside the SSO button unless
  `OIDC_DISABLE_LOCAL_LOGIN=True` is set.
- **REST API authentication** is unaffected: `/api/` continues to use
  `TokenAuthentication` (API keys) and `SessionAuthentication`. OIDC users can
  still generate and use API keys from User Settings.
- **Reverse proxy authentication (`REVERSE_PROXY_AUTH`)** is unchanged. Do not
  enable both `REVERSE_PROXY_AUTH` and `OIDC_ENABLED` at the same time; see
  [Security](security.md#oidc-vs-reverse-proxy-authentication).

## Logout Behavior

- Baby Buddy logout remains `POST /logout/` (protected by CSRF).
- By default, logging out only ends the local Baby Buddy session; your OIDC
  provider session remains active.
- If `OIDC_OP_LOGOUT_ENDPOINT` is configured, Baby Buddy redirects the browser
  to that endpoint after local logout, passing `client_id` and
  `post_logout_redirect_uri` (pointing back to Baby Buddy's login page).

## Security Recommendations

- Always use HTTPS for both Baby Buddy and your OIDC provider in production.
- Keep `OIDC_VERIFY_SSL=True` and `OIDC_USE_PKCE=True` in production.
- Set `OIDC_OP_ISSUER` explicitly so the ID token `iss` claim is strictly
  verified.
- Never commit `OIDC_RP_CLIENT_SECRET` to version control or include it in logs.
- Configure `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_PROXY_SSL_HEADER`,
  `SESSION_COOKIE_SECURE`, and `CSRF_COOKIE_SECURE` appropriately behind a
  reverse proxy.

## Troubleshooting

- **`redirect_uri` mismatch:** Ensure the callback URI registered in Authelia
  matches `https://<your-host>/oidc/callback/` exactly (including trailing
  slash, scheme, and any `SUB_PATH`). Check `SECURE_PROXY_SSL_HEADER=True` if
  Django is generating `http://` instead of `https://`.
- **Issuer or audience validation error:** Confirm `OIDC_OP_ISSUER` matches the
  `issuer` value in your provider's `.well-known/openid-configuration` (check
  for trailing slashes) and `OIDC_RP_CLIENT_ID` matches the token's `aud` claim.
- **JWKS or TLS error:** Confirm the Baby Buddy container/host can reach
  `OIDC_OP_JWKS_ENDPOINT` over HTTPS and trusts the provider's CA certificate.
  Only set `OIDC_VERIFY_SSL=False` for local development.
- **User can log in but sees no data / permission denied:** By default, new
  OIDC users are created with no privileges. Either assign a role in Baby
  Buddy's **Users** page or configure group mapping (and ensure `groups` is
  included in `OIDC_RP_SCOPES` and allowed on the Authelia client).
- **Username has a `-2` suffix:** Another local or OIDC user already uses that
  username. Baby Buddy never auto-links existing accounts by username or email;
  rename the conflicting account or link the `OIDCIdentity` explicitly in
  Django Admin if intended.
