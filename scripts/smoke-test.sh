#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${UNITMESH_BASE_URL:-http://localhost:8080}"
echo "==> Running UnitMesh E2E smoke test against $BASE_URL"

echo "1. Checking reverse proxy & JWKS health..."
curl -fsS "$BASE_URL/proxy/health" | grep -q '"UP"'
curl -fsS "$BASE_URL/.well-known/jwks.json" | grep -q '"keys"'
curl -fsS "$BASE_URL/platform/.well-known/jwks.json" | grep -q '"keys"'

echo "2. Logging in as bootstrap admin..."
LOGIN_JSON=$(curl -fsS -X POST "$BASE_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"identifier\":\"${UNITMESH_BOOTSTRAP_ADMIN_EMAIL:-admin@unitmesh.local}\",\"password\":\"${UNITMESH_BOOTSTRAP_ADMIN_PASSWORD:-AdminChangeMe123!}\"}")
TOKEN=$(echo "$LOGIN_JSON" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['accessToken'])")

echo "3. Listing active UnitMesh virtual currencies..."
curl -fsS "$BASE_URL/api/v1/currencies" \
  -H "Authorization: Bearer $TOKEN" | grep -q '"HTS"'

echo "4. Creating two personal UnitMesh HTS accounts..."
ACC1=$(curl -fsS -X POST "$BASE_URL/api/v1/accounts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"currencyCode":"HTS","accountName":"Smoke Source"}' | python3 -c "import sys,json; d=json.load(sys.stdin)['data']; print(d['id'])")

ACC2_JSON=$(curl -fsS -X POST "$BASE_URL/api/v1/accounts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"currencyCode":"HTS","accountName":"Smoke Dest"}')
ACC2_NUM=$(echo "$ACC2_JSON" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['accountNumber'])")

echo "5. Minting 1000.00 HTS into $ACC1..."
IDEM_MINT="smoke-mint-$(date +%s)-$$"
curl -fsS -X POST "$BASE_URL/api/v1/mint" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $IDEM_MINT" \
  -d "{\"accountId\":\"$ACC1\",\"amount\":\"1000.00\",\"description\":\"Smoke test mint\"}" | grep -q '"POSTED"'

echo "6. Transferring 250.00 HTS to $ACC2_NUM..."
IDEM_TRF="smoke-trf-$(date +%s)-$$"
curl -fsS -X POST "$BASE_URL/api/v1/transfers" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $IDEM_TRF" \
  -d "{\"fromAccountId\":\"$ACC1\",\"toAccountNumber\":\"$ACC2_NUM\",\"amount\":\"250.00\",\"currency\":\"HTS\",\"description\":\"Smoke test transfer\"}" | grep -q '"POSTED"'

echo "7. Checking transaction history..."
curl -fsS "$BASE_URL/api/v1/transactions?size=5" \
  -H "Authorization: Bearer $TOKEN" | grep -q '"TRANSFER"'

echo "==> All UnitMesh E2E smoke checks PASSED!"
