#!/usr/bin/env bash
set -euo pipefail

# UnitMesh Interactive First-Time Setup Wizard
# Choose between:
#   - blank  : Clean production-ready installation (Admin + UnitMesh HTS base currency only)
#   - sample : Professional showcase dataset (5 demo users, 5 virtual currencies, 2 custom currencies,
#              balanced double-entry transactions, 2 developer projects, API keys, OAuth2 & webhooks)

MODE=""
USE_NETWORK=false
USE_BUILD=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="$2"
      shift 2
      ;;
    --blank)
      MODE="blank"
      shift
      ;;
    --sample)
      MODE="sample"
      shift
      ;;
    --network)
      USE_NETWORK=true
      shift
      ;;
    --build)
      USE_BUILD=true
      shift
      ;;
    -h|--help)
      echo "Usage: ./scripts/setup.sh [--mode blank|sample] [--network] [--build]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      exit 1
      ;;
  esac
done

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "==> Created .env from .env.example"
fi

if [[ -z "$MODE" ]]; then
  echo ""
  echo "========================================================"
  echo "  UnitMesh First-Time Setup"
  echo "========================================================"
  echo "  1) Blank  — Clean start (Admin + UnitMesh HTS only)"
  echo "  2) Sample — Professional demo dataset (5 users, 5+2"
  echo "              virtual currencies, ledger txs & projects)"
  echo "========================================================"
  read -rp "Select setup mode [1/2] (default: 2): " choice
  case "${choice:-2}" in
    1|blank|BLANK) MODE="blank" ;;
    2|sample|SAMPLE) MODE="sample" ;;
    *) echo "Invalid selection: $choice"; exit 1 ;;
  esac
fi

COMPOSE_FILES=(-f docker-compose.yml)

if [[ "$MODE" == "blank" ]]; then
  echo "==> Mode: BLANK (required Liquibase context only — Admin + UnitMesh HTS)"
  sed -i 's/^UNITMESH_LIQUIBASE_CONTEXTS=.*/UNITMESH_LIQUIBASE_CONTEXTS=required/' .env 2>/dev/null || true
  sed -i 's/^UNITMESH_SETUP_MODE=.*/UNITMESH_SETUP_MODE=blank/' .env 2>/dev/null || true
else
  echo "==> Mode: SAMPLE (professional showcase dataset via real ledger APIs)"
  sed -i 's/^UNITMESH_LIQUIBASE_CONTEXTS=.*/UNITMESH_LIQUIBASE_CONTEXTS=required,dev/' .env 2>/dev/null || true
  sed -i 's/^UNITMESH_SETUP_MODE=.*/UNITMESH_SETUP_MODE=sample/' .env 2>/dev/null || true
  COMPOSE_FILES+=(-f docker-compose.sample.yml)
fi

if [[ "$USE_BUILD" == true ]]; then
  COMPOSE_FILES+=(-f docker-compose.build.yml)
fi

if [[ "$USE_NETWORK" == true ]]; then
  COMPOSE_FILES+=(-f docker-compose.network.yml)
fi

echo "==> Starting UnitMesh stack: docker compose ${COMPOSE_FILES[*]} up -d"
if [[ "$USE_BUILD" == true ]]; then
  docker compose "${COMPOSE_FILES[@]}" up --build -d
else
  docker compose "${COMPOSE_FILES[@]}" up -d
fi

if [[ "$MODE" == "sample" ]]; then
  echo "==> Streaming unitmesh-seeder logs until sample data finishes..."
  docker compose "${COMPOSE_FILES[@]}" logs -f unitmesh-seeder
fi

echo ""
echo "==> UnitMesh is ready!"
if [[ "$USE_NETWORK" == true ]]; then
  echo "    Edge Gateway (Docker network): http://unitmesh-edge:80"
else
  HTTP_PORT=$(grep -E '^UNITMESH_HTTP_PORT=' .env | cut -d= -f2 || echo "8080")
  echo "    Web & API Edge Gateway : http://localhost:${HTTP_PORT:-8080}"
  echo "    Mailpit Dev Inbox      : http://localhost:${HTTP_PORT:-8080}/mailpit/"
fi
