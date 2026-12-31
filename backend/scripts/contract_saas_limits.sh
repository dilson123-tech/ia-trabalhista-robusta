#!/usr/bin/env bash
set -euo pipefail

# Contract: SaaS limits (cases + AI) must enforce 402 when exceeded
# Uses AUTH_ENABLED=false (dev admin tenant_id=1), so it is deterministic.
#
# DESTRUTIVO: cria casos, reescreve a assinatura e apaga contadores do tenant 1.
# Só roda contra PostgreSQL local, descartável e nomeado *_test:
#   CONTRACT_ISOLATED_DB=1 \
#   DATABASE_URL=postgresql+psycopg2://USUARIO:SENHA@127.0.0.1:PORTA/NOME_test \
#   ./scripts/contract_saas_limits.sh
# `--check-guard` avalia apenas a barreira, sem conectar a nada.

PORT="${PORT:-18099}"
BASE="http://127.0.0.1:${PORT}"
API="${BASE}/api/v1"
RUN_ID="$(date +%s)"

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(cd "${BACKEND_DIR}/.." && pwd)"
VENV_DIR="${CONTRACT_VENV:-${REPO_DIR}/.venv}"
LOG="/tmp/ia_trabalhista_contract_${RUN_ID}.log"

refuse() {
  # nunca imprime a URL: ela carrega senha
  echo "[contract] REFUSED: $1" >&2
  exit 3
}

guard_isolated_environment() {
  [ "${CONTRACT_ISOLATED_DB:-}" = "1" ] || refuse "CONTRACT_ISOLATED_DB=1 ausente"
  [ -z "${APP_ENV:-}" ] || [ "${APP_ENV}" = "test" ] || refuse "APP_ENV diferente de test"
  [ -z "$(compgen -e | grep '^RAILWAY_' || true)" ] || refuse "variáveis RAILWAY_* presentes"
  [[ "${PORT}" =~ ^[0-9]{1,5}$ ]] || refuse "PORT inválida"
  [ -n "${DATABASE_URL:-}" ] || refuse "DATABASE_URL obrigatória (não há padrão)"
  # Formato estrito: sem query string (libpq aceita ?host= e sobrepõe o host).
  local re='^postgresql(\+psycopg2)?://[A-Za-z0-9_]+:[A-Za-z0-9_.~-]+@(127\.0\.0\.1|localhost):[0-9]{1,5}/[a-z0-9_]+_test$'
  [[ "${DATABASE_URL}" =~ ${re} ]] || refuse "DATABASE_URL não é um PostgreSQL local com banco *_test"
}

guard_isolated_environment
if [ "${1:-}" = "--check-guard" ]; then
  echo "[contract] guard ok"
  exit 0
fi

PSQL_URL="${DATABASE_URL/postgresql+psycopg2:\/\//postgresql:\/\/}"

# ambiente limpo: nada de PG*, ~/.psqlrc ou ~/.pgpass
run_psql() {
  env -i PATH="${PATH}" PGPASSFILE=/dev/null psql -X "${PSQL_URL}" -v ON_ERROR_STOP=1 "$@"
}

