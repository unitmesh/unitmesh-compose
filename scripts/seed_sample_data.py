#!/usr/bin/env python3
"""
UnitMesh Professional Sample Data Seeder (Idempotent & 100% Ledger-Backed)

Populates a realistic showcase dataset exclusively through UnitMesh's real REST APIs
via unitmesh-edge so every balance is backed by balanced double-entry ledger entries
(SUM(DEBIT) == SUM(CREDIT)) with zero projection drift.

Safe to re-run: all users, currencies, projects, and money mutations use deterministic
slugs and Idempotency-Key headers.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

EDGE_URL = os.environ.get("UNITMESH_EDGE_URL", "http://unitmesh-edge:80").rstrip("/")
MAILPIT_URL = os.environ.get("UNITMESH_MAILPIT_URL", f"{EDGE_URL}/mailpit").rstrip("/")
ADMIN_EMAIL = os.environ.get("UNITMESH_BOOTSTRAP_ADMIN_EMAIL", "admin@unitmesh.local")
ADMIN_PASSWORD = os.environ.get("UNITMESH_BOOTSTRAP_ADMIN_PASSWORD", "AdminChangeMe123!")
DEMO_PASSWORD = os.environ.get("UNITMESH_DEMO_PASSWORD", "UnitMeshDemo123!")

DEMO_USERS = [
    {"username": "alice", "email": "alice@unitmesh.local", "displayName": "Alice Nguyen", "developer": True},
    {"username": "bob", "email": "bob@unitmesh.local", "displayName": "Bob Tran", "developer": True},
    {"username": "charlie", "email": "charlie@unitmesh.local", "displayName": "Charlie Le", "developer": False},
    {"username": "dana", "email": "dana@unitmesh.local", "displayName": "Dana Pham", "developer": True},
]

SYSTEM_CURRENCIES = [
    {"code": "UMC", "name": "UnitMesh Coin", "symbol": "UMC", "decimalPlaces": 6, "rateToBase": "10.000000"},
    {"code": "UMX", "name": "UnitMesh Credit", "symbol": "UMX", "decimalPlaces": 2, "rateToBase": "1.00"},
    {"code": "UMP", "name": "UnitMesh Point", "symbol": "UMP", "decimalPlaces": 0, "rateToBase": "0.01"},
    {"code": "UMT", "name": "UnitMesh Token", "symbol": "UMT", "decimalPlaces": 4, "rateToBase": "2.5000"},
]


def http_json(method, url, body=None, token=None, idempotency_key=None, timeout=15):
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            parsed = {"raw": raw}
        return e.code, parsed


def wait_for_edge():
    print(f"[seeder] Waiting for UnitMesh Edge Gateway at {EDGE_URL} ...")
    for attempt in range(1, 61):
        try:
            code, payload = http_json("GET", f"{EDGE_URL}/edge/health", timeout=5)
            if code == 200 and payload.get("status") == "UP":
                # Also verify Identity JWKS is live
                jcode, _ = http_json("GET", f"{EDGE_URL}/.well-known/jwks.json", timeout=5)
                if jcode == 200:
                    print("[seeder] UnitMesh Edge & Identity JWKS are UP!")
                    return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Timed out waiting for UnitMesh Edge Gateway")


def login(identifier, password):
    code, res = http_json("POST", f"{EDGE_URL}/api/v1/auth/login", {"identifier": identifier, "password": password})
    if code != 200 or not res.get("success"):
        raise RuntimeError(f"Login failed for {identifier}: HTTP {code} {res}")
    return res["data"]["accessToken"]


def fetch_verification_token_from_mailpit(email):
    for _ in range(15):
        code, listing = http_json("GET", f"{MAILPIT_URL}/api/v1/messages?limit=50")
        if code == 200:
            for msg in listing.get("messages", []):
                recipients = [r.get("Address", "").lower() for r in msg.get("To", [])]
                if email.lower() in recipients:
                    mid = msg.get("ID")
                    mcode, detail = http_json("GET", f"{MAILPIT_URL}/api/v1/message/{mid}")
                    if mcode == 200:
                        text = (detail.get("Text", "") or "") + "\n" + (detail.get("HTML", "") or "")
                        match = re.search(r"token=([A-Za-z0-9_\-.]+)", text)
                        if match:
                            return match.group(1)
        time.sleep(0.5)
    return None


def ensure_demo_users():
    tokens = {}
    for u in DEMO_USERS:
        code, res = http_json("POST", f"{EDGE_URL}/api/v1/auth/register", {
            "username": u["username"],
            "email": u["email"],
            "password": DEMO_PASSWORD,
            "displayName": u["displayName"],
        })
        if code in (200, 201):
            print(f"[seeder] Registered user @{u['username']} ({u['displayName']})")
            vtok = fetch_verification_token_from_mailpit(u["email"])
            if vtok:
                vcode, vres = http_json("POST", f"{EDGE_URL}/api/v1/auth/verify-email", {"token": vtok})
                print(f"[seeder] Verified email for @{u['username']}: HTTP {vcode} success={vres.get('success')}")
            else:
                print(f"[seeder] Warning: verification token not found in Mailpit for {u['email']}")
        elif code == 409:
            print(f"[seeder] User @{u['username']} already exists (reusing)")
        else:
            raise RuntimeError(f"Unexpected register response for {u['username']}: HTTP {code} {res}")

        tok = login(u["email"], DEMO_PASSWORD)
        if u["developer"]:
            http_json("POST", f"{EDGE_URL}/api/v1/users/me/developer-role", {}, token=tok)
            # Re-login to refresh JWT with DEVELOPER role claim
            tok = login(u["email"], DEMO_PASSWORD)
        tokens[u["username"]] = tok
    return tokens


def ensure_system_currencies(admin_token):
    code, res = http_json("GET", f"{EDGE_URL}/api/v1/currencies", token=admin_token)
    existing = {c["code"] for c in res.get("data", [])} if code == 200 else set()
    print(f"[seeder] Existing active currencies: {sorted(existing)}")
    for c in SYSTEM_CURRENCIES:
        if c["code"] in existing:
            continue
        ccode, cres = http_json("POST", f"{EDGE_URL}/api/v1/admin/currencies", {
            "code": c["code"],
            "name": c["name"],
            "symbol": c["symbol"],
            "decimalPlaces": c["decimalPlaces"],
            "baseCurrency": False,
        }, token=admin_token)
        if ccode in (200, 201):
            print(f"[seeder] Seeded system currency {c['code']} ({c['name']})")
            http_json("POST", f"{EDGE_URL}/api/v1/admin/currencies/rates", {
                "sourceCurrencyCode": c["code"],
                "targetCurrencyCode": "HTS",
                "rate": c["rateToBase"],
            }, token=admin_token)


def ensure_custom_currency(token, code_str, name, symbol, decimals, rate, max_supply):
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/currencies", {
        "code": code_str,
        "name": name,
        "symbol": symbol,
        "decimalPlaces": decimals,
        "conversionRateToBase": rate,
        "maxSupply": max_supply,
        "transfersEnabled": True,
    }, token=token)
    if c in (200, 201):
        print(f"[seeder] Created custom virtual currency {code_str} (1 {code_str} = {rate} HTS)")
    elif c == 409:
        print(f"[seeder] Custom currency {code_str} already exists")
    else:
        print(f"[seeder] Note creating {code_str}: HTTP {c} {res.get('error')}")


def ensure_account(token, currency_code, account_name):
    c, res = http_json("GET", f"{EDGE_URL}/api/v1/accounts?currency={currency_code}", token=token)
    if c == 200:
        for acc in res.get("data", []):
            if acc.get("accountName") == account_name and acc.get("status") == "ACTIVE":
                return acc
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/accounts", {
        "currencyCode": currency_code,
        "accountName": account_name,
    }, token=token)
    if c not in (200, 201):
        raise RuntimeError(f"Failed creating account {account_name} ({currency_code}): HTTP {c} {res}")
    acc = res["data"]
    print(f"[seeder] Created account '{account_name}' ({currency_code}) -> {acc['accountNumber']}")
    return acc


def idempotent_mint(token, account_id, amount, description, idem_key):
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/mint", {
        "accountId": account_id,
        "amount": amount,
        "description": description,
    }, token=token, idempotency_key=idem_key)
    print(f"[seeder] Mint {amount} [{idem_key}] -> HTTP {c} ({res.get('data', {}).get('reference', res.get('error', {}).get('code'))})")


def idempotent_transfer(token, from_id, to_num, amount, currency, description, idem_key):
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/transfers", {
        "fromAccountId": from_id,
        "toAccountNumber": to_num,
        "amount": amount,
        "currency": currency,
        "description": description,
    }, token=token, idempotency_key=idem_key)
    print(f"[seeder] Transfer {amount} {currency} -> {to_num} [{idem_key}] -> HTTP {c}")


def idempotent_convert(token, from_id, to_id, source_amount, description, idem_key):
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/conversions", {
        "fromAccountId": from_id,
        "toAccountId": to_id,
        "sourceAmount": source_amount,
        "description": description,
    }, token=token, idempotency_key=idem_key)
    print(f"[seeder] Convert {source_amount} [{idem_key}] -> HTTP {c}")


def idempotent_burn(token, account_id, amount, description, idem_key):
    c, res = http_json("POST", f"{EDGE_URL}/api/v1/burn", {
        "accountId": account_id,
        "amount": amount,
        "description": description,
    }, token=token, idempotency_key=idem_key)
    print(f"[seeder] Burn {amount} [{idem_key}] -> HTTP {c}")


def ensure_developer_project(token, name, slug, description, currency_code, webhook_url, events):
    c, res = http_json("GET", f"{EDGE_URL}/api/v1/projects", token=token)
    project = None
    if c == 200:
        for p in res.get("data", []):
            if p.get("slug") == slug:
                project = p
                break
    if not project:
        c, res = http_json("POST", f"{EDGE_URL}/api/v1/projects", {
            "name": name,
            "slug": slug,
            "description": description,
        }, token=token)
        if c not in (200, 201):
            print(f"[seeder] Note creating project {slug}: HTTP {c} {res.get('error')}")
            return
        project = res["data"]
        print(f"[seeder] Created developer project '{name}' (slug={slug})")
        pid = project["id"]

        # Create scoped API Key
        kcode, kres = http_json("POST", f"{EDGE_URL}/api/v1/projects/{pid}/api-keys", {
            "name": f"{name} Primary Key",
            "scopes": ["accounts:read", "accounts:create", "balances:read", "transfers:create", "transactions:read", "webhooks:manage"],
            "expiresInDays": 90,
        }, token=token)
        if kcode in (200, 201):
            print(f"[seeder]   API Key created (prefix={kres['data'].get('keyPrefix')})")

        # Create APPLICATION account
        acode, ares = http_json("POST", f"{EDGE_URL}/api/v1/projects/{pid}/accounts", {
            "currencyCode": currency_code,
            "accountName": f"{name} App Treasury",
        }, token=token)
        if acode in (200, 201):
            print(f"[seeder]   Application Account created ({currency_code})")

        # Create OAuth2 PKCE Client
        ocode, ores = http_json("POST", f"{EDGE_URL}/api/v1/projects/{pid}/oauth-clients", {
            "clientName": f"{name} Web App",
            "redirectUris": ["http://localhost:8080/oauth/callback"],
            "scopes": ["accounts:read", "balances:read", "transfers:create"],
        }, token=token)
        if ocode in (200, 201):
            print(f"[seeder]   OAuth2 PKCE client registered")

        # Create Webhook subscription
        wcode, _ = http_json("POST", f"{EDGE_URL}/api/v1/projects/{pid}/webhooks", {
            "url": webhook_url,
            "eventTypes": events,
            "description": f"Sample webhook for {name}",
        }, token=token)
        if wcode in (200, 201):
            print(f"[seeder]   Webhook subscribed to {events}")
    else:
        print(f"[seeder] Developer project '{slug}' already exists (reusing)")


def main():
    wait_for_edge()
    admin_token = login(ADMIN_EMAIL, ADMIN_PASSWORD)
    ensure_system_currencies(admin_token)
    tokens = ensure_demo_users()

    # Wait briefly for Identity outbox -> Payment user_status_cache sync
    time.sleep(2)

    # Custom currencies
    ensure_custom_currency(tokens["alice"], "ALICE_GOLD", "Alice Guild Gold", "AGLD", 2, "2.00", "1000000.00")
    ensure_custom_currency(tokens["bob"], "NEXUS_XP", "Nexus Arena XP", "NXP", 0, "0.25", "500000")

    # Personal accounts
    alice_hts = ensure_account(tokens["alice"], "HTS", "Alice Main HTS")
    alice_umc = ensure_account(tokens["alice"], "UMC", "Alice UMC Vault")
    alice_gold = ensure_account(tokens["alice"], "ALICE_GOLD", "Alice Guild Treasury")

    bob_hts = ensure_account(tokens["bob"], "HTS", "Bob Studio HTS")
    bob_xp = ensure_account(tokens["bob"], "NEXUS_XP", "Bob Arena XP Pool")

    charlie_hts = ensure_account(tokens["charlie"], "HTS", "Charlie Personal HTS")
    charlie_gold = ensure_account(tokens["charlie"], "ALICE_GOLD", "Charlie Guild Wallet")

    dana_hts = ensure_account(tokens["dana"], "HTS", "Dana Agent Ops HTS")
    dana_umx = ensure_account(tokens["dana"], "UMX", "Dana Compute Credits")

    # Balanced double-entry mints
    idempotent_mint(tokens["alice"], alice_hts["id"], "50000.00", "Initial UnitMesh HTS virtual allocation", "seed-v1-mint-alice-hts")
    idempotent_mint(tokens["alice"], alice_gold["id"], "10000.00", "Genesis Alice Guild Gold issuance", "seed-v1-mint-alice-agld")
    idempotent_mint(tokens["bob"], bob_hts["id"], "25000.00", "Bob Studio initial HTS grant", "seed-v1-mint-bob-hts")
    idempotent_mint(tokens["bob"], bob_xp["id"], "50000", "Season 1 Nexus Arena XP mint", "seed-v1-mint-bob-nxp")
    idempotent_mint(tokens["dana"], dana_hts["id"], "15000.00", "AI Agent sandbox HTS funding", "seed-v1-mint-dana-hts")
    idempotent_mint(tokens["dana"], dana_umx["id"], "8000.00", "AI Agent compute credit mint", "seed-v1-mint-dana-umx")

    # P2P transfers
    idempotent_transfer(tokens["alice"], alice_hts["id"], bob_hts["accountNumber"], "4500.00", "HTS", "Design sprint virtual milestone", "seed-v1-trf-alice-bob-hts")
    idempotent_transfer(tokens["alice"], alice_hts["id"], charlie_hts["accountNumber"], "1250.50", "HTS", "Community contributor reward", "seed-v1-trf-alice-charlie-hts")
    idempotent_transfer(tokens["bob"], bob_hts["id"], dana_hts["accountNumber"], "3200.00", "HTS", "Autonomous agent evaluation bounty", "seed-v1-trf-bob-dana-hts")
    idempotent_transfer(tokens["alice"], alice_gold["id"], charlie_gold["accountNumber"], "750.00", "ALICE_GOLD", "Guild quest completion prize", "seed-v1-trf-alice-charlie-agld")

    # 4-entry FX Conversion via FX_POSITION
    idempotent_convert(tokens["alice"], alice_hts["id"], alice_umc["id"], "2500.00", "Convert 2,500 HTS to UMC (4-entry FX)", "seed-v1-cnv-alice-hts-umc")

    # Custom currency Burn (supply control)
    idempotent_burn(tokens["alice"], alice_gold["id"], "250.00", "Quarterly guild supply burn", "seed-v1-burn-alice-agld")

    # Developer projects, API keys, OAuth2 PKCE, Application accounts & Webhooks
    ensure_developer_project(
        tokens["bob"],
        "Nexus Arena Economy",
        "nexus-arena",
        "Multiplayer virtual game economy powered by UnitMesh HTS & custom XP tokens",
        "HTS",
        "https://webhook.site/unitmesh-nexus-arena-demo",
        ["transfer.completed", "balance.minted", "account.created"],
    )
    ensure_developer_project(
        tokens["dana"],
        "AgentFlow AI Studio",
        "agentflow-studio",
        "Multi-agent orchestration platform with delegated virtual compute budgets",
        "UMX",
        "https://webhook.site/unitmesh-agentflow-demo",
        ["account.created", "transfer.completed", "transfer.failed"],
    )

    print("\n============================================================")
    print(" UnitMesh Sample Data Setup COMPLETE! (100% Double-Entry)")
    print("============================================================")
    print(f" Admin login   : {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    print(f" Demo users    : alice@unitmesh.local, bob@unitmesh.local,")
    print(f"                 charlie@unitmesh.local, dana@unitmesh.local")
    print(f" Demo password : {DEMO_PASSWORD}")
    print(" Base currency : HTS (UnitMesh HTS — Hỗ Trợ Số)")
    print("============================================================")


if __name__ == "__main__":
    main()
