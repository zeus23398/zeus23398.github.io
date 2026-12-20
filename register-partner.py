#!/usr/bin/env python3
"""One-time Tesla Fleet API partner registration for Momo.

Run this on your own computer (Mac Terminal):
    python3 register-partner.py

It asks for your Tesla developer app Client ID and Client Secret.
The secret prompt is hidden, nothing is saved to disk, and the partner
token is never printed. Do not paste the secret into any chat.

Prerequisite: the public key must already be live at
https://zeus23398.github.io/.well-known/appspecific/com.tesla.3p.public-key.pem
"""
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

DOMAIN = "zeus23398.github.io"
REGION_BASE = "https://fleet-api.prd.na.vn.cloud.tesla.com"  # NA + Asia-Pacific
AUTH_URL = "https://fleet-auth.prd.vn.cloud.tesla.com/oauth2/v3/token"
KEY_URL = f"https://{DOMAIN}/.well-known/appspecific/com.tesla.3p.public-key.pem"
SCOPES = "openid vehicle_device_data vehicle_location vehicle_cmds vehicle_charging_cmds"


def request(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def main():
    print(f"Checking public key is live: {KEY_URL}")
    status, body = request(KEY_URL)
    if status != 200 or "BEGIN PUBLIC KEY" not in body:
        print(f"Public key not reachable yet (HTTP {status}).")
        print("Create the GitHub Pages repo first and let Muse push the key, then rerun.")
        return 1
    print("Public key OK.")

    client_id = input("Tesla Client ID: ").strip()
    client_secret = getpass.getpass("Tesla Client Secret (hidden): ").strip()
    if not client_id or not client_secret:
        print("Both values are required.")
        return 1

    print("Requesting partner token...")
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": SCOPES,
        "audience": REGION_BASE,
    }).encode()
    status, body = request(AUTH_URL, data=form,
                           headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        print(f"Partner token request failed (HTTP {status}): {body[:300]}")
        return 1
    token = json.loads(body)["access_token"]
    print("Partner token OK (not printed, not saved).")

    print(f"Registering domain {DOMAIN} in the NA/Asia-Pacific region...")
    status, body = request(
        f"{REGION_BASE}/api/1/partner_accounts",
        data=json.dumps({"domain": DOMAIN}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    print(f"Register response HTTP {status}: {body[:500]}")
    if status >= 400:
        return 1

    print("Verifying registration...")
    status, body = request(
        f"{REGION_BASE}/api/1/partner_accounts/public_key?domain={DOMAIN}",
        headers={"Authorization": f"Bearer {token}"},
    )
    print(f"Public key check HTTP {status}: {body[:500]}")
    print("Done. Tell Muse it finished, and Muse will verify read-only access to Momo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
