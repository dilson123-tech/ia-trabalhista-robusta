# Procedimento de DICO — autorizar a revisão B01-T03-R01-AUD

Executar pessoalmente, em um terminal seu, fora de sessão de agente.

## 0. Antes: o limite do sandbox

No codex-cli 0.180.0, o sandbox bloqueia socket e PostgreSQL. O Codex só
executa os testes da barreira (20) e os de override (7). Os demais você executa
no passo 3 e o Codex confere. Se a coordenação exigir que o próprio Codex rode
tudo, este procedimento não serve: isso pediria permissão adicional.

## 1. Conferir a publicação

A preparação foi publicada no PR #332. Conferir os cinco checks verdes:

```bash
cd ~/projetos/ia_trabalhista_robusta
git pull --ff-only
gh pr checks 332
```

## 2. Autorizar a missão

Ler a missão inteira. Depois:

```bash
sed -i "s/^Commit auditado: .*/Commit auditado: $(git rev-parse HEAD)/" docs/missoes/B01-T03-R01-AUD/MISSION.md
nano docs/missoes/B01-T03-R01-AUD/MISSION.md
```

No editor, preencher você mesmo a seção 12: `Status: AUTORIZADA`,
`Autorizada por: DICO`, a data e, em `Evidência`, a sua frase de autorização.
Se não concordar, não preencha. Então:

```bash
git add docs/missoes/B01-T03-R01-AUD/MISSION.md
git commit -m "docs: authorize B01-T03-R01 independent review"
git push
```

## 3. Preparar o ambiente isolado e executar os testes

```bash
git clone --no-hardlinks --branch feat/b01-t03-planos-comerciais ~/projetos/ia_trabalhista_robusta ~/revisao-b01-t03
cd ~/revisao-b01-t03
git show origin/feat/b01-t03-planos-comerciais:docs/missoes/B01-T03-R01-AUD/MISSION.md > ~/MISSION-B01-T03-R01-AUD.md
git checkout --detach $(sed -n 's/^Commit auditado: //p' ~/MISSION-B01-T03-R01-AUD.md)
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend ci
docker compose -f backend/tests/docker-compose.test-pg.yml up -d --wait
mkdir -p ~/r01-execucao
env -i PATH="$PATH" IA_TRAB_TEST_PG_OWNER_URL=postgresql+psycopg2://ia_trab_test_owner:ia_trab_test_owner_pass@127.0.0.1:55433/ia_trab_test .venv/bin/python -m pytest backend/tests -q > ~/r01-execucao/suite.txt 2>&1
env -i PATH="$PATH" HOME="$HOME" PYTHON="$PWD/.venv/bin/python" NODE_MODULES="$PWD/frontend/node_modules" bash docs/evidencias/B01-T03-R01/reproduzir.sh ~/r01-execucao/red-green
npm --prefix frontend test > ~/r01-execucao/frontend-test.txt 2>&1
npm --prefix frontend run build > ~/r01-execucao/frontend-build.txt 2>&1
docker exec ia_trab_pytest_pg16 psql -U ia_trab_test_owner -d ia_trab_test -c 'CREATE DATABASE ia_trab_contract_test'
URL=postgresql+psycopg2://ia_trab_test_owner:ia_trab_test_owner_pass@127.0.0.1:55433/ia_trab_contract_test
(cd backend && env -i PATH="$PATH" IA_TRAB_TEST_MODE=1 JWT_SECRET=synthetic-secret-for-migration-only-000000 DATABASE_URL=$URL ../.venv/bin/python -m alembic upgrade head)
env -i PATH="$PATH" CONTRACT_ISOLATED_DB=1 DATABASE_URL=$URL bash backend/scripts/contract_saas_limits.sh > ~/r01-execucao/contrato.txt 2>&1
(cd ~/r01-execucao && sha256sum *.txt red-green/*.txt > SHA256SUMS)
docker compose -f backend/tests/docker-compose.test-pg.yml down -v
git status --short
ls -a | grep '^\.env'
```

Esperado: `git status` vazio, apenas `.env.example`, `red-green/RESUMO.txt` com
18 falhas/7 sucessos em `1260f9c` e 25 sucessos no código corrigido, e
`contrato.txt` terminando em PASS. Guardar as saídas como vieram, mesmo se
algo falhar.

## 4. Iniciar o Codex e confirmar

```bash
env -i HOME="$HOME" PATH="$PATH" TERM="$TERM" LANG="$LANG" codex -C ~/revisao-b01-t03 -s workspace-write -a never
```

Digitar no Codex, trocando `<SHA>` pelo commit auditado:

> AUTORIZADO — EXECUTEM. Missão B01-T03-R01-AUD, commit <SHA>. Leia
> ~/MISSION-B01-T03-R01-AUD.md e cumpra o preflight antes de qualquer teste.

`-a never` impede o Codex de pedir permissões fora do sandbox. Manter assim.

## 5. Encerrar

Guardar o parecer e enviá-lo à coordenação junto com `~/r01-execucao/`.
