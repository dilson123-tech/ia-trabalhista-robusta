from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from math import ceil

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.plans import BILLING_CYCLE_DAYS, PlanType, limits_for
from app.models.case import Case
from app.models.subscription import Subscription
from app.models.tenant import Tenant
from app.models.tenant_member import TenantMember
from app.models.usage_counter import UsageCounter
from app.models.user import User


NON_OPERATIONAL_STATUSES = ("expired", "canceled", "missing")

SUBSCRIPTION_BLOCKED_DETAIL = (
    "Assinatura ausente, vencida ou cancelada. Consulta e exportação seguem disponíveis; "
    "renove o plano para realizar novas operações."
)


class PlanAction:
    CASE_CREATE = "cases.create"
    CASE_RESTORE = "cases.restore"
    AI_ANALYSIS_CREATE = "case_analyses.create"


@dataclass(frozen=True)
class EffectivePlan:
    plan_type: PlanType
    status: str  # active/trial (banco) ou expired/canceled/missing (não operacional)

    @property
    def operational(self) -> bool:
        return self.status not in NON_OPERATIONAL_STATUSES


@dataclass(frozen=True)
class CaseCapacitySummary:
    active_cases: int
    archived_cases: int
    case_records: int
    active_cases_limit: int
    case_records_limit: int
    remaining_active_cases: int
    remaining_case_records: int


def _aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _subscription_for(db: Session, tenant_id: int) -> Subscription | None:
    return (
        db.query(Subscription)
        .filter(Subscription.tenant_id == tenant_id)
        .one_or_none()
    )


def get_effective_plan(db: Session, tenant_id: int) -> EffectivePlan:
    now = datetime.now(timezone.utc)
    sub = _subscription_for(db, tenant_id)

    if not sub:
        return EffectivePlan(plan_type=PlanType.basic, status="missing")

    try:
        pt = PlanType(sub.plan_type)
    except Exception:
        pt = PlanType.basic

    if sub.status == "canceled" or sub.active is False:
        return EffectivePlan(plan_type=pt, status="canceled")

    exp = _aware(sub.expires_at)
    if exp is None and sub.status == "trial":
        return EffectivePlan(plan_type=pt, status="expired")  # trial exige expiração definida
    if exp is not None and exp <= now:
        return EffectivePlan(plan_type=pt, status="expired")

    return EffectivePlan(plan_type=pt, status=sub.status)


def ensure_subscription_operational(db: Session, tenant_id: int) -> None:
    if not get_effective_plan(db, tenant_id).operational:
        raise HTTPException(status_code=402, detail=SUBSCRIPTION_BLOCKED_DETAIL)


def _cycle_start_at(sub: Subscription, now: datetime) -> datetime | None:
    anchor = _aware(sub.expires_at or sub.created_at)
    if anchor is None:
        return None
    cycle = timedelta(days=BILLING_CYCLE_DAYS)
    if sub.expires_at is not None and anchor <= now:
        return anchor - cycle  # vencida: último ciclo pago
    return anchor - ceil((anchor - now) / cycle) * cycle


def current_cycle_start(db: Session, tenant_id: int, now: datetime | None = None) -> date:
    """
    Chave do ciclo vigente em usage_counters (coluna legada `month`).

    A grade de 30 dias é ancorada no vencimento (ou na criação, se não houver
    vencimento): renovar antecipadamente não zera a cota do ciclo em curso.
    Chaves de ciclo nunca caem no dia 1º, que identifica as linhas gravadas por
    mês-calendário (um ciclo iniciado no dia 1º usa o dia 2). Sem assinatura,
    devolve o mês-calendário, apenas para consulta.
    """
    now = now or datetime.now(timezone.utc)
    sub = _subscription_for(db, tenant_id)
    start = _cycle_start_at(sub, now) if sub else None
    if start is None:
        return now.date().replace(day=1)
    key = start.date()
    return key + timedelta(days=1) if key.day == 1 else key


def _counter(db: Session, tenant_id: int, key: date):
    return db.query(UsageCounter).filter(UsageCounter.tenant_id == tenant_id, UsageCounter.month == key)


def _carried_from_calendar_month(db: Session, tenant_id: int) -> tuple[int, int]:
    """
    Transição única do mês-calendário para o ciclo: enquanto o tenant não tem
    nenhuma linha de ciclo, o contador do mês corrente segue valendo, desde que
    tenha sido usado dentro do ciclo vigente.
    """
    now = datetime.now(timezone.utc)
    sub = _subscription_for(db, tenant_id)
    start = _cycle_start_at(sub, now) if sub else None
    if start is None:
        return 0, 0
    keys = db.query(UsageCounter.month).filter(UsageCounter.tenant_id == tenant_id).all()
    if any(row.month.day != 1 for row in keys):
        return 0, 0
    legacy = _counter(db, tenant_id, now.date().replace(day=1)).one_or_none()
    if legacy is None or _aware(legacy.updated_at) < start:
        return 0, 0
    return legacy.cases_created, legacy.ai_analyses_generated


def read_usage(db: Session, tenant_id: int) -> tuple[int, int]:
    """(casos criados, análises de IA) do ciclo vigente, sem gravar."""
    row = _counter(db, tenant_id, current_cycle_start(db, tenant_id)).one_or_none()
    if row is not None:
        return row.cases_created, row.ai_analyses_generated
    return _carried_from_calendar_month(db, tenant_id)


