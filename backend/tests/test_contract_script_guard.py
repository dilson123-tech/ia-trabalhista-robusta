"""Barreira do script destrutivo de contrato: nada é executado fora de teste isolado."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "contract_saas_limits.sh"
OK_URL = "postgresql+psycopg2://u:p@127.0.0.1:55433/contract_test"


def _fake(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/usr/bin/env bash\n{body}\n")
    path.chmod(0o755)


@pytest.fixture
def sandbox(tmp_path):
    """psql, curl, docker e python falsos: registram a chamada e não tocam em nada."""
    calls = tmp_path / "calls"
    env_dump = tmp_path / "backend_env"
    bindir = tmp_path / "bin"
    _fake(bindir / "psql", f'echo psql >> "{calls}"; echo 0')
    _fake(bindir / "docker", f'echo docker >> "{calls}"')
    # porta livre até o backend falso subir
    _fake(bindir / "curl", f'echo curl >> "{calls}"; [ -f "{env_dump}" ] || [ -f "{tmp_path}/busy" ]')
    venv = tmp_path / "venv"
    _fake(venv / "bin" / "python", f'env > "{env_dump}.tmp"; mv "{env_dump}.tmp" "{env_dump}"; echo python >> "{calls}"')
    # PATH herdado só para utilitários do sistema; os falsos têm prioridade
    base = {"PATH": f"{bindir}:{os.environ['PATH']}", "CONTRACT_VENV": str(venv)}
    return tmp_path, base


def _run(env, *args):
    return subprocess.run(["bash", str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60)


def _calls(tmp_path):
    path = tmp_path / "calls"
    return path.read_text().split() if path.exists() else []


@pytest.mark.parametrize("url", [
    OK_URL,
    "postgresql://u:p@localhost:5432/ia_trab_contract_test",
])
def test_guard_accepts_local_test_database(sandbox, url):
    tmp_path, base = sandbox
    result = _run({**base, "CONTRACT_ISOLATED_DB": "1", "DATABASE_URL": url}, "--check-guard")
    assert result.returncode == 0, result.stderr
    assert _calls(tmp_path) == []


@pytest.mark.parametrize("override", [
    {"CONTRACT_ISOLATED_DB": ""},
    {"DATABASE_URL": ""},
    {"APP_ENV": "production"},
    {"APP_ENV": "dev"},
    {"RAILWAY_ENVIRONMENT": "production"},
    {"PORT": "1; true"},
    {"DATABASE_URL": "postgresql://u:p@db.example.com:5432/contract_test"},
    {"DATABASE_URL": "postgresql://u:p@postgres.railway.internal:5432/railway"},
    {"DATABASE_URL": "postgresql://u:p@127.0.0.1:5432/ia_trabalhista"},
    {"DATABASE_URL": "postgresql://u:p@127.0.0.1:5432/railway"},
    {"DATABASE_URL": OK_URL + "?host=db.example.com"},
    {"DATABASE_URL": "postgresql://u:p@127.0.0.1:5432,db.example.com:5432/contract_test"},
    {"DATABASE_URL": "postgresql://u:p@127.0.0.1@db.example.com:5432/contract_test"},
    {"DATABASE_URL": "postgresql://127.0.0.1:5432/contract_test"},
    {"DATABASE_URL": "sqlite:////tmp/contract_test"},
])
def test_guard_refuses_and_runs_nothing(sandbox, override):
    tmp_path, base = sandbox
    env = {**base, "CONTRACT_ISOLATED_DB": "1", "DATABASE_URL": OK_URL, **override}
    result = _run(env)
    assert result.returncode == 3, (result.returncode, result.stdout, result.stderr)
    assert "REFUSED" in result.stderr
    assert "u:p@" not in result.stdout + result.stderr
    assert _calls(tmp_path) == []


def test_busy_port_is_refused_before_any_database_access(sandbox):
    tmp_path, base = sandbox
    (tmp_path / "busy").touch()
    result = _run({**base, "CONTRACT_ISOLATED_DB": "1", "DATABASE_URL": OK_URL})
    assert result.returncode == 3, result.stderr
    assert _calls(tmp_path) == ["curl"]


def test_database_with_other_tenants_is_refused_before_writing(sandbox):
    tmp_path, base = sandbox
    env = {**base, "CONTRACT_ISOLATED_DB": "1", "DATABASE_URL": OK_URL}
    _fake(tmp_path / "bin" / "psql", f'echo psql >> "{tmp_path}/calls"; echo 3')
    result = _run(env)
    assert result.returncode == 3, result.stderr
    assert _calls(tmp_path) == ["curl", "psql"]  # só a contagem; nenhuma escrita


def test_backend_gets_no_local_credentials(sandbox):
    tmp_path, base = sandbox
    leaked = {
        "LLM_API_KEY": "sentinel-llm",
        "ASAAS_API_KEY": "sentinel-asaas",
        "ADMIN_DATABASE_URL": "postgresql://sentinel-admin",
        "JWT_SECRET": "sentinel-jwt",
        "PGHOSTADDR": "sentinel-pghost",
    }
    _run({**base, **leaked, "CONTRACT_ISOLATED_DB": "1", "DATABASE_URL": OK_URL})
    dumped = (tmp_path / "backend_env").read_text()
    assert "sentinel" not in dumped
    assert "IA_TRAB_TEST_MODE=1\n" in dumped  # settings.py não carrega o .env da raiz
    assert "docker" not in _calls(tmp_path)
