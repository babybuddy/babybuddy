import json
from unittest.mock import Mock, patch

from django.test import RequestFactory, SimpleTestCase

from api_v2 import mcp
from babybuddy import mcp_oauth as oauth


class OAuthPolicyTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.request = self.factory.post("/api/v2/mcp/", secure=True)
        self.request.user = Mock(is_authenticated=False)

    @patch.object(oauth.cache, "add", return_value=True)
    def test_registration_policy(self, cache_add):
        redirect = "https://chatgpt.com/connector/oauth/abc"

        def allowed(body, authenticated=False):
            req = self.factory.post("/", body, content_type="application/json")
            req.user = Mock(is_authenticated=authenticated)
            return oauth.ChatGPTRegistration().has_permission(req)

        data = json.dumps({"redirect_uris": [redirect]})
        self.assertTrue(allowed(data))
        cache_add.return_value = False
        self.assertFalse(allowed(data))
        self.assertFalse(allowed(data, True))
        for body in (
            "invalid",
            "[]",
            json.dumps({"redirect_uris": [redirect + ".com"]}),
            json.dumps(
                {"redirect_uris": [redirect], "grant_types": ["client_credentials"]}
            ),
        ):
            self.assertFalse(allowed(body))

    @patch("oauth2_provider.views.AuthorizationView.dispatch", return_value="consent")
    def test_consent(self, dispatch):
        self.request.session = {"connected_app": True}
        self.assertEqual(oauth.Consent().dispatch(self.request).status_code, 403)
        self.request.session.clear()
        self.assertEqual(oauth.Consent().dispatch(self.request).status_code, 400)
        self.request = self.factory.get(
            "/", {"resource": "https://testserver/api/v2/mcp"}, secure=True
        )
        self.request.session = {}
        self.assertEqual(oauth.Consent().dispatch(self.request), "consent")

    @patch.object(oauth, "access_expired", return_value=False)
    @patch.object(oauth, "get_oauthlib_core")
    def test_identity_scope_and_audience(self, core, expired):
        context = Mock()
        context.access_token.resource = ["https://testserver/api/v2/mcp/"]
        verify = core.return_value.verify_request
        verify.return_value = (True, context)
        self.request.META["HTTP_AUTHORIZATION"] = "Bearer " + oauth.access_token(
            self.request
        )
        self.assertIs(mcp.Token()(self.request), context.user)
        verify.assert_called_once_with(self.request, ["mcp.read"])
        self.assertTrue(self.request.mcp_delegated)
        self.assertTrue(
            mcp.read(
                self.request,
                "/",
                {"properties": {"kind": {}}, "required": []},
                {"kind": "users"},
            )["isError"]
        )
        context.access_token.resource = []
        self.assertIsNone(oauth.authenticate(self.request))
        expired.return_value = True
        self.assertIsNone(oauth.authenticate(self.request))
        verify.return_value = (False, None)
        with self.assertRaises(oauth.MissingCredential):
            mcp.Token()(self.request)
        for suffix in ("", "/"):
            request = self.factory.get(
                "/.well-known/oauth-protected-resource/api/v2/mcp" + suffix, secure=True
            )
            self.assertEqual(
                oauth.ResourceMetadata().get_resource(request),
                "https://testserver/api/v2/mcp" + suffix,
            )
            self.assertIn(
                "mcp" + suffix + '"', oauth.challenge(request, None)["WWW-Authenticate"]
            )
