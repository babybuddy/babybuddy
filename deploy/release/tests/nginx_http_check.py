"""HTTP regression check restricted to the disposable release fixture container."""

import json
import logging
import re
import socket
import sys
import time
from http.cookies import SimpleCookie
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://babybuddy-nginx-check:8000"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
ORIGIN = "https://fixture.example.invalid"
trusted = sys.argv[1] == "trusted"
cookies = {}


def request(path, payload=None, origin=ORIGIN, token=None):
    headers = {
        "Host": "fixture.example.invalid",
        "Origin": origin,
        "Referer": origin + "/",
        "X-Forwarded-Proto": "https",
        "X-Forwarded-For": "10.11.0.6",
        "Cookie": "; ".join(f"{k}={v}" for k, v in cookies.items()),
    }
    if token is not None:
        headers["X-CSRFToken"] = token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    try:
        response = urlopen(Request(BASE + path, data=data, headers=headers), timeout=5)
    except HTTPError as error:
        response = error
    for raw in response.headers.get_all("Set-Cookie", []):
        parsed = SimpleCookie(raw)
        cookies.update({k: v.value for k, v in parsed.items()})
    return response.status, response.read(), response.headers


for attempt in range(40):
    try:
        status, body, _ = request("/api/v2/session/")
        if status == 200:
            break
    except URLError:
        pass
    time.sleep(0.5)
else:
    raise AssertionError("Fixture did not become ready")
token = json.loads(body)["csrf_token"]
payload = {"username": "release-test", "password": "release-test-only"}
status, body, _ = request("/api/v2/session/login/", payload, token=token)
assert status == (200 if trusted else 403), ("login", status)
if not trusted:
    logger.info("PASS: non-10 peer cannot forge HTTPS with X-Forwarded-For=10.11.0.6")
    sys.exit(0)
token = json.loads(body)["csrf_token"]
assert request("/api/v2/dashboard/")[0] == 200
assert (
    request(
        "/api/v2/session/login/", payload, origin="https://foreign.invalid", token=token
    )[0]
    == 403
)
assert request("/api/v2/session/login/", payload, token="invalid")[0] == 403
assert request("/api/v2/session/login/", payload)[0] == 403
assert request("/api/")[0] == 200
status, html, headers = request("/")
assert status == 200 and b"<!doctype html" in html.lower()
assert "nginx" in headers.get("Server", "")
assert headers.get("Cache-Control") == "no-cache"
asset = re.search(rb'(/_nuxt/[^"\s>]+\.(?:js|css))', html).group(1).decode()
assert request(asset)[0] == 200
assert request("/_nuxt/not-present.js")[0] == 404
assert request("/api/v2/not-present/")[0] == 404
assert request("/static/admin/css/base.css")[0] == 200
assert request("/media/fixture.txt")[1] == b"synthetic media"
assert request("/media/%2e%2e/.secretkey")[0] == 404
assert request("/countdown-sw.js")[0] == 200
assert request("/login/")[0] == 200
try:
    socket.create_connection(("babybuddy-nginx-check", 3000), timeout=2).close()
except OSError:
    pass
else:
    raise AssertionError("Gunicorn must not be exposed outside loopback")
logger.info(
    "PASS: real Nginx, trusted HTTPS login without trusted-origins override, CSRF rejection, API, frontend, static, media, worker script and loopback-only Gunicorn"
)
