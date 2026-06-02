import os
import time
import hmac
import hashlib
from datetime import datetime
from typing import Any, Dict, Optional

try:
    import requests
except Exception:  # pragma: no cover
    requests = None
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

from CommonFunction import log_exception, to_json
from tblOrder_Repository import tblOrder, savetblOrder
from tblOrderStatus_Repository import savetblOrderStatus
from tblTransaction_Repository import GettblTransactionByOrderId, savetblTransaction
from tblNotification_Repository import savetblNotification


RAZORPAY_API_BASE = "https://api.razorpay.com/v1"


def _get_keys():
    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    return key_id, key_secret


def _order_to_dict(order_obj):
    return jsonable_encoder(to_json(order_obj, order_obj.id))


def _tx_to_dict(tx_obj):
    return {
        "id": tx_obj.id,
        "intOrderId": tx_obj.intOrderId,
        "nvcharTransactionNo": tx_obj.nvcharTransactionNo,
        "floatAmount": tx_obj.floatAmount,
        "nvcharPaymentMethod": tx_obj.nvcharPaymentMethod,
        "nvcharPaymentStatus": tx_obj.nvcharPaymentStatus,
        "dtTransactionDate": tx_obj.dtTransactionDate.isoformat() if tx_obj.dtTransactionDate else None,
    }


def create_razorpay_order(json_data: dict):
    try:
        key_id, key_secret = _get_keys()
        if not key_id or not key_secret:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Razorpay keys not configured"}
            )

        amount = json_data.get("amount")
        if not amount:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "amount is required (in paise)"}
            )

        payload = {
            "amount": int(amount),
            "currency": json_data.get("currency", "INR"),
            "receipt": json_data.get("receipt", f"ORD-{int(time.time())}"),
            "payment_capture": 1,
        }

        notes = json_data.get("notes")
        if isinstance(notes, dict) and notes:
            payload["notes"] = notes

        if requests is None:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "message": "requests library not available on server"},
            )

        resp = requests.post(
            f"{RAZORPAY_API_BASE}/orders",
            json=payload,
            auth=(key_id, key_secret),
            timeout=20,
        )

        if resp.status_code >= 400:
            return JSONResponse(
                status_code=resp.status_code,
                content={"status": "error", "message": "Failed to create Razorpay order", "details": resp.text},
            )

        data = resp.json()
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Razorpay order created",
                "data": {
                    "keyId": key_id,
                    "orderId": data.get("id"),
                    "amount": data.get("amount"),
                    "currency": data.get("currency"),
                    "receipt": data.get("receipt"),
                },
            },
        )

    except Exception as e:
        log_exception("razorpay_contract", "create_razorpay_order", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to create Razorpay order"},
        )


def verify_payment_and_create_order(json_data: dict):
    try:
        key_id, key_secret = _get_keys()
        if not key_id or not key_secret:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Razorpay keys not configured"}
            )

        rzp_order_id = json_data.get("razorpay_order_id")
        rzp_payment_id = json_data.get("razorpay_payment_id")
        rzp_signature = json_data.get("razorpay_signature")
        order_payload = json_data.get("order") or {}

        if not rzp_order_id or not rzp_payment_id or not rzp_signature:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Missing Razorpay payment fields"}
            )

        signature_payload = f"{rzp_order_id}|{rzp_payment_id}".encode("utf-8")
        expected_signature = hmac.new(
            key_secret.encode("utf-8"),
            signature_payload,
            hashlib.sha256
        ).hexdigest()

        if expected_signature != rzp_signature:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Invalid payment signature"}
            )

        # Normalize order payload
        order_payload = dict(order_payload)
        order_payload["nvcharStatus"] = order_payload.get("nvcharStatus") or "Pending"
        order_payload["nvcharOrderNumber"] = (
            order_payload.get("nvcharOrderNumber")
            or order_payload.get("receipt")
            or f"ORD-{int(time.time())}"
        )

        if not order_payload.get("intBuyerId") or not order_payload.get("intFarmerId"):
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Missing buyer or farmer id"}
            )

        order = savetblOrder(order_payload)
        if not order:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Failed to create order"}
            )

        tx = savetblTransaction({
            "intOrderId": order.id,
            "nvcharTransactionNo": rzp_payment_id,
            "floatAmount": float(order_payload.get("intTotalPrice", 0)),
            "nvcharPaymentMethod": "Razorpay",
            "nvcharPaymentStatus": "Paid",
        })

        savetblOrderStatus({
            "intOrderId": order.id,
            "nvcharStatus": order_payload.get("nvcharStatus", "Pending"),
            "nvcharDescription": "Order placed and payment received"
        })

        savetblNotification({
            "intFarmerId": order.intFarmerId,
            "nvcharTitle": "New Order Received",
            "nvcharMessage": f"Order {order.nvcharOrderNumber} has been placed.",
            "nvcharNotificationType": "Order",
            "intIsRead": False,
            "intPriority": 1,
            "nvcharRelatedEntity": "Order",
            "intRelatedEntityId": order.id
        })

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Payment verified and order created",
                "data": {
                    "order": _order_to_dict(order),
                    "transaction": _tx_to_dict(tx) if tx else None,
                },
            },
        )

    except Exception as e:
        log_exception("razorpay_contract", "verify_payment_and_create_order", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to verify payment"},
        )


