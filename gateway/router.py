from fastapi import APIRouter

from schemas.payment import PaymentRequest
from schemas.callback import GatewayCallback
from gateway.handler import (
    handle_pay,
    handle_callback
)

router = APIRouter()


@router.post("/pay")
async def pay(data: PaymentRequest):
    return await handle_pay(data)


@router.post("/callback")
async def callback(data: GatewayCallback):
    return await handle_callback(data)

