"""Contrato comercial dos planos (DECISIONS.md, PROD-004 / ARCH-002)."""

import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.api.v1.routes import admin as admin_routes
from app.core import plans
from app.core.plans import PlanType, limits_for
from app.core.security import issue_token, pwd_context, require_auth
from app.core.settings import settings
from app.main import app as fastapi_app
from app.models.billing_request import BillingRequest
from app.models.case_analysis import CaseAnalysis
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.models.tenant_member import TenantMember
from app.models.usage_counter import UsageCounter
from app.models.user import User
from app.services.payment_checkout import CheckoutSession
from app.services.plan_enforcement import current_cycle_start, next_expiration

API = "/api/v1"
ADMIN = {"X-Admin-Key": "test-admin-key"}


def _now():
    return datetime.now(timezone.utc)


def _tenant(db, plan="basic", status="active", expires_in=timedelta(days=20), name="Contrato"):
    tenant = Tenant(name=f"{name}-{plan}-{status}", plan="basic")
    db.add(tenant)
    db.flush()
    db.add(
        Subscription(
            tenant_id=tenant.id,
            plan_type=plan,
            status=status,
            case_limit=10,
            active=status != "canceled",
            expires_at=_now() + expires_in,
        )
    )
    user = User(username=f"admin{tenant.id}@x.test", password_hash=pwd_context.hash("senha-antiga"), role="admin", is_active=True)
    db.add(user)
    db.flush()
    db.add(TenantMember(tenant_id=tenant.id, user_id=user.id, role="admin"))
    db.commit()
    token = issue_token(user.username, "admin", tenant.id)
    return tenant, {"Authorization": f"Bearer {token}"}


def _expire(db, tenant_id, status=None):
    sub = db.query(Subscription).filter(Subscription.tenant_id == tenant_id).one()
    if status == "canceled":
        sub.status, sub.active = "canceled", False
    else:
        sub.expires_at = _now() - timedelta(minutes=1)
    db.commit()


def _add_user(client, headers, name):
    return client.post(f"{API}/auth/users", headers=headers, json={"username": name, "password": "senha-segura", "role": "advogado"})


def _new_case(client, headers, number):
    return client.post(f"{API}/cases", headers=headers, json={"case_number": number, "title": "Caso", "description": "Horas extras sem pagamento", "status": "draft"})


# --- fonte única -------------------------------------------------------------

def test_approved_contract_values():
    got = {
        p["type"]: (p["price_cents"], p["users"], p["active_cases"], p["case_records"], p["ai_analyses_per_cycle"])
        for p in plans.plan_catalog()
    }
    assert got == {
        "basic": (24700, 2, 50, 200, 20),
        "pro": (49700, 5, 200, 1000, 100),
        "office": (109700, 10, 1000, 10000, 500),
    }
    assert admin_routes.PLAN_MONTHLY_PRICES_CENTS == {"basic": 24700, "pro": 49700, "office": 109700}
    assert plans.TRIAL_DAYS == 7


def test_environment_cannot_change_contract_without_test_flag(monkeypatch):
    monkeypatch.setattr(settings, "PLAN_BASIC_ACTIVE_CASES_LIMIT", 9999)
    approved = plans._APPROVED[PlanType.basic]

    monkeypatch.setattr(settings, "PLAN_LIMITS_TEST_OVERRIDE", False)
    assert plans._with_test_overrides(PlanType.basic, approved) == approved

    monkeypatch.setattr(settings, "PLAN_LIMITS_TEST_OVERRIDE", True)
    monkeypatch.setattr(settings, "APP_ENV", "test")
    for name in [n for n in os.environ if n.upper().startswith("RAILWAY_")]:
        monkeypatch.delenv(name)
    assert plans._with_test_overrides(PlanType.basic, approved).active_cases_limit == 9999


def test_usage_summary_exposes_catalog_and_users(client, db_session):
    _, headers = _tenant(db_session, plan="pro")
    data = client.get(f"{API}/usage/summary-v2", headers=headers).json()
    assert [p["type"] for p in data["catalog"]] == ["basic", "pro", "office"]
    assert (data["limits"]["users"], data["used"]["users"], data["remaining"]["users"]) == (5, 1, 4)


