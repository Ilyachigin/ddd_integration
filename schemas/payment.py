from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any


class CustomerParams(BaseModel):
    email: str
    first_name: str
    last_name: str
    birthday: str


class InnerParams(BaseModel):
    customer: CustomerParams


class PaymentInfo(BaseModel):
    gateway_amount: int
    gateway_currency: str
    product: str
    merchant_private_key: str


class PaymentRequest(BaseModel):
    params: Optional[InnerParams]
    payment: PaymentInfo
    settings: Optional[Dict[str, Any]]
    processing_url: Optional[HttpUrl]
    method_name: Optional[str]
