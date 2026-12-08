# Login QR code

Baby Buddy pairs each application or device with an independent connection.
A user can have several connections, each with its own token and QR code.

## Where to find it

In the new interface, open **Account and settings → Connected apps**. Enter a
name such as “My phone” and choose **Connect app**. Copy the token or scan its
QR code with your app. Both contain the same credential.

The token and QR are shown only when creating or replacing a token. Hiding the
panel or leaving the screen discards the displayed secret. If you need to pair
again and did not save it, choose **Replace token** on that connection. This
invalidates its previous token without changing any other connection.

The list shows creation, last use and active/revoked status. **Rename** changes
the display name. **Revoke access** disconnects that connection; create another
connection if it is needed again. Each connection inherits its owner's current
permissions and account expiry. Last use is updated at most every five minutes.

The classic **User → Add a device** screen remains separate and continues to
manage its shared key. It is not the new connected-app interface.

## What the code contains

The QR code holds a single line of text: the literal prefix `BABYBUDDY-LOGIN:`
followed by a JSON object.

```text
BABYBUDDY-LOGIN:{"url": "https://baby.example.com/", "api_key": "2h23807gd72h7hop382p98hd823dw3g665g56", "session_cookies": {}}
```

| Field             | Type   | Description                                                                                                                             |
| ----------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| `url`             | string | Absolute base URL of the instance, with a trailing slash.                                                                               |
| `api_key`         | string | This connection's token — the same value offered by **Copy token**.                                                                     |
| `session_cookies` | object | Cookies the app has to send back. Empty unless Home Assistant support is enabled, see [Home Assistant](configuration/homeassistant.md). |

## Reading it

Split the prefix off, parse the remainder as JSON, then use `api_key` exactly like
a token copied by hand.

```python
import json
import urllib.request
from urllib.parse import urljoin

raw = "BABYBUDDY-LOGIN:{...}"
prefix, _, payload = raw.partition(":")
assert prefix == "BABYBUDDY-LOGIN", "not a Baby Buddy login code"
config = json.loads(payload)

request = urllib.request.Request(
    urljoin(config["url"], "api/children/"),
    headers={"Authorization": "Token " + config["api_key"]},
)
print(urllib.request.urlopen(request).read().decode())
```

From there every endpoint listed in the [API documentation](api.md) is reachable,
with the same access as the user the token belongs to.

`session_cookies` is only populated for the Home Assistant ingress setup, where
the ingress service is what terminates the connection to Baby Buddy. An app handed
those cookies has to replay them on every request:

```python
if config["session_cookies"]:
    request.add_header(
        "Cookie",
        "; ".join("%s=%s" % item for item in config["session_cookies"].items()),
    )
```

## Where `url` comes from

`url` is assembled from the request that rendered the page rather than from a
setting of its own, so it is the host the user is browsing through. That is
usually what a device on the same network needs, but it does mean the request has
to arrive with the right details when Baby Buddy sits behind something else:

- [Proxy configuration](setup/proxy.md) — including
  `SECURE_PROXY_SSL_HEADER`, which decides whether the code says `https`.
- [Subdirectory configuration](setup/subdirectory.md) — the code then points at
  the subdirectory root.
- [Home Assistant](configuration/homeassistant.md) — required for ingress, where
  the real host URL is otherwise hidden.

## Flutter Android pairing

In the Android login screen, choose **Connect with QR or token**. Scan the code
from **Connected apps**, or enter its server address and individual token. Check
the displayed server and choose **Sign in**. Username/password login remains
available. Camera permission is optional when entering the token manually.

The Flutter client exchanges the individual token through
`POST /api/v2/session/connect/`, after fetching the CSRF cookie/token from
`GET /api/v2/session/`. It stores the resulting session cookies in secure storage,
not the original token. Only `ingress_session` is imported from QR cookies.
The server must include the Mobile App Pairing feature for this flow to work.
Replacing or revoking the connected app invalidates its linked sessions on their
next request. Other connected apps remain usable.

## Keep it secret

The code is a credential, so treat it like the token inside it.

- Anyone who can photograph the screen can read the key out of the code, so pair
  devices over a channel you trust.
- **Replace token** invalidates this connection's previous token and QR.
  **Revoke access** disables this connection. Other connections are unaffected.
- `api_key` is sent in a header, so serve Baby Buddy over `https` before pairing
  anything that is not on the same machine.