def create_cod_order(json_data: dict):
    try:
        order_payload = json_data.get("order") or json_data
        order_payload = dict(order_payload)

        if not order_payload.get("intBuyerId") or not order_payload.get("intFarmerId"):
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Missing buyer or farmer id"}
            )

        order_payload["nvcharStatus"] = order_payload.get("nvcharStatus") or "Pending"
        order_payload["nvcharOrderNumber"] = (
            order_payload.get("nvcharOrderNumber")
            or f"ORD-{int(time.time())}"
        )

        order = savetblOrder(order_payload)
        if not order:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Failed to create COD order"}
            )

        tx = savetblTransaction({
            "intOrderId": order.id,
            "nvcharTransactionNo": f"COD-{order.nvcharOrderNumber}",
            "floatAmount": float(order_payload.get("intTotalPrice", 0)),
            "nvcharPaymentMethod": "COD",
            "nvcharPaymentStatus": "Pending",
        })

        savetblOrderStatus({
            "intOrderId": order.id,
            "nvcharStatus": order_payload.get("nvcharStatus", "Pending"),
            "nvcharDescription": "Order placed with Cash on Delivery"
        })

        savetblNotification({
            "intFarmerId": order.intFarmerId,
            "nvcharTitle": "New COD Order Received",
            "nvcharMessage": f"Order {order.nvcharOrderNumber} placed with COD.",
            "nvcharNotificationType": "Order",
            "intIsRead": False,
            "intPriority": 1,
            "nvcharRelatedEntity": "Order",
            "intRelatedEntityId": order.id
        })

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "COD order created",
                "data": {
                    "order": _order_to_dict(order),
                    "transaction": _tx_to_dict(tx) if tx else None,
                },
            },
        )

    except Exception as e:
        log_exception("razorpay_contract", "create_cod_order", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to create COD order"},
        )


