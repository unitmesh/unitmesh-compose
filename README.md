# UnitMesh Compose

Single-entry **Edge Gateway (`unitmesh-edge`)** + Docker network composition for **UnitMesh** Global Virtual Banking & Open Payment Infrastructure.

> **Important Legal & Non-Cryptocurrency Disclaimer:** UnitMesh is **NOT** a cryptocurrency, coin, blockchain, or licensed financial service. It is open-source virtual accounting software provided "AS IS" under the MIT License. All balances represent closed-loop, non-redeemable virtual units anchored on **UnitMesh HTS** with zero real-world monetary value.

- **Docs:** https://unitmesh.github.io/compose/ · https://unitmesh.github.io/unitmesh-compose/
- **Unified API Hub:** https://unitmesh.github.io/api/

## Architecture: Single Edge Gateway Over Docker Network

**No backend service, database, Redis, Web app, or Mailpit exposes a host port.** Every component communicates exclusively inside the private `unitmesh-net` Docker network, and **100% of external HTTP traffic enters through one single container: `unitmesh-edge:80`** (`ghcr.io/unitmesh/unitmesh-edge:1.0.0`).

### Mode A — Interactive First-Time Setup Wizard (Blank or Sample Dataset)

Choose between a **Blank** clean installation (only Admin + `HTS` base unit) or a **Sample** professional showcase dataset (5 demo personas, 5 virtual system currencies + 2 custom currencies, balanced double-entry mints/transfers/FX conversions/burns, 2 developer projects with API keys, OAuth2 PKCE clients, Application accounts & webhooks):

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh                 # Interactive prompt: [1] Blank or [2] Sample
./scripts/setup.sh --mode blank    # Clean start (no demo users/transactions)
./scripts/setup.sh --mode sample   # Load professional ledger-backed sample data
./scripts/setup.sh --mode sample --network   # Zero host ports (Docker network mode)
```

Or run Docker Compose directly:

```bash
cp .env.example .env
# Blank mode:
docker compose up -d
# Sample mode (auto-runs idempotent unitmesh-seeder container via unitmesh-edge):
docker compose -f docker-compose.yml -f docker-compose.sample.yml up -d
./scripts/smoke-test.sh
```

Everything is served under `http://localhost:8080`:
- **Web Dashboard:** `http://localhost:8080/`
- **All APIs (`/api/v1/**`, `/oauth2/**`, `/.well-known/**`):** `http://localhost:8080/...`
- **Mailpit Dev Inbox:** `http://localhost:8080/mailpit/`
- **Swagger UIs:** `/docs/identity/swagger-ui.html`, `/docs/payment/swagger-ui.html`, `/docs/platform/swagger-ui.html`

### Mode B — Shared Docker Network Behind Your Existing Nginx / Traefik (ZERO Host Ports!)

When deploying onto a VPS that already runs Nginx/Traefik/Caddy on a Docker network (e.g., `proxy-net`):

```bash
docker network create proxy-net   # once
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.network.yml up -d
```

Then add ONE upstream block in your external Nginx (see [`proxy/external-nginx-example.conf`](proxy/external-nginx-example.conf)):

```nginx
location / {
    proxy_pass http://unitmesh-edge:80;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Published OCI Images (`ghcr.io/unitmesh/*`)

| Component | OCI Image | Internal Network DNS |
|---|---|---|
| Edge Gateway | `ghcr.io/unitmesh/unitmesh-edge:1.0.0` | `unitmesh-edge:80` |
| Identity Service | `ghcr.io/unitmesh/unitmesh-identity-service:1.0.0` | `unitmesh-identity-service:8081` |
| Payment Service | `ghcr.io/unitmesh/unitmesh-payment-service:1.0.0` | `unitmesh-payment-service:8082` |
| Platform Service | `ghcr.io/unitmesh/unitmesh-platform-service:1.0.0` | `unitmesh-platform-service:8083` |
| Web Dashboard | `ghcr.io/unitmesh/unitmesh-web:1.0.0` | `unitmesh-web:3000` |

## Build From Sibling Source Repositories

```bash
docker compose -f docker-compose.yml -f docker-compose.build.yml up --build -d
```

## Sandbox Environment (Resettable)

```bash
docker compose -f docker-compose.yml -f docker-compose.sandbox.yml up -d
docker compose -f docker-compose.yml -f docker-compose.sandbox.yml down -v
```

> **Note (REQ-DST-005..006):** Kubernetes manifests, Helm charts, Kustomize overlays, ArgoCD applications, and GitOps repositories are intentionally not supplied. Operators build orchestrator-specific configs directly from the documented OCI image runtime contract ([`docs/RUNTIME-CONTRACT.md`](docs/RUNTIME-CONTRACT.md)).
