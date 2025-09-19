import jwt
import base64
from fastapi import Response
from fastapi.encoders import jsonable_encoder
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

import config
from client.http import send_request
from utils.db import DatabaseStorage
from schemas.payment import PaymentRequest
from schemas.callback import GatewayCallback
from utils.logger import logger

from gateway.builder import (
    gateway_body,
    customer_params,
    gateway_pay_response,
    gateway_callback_body
)

db = DatabaseStorage()


async def handle_pay(data: PaymentRequest):
    url = f"{config.GATEWAY_URL}/orders/create"
    raw_data = data.model_dump(exclude_none=True)
    logger.info(f"Business request body: {raw_data}")

    bearer_token = raw_data.get("payment", {}).get("merchant_private_key")
    api_key = raw_data.get("settings", {}).get("api_key")
    headers = headers_param(api_key)

    client_url, client_body, client_response = create_client(headers, raw_data)
    client_uuid = client_response["response"].get("uuid")
    client_data = {
        "kind": "client",
        "url": client_url,
        "body": client_body,
        "response": client_response
    }

    gateway_payload = gateway_body(raw_data, client_uuid)
    response = send_request('POST', url, headers, jsonable_encoder(gateway_payload))
    database_insert(response.get('response'), bearer_token)
    pay_data = {
        "kind": "pay",
        "url": url,
        "body": gateway_payload,
        "response": response
    }

    return response_handler(client_data, pay_data)


async def handle_callback(data: GatewayCallback):
    raw_data = data.model_dump(exclude_none=True)
    logger.info(f"Gateway callback body: {raw_data}")
    bearer_token = db.get_token(raw_data.get("order_uuid"))

    gateway_token, callback_body = gateway_callback_body(raw_data)
    if bearer_token:
        secure_data = merchant_token_encrypt(bearer_token, config.SIGN_KEY)
        jwt_payload = {
            **callback_body,
            "secure": secure_data
        }
        jwt_token = callback_jwt(jwt_payload, config.SIGN_KEY)
        callback_headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json"
        }

        url = f"{config.BUSINESS_URL}/callbacks/v2/gateway_callbacks/{gateway_token}"
        send_request('POST', url, callback_headers, callback_body)
        return Response(content="ok", status_code=200)
    else:
        return Response(content="ok", status_code=404)


def create_client(headers: dict, body: dict) -> tuple[str, dict, dict]:
    gateway_payload = customer_params(body)
    url = f"{config.GATEWAY_URL}/clients/create"
    response = send_request('POST', url, headers, gateway_payload)

    return url, gateway_payload, response


def callback_jwt(callback_body: dict, sign_key: str) -> str:
    return jwt.encode(
        payload=callback_body,
        key=sign_key,
        algorithm="HS512"
    )


def merchant_token_encrypt(merchant_token: str, sign_key: str) -> dict:
    def pad(data: bytes) -> bytes:
        pad_len = 16 - (len(data) % 16)
        return data + bytes([pad_len] * pad_len)

    key = sign_key.encode('utf-8')[:32]
    iv = get_random_bytes(16)

    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_data = pad(merchant_token.encode('utf-8'))
    encrypted = cipher.encrypt(padded_data)

    return {
        "encrypted_data": base64.b64encode(encrypted).decode('utf-8'),
        "iv_value": base64.b64encode(iv).decode('utf-8')
    }


def headers_param(api_key) -> dict:
    return {
        "X-Api-Key": f"{api_key}",
        "Content-Type": "application/json"
    }


def response_handler(client_data: dict, pay_data: dict):
    if pay_data["response"].get("status") == "ok":
        return gateway_pay_response(client_data, pay_data)
    else:
        return {
            "status": "error",
            "message": pay_data["error"],
            "status_code": pay_data.get("status_code")
        }


def database_insert(data, bearer_token):
    token = data.get("uuid")
    if token:
        db.insert_token(token, bearer_token)
        db.delete_old_tokens()