def keep_usage_after_date_change(db: Session, tenant_id: int, previous_key: date, usage: tuple[int, int]) -> None:
    """Ajuste administrativo de vencimento desloca a grade: o consumo acompanha."""
    db.flush()
    if current_cycle_start(db, tenant_id) == previous_key:
        return
    row = _get_or_create_counter_locked(db, tenant_id, current_cycle_start(db, tenant_id))
    row.cases_created = max(row.cases_created, usage[0])
    row.ai_analyses_generated = max(row.ai_analyses_generated, usage[1])


def lock_tenant(db: Session, tenant_id: int) -> None:
    """Serializa, até o commit, operações concorrentes de assinatura e usuários."""
    db.query(Tenant.id).filter(Tenant.id == tenant_id).with_for_update(key_share=True).one_or_none()


def next_expiration(sub: Subscription | None, plan_type: str, paid_at: datetime) -> datetime:
    """Novo vencimento após pagamento: renovação antecipada preserva os dias restantes."""
    base = paid_at
    if sub is not None and sub.status == "active" and sub.active and sub.plan_type == plan_type:
        current = _aware(sub.expires_at)
        if current is not None and current > paid_at:
            base = current
    return base + timedelta(days=BILLING_CYCLE_DAYS)


def count_active_users(db: Session, tenant_id: int) -> int:
    return (
        db.query(User.id)
        .join(TenantMember, TenantMember.user_id == User.id)
        .filter(TenantMember.tenant_id == tenant_id, User.is_active.is_(True))
        .count()
    )


def enforce_user_limit(db: Session, tenant_id: int) -> None:
    """Chamar antes de criar ou reativar um usuário, na mesma transação."""
    lock_tenant(db, tenant_id)
    limit = limits_for(get_effective_plan(db, tenant_id).plan_type).users_limit
    if count_active_users(db, tenant_id) >= limit:
        raise HTTPException(
            status_code=402,
            detail=f"Limite de {limit} usuários do plano atingido. Desative um usuário ou faça upgrade.",
        )


def _get_or_create_counter_locked(db: Session, tenant_id: int, key: date) -> UsageCounter:
    q = _counter(db, tenant_id, key).with_for_update()
    row = q.one_or_none()
    if row:
        return row

    cases_created, ai_generated = _carried_from_calendar_month(db, tenant_id)
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    # Criação concorrente: quem chegar depois reaproveita a linha já gravada.
    db.execute(
        insert(UsageCounter)
        .values(tenant_id=tenant_id, month=key, cases_created=cases_created, ai_analyses_generated=ai_generated)
        .on_conflict_do_nothing(index_elements=["tenant_id", "month"])
    )
    return q.one()


def _active_case_filter():
    return or_(Case.status.is_(None), Case.status != "archived")


def _count_active_cases(db: Session, tenant_id: int) -> int:
    return (
        db.query(Case)
        .filter(Case.tenant_id == tenant_id)
        .filter(_active_case_filter())
        .count()
    )


def _count_case_records(db: Session, tenant_id: int) -> int:
    return db.query(Case).filter(Case.tenant_id == tenant_id).count()


def get_case_capacity_summary(db: Session, tenant_id: int) -> CaseCapacitySummary:
    eff = get_effective_plan(db, tenant_id)
    lim = limits_for(eff.plan_type)

    active_cases = _count_active_cases(db, tenant_id)
    case_records = _count_case_records(db, tenant_id)
    archived_cases = max(case_records - active_cases, 0)

    return CaseCapacitySummary(
        active_cases=active_cases,
        archived_cases=archived_cases,
        case_records=case_records,
        active_cases_limit=lim.active_cases_limit,
        case_records_limit=lim.case_records_limit,
        remaining_active_cases=max(lim.active_cases_limit - active_cases, 0),
        remaining_case_records=max(lim.case_records_limit - case_records, 0),
    )


def _enforce_case_storage_limits(
    db: Session,
    tenant_id: int,
    *,
    extra_active: int,
    extra_records: int,
) -> None:
    storage = get_case_capacity_summary(db, tenant_id)

    if (storage.case_records + extra_records) > storage.case_records_limit:
        raise HTTPException(
            status_code=402,
            detail="Limite de acervo do plano atingido. Faça upgrade para armazenar mais casos.",
        )

    if (storage.active_cases + extra_active) > storage.active_cases_limit:
        raise HTTPException(
            status_code=402,
            detail="Limite de casos ativos do plano atingido. Arquive um caso ou faça upgrade.",
        )


def enforce_plan_limits(db: Session, tenant_id: int, action: str) -> None:
    ensure_subscription_operational(db, tenant_id)
    eff = get_effective_plan(db, tenant_id)
    lim = limits_for(eff.plan_type)
    month = current_cycle_start(db, tenant_id)

    counter = _get_or_create_counter_locked(db, tenant_id, month)

    if action == PlanAction.CASE_CREATE:
        _enforce_case_storage_limits(db, tenant_id, extra_active=1, extra_records=1)
        counter.cases_created += 1
        db.flush()
        return

    if action == PlanAction.CASE_RESTORE:
        _enforce_case_storage_limits(db, tenant_id, extra_active=1, extra_records=0)
        db.flush()
        return

    if action == PlanAction.AI_ANALYSIS_CREATE:
        if (counter.ai_analyses_generated + 1) > lim.ai_analyses_per_month:
            raise HTTPException(status_code=402, detail="Limite do plano atingido. Faça upgrade.")
        counter.ai_analyses_generated += 1
        db.flush()
        return

    raise HTTPException(status_code=400, detail=f"Ação inválida de plano: {action}")
