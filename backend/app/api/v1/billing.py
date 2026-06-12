from typing import Any

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.credit_txn import CreditTransaction
from app.models.user import User
from app.schemas.task import CreateCheckoutRequest


router = APIRouter()
stripe.api_key = settings.stripe_api_key


@router.post("/checkout-session")
def create_checkout_session(payload: CreateCheckoutRequest, current_user: User = Depends(get_current_user)) -> dict:
    if not settings.stripe_api_key:
        return {
            "mock": True,
            "message": "Stripe 未配置，当前返回模拟支付结果。",
            "points": payload.points,
        }

    try:
        unit_amount = max(payload.points, 1) * 100
        session = stripe.checkout.Session.create(
            mode="payment",
            success_url=f"{settings.frontend_url}/billing?status=success",
            cancel_url=f"{settings.frontend_url}/billing?status=cancel",
            line_items=[
                {
                    "price_data": {
                        "currency": "usd",
                        "product_data": {"name": f"{payload.points} points"},
                        "unit_amount": unit_amount,
                    },
                    "quantity": 1,
                }
            ],
            metadata={"user_id": str(current_user.id), "points": str(payload.points)},
        )
        return {"url": session.url, "id": session.id}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/stripe-webhook")
async def stripe_webhook(request: Request) -> dict[str, Any]:
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if settings.stripe_webhook_secret:
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, settings.stripe_webhook_secret)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    else:
        event = stripe.Event.construct_from(await request.json(), stripe.api_key)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session.get("metadata", {}).get("user_id")
        points = int(session.get("metadata", {}).get("points", 0))
        if user_id and points:
            db = SessionLocal()
            user = db.get(User, int(user_id))
            if user:
                user.points += points
                db.add(user)
                db.add(CreditTransaction(user_id=user.id, delta=points, reason="stripe_topup"))
                db.commit()
            db.close()

    return {"received": True}