reset_usage_counters() {
  # Determinismo: limpa usage_counters do tenant 1 e garante assinatura válida.
  echo "[contract] resetting usage_counters for tenant 1..."

SQL_ENSURE_TENANT_1=$(cat <<'SQL'
DO $$
DECLARE
  cols text := '';
  vals text := '';
  r record;
BEGIN
  PERFORM set_config('app.tenant_id','1',false);
  IF NOT EXISTS (SELECT 1 FROM tenants WHERE id=1) THEN
    -- Sempre tenta setar campos comuns se existirem
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='id') THEN
      cols := cols || 'id,';
      vals := vals || '1,';
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='name') THEN
      cols := cols || 'name,';
      vals := vals || quote_literal('Tenant CI') || ',';
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='slug') THEN
      cols := cols || 'slug,';
      vals := vals || quote_literal('tenant-ci') || ',';
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='created_at') THEN
      cols := cols || 'created_at,';
      vals := vals || 'now(),';
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name IN ('is_active','active','enabled')) THEN
      -- pega o primeiro que existir
      IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='is_active') THEN
        cols := cols || 'is_active,';
      ELSIF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='tenants' AND column_name='active') THEN
        cols := cols || 'active,';
      ELSE
        cols := cols || 'enabled,';
      END IF;
      vals := vals || 'true,';
    END IF;

    -- Completa qualquer NOT NULL sem default (best-effort)
    FOR r IN
      SELECT column_name, data_type
      FROM information_schema.columns
      WHERE table_name='tenants'
        AND is_nullable='NO'
        AND column_default IS NULL
        AND column_name NOT IN ('id')
    LOOP
      IF position(r.column_name in cols) = 0 THEN
        cols := cols || quote_ident(r.column_name) || ',';
        IF r.data_type IN ('character varying','text','character') THEN
          vals := vals || quote_literal('') || ',';
        ELSIF r.data_type IN ('integer','bigint','smallint','numeric','double precision','real') THEN
          vals := vals || '0,';
        ELSIF r.data_type = 'boolean' THEN
          vals := vals || 'true,';
        ELSIF r.data_type LIKE '%timestamp%' THEN
          vals := vals || 'now(),';
        ELSE
          vals := vals || 'NULL,';
        END IF;
      END IF;
    END LOOP;

    cols := left(cols, length(cols)-1);
    vals := left(vals, length(vals)-1);

    EXECUTE format('INSERT INTO tenants (%s) VALUES (%s)', cols, vals);
  END IF;

  -- Sem assinatura válida o backend bloqueia escritas (fail-closed).
  INSERT INTO subscriptions (tenant_id, plan_type, status, case_limit, active, expires_at)
  VALUES (1, 'basic', 'active', 2, true, now() + interval '30 days')
  ON CONFLICT (tenant_id) DO UPDATE
    SET plan_type = 'basic', status = 'active', active = true, expires_at = now() + interval '30 days';
END $$;
SQL
)

  run_psql -c "$SQL_ENSURE_TENANT_1" >/dev/null
  run_psql -c "SELECT set_config('app.tenant_id','1',false); DELETE FROM usage_counters WHERE tenant_id=1;" >/dev/null
}

echo "[contract] repo=${REPO_DIR}"
echo "[contract] backend=${BACKEND_DIR}"
echo "[contract] port=${PORT}"
echo "[contract] log=${LOG}"

# Um servidor já escutando na porta receberia as escritas no lugar do nosso.
if curl -fsS "${BASE}/openapi.json" >/dev/null 2>&1; then
  refuse "porta ${PORT} já atendida por outro servidor"
fi

# Banco com outros tenants não é descartável.
OTHERS="$(run_psql -tAc 'SELECT count(*) FROM tenants WHERE id <> 1')" || refuse "banco de teste inacessível ou sem migrações"
[ "${OTHERS}" = "0" ] || refuse "banco contém outros tenants"

# Start API
echo "[contract] starting uvicorn..."
cd "${BACKEND_DIR}"
STORAGE_DIR="$(mktemp -d)"

# env -i: nenhuma credencial do shell chega ao backend.
# IA_TRAB_TEST_MODE=1: app/core/settings.py não carrega o .env da raiz.
env -i \
  PATH="${PATH}" \
  IA_TRAB_TEST_MODE=1 \
  APP_ENV=test \
  AUTH_ENABLED=false \
  JWT_SECRET=contract-synthetic-jwt-secret-not-a-real-secret \
  DATABASE_URL="${DATABASE_URL}" \
  CASE_ATTACHMENT_STORAGE_DIR="${STORAGE_DIR}" \
  LLM_ANALYSIS_ENABLED=false \
  PAYMENT_PROVIDER=manual \
  PLAN_LIMITS_TEST_OVERRIDE=true \
  PLAN_BASIC_CASES_PER_MONTH=2 \
  PLAN_BASIC_AI_ANALYSES_PER_MONTH=1 \
  "${VENV_DIR}/bin/python" -m uvicorn app.main:app --port "${PORT}" --log-level warning >"${LOG}" 2>&1 &
PID=$!

