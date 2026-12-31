"""Correções B01-T03-R01: fail-closed, checkout, contadores, override e concorrência."""

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.core.security import issue_token, pwd_context
from app.core.settings import settings
from app.core.tenant import set_tenant_on_session
from app.main import app as fastapi_app
from app.models.billing_request import BillingRequest
from app.models.case import Case
from app.models.case_analysis import CaseAnalysis
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.models.tenant_member import TenantMember
from app.models.usage_counter import UsageCounter
from app.models.user import User
from tests.test_plan_contract import (  # noqa: F401  (fake_checkout é fixture)
    ADMIN,
    API,
    _add_user,
    _new_case,
    _tenant,
    fake_checkout,
)

BACKEND = Path(__file__).resolve().parents[1]


def _now():
    return datetime.now(timezone.utc)


def _summary(client, headers):
    return client.get(f"{API}/usage/summary-v2", headers=headers).json()


def _sub(db, tenant_id):
    return db.query(Subscription).filter(Subscription.tenant_id == tenant_id).one()


def _member(db, tenant_id, role):
    user = User(username=f"{role}{tenant_id}@x.test", password_hash=pwd_context.hash("senha-segura"), role=role, is_active=True)
    db.add(user)
    db.flush()
    db.add(TenantMember(tenant_id=tenant_id, user_id=user.id, role=role))
    db.commit()
    return {"Authorization": f"Bearer {issue_token(user.username, role, tenant_id)}"}


# --- R01-01: assinatura ausente ou trial sem expiração -------------------------

@pytest.mark.parametrize("case", ["missing", "trial_without_expiry"])
def test_no_valid_subscription_is_fail_closed(client, db_session, case):
    tenant, headers = _tenant(db_session)
    case_id = _new_case(client, headers, "S-1").json()["id"]
    other_id = _new_case(client, headers, "S-2").json()["id"]
    assert client.get(f"{API}/cases/{case_id}/analysis", headers=headers).status_code == 200

    sub = _sub(db_session, tenant.id)
    if case == "missing":
        db_session.delete(sub)
    else:
        sub.status, sub.expires_at = "trial", None
    db_session.commit()

    assert _new_case(client, headers, "S-3").status_code == 402
    assert _add_user(client, headers, "s@x.test").status_code == 402
    assert client.get(f"{API}/cases/{other_id}/analysis", headers=headers).status_code == 402
    assert client.get(f"{API}/cases", headers=headers).status_code == 200
    assert client.get(f"{API}/cases/{case_id}/executive-pdf", headers=headers).status_code == 200
    assert _summary(client, headers)["plan"]["status"] in ("missing", "expired")


