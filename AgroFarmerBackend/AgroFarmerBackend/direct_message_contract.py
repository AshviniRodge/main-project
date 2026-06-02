from datetime import datetime
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

from CommonFunction import log_exception, to_json
from tblDirectMessage_Repository import (
    GettblDirectMessageByUsers,
    GettblDirectMessageByUser,
    savetblDirectMessage
)


def _extract_ids(json_data: dict):
    sender_id = json_data.get("sender_id") or json_data.get("intSenderId")
    receiver_id = json_data.get("receiver_id") or json_data.get("intReceiverId")
    return sender_id, receiver_id


def send_direct_message1(json_data: dict):
    try:
        sender_id, receiver_id = _extract_ids(json_data)
        message_text = json_data.get("message") or json_data.get("nvcharMessage")

        if not sender_id or not receiver_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "sender_id and receiver_id are required"}
            )

        if not message_text or not str(message_text).strip():
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "message text is required"}
            )

        payload = {
            "intSenderId": sender_id,
            "intReceiverId": receiver_id,
            "nvcharMessage": str(message_text).strip(),
            "dtMessageDate": datetime.now(),
        }

        message = savetblDirectMessage(payload)

        if not message:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "Failed to save message"}
            )

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Message sent",
                "data": jsonable_encoder(to_json(message, message.id)),
            },
        )

    except Exception as e:
        log_exception("direct_message_contract", "send_direct_message1", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to send message"}
        )


def get_direct_messages_between_users1(json_data: dict):
    try:
        sender_id, receiver_id = _extract_ids(json_data)

        if not sender_id or not receiver_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "sender_id and receiver_id are required", "data": []}
            )

        rows = GettblDirectMessageByUsers(sender_id, receiver_id)
        result = [to_json(r, r.id) for r in rows]

        result.sort(key=lambda x: x.get("dtMessageDate") or x.get("dtDateOfCreation") or "")

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Messages fetched",
                "data": jsonable_encoder(result),
            },
        )

    except Exception as e:
        log_exception("direct_message_contract", "get_direct_messages_between_users1", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to fetch messages", "data": []}
        )


def get_direct_messages_by_user1(json_data: dict):
    try:
        user_id = json_data.get("user_id") or json_data.get("intUserId")
        if not user_id:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "user_id is required", "data": []}
            )

        rows = GettblDirectMessageByUser(user_id)
        result = [to_json(r, r.id) for r in rows]
        result.sort(key=lambda x: x.get("dtMessageDate") or x.get("dtDateOfCreation") or "")

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Messages fetched",
                "data": jsonable_encoder(result),
            },
        )

    except Exception as e:
        log_exception("direct_message_contract", "get_direct_messages_by_user1", json_data, e)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Failed to fetch messages", "data": []}
        )
