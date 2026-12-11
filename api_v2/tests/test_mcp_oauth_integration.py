import base64
import hashlib
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.conf import settings


@override_settings(
    STORAGES={
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class OAuthFlowTests(TestCase):
    base = "/api/v2/oauth/"
    mcp = "/api/v2/mcp"
    resource = "https://testserver" + mcp
    redirect = "https://chatgpt.com/connector_platform_oauth_redirect"

    def rpc(self, token="", method="tools/list", params=None):
        return self.client.post(
            self.mcp,
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
            secure=True,
        )

    def test_discovery_consent_exchange_read_refresh_and_revoke(self):
        challenge = self.rpc()
        self.assertEqual(challenge.status_code, 401)
        url = challenge["WWW-Authenticate"].split('"')[1]
        metadata = self.client.get(url, secure=True).json()
        self.assertEqual(metadata["resource"], self.resource)
        issuer = metadata["authorization_servers"][0]
        server = self.client.get(
            issuer + "/.well-known/oauth-authorization-server", secure=True
        ).json()
        self.assertEqual(server["issuer"], issuer)
        self.assertEqual(server["code_challenge_methods_supported"], ["S256"])
        registration = self.client.post(
            server["registration_endpoint"],
            {
                "client_name": "Baby",
                "redirect_uris": [self.redirect],
                "grant_types": ["authorization_code", "refresh_token"],
                "token_endpoint_auth_method": "none",
            },
            content_type="application/json",
            secure=True,
        )
        self.assertEqual(registration.status_code, 201, registration.content)
        client_id = registration.json()["client_id"]
        verifier = "a" * 64
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        data = dict(
            client_id=client_id,
            redirect_uri=self.redirect,
            state="check",
            response_type="code",
            resource=self.resource,
            scope="mcp.read offline_access",
            code_challenge=challenge,
            code_challenge_method="S256",
        )
        self.assertEqual(
            self.client.get(
                server["authorization_endpoint"], data, secure=True
            ).status_code,
            302,
        )
        self.client.force_login(get_user_model().objects.create_user("reader"))
        consent = self.client.get(server["authorization_endpoint"], data, secure=True)
        self.assertContains(consent, "authorizationForm")
        fields = {k: v for k, v in consent.context["form"].initial.items() if v}
        consent = self.client.post(
            server["authorization_endpoint"],
            {**fields, "allow": "Authorize"},
            secure=True,
        )
        query = parse_qs(urlsplit(consent["Location"]).query)
        self.assertEqual(query["iss"], [issuer])
        self.assertEqual(query["state"], ["check"])
        self.client.logout()
        exchange = dict(
            client_id=client_id,
            grant_type="authorization_code",
            code=query["code"][0],
            redirect_uri=self.redirect,
            code_verifier=verifier,
            resource=self.resource,
        )

        def token(data):
            from urllib.parse import urlencode

            return self.client.post(
                server["token_endpoint"],
                urlencode(data),
                content_type="application/x-www-form-urlencoded",
                secure=True,
            )

        self.assertEqual(
            token({**exchange, "code_verifier": "z" * 64}).status_code, 400
        )
        response = token(exchange)
        self.assertEqual(response.status_code, 200, response.content)
        pair = response.json()
        self.assertEqual(token(exchange).status_code, 400)
        result = self.rpc(
            pair["access_token"], "tools/call", {"name": "workspace_workspace"}
        )
        self.assertEqual(result.status_code, 200, result.content)
        self.assertFalse(result.json()["result"]["isError"])
        refreshed = token(
            dict(
                client_id=client_id,
                grant_type="refresh_token",
                refresh_token=pair["refresh_token"],
                resource=self.resource,
            )
        )
        self.assertEqual(refreshed.status_code, 200, refreshed.content)
        key = refreshed.json()["access_token"]
        self.assertEqual(self.rpc(key).status_code, 200)
        from urllib.parse import urlencode

        revoked = self.client.post(
            server["revocation_endpoint"],
            urlencode(dict(token=key, client_id=client_id)),
            content_type="application/x-www-form-urlencoded",
            secure=True,
        )
        self.assertEqual(revoked.status_code, 200)
        self.assertEqual(self.rpc(key).status_code, 401)
