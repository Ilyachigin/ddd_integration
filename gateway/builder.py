from datetime import datetime
from typing import Dict, Any


def gateway_body(business_data: Dict, client_uuid: Any) -> Dict:
    request_body = business_data.get("payment", {})

    return {
        "client_uuid": client_uuid,
        "amount": float(request_body.get("gateway_amount")) / 100,
        "currency": request_body.get("gateway_currency"),
        "product_description": request_body.get("product"),
        "on_success_url": business_data.get("processing_url"),
        "on_failed_url": business_data.get("processing_url"),
        "on_cancelled_url": business_data.get("processing_url")
    }


def customer_params(business_data: dict) -> Dict:
    request_body = business_data.get("params", {}).get("customer")
    params = {
        "email": request_body.get("email"),
        "first_name": request_body.get("first_name"),
        "last_name": request_body.get("last_name"),
        "birthday": request_body.get("birthday")
    }

    return {k: v for k, v in params.items() if v is not None}


def response_redirect_params(redirect_request: dict) -> Dict:
    redirect_url = redirect_request['pay_prompt_url_token']

    return {
        "url": redirect_url,
        "type": "get"
    }


def response_logs_params(client_data, pay_data) -> list:
    return [
        {
            "gateway": "DigitalDealingDesk",
            "request": {"url": data.get("url"), "params": data.get("body")},
            "status": data.get("response", {}).get("status_code"),
            "response": data.get("response", {}).get("response"),
            "kind": data.get("kind"),
            "created_at": datetime.now().isoformat(),
            "duration": data.get("response", {}).get("duration")
        }
        for data in (client_data, pay_data)
    ]


def gateway_callback_body(data: dict) -> tuple[str | None, dict[str, str | int]]:
    token = data.get("order_uuid")
    status = status_mapping(data.get("order_status"))
    callback_body = {
        "status": status,
        "currency": data.get("order_currency"),
        "amount": int(float(data.get("order_amount")) * 100)
    }

    if status == "declined":
        callback_body["reason"] = "Transaction declined"

    return token, callback_body


def gateway_pay_response(client_data: dict, pay_data: dict) -> Dict:
    response_body = pay_data.get("response", {}).get("response")
    token = response_body.get("uuid")
    processing_url = response_body.get("pay_prompt_url_token")
    transaction_status = status_mapping(response_body["status"])

    return {
        "status": "OK",
        "gateway_token": token,
        "result": transaction_status,
        "processing_url": processing_url,
        "redirect_request": response_redirect_params(response_body),
        "logs": response_logs_params(client_data, pay_data)
    }


def status_mapping(status: str) -> str:
    mapping = {
        "approved": ["PAYMENT_COMPLETED"],
        "declined": ["PAYMENT_CANCELLED",
                     "PAYMENT_FAILED"]
    }

    for key, values in mapping.items():
        if status in values:
            return key

    return "pending"

