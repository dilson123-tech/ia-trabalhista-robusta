from __future__ import annotations

import enum
import os
from dataclasses import dataclass, replace

from app.core.settings import settings


class PlanType(str, enum.Enum):
    basic = "basic"
    pro = "pro"
    office = "office"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    trial = "trial"
    canceled = "canceled"


# Contrato comercial aprovado (DECISIONS.md, PROD-004). Este módulo é a fonte
# única de planos, preços e limites; o frontend os recebe via usage/summary-v2.
TRIAL_DAYS = 7
BILLING_CYCLE_DAYS = 30


@dataclass(frozen=True)
class PlanLimits:
    price_cents: int
    users_limit: int
    active_cases_limit: int
    case_records_limit: int
    ai_analyses_per_month: int  # por ciclo da assinatura (nome mantido no contrato da API)

    @property
    def cases_per_month(self) -> int:
        # alias legado para não quebrar contratos antigos imediatamente
        return self.active_cases_limit


_APPROVED: dict[PlanType, PlanLimits] = {
    PlanType.basic: PlanLimits(24700, 2, 50, 200, 20),
    PlanType.pro: PlanLimits(49700, 5, 200, 1000, 100),
    PlanType.office: PlanLimits(109700, 10, 1000, 10000, 500),
}


def _test_overrides_allowed() -> bool:
    # Três condições cumulativas; nunca na Railway, qualquer que seja o APP_ENV.
    return (
        settings.PLAN_LIMITS_TEST_OVERRIDE
        and settings.APP_ENV.strip().lower() == "test"
        and not any(name.upper().startswith("RAILWAY_") for name in os.environ)
    )


def _with_test_overrides(plan: PlanType, limits: PlanLimits) -> PlanLimits:
    # Somente scripts de contrato/CI: fora do ambiente de teste, o ambiente não
    # altera o contrato comercial.
    if not _test_overrides_allowed():
        return limits
    prefix = f"PLAN_{plan.value.upper()}_"
    changes = {
        field: value
        for field, value in (
            ("active_cases_limit", getattr(settings, prefix + "ACTIVE_CASES_LIMIT")),
            ("case_records_limit", getattr(settings, prefix + "CASE_RECORDS_LIMIT")),
            ("ai_analyses_per_month", getattr(settings, prefix + "AI_ANALYSES_PER_MONTH")),
        )
        if value is not None
    }
    return replace(limits, **changes)


LIMITS: dict[PlanType, PlanLimits] = {
    plan: _with_test_overrides(plan, limits) for plan, limits in _APPROVED.items()
}


def limits_for(plan_type: PlanType | str | None) -> PlanLimits:
    try:
        pt = plan_type if isinstance(plan_type, PlanType) else PlanType(str(plan_type))
    except Exception:
        pt = PlanType.basic
    return LIMITS.get(pt, LIMITS[PlanType.basic])


def plan_catalog() -> list[dict]:
    return [
        {
            "type": plan.value,
            "price_cents": lim.price_cents,
            "users": lim.users_limit,
            "active_cases": lim.active_cases_limit,
            "case_records": lim.case_records_limit,
            "ai_analyses_per_cycle": lim.ai_analyses_per_month,
        }
        for plan, lim in LIMITS.items()
    ]