cleanup() {
  if ps -p "${PID}" >/dev/null 2>&1; then
    kill "${PID}" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

# Wait for server
echo "[contract] waiting for server..."
ok=0
for _ in $(seq 1 80); do
  if curl -fsS "${BASE}/openapi.json" >/dev/null 2>&1; then
    ok=1; break
  fi
  sleep 0.2
done
if [ "${ok}" -ne 1 ]; then
  echo "[contract] server did not start. tail log:"
  tail -n 80 "${LOG}" || true
  exit 1
fi

# assinatura válida para o tenant 1 e contadores zerados
reset_usage_counters

mk_payload() {
  local n="$1"
  cat <<JSON
{"case_number":"SaaS-${RUN_ID}-${n}","title":"Teste ${n}","description":"Contrato","status":"open"}
JSON
}

echo "[contract] create 2 cases (expect 200)..."

case1_out="/tmp/contract_case1_${RUN_ID}.json"
case2_out="/tmp/contract_case2_${RUN_ID}.json"

CODE1="$(curl -sS -o "${case1_out}" -w "%{http_code}" \
  -X POST "${API}/cases" -H "Content-Type: application/json" -d "$(mk_payload 1)")"
if [ "${CODE1}" != "200" ]; then
  echo "[contract] FAIL: expected 200 on case1, got ${CODE1}"
  cat "${case1_out}" || true
  echo "[contract] tail log:"
  tail -n 120 "${LOG}" || true
  exit 1
fi
ID1="$(jq -r '.id' < "${case1_out}")"

CODE2="$(curl -sS -o "${case2_out}" -w "%{http_code}" \
  -X POST "${API}/cases" -H "Content-Type: application/json" -d "$(mk_payload 2)")"
if [ "${CODE2}" != "200" ]; then
  echo "[contract] FAIL: expected 200 on case2, got ${CODE2}"
  cat "${case2_out}" || true
  echo "[contract] tail log:"
  tail -n 120 "${LOG}" || true
  exit 1
fi
ID2="$(jq -r '.id' < "${case2_out}")"

echo "[contract] ids: ${ID1}, ${ID2}"

echo "[contract] create 3rd case (expect 402)..."
CODE3="$(curl -sS -o /tmp/contract_case3_${RUN_ID}.json -w "%{http_code}" \
  -X POST "${API}/cases" -H "Content-Type: application/json" -d "$(mk_payload 3)")"
if [ "${CODE3}" != "402" ]; then
  echo "[contract] FAIL: expected 402 on 3rd case, got ${CODE3}"
  cat /tmp/contract_case3_${RUN_ID}.json || true
  exit 1
fi

echo "[contract] executive-pdf for case1 (expect 200)..."
CODE_PDF1="$(curl -sS -o /dev/null -w "%{http_code}" "${API}/cases/${ID1}/executive-pdf")"
if [ "${CODE_PDF1}" != "200" ]; then
  echo "[contract] FAIL: expected 200 on executive-pdf case1, got ${CODE_PDF1}"
  tail -n 80 "${LOG}" || true
  exit 1
fi

echo "[contract] executive-pdf for case2 (expect 402 due AI limit)..."
CODE_PDF2="$(curl -sS -o /dev/null -w "%{http_code}" "${API}/cases/${ID2}/executive-pdf")"
if [ "${CODE_PDF2}" != "402" ]; then
  echo "[contract] FAIL: expected 402 on executive-pdf case2, got ${CODE_PDF2}"
  tail -n 80 "${LOG}" || true
  exit 1
fi

echo "[contract] usage summary v2 checks..."
S="$(curl -fsS "${API}/usage/summary-v2")"

# Assertions
jq -e '.limits.cases_per_month == 2' >/dev/null <<<"${S}"
jq -e '.limits.ai_analyses_per_month == 1' >/dev/null <<<"${S}"
jq -e '.used.cases_created == 2' >/dev/null <<<"${S}"
jq -e '.used.ai_analyses_generated == 1' >/dev/null <<<"${S}"
jq -e '.remaining.cases == 0' >/dev/null <<<"${S}"
jq -e '.remaining.ai_analyses == 0' >/dev/null <<<"${S}"

echo "[contract] ✅ PASS (cases+AI limits enforced, summary ok)"
