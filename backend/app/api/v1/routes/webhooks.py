from __future__ import annotations

import hmac
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.plans import PlanType, limits_for
from app.services.plan_enforcement import lock_tenant, next_expiration
from app.core.settings import settings
from app.core.tenant import clear_tenant_on_session, set_tenant_on_session
from app.db import session as db_session_module
from app.db.session import AdminDatabaseNotConfigured, get_db
from app.models.billing_request import BillingRequest
from app.models.subscription import Subscription

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)

PAYMENT_EVENTS_TO_PROCESS = {"PAYMENT_RECEIVED", "PAYMENT_CONFIRMED", "PAYMENT_UPDATED"}
PAYMENT_STATUSES_PAID = {"RECEIVED", "CONFIRMED"}


def _authorized(token: str | None) -> bool:
    expected = (settings.ASAAS_WEBHOOK_TOKEN or "").strip()
    provided = (token or "").strip()
    return bool(expected and provided and hmac.compare_digest(provided, expected))


def _payment_payload(payload: dict[str, Any]) -> dict[str, Any]:
    payment = payload.get("payment")
    return payment if isinstance(payment, dict) else {}


def _billing_request_tenant_id(billing_id: int) -> int | None:
    """
    Descobre o tenant da BillingRequest pela conexão admin (leitura global).

    Sem fallback para DATABASE_URL: se a conexão admin não estiver configurada,
    responde 503 para o provedor reenviar o evento, nunca um sucesso falso.
    """
    try:
        admin_db = db_session_module.AdminSessionLocal()
    except AdminDatabaseNotConfigured as exc:
        logger.error("asaas webhook failed: admin database unavailable")
        raise HTTPException(status_code=503, detail="admin database unavailable") from exc
    try:
        tenant_id = (
            admin_db.query(BillingRequest.tenant_id)
            .filter(BillingRequest.id == billing_id)
            .scalar()
        )
    finally:
        admin_db.close()
    return int(tenant_id) if tenant_id is not None else None


@router.post("/asaas")
async def asaas_webhook(
    request: Request,
    asaas_access_token: str | None = Header(default=None, alias="asaas-access-token"),
    db: Session = Depends(get_db),
):
    if not _authorized(asaas_access_token):
        logger.warning("asaas webhook rejected: invalid token")
        raise HTTPException(status_code=403, detail="Webhook token inválido.")

    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            logger.warning("asaas webhook ignored: non-object payload")
            return {"ok": True, "ignored": "invalid_payload"}

        event = str(payload.get("event") or "").strip()
        payment = _payment_payload(payload)
        payment_id = str(payment.get("id") or "").strip()
        status = str(payment.get("status") or "").strip().upper()
        external_reference = str(payment.get("externalReference") or "").strip()

        logger.info(
            "asaas webhook received event=%s status=%s payment_id=%s external_reference=%s",
            event,
            status,
            payment_id,
            external_reference,
        )

        if event not in PAYMENT_EVENTS_TO_PROCESS:
            return {"ok": True, "ignored_event": event}

        if status not in PAYMENT_STATUSES_PAID:
            return {"ok": True, "ignored_status": status}

        if not external_reference.isdigit():
            return {"ok": True, "ignored_reference": external_reference}

        billing_id = int(external_reference)

        # RLS (BLOCO 2): o tenant da cobrança ainda é desconhecido. A descoberta
        # usa somente leitura pela conexão admin separada; toda mutação segue pela
        # sessão runtime, já com o contexto do tenant aplicado.
        tenant_id = _billing_request_tenant_id(billing_id)
        if tenant_id is None:
            return {"ok": True, "missing_billing_request": billing_id}

        set_tenant_on_session(db, tenant_id)
        lock_tenant(db, tenant_id)

        billing = (
            db.query(BillingRequest)
            .filter(BillingRequest.id == billing_id, BillingRequest.tenant_id == tenant_id)
            .one_or_none()
        )
        if billing is None:
            return {"ok": True, "missing_billing_request": billing_id}

        if billing.status == "paid":
            return {
                "ok": True,
                "already_paid": billing.id,
                "provider_reference": billing.provider_reference,
            }

        if billing.status in {"canceled", "expired", "failed"}:
            return {
                "ok": True,
                "ignored_billing_status": billing.status,
                "billing_request_id": billing.id,
            }

        paid_at = datetime.now(timezone.utc)

        if billing.billing_reason == "validation_test":
            billing.status = "paid"
            billing.paid_at = paid_at
            billing.provider_reference = payment_id or billing.provider_reference

            db.commit()

            return {
                "ok": True,
                "billing_request_id": billing.id,
                "tenant_id": billing.tenant_id,
                "plan_type": billing.requested_plan_type,
                "provider_reference": billing.provider_reference,
                "validation_test": True,
                "subscription_changed": False,
            }

        requested_plan = PlanType(billing.requested_plan_type)
        lim = limits_for(requested_plan)
        sub = db.query(Subscription).filter(Subscription.tenant_id == billing.tenant_id).one_or_none()
        new_expires_at = next_expiration(sub, billing.requested_plan_type, paid_at)

        if sub is None:
            sub = Subscription(
                tenant_id=billing.tenant_id,
                plan_type=billing.requested_plan_type,
                status="active",
                case_limit=lim.cases_per_month,
                active=True,
                expires_at=new_expires_at,
            )
            db.add(sub)
        else:
            sub.plan_type = billing.requested_plan_type
            sub.status = "active"
            sub.case_limit = lim.cases_per_month
            sub.active = True
            sub.expires_at = new_expires_at

        billing.status = "paid"
        billing.paid_at = paid_at
        billing.provider_reference = payment_id or billing.provider_reference

        db.commit()

        return {
            "ok": True,
            "billing_request_id": billing.id,
            "tenant_id": billing.tenant_id,
            "plan_type": billing.requested_plan_type,
            "provider_reference": billing.provider_reference,
        }

    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        logger.exception("asaas webhook failed due to database error")
        raise HTTPException(status_code=500, detail="Erro ao processar webhook Asaas.")
    except Exception:
        db.rollback()
        logger.exception("asaas webhook failed unexpectedly")
        raise HTTPException(status_code=500, detail="Erro inesperado ao processar webhook Asaas.")
    finally:
        clear_tenant_on_session(db)
