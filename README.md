# UnitMesh Compose

Local development, evaluation, sandbox, and simple self-hosting composition for the **UnitMesh** Global Virtual Banking & Open Payment Infrastructure.

> **Disclaimer:** All UnitMesh balances represent non-redeemable virtual units with no real-world monetary value.

## Included Components

- **MySQL 8.0** (InnoDB, UTC, utf8mb4) initialized with three strictly isolated databases: `unitmesh_identity`, `unitmesh_payment`, `unitmesh_platform`
- **Redis 7** for distributed rate limiting and caching
- **Mailpit** for local email verification & password reset capture (`http://localhost:8025`)
- **Nginx Reverse Proxy** (`proxy/nginx.conf`) routing requests cleanly to services without embedding business logic (`http://localhost:8080`)
- **Pinned OCI Services**:
  - `ghcr.io/unitmesh/unitmesh-identity-service:1.0.0` (port 8081)
  - `ghcr.io/unitmesh/unitmesh-payment-service:1.0.0` (port 8082)
  - `ghcr.io/unitmesh/unitmesh-platform-service:1.0.0` (port 8083)
  - `ghcr.io/unitmesh/unitmesh-web:1.0.0` (port 3000)

## Quickstart (Published Images)

```bash
cp .env.example .env
# Edit .env to customize secrets and bootstrap credentials
docker compose up -d
```

Access:
- **UnitMesh Web UI:** http://localhost:8080
- **Mailpit Inbox:** http://localhost:8025
- **Identity Swagger UI:** http://localhost:8080/docs/identity/swagger-ui.html
- **Payment Swagger UI:** http://localhost:8080/docs/payment/swagger-ui.html
- **Platform Swagger UI:** http://localhost:8080/docs/platform/swagger-ui.html

## Build from Sibling Source Repositories

If you cloned all UnitMesh repositories side-by-side:

```bash
docker compose -f docker-compose.yml -f docker-compose.build.yml up --build -d
```

## Sandbox Environment (Isolated & Resettable)

```bash
docker compose -f docker-compose.yml -f docker-compose.sandbox.yml up -d
# Reset sandbox state completely:
docker compose -f docker-compose.yml -f docker-compose.sandbox.yml down -v
```

## End-to-End Smoke Test

```bash
chmod +x scripts/smoke-test.sh
./scripts/smoke-test.sh
```

## Compatibility & Runtime Contract

- See [`compatibility.yaml`](compatibility.yaml) for verified service version combinations.
- See [`docs/RUNTIME-CONTRACT.md`](docs/RUNTIME-CONTRACT.md) for ports, environment variables, secrets, health checks, and Liquibase controls.
- See [`monitoring/`](monitoring/) for Prometheus scrape targets and SLO alert rules.
- **Note:** Per UnitMesh distribution policy, Kubernetes manifests, Helm charts, Kustomize overlays, ArgoCD applications, and GitOps repositories are intentionally not supplied. Operators build orchestrator-specific configs directly from the documented OCI image runtime contract.
