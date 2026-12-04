# UnitMesh Runtime & Distribution Contract

## Distribution Scope (REQ-DST-005 & REQ-DST-006)

UnitMesh distributes:
1. Independent source repositories (`unitmesh-identity-service`, `unitmesh-payment-service`, `unitmesh-platform-service`, `unitmesh-web`, `unitmesh-compose`, `unitmesh-sdk-ts`, `unitmesh-sdk-java`).
2. Independently versioned OCI-compatible container images (`ghcr.io/unitmesh/<service>:<semver>`).
3. Local / simple self-hosting orchestration via Docker Compose (`unitmesh-compose`).

**Explicitly excluded artifacts:**
UnitMesh does **not** supply Kubernetes manifests, Helm charts, Kustomize overlays, ArgoCD applications, or a GitOps repository. Services make zero assumptions about any external orchestrator at runtime. Operators running Kubernetes, Nomad, ECS, or ArgoCD build their own deployment definitions from the documented image and environment contracts below.

## Service Runtime Matrix

| Service | Port | Health / Readiness | Database | Required Secrets |
|---------|------|--------------------|----------|------------------|
| `unitmesh-identity-service` | `8081` | `/actuator/health/liveness`, `/actuator/health/readiness` | `unitmesh_identity` (MySQL 8 InnoDB) | `SPRING_DATASOURCE_PASSWORD`, `UNITMESH_INTERNAL_SERVICE_TOKEN` |
| `unitmesh-payment-service` | `8082` | `/actuator/health/liveness`, `/actuator/health/readiness` | `unitmesh_payment` (MySQL 8 InnoDB) | `SPRING_DATASOURCE_PASSWORD`, `UNITMESH_INTERNAL_SERVICE_TOKEN` |
| `unitmesh-platform-service` | `8083` | `/actuator/health/liveness`, `/actuator/health/readiness` | `unitmesh_platform` (MySQL 8 InnoDB) | `SPRING_DATASOURCE_PASSWORD`, `UNITMESH_INTERNAL_SERVICE_TOKEN` |
| `unitmesh-web` | `3000` | `/api/health` | None | None |

## Database Isolation & Migrations

- Each backend service owns an independent MySQL 8 database and Liquibase changelog (`db/changelog/db.changelog-master.yaml`).
- Local Docker Compose places the three databases on one MySQL 8 container for convenience; production deployments can point each service to an independent MySQL server with zero application changes.
- Set `SPRING_LIQUIBASE_ENABLED=false` in production if you run Liquibase as a pre-deployment migration job.
- Use `SPRING_LIQUIBASE_CONTEXTS=required` in production (`required,dev` is for local development only).

## Startup Order & Degradation Behavior

1. Databases & Redis start first.
2. `unitmesh-identity-service` starts and publishes `/.well-known/jwks.json`.
3. `unitmesh-payment-service` and `unitmesh-platform-service` start and cache JWKS locally.
4. Once JWKS is cached, `unitmesh-payment-service` continues posting valid ledger transactions even during a temporary Identity or Platform outage (REQ-ARC-009).
