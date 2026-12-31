#!/usr/bin/env bash
# Reproduz RED/GREEN dos 25 casos corretivos e o lint comparativo.
# Exporta os commits com `git archive` (sem .env, sem alterar worktrees ou o histórico).
# Requer: PostgreSQL efêmero de teste no ar (backend/tests/docker-compose.test-pg.yml).
#   PYTHON=/caminho/venv/bin/python NODE_MODULES=/caminho/frontend/node_modules \
#   bash docs/evidencias/B01-T03-R01/reproduzir.sh DIRETORIO_DE_SAIDA
set -euo pipefail

OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
REPO="$(git rev-parse --show-toplevel)"
PYTHON="${PYTHON:-${REPO}/.venv/bin/python}"
NODE_MODULES="${NODE_MODULES:-${REPO}/frontend/node_modules}"

RED_BASE=1260f9c          # código reprovado
FIXED=8c51628             # código corrigido (HEAD auditado no parecer R01)
LINT_BASE=7da2af0         # main
TESTS=tests/test_plan_contract_r01.py
PG_URL=postgresql+psycopg2://ia_trab_test_owner:ia_trab_test_owner_pass@127.0.0.1:55433/ia_trab_test

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

export_commit() {
  mkdir -p "${WORK}/$2"
  git -C "${REPO}" archive "$1" | tar -x -C "${WORK}/$2"
}

clean_log() { sed -E -e "s#${WORK}#<tmp>#g" -e "s#$(dirname "$(dirname "${PYTHON}")")#<venv>#g" -e "s#${HOME}#<home>#g" \
  -e 's/eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/<jwt-de-teste>/g' \
  -e 's/[[:space:]]+$//' | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}'; }

run_tests() {
  ( cd "${WORK}/$1/backend" &&
    env -i PATH="${PATH}" IA_TRAB_TEST_PG_OWNER_URL="${PG_URL}" \
      "${PYTHON}" -m pytest "${TESTS}" -v -rf -p no:cacheprovider -p no:warnings --tb=short 2>&1 ) | clean_log
}

export_commit "${RED_BASE}" red
export_commit "${FIXED}" green
# os testes corretivos (de FIXED) rodam contra o código reprovado
cp "${WORK}/green/backend/${TESTS}" "${WORK}/red/backend/${TESTS}"

run_tests red   > "${OUT}/red-1260f9c.txt"   || true
run_tests green > "${OUT}/green-8c51628.txt" || true

lint() {
  export_commit "$1" "lint-$1"
  ln -s "${NODE_MODULES}" "${WORK}/lint-$1/frontend/node_modules"
  ( cd "${WORK}/lint-$1/frontend" && npm run lint 2>&1 ) | sed "s#${WORK}/lint-$1#<repo>#g" | clean_log
}
lint "${LINT_BASE}" > "${OUT}/lint-7da2af0.txt" || true
lint "${FIXED}"     > "${OUT}/lint-8c51628.txt" || true

findings() { grep -v '^>' "${OUT}/lint-$1.txt" | sed -E 's/^ +[0-9]+:[0-9]+//'; }

{
  echo "RED   ${RED_BASE}: $(tail -n 1 "${OUT}/red-1260f9c.txt")"
  echo "GREEN ${FIXED}: $(tail -n 1 "${OUT}/green-8c51628.txt")"
  echo "lint  ${LINT_BASE}: $(grep -F 'problems' "${OUT}/lint-7da2af0.txt")"
  echo "lint  ${FIXED}: $(grep -F 'problems' "${OUT}/lint-8c51628.txt")"
  if diff <(findings "${LINT_BASE}") <(findings "${FIXED}") >/dev/null; then
    echo "lint: mesmos achados (desconsiderando linha e coluna)"
  else
    echo "lint: achados DIFERENTES"
  fi
  echo "ExpansionWorkspace.tsx (blob) ${LINT_BASE}: $(git -C "${REPO}" rev-parse "${LINT_BASE}:frontend/src/components/expansion/ExpansionWorkspace.tsx")"
  echo "ExpansionWorkspace.tsx (blob) ${FIXED}: $(git -C "${REPO}" rev-parse "${FIXED}:frontend/src/components/expansion/ExpansionWorkspace.tsx")"
} | tee "${OUT}/RESUMO.txt"

( cd "${OUT}" && sha256sum ./*.txt > SHA256SUMS )
