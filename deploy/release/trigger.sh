#!/usr/bin/env bash
# Trigger deployment without exposing the secret URL or following redirects.
set +x
set -u
webhook_url=${EASYPANEL_DEPLOY_WEBHOOK:-}
authority=${webhook_url#https://}
authority=${authority%%[/?#]*}
if [[ $webhook_url != https://* || -z $authority || $authority == *@* || $webhook_url == *[$'\r\n\t '"\""'\\']* ]]; then
  echo 'deploy_webhook_invalid_https_url' >&2
  exit 1
fi
status=$(printf 'url = "%s"\n' "$webhook_url" | curl --config - --silent --output /dev/null --write-out '%{http_code}' --proto '=https' --connect-timeout 10 --max-time 30 2>/dev/null)
result=$?
if (( result != 0 )); then
  printf 'deploy_webhook_request_failed curl_exit=%s\n' "$result" >&2
  exit 1
fi
if [[ ! $status =~ ^2[0-9][0-9]$ ]]; then
  printf 'deploy_webhook_rejected status=%s\n' "$status" >&2
  exit 1
fi
echo 'deploy_webhook_accepted'