def update_order_status_with_history(json_data: dict):
    try:
        order_id = json_data.get("id") or json_data.get("intOrderId")
        new_status = json_data.get("nvcharStatus")
        description = json_data.get("nvcharDescription") or f"Status updated to {new_status}"

        if not order_id or not new_status:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "id and nvcharStatus are required"}
            )

        order = tblOrder.get(order_id)
        order.nvcharStatus = new_status
        order.dtDateofModification = datetime.now()

        savetblOrderStatus({
            "intOrderId": order.id,
            "nvcharStatus": new_status,
            "nvcharDescription": description
        })

        tx_data: Optional[Dict[str, Any]] = None
        if new_status in ["Rejected", "Cancelled"]:
            transactions = list(GettblTransactionByOrderId(order.id))
            tx = transactions[0] if transactions else None
            if tx:
                payment_status = str(tx.nvcharPaymentStatus or "").lower()
                payment_method = str(tx.nvcharPaymentMethod or "")

                if payment_method == "Razorpay" and payment_status == "paid":
                    key_id, key_secret = _get_keys()
                    if key_id and key_secret and tx.nvcharTransactionNo:
                        if requests is None:
                            tx.nvcharPaymentStatus = "RefundPending"
                        else:
                            refund_resp = requests.post(
                                f"{RAZORPAY_API_BASE}/payments/{tx.nvcharTransactionNo}/refund",
                                json={"amount": int(float(tx.floatAmount) * 100)},
                                auth=(key_id, key_secret),
                                timeout=20,
                            )
                            if refund_resp.status_code < 400:
                                tx.nvcharPaymentStatus = "Refunded"
                            else:
                                tx.nvcharPaymentStatus = "RefundPending"
                    else:
                        tx.nvcharPaymentStatus = "RefundPending"
                elif payment_method == "COD":
                    tx.nvcharPaymentStatus = "Cancelled"
                else:
                    if payment_status in ["paid", "pending"]:
                        tx.nvcharPaymentStatus = "RefundPending"

                tx_data = _tx_to_dict(tx)
        elif new_status == "Delivered":
            transactions = list(GettblTransactionByOrderId(order.id))
            tx = transactions[0] if transactions else None
            if tx:
                payment_status = str(tx.nvcharPaymentStatus or "").lower()
                payment_method = str(tx.nvcharPaymentMethod or "")

                if payment_method == "Razorpay" and payment_status in ["paid", "settled"]:
                    tx.nvcharPaymentStatus = "Settled"
                    tx_data = _tx_to_dict(tx)

                    # Auto-complete prepaid orders after delivery
                    order.nvcharStatus = "Completed"
                    order.dtDateofModification = datetime.now()
                    savetblOrderStatus({
                        "intOrderId": order.id,
                        "nvcharStatus": "Completed",
                        "nvcharDescription": "Order delivered and payment settled"
                    })
                elif payment_method == "COD" and payment_status == "collected":
                    tx_data = _tx_to_dict(tx)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Order status updated",
                "data": _order_to_dict(order),
                "transaction": tx_data,
            }
        )

    except Exception as e:
        log_exception("razorpay_contract", "update_order_status_with_history", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to update order status"}
        )


def cancel_order_and_refund(json_data: dict):
    try:
        key_id, key_secret = _get_keys()
        order_id = json_data.get("intOrderId") or json_data.get("id")
        reason = json_data.get("reason", "Cancelled by buyer")

        if not order_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "intOrderId is required"}
            )

        order = tblOrder.get(order_id)
        current_status = str(order.nvcharStatus or "Pending")
        if current_status in ["Shipped", "Delivered", "Rejected", "Cancelled"]:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": f"Order cannot be cancelled in {current_status} status"}
            )

        order.nvcharStatus = "Cancelled"
        order.dtDateofModification = datetime.now()

        savetblOrderStatus({
            "intOrderId": order.id,
            "nvcharStatus": "Cancelled",
            "nvcharDescription": reason
        })

        tx_data: Optional[Dict[str, Any]] = None
        transactions = list(GettblTransactionByOrderId(order.id))
        tx = transactions[0] if transactions else None

        if tx and str(tx.nvcharPaymentStatus or "").lower() == "paid":
            if key_id and key_secret and tx.nvcharTransactionNo:
                if requests is None:
                    tx.nvcharPaymentStatus = "RefundPending"
                else:
                    refund_resp = requests.post(
                        f"{RAZORPAY_API_BASE}/payments/{tx.nvcharTransactionNo}/refund",
                        json={"amount": int(float(tx.floatAmount) * 100)},
                        auth=(key_id, key_secret),
                        timeout=20,
                    )
                    if refund_resp.status_code < 400:
                        tx.nvcharPaymentStatus = "Refunded"
                    else:
                        tx.nvcharPaymentStatus = "RefundPending"
            else:
                tx.nvcharPaymentStatus = "RefundPending"

            tx_data = _tx_to_dict(tx)

        savetblNotification({
            "intFarmerId": order.intFarmerId,
            "nvcharTitle": "Order Cancelled",
            "nvcharMessage": f"Order {order.nvcharOrderNumber} has been cancelled.",
            "nvcharNotificationType": "Order",
            "intIsRead": False,
            "intPriority": 1,
            "nvcharRelatedEntity": "Order",
            "intRelatedEntityId": order.id
        })

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Order cancelled",
                "data": {
                    "order": _order_to_dict(order),
                    "transaction": tx_data,
                },
            },
        )

    except Exception as e:
        log_exception("razorpay_contract", "cancel_order_and_refund", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to cancel order"},
        )
