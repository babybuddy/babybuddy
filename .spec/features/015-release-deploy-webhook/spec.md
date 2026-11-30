# Release Deploy Webhook

Status: implemented; publication run pending. Date: 2026-11-30.

Publish release images with version and latest tags. After the image job succeeds,
use the GitHub prod environment and its EASYPANEL_DEPLOY_WEBHOOK secret to
trigger Easypanel over HTTPS. Never write the token to the repository or logs.
The user confirmed that the service is configured with ghcr.io/jairomr/babybuddy:latest.
The webhook response indicates acceptance of the request, not deployment completion.
Do not change the Dockerfile, volumes, databases or runtime contracts.
Source: https://easypanel.io/docs/services/app

Failures must display the HTTP status or a safe transport category (DNS,
timeout, TLS, certificate, connection refused/reset or generic network), without
the URL, response body, headers or raw exception message.
