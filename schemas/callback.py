from pydantic import BaseModel, ConfigDict


class GatewayCallback(BaseModel):
    model_config = ConfigDict(extra='allow')
    merchant_uuid: str
    order_uuid: str
    order_status: str
    order_amount: str
    order_currency: str