def test_admin_cannot_register_trial_without_expiry(client, db_session, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")
    tenant, _ = _tenant(db_session)
    r = client.post(f"{API}/admin/tenants/{tenant.id}/subscription", headers=ADMIN, json={"plan_type": "basic", "status": "trial"})
    assert r.status_code == 422, r.text


# --- R01-02: checkout restrito ao administrador do próprio tenant ---------------

@pytest.mark.parametrize("role", ["advogado", "estagiario", "leitura"])
def test_checkout_refused_to_non_admin(client, db_session, fake_checkout, role):
    tenant, _ = _tenant(db_session, plan="pro")
    headers = _member(db_session, tenant.id, role)
    for target in ("pro", "office", "basic"):
        r = client.post(f"{API}/billing/plan-change", headers=headers, json={"requested_plan_type": target})
        assert r.status_code == 403, r.text
    assert db_session.query(BillingRequest).count() == 0


def test_checkout_only_for_own_tenant(client, db_session, fake_checkout):
    tenant_a, headers_a = _tenant(db_session, plan="pro", name="A")
    tenant_b, _ = _tenant(db_session, plan="basic", name="B")
    a_id, b_id = tenant_a.id, tenant_b.id

    admin_a = db_session.query(User).filter(User.username == f"admin{a_id}@x.test").one().username
    forged = {"Authorization": f"Bearer {issue_token(admin_a, 'admin', b_id)}"}
    assert client.post(f"{API}/billing/plan-change", headers=forged, json={"requested_plan_type": "office"}).status_code == 403
    assert db_session.query(BillingRequest).count() == 0

    r = client.post(f"{API}/billing/plan-change", headers=headers_a, json={"requested_plan_type": "office", "tenant_id": b_id})
    assert r.status_code == 200, r.text
    assert [b.tenant_id for b in db_session.query(BillingRequest).all()] == [a_id]


# --- R01-03: continuidade dos contadores ----------------------------------------

def _legacy_counter(db, tenant_id, ai, cases, updated_at=None):
    """Linha gravada pelo código anterior: chave = 1º dia do mês corrente."""
    row = UsageCounter(tenant_id=tenant_id, month=_now().date().replace(day=1), cases_created=cases, ai_analyses_generated=ai, updated_at=updated_at or _now())
    db.add(row)
    db.commit()
    return row.id


def test_calendar_month_usage_carries_into_current_cycle_once(client, db_session):
    tenant, headers = _tenant(db_session, plan="basic")
    legacy_id = _legacy_counter(db_session, tenant.id, ai=19, cases=4)

    before_first_write = _summary(client, headers)
    assert before_first_write["used"]["ai_analyses_generated"] == 19
    assert before_first_write["used"]["cases_created"] == 4

    first = _new_case(client, headers, "C-1").json()["id"]
    second = _new_case(client, headers, "C-2").json()["id"]
    assert client.get(f"{API}/cases/{first}/analysis", headers=headers).status_code == 200
    assert client.get(f"{API}/cases/{second}/analysis", headers=headers).status_code == 402

    used = _summary(client, headers)["used"]
    assert (used["ai_analyses_generated"], used["cases_created"]) == (20, 6)
    db_session.expire_all()
    legacy = db_session.get(UsageCounter, legacy_id)
    assert (legacy.ai_analyses_generated, legacy.cases_created) == (19, 4)
    assert db_session.query(UsageCounter).count() == 2


def test_usage_from_before_the_cycle_is_not_charged_again(client, db_session):
    tenant, headers = _tenant(db_session, plan="basic", expires_in=timedelta(days=30))  # ciclo começa agora
    _legacy_counter(db_session, tenant.id, ai=20, cases=1, updated_at=_now() - timedelta(minutes=5))
    assert _summary(client, headers)["used"]["ai_analyses_generated"] == 0


def test_changing_expiry_by_admin_does_not_reset_usage(client, db_session, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")
    tenant, headers = _tenant(db_session, plan="basic", expires_in=timedelta(days=20))
    case_id = _new_case(client, headers, "E-1").json()["id"]
    assert client.get(f"{API}/cases/{case_id}/analysis", headers=headers).status_code == 200

    body = {"plan_type": "basic", "status": "active", "expires_at": (_now() + timedelta(days=25)).isoformat()}
    assert client.post(f"{API}/admin/tenants/{tenant.id}/subscription", headers=ADMIN, json=body).status_code == 200
    assert _summary(client, headers)["used"]["ai_analyses_generated"] == 1


# --- R01-04: override somente em ambiente de teste -------------------------------

_PROBE = "import json; from app.core.plans import limits_for; print(json.dumps(limits_for('basic').active_cases_limit))"


@pytest.mark.parametrize(
    "extra,expected",
    [
        ({"APP_ENV": "production"}, 50),
        ({"APP_ENV": "staging"}, 50),
        ({"APP_ENV": "dev"}, 50),
        ({}, 50),
        ({"APP_ENV": "test", "RAILWAY_ENVIRONMENT": "production"}, 50),
        ({"APP_ENV": "test", "RAILWAY_PROJECT_ID": "x"}, 50),
        ({"APP_ENV": "test"}, 9999),
    ],
)
def test_override_only_applies_in_test_environment(extra, expected):
    env = {
        "PATH": os.environ["PATH"],
        "IA_TRAB_TEST_MODE": "1",
        "AUTH_ENABLED": "true",
        "AUTH_PROTECT_DOCS": "true",
        "JWT_SECRET": "probe-secret-not-real-000000000000000000",
        "DATABASE_URL": "postgresql+psycopg2://p:p@127.0.0.1:9/probe",
        "PLAN_LIMITS_TEST_OVERRIDE": "true",
        "PLAN_BASIC_ACTIVE_CASES_LIMIT": "9999",
        **extra,
    }
    out = subprocess.run([sys.executable, "-c", _PROBE], cwd=BACKEND, env=env, capture_output=True, text=True, check=True)
    assert json.loads(out.stdout.strip().splitlines()[-1]) == expected


# --- R01-05: concorrência e isolamento em PostgreSQL ------------------------------

@contextmanager
def _slow_after(fragment, seconds=0.4):
    """Alarga a janela entre a leitura e a escrita para expor corridas."""

    def _sleep(conn, cursor, statement, parameters, context, executemany):
        text_ = " ".join(statement.lower().split())
        if text_.startswith("select") and fragment in text_:
            time.sleep(seconds)

    event.listen(Engine, "after_cursor_execute", _sleep)
    try:
        yield
    finally:
        event.remove(Engine, "after_cursor_execute", _sleep)


def _parallel(*calls):
    def run(call):
        with TestClient(fastapi_app) as client:
            return call(client)

    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(run, calls))


def _pg_tenant(factory, plan="basic", expires_in=timedelta(days=20), cases=0):
    db = factory()
    tenant = Tenant(name=f"PG-{time.monotonic_ns()}", plan="basic")
    db.add(tenant)
    db.commit()
    tenant_id = tenant.id
    set_tenant_on_session(db, tenant_id)
    user = User(username=f"pg{tenant_id}@x.test", password_hash=pwd_context.hash("senha-segura"), role="admin", is_active=True)
    db.add(user)
    db.add(Subscription(tenant_id=tenant_id, plan_type=plan, status="active", case_limit=50, active=True, expires_at=_now() + expires_in))
    db.flush()
    db.add(TenantMember(tenant_id=tenant_id, user_id=user.id, role="admin"))
    case_ids = []
    for i in range(cases):
        case = Case(tenant_id=tenant_id, case_number=f"PG-{tenant_id}-{i}", title="Caso", description="Horas extras", status="draft")
        db.add(case)
        db.flush()
        case_ids.append(case.id)
    db.commit()
    headers = {"Authorization": f"Bearer {issue_token(user.username, 'admin', tenant_id)}"}
    db.close()
    return tenant_id, headers, case_ids


def _read(factory, tenant_id, model):
    db = factory()
    set_tenant_on_session(db, tenant_id)
    rows = db.query(model).filter(model.tenant_id == tenant_id).all()
    db.close()
    return rows


@pytest.mark.pg
def test_pg_concurrent_user_creation_respects_limit(pg_request_db):
    tenant_id, headers, _ = _pg_tenant(pg_request_db)
    with _slow_after("from users join tenant_members"):
        codes = _parallel(*[lambda c, n=n: _add_user(c, headers, f"race{n}-{tenant_id}@x.test").status_code for n in range(3)])
    assert sorted(codes) == [200, 402, 402]
    assert len(_read(pg_request_db, tenant_id, TenantMember)) == 2


@pytest.mark.pg
@pytest.mark.parametrize("already_used", [None, 19])
def test_pg_concurrent_analyses_respect_quota(pg_request_db, already_used):
    tenant_id, headers, case_ids = _pg_tenant(pg_request_db, cases=3)
    if already_used is not None:
        db = pg_request_db()
        set_tenant_on_session(db, tenant_id)
        db.add(UsageCounter(tenant_id=tenant_id, month=_now().date().replace(day=1), cases_created=0, ai_analyses_generated=already_used, updated_at=_now()))
        db.commit()
        db.close()
    with _slow_after("from usage_counters"):
        codes = _parallel(*[lambda c, i=i: c.get(f"{API}/cases/{i}/analysis", headers=headers).status_code for i in case_ids])
    expected = [200, 200, 200] if already_used is None else [200, 402, 402]
    assert sorted(codes) == expected
    counted = max(r.ai_analyses_generated for r in _read(pg_request_db, tenant_id, UsageCounter))
    assert counted == (3 if already_used is None else 20)
    assert len(_read(pg_request_db, tenant_id, CaseAnalysis)) == (3 if already_used is None else 1)


def _pg_billing(factory, tenant_id, plan="basic"):
    db = factory()
    set_tenant_on_session(db, tenant_id)
    billing = BillingRequest(tenant_id=tenant_id, requested_plan_type=plan, current_plan_type=plan, billing_reason="plan_renewal", amount_cents=24700, status="checkout_pending")
    db.add(billing)
    db.commit()
    billing_id = billing.id
    db.close()
    return billing_id


def _mark_paid(billing_id):
    return lambda c: c.patch(f"{API}/admin/billing-requests/{billing_id}/mark-paid", headers=ADMIN, json={}).status_code


def _webhook(billing_id):
    body = {"event": "PAYMENT_CONFIRMED", "payment": {"id": f"pay-{billing_id}", "status": "CONFIRMED", "externalReference": str(billing_id)}}
    return lambda c: c.post(f"{API}/webhooks/asaas", headers={"asaas-access-token": "token-de-teste"}, json=body).status_code


@pytest.mark.pg
@pytest.mark.parametrize(
    "second,same_billing,expected_days",
    [("mark_paid", False, 80), ("webhook", False, 80), ("mark_paid", True, 50), ("webhook", True, 50)],
)
def test_pg_concurrent_renewals(pg_request_db, monkeypatch, second, same_billing, expected_days):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")
    monkeypatch.setattr(settings, "ASAAS_WEBHOOK_TOKEN", "token-de-teste")
    tenant_id, _, _ = _pg_tenant(pg_request_db)
    first_id = _pg_billing(pg_request_db, tenant_id)
    second_id = first_id if same_billing else _pg_billing(pg_request_db, tenant_id)
    other = _mark_paid if second == "mark_paid" else _webhook

    with _slow_after("from subscriptions"):
        codes = _parallel(_mark_paid(first_id), other(second_id))

    assert all(code in (200, 409) for code in codes), codes
    [sub] = _read(pg_request_db, tenant_id, Subscription)
    remaining = sub.expires_at - _now()
    assert timedelta(days=expected_days - 1) < remaining <= timedelta(days=expected_days), remaining


@pytest.mark.pg
def test_pg_tenant_isolation_of_limits_usage_and_billing(pg_request_db, fake_checkout):
    a_id, a_headers, a_cases = _pg_tenant(pg_request_db, cases=1)
    b_id, b_headers, b_cases = _pg_tenant(pg_request_db, cases=1)

    with TestClient(fastapi_app) as client:
        assert _add_user(client, a_headers, f"a2-{a_id}@x.test").status_code == 200
        assert _add_user(client, a_headers, f"a3-{a_id}@x.test").status_code == 402
        assert client.get(f"{API}/cases/{a_cases[0]}/analysis", headers=a_headers).status_code == 200

        b = _summary(client, b_headers)
        assert (b["used"]["users"], b["used"]["ai_analyses_generated"]) == (1, 0)
        assert _add_user(client, b_headers, f"b2-{b_id}@x.test").status_code == 200
        assert client.get(f"{API}/cases/{a_cases[0]}/analysis", headers=b_headers).status_code == 404

        r = client.post(f"{API}/billing/plan-change", headers=a_headers, json={"requested_plan_type": "basic", "tenant_id": b_id})
        assert r.status_code == 200, r.text

    assert len(_read(pg_request_db, a_id, BillingRequest)) == 1
    assert _read(pg_request_db, b_id, BillingRequest) == []
    assert _read(pg_request_db, b_id, UsageCounter) == []