# --- limite de usuários -------------------------------------------------------

@pytest.mark.parametrize("plan", ["basic", "pro", "office"])
def test_user_limit_enforced_on_create_and_reactivate(client, db_session, plan):
    _, headers = _tenant(db_session, plan=plan)
    limit = limits_for(plan).users_limit

    for i in range(limit - 1):
        assert _add_user(client, headers, f"{plan}{i}@x.test").status_code == 200
    blocked = _add_user(client, headers, f"{plan}-extra@x.test")
    assert blocked.status_code == 402
    assert "usuários" in blocked.json()["detail"]
    assert db_session.query(User).filter(User.username == f"{plan}-extra@x.test").count() == 0

    victim = db_session.query(User).filter(User.username == f"{plan}0@x.test").one().id
    assert client.patch(f"{API}/auth/users/{victim}/deactivate", headers=headers).status_code == 200
    assert _add_user(client, headers, f"{plan}-extra@x.test").status_code == 200
    assert client.patch(f"{API}/auth/users/{victim}/activate", headers=headers).status_code == 402


# --- trial ---------------------------------------------------------------------

def test_assisted_onboarding_trial_is_seven_days(client, db_session, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")
    body = {"tenant_name": "Escritorio Trial", "username": "trial@x.test", "password": "senha-segura"}

    assert client.post(f"{API}/admin/onboarding/bootstrap", headers=ADMIN, json={**body, "trial_days": 30}).status_code == 422
    assert client.post(f"{API}/admin/onboarding/bootstrap", headers=ADMIN, json=body).status_code == 200

    sub = db_session.query(Subscription).one()
    expires = sub.expires_at.replace(tzinfo=timezone.utc)
    assert timedelta(days=6, hours=23) < expires - _now() <= timedelta(days=7)


def test_auto_provision_trial_is_seven_days(client, db_session, monkeypatch):
    monkeypatch.setattr(settings, "ALLOW_SEED_ADMIN", True)
    monkeypatch.setattr(settings, "ADMIN_SEED_TOKEN", "seed-teste")

    r = client.post(f"{API}/auth/seed-admin", headers={"X-Seed-Token": "seed-teste"}, json={"username": "seed@x.test", "password": "senha-segura", "role": "admin"})
    assert r.status_code == 200, r.text

    expires = db_session.query(Subscription).one().expires_at.replace(tzinfo=timezone.utc)
    assert timedelta(days=6, hours=23) < expires - _now() <= timedelta(days=7)


# --- assinatura vencida ou cancelada -------------------------------------------

@pytest.mark.parametrize("how", ["expired", "canceled"])
def test_not_operational_blocks_writes_and_keeps_reads_and_exports(client, db_session, how):
    tenant, headers = _tenant(db_session, plan="pro")
    case_id = _new_case(client, headers, "V-1").json()["id"]
    other_id = _new_case(client, headers, "V-2").json()["id"]
    assert client.get(f"{API}/cases/{case_id}/analysis", headers=headers).status_code == 200
    _expire(db_session, tenant.id, how)

    def snapshot():
        db_session.expire_all()
        row = db_session.query(CaseAnalysis).one()
        return row.id, row.summary, row.analysis, row.executive_data, db_session.query(UsageCounter).one().ai_analyses_generated

    before = snapshot()

    # novas operações
    assert _new_case(client, headers, "V-3").status_code == 402
    assert client.patch(f"{API}/cases/{case_id}", headers=headers, json={"title": "Outro"}).status_code in (402, 405)
    assert _add_user(client, headers, "novo@x.test").status_code == 402
    assert client.get(f"{API}/cases/{case_id}/analysis?force=true", headers=headers).status_code == 402
    assert client.get(f"{API}/cases/{other_id}/analysis", headers=headers).status_code == 402
    assert client.get(f"{API}/cases/{other_id}/executive-pdf", headers=headers).status_code == 402

    # consulta e exportação, sem gravação
    assert client.get(f"{API}/cases", headers=headers).status_code == 200
    for path in ("", "/analysis", "/report", "/executive-summary", "/executive-report", "/executive-pdf"):
        assert client.get(f"{API}/cases/{case_id}{path}", headers=headers).status_code == 200, path
    assert snapshot() == before

    status = client.get(f"{API}/usage/summary-v2", headers=headers).json()["plan"]
    assert status == {"type": "pro", "status": how}

    # proteção da conta continua disponível
    password = {"old_password": "senha-antiga", "new_password": "senha-nova-123"}
    assert client.post(f"{API}/auth/me/password", headers=headers, json=password).status_code == 200


def test_every_tenant_write_route_is_covered_by_the_auth_guard():
    def uses_auth(dependant):
        return dependant.call is require_auth or any(uses_auth(d) for d in dependant.dependencies)

    unguarded = {
        route.path
        for route in fastapi_app.routes
        if isinstance(route, APIRoute)
        and route.methods - {"GET", "HEAD", "OPTIONS"}
        and not uses_auth(route.dependant)
    }
    # rotas sem sessão de tenant: login, break-glass, webhook e operação administrativa
    assert {p for p in unguarded if not p.startswith(f"{API}/admin/")} == {
        f"{API}/auth/login",
        f"{API}/auth/seed-admin",
        f"{API}/webhooks/asaas",
    }


# --- renovação ------------------------------------------------------------------

@pytest.fixture()
def fake_checkout(monkeypatch):
    """Nenhuma chamada externa: substitui o provedor de pagamento."""

    def _create(**kwargs):
        return CheckoutSession(provider="asaas", provider_reference=f"fake-{kwargs['billing_request_id']}", checkout_url="https://example.test/pay", expires_at=None, raw_payload={})

    monkeypatch.setattr(admin_routes, "create_checkout_session", _create)
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")


def test_expired_client_renews_by_self_service(client, db_session, fake_checkout):
    tenant, headers = _tenant(db_session, plan="pro", expires_in=timedelta(days=-2))
    tenant_id = tenant.id

    r = client.post(f"{API}/billing/plan-change", headers=headers, json={"requested_plan_type": "pro"})
    assert r.status_code == 200, r.text
    billing = db_session.query(BillingRequest).one()
    assert (billing.billing_reason, billing.amount_cents, billing.status) == ("plan_renewal", 49700, "checkout_pending")
    billing_id = billing.id

    # ainda bloqueado até o pagamento
    assert _new_case(client, headers, "R-1").status_code == 402

    paid = client.patch(f"{API}/admin/billing-requests/{billing_id}/mark-paid", headers=ADMIN, json={})
    assert paid.status_code == 200, paid.text
    assert _new_case(client, headers, "R-1").status_code == 200

    expires = db_session.query(Subscription).filter(Subscription.tenant_id == tenant_id).one().expires_at
    assert timedelta(days=29, hours=23) < expires.replace(tzinfo=timezone.utc) - _now() <= timedelta(days=30)

    # repetir a baixa não acumula outro ciclo
    again = client.patch(f"{API}/admin/billing-requests/{billing_id}/mark-paid", headers=ADMIN, json={})
    assert again.status_code == 409


def test_downgrade_refused_while_users_exceed_target_limit(client, db_session, fake_checkout):
    _, headers = _tenant(db_session, plan="pro")
    for i in range(2):
        assert _add_user(client, headers, f"d{i}@x.test").status_code == 200

    r = client.post(f"{API}/billing/plan-change", headers=headers, json={"requested_plan_type": "basic"})
    assert r.status_code == 422
    assert db_session.query(BillingRequest).count() == 0


def test_early_renewal_preserves_remaining_days():
    paid_at = _now()
    sub = Subscription(plan_type="pro", status="active", active=True, expires_at=paid_at + timedelta(days=10))
    assert next_expiration(sub, "pro", paid_at) == paid_at + timedelta(days=40)
    assert next_expiration(sub, "office", paid_at) == paid_at + timedelta(days=30)
    sub.status = "trial"
    assert next_expiration(sub, "pro", paid_at) == paid_at + timedelta(days=30)


# --- cota de IA por ciclo --------------------------------------------------------

def test_ai_quota_follows_subscription_cycle_not_calendar_month(client, db_session):
    tenant, _ = _tenant(db_session, plan="basic", expires_in=timedelta(days=10))
    sub = db_session.query(Subscription).filter(Subscription.tenant_id == tenant.id).one()
    expires = datetime(2026, 3, 20, 12, tzinfo=timezone.utc)
    sub.expires_at = expires
    db_session.commit()

    def start(now):
        return current_cycle_start(db_session, tenant.id, now).isoformat()

    # ciclo 18/02–20/03: a virada do mês não zera
    assert start(datetime(2026, 2, 28, tzinfo=timezone.utc)) == "2026-02-18"
    assert start(datetime(2026, 3, 2, tzinfo=timezone.utc)) == "2026-02-18"

    # renovação antecipada estende o vencimento e mantém o ciclo em curso
    sub.expires_at = expires + timedelta(days=30)
    db_session.commit()
    assert start(datetime(2026, 3, 2, tzinfo=timezone.utc)) == "2026-02-18"
    assert start(datetime(2026, 3, 21, tzinfo=timezone.utc)) == "2026-03-20"


def test_ai_quota_blocks_at_limit_and_resets_on_new_cycle(client, db_session):
    tenant, headers = _tenant(db_session, plan="basic")
    case_id = _new_case(client, headers, "Q-1").json()["id"]
    db_session.add(UsageCounter(tenant_id=tenant.id, month=current_cycle_start(db_session, tenant.id) - timedelta(days=30), cases_created=0, ai_analyses_generated=20))
    db_session.commit()

    # consumo do ciclo anterior não conta
    assert client.get(f"{API}/cases/{case_id}/analysis", headers=headers).status_code == 200

    counter = db_session.query(UsageCounter).filter(UsageCounter.month == current_cycle_start(db_session, tenant.id)).one()
    counter.ai_analyses_generated = 20
    db_session.commit()

    # no teto, regenerar é recusado sem apagar a análise existente
    assert client.get(f"{API}/cases/{case_id}/analysis?force=true", headers=headers).status_code == 402
    assert db_session.query(CaseAnalysis).count() == 1


# --- PostgreSQL com RLS -----------------------------------------------------------

@pytest.mark.pg
def test_user_limit_and_expiry_under_rls(pg_request_db):
    db = pg_request_db()
    tenant = Tenant(name="RLS contrato", plan="basic")
    db.add(tenant)
    db.commit()
    from app.core.tenant import set_tenant_on_session

    set_tenant_on_session(db, tenant.id)
    user = User(username="rls@x.test", password_hash=pwd_context.hash("senha-segura"), role="admin", is_active=True)
    db.add(user)
    db.add(Subscription(tenant_id=tenant.id, plan_type="basic", status="active", case_limit=50, active=True, expires_at=_now() + timedelta(days=5)))
    db.flush()
    db.add(TenantMember(tenant_id=tenant.id, user_id=user.id, role="admin"))
    db.commit()
    headers = {"Authorization": f"Bearer {issue_token(user.username, 'admin', tenant.id)}"}

    with TestClient(fastapi_app) as client:
        assert _add_user(client, headers, "rls2@x.test").status_code == 200
        assert _add_user(client, headers, "rls3@x.test").status_code == 402
        assert _new_case(client, headers, "P-1").status_code == 200

        set_tenant_on_session(db, tenant.id)
        sub = db.query(Subscription).filter(Subscription.tenant_id == tenant.id).one()
        sub.expires_at = _now() - timedelta(minutes=1)
        db.commit()

        assert _new_case(client, headers, "P-2").status_code == 402
        assert client.get(f"{API}/cases", headers=headers).status_code == 200
    db.close()
