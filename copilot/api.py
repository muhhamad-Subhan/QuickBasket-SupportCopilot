"""FastAPI backend for the QuickBasket customer assistant."""

from __future__ import annotations

import os
import json
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from copilot.accounts import CustomerAccounts
from copilot.config import (
    _load_settings,
    get_embeddings,
    get_model,
    get_vector_client,
)
from copilot.customer_agent import (
    build_customer_agent,
    chat_once,
    check_login,
    load_customers,
    is_direct_refund_request,
    try_direct_refund,
)
from copilot.knowledge import HelpSearch
from copilot.logs import log_event
from copilot.store import Store

WINDOW_SECONDS = 10 * 60
LOCK_SECONDS = 10 * 60
MAX_LOGIN_FAILURES = 5


class LoginRequest(BaseModel):
    customer_id: str
    last4: str


class SignupRequest(BaseModel):
    name: str
    phone: str
    area: str


class ChatRequest(BaseModel):
    chat_id: str
    message: str


class ShopLine(BaseModel):
    sku: str
    qty: int


class ShopOrderRequest(BaseModel):
    items: list[ShopLine]


def _default_search() -> HelpSearch:
    return HelpSearch(get_vector_client(), get_embeddings())


def _default_db_path() -> str:
    return os.getenv("DB_PATH") or "db/quickbasket.db"


def _default_desk():
    from copilot.tickets import TicketDesk

    return TicketDesk(_default_db_path())


def _detect_handover(message: str):
    from copilot.tickets import detect_handover

    return detect_handover(message)


def _triage_fields(text: str, model) -> dict:
    from copilot.triage import triage_fields

    return triage_fields(text, model)


def _bearer_token(request: Request) -> str | None:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.casefold() != "bearer" or not token:
        return None
    return token


def _accept_customer_message(app: FastAPI, customer_id: str) -> bool:
    """Apply the rolling per-customer message window to every chat endpoint."""
    now = time.time()
    recent = [
        moment
        for moment in app.state.message_times.get(customer_id, [])
        if moment > now - WINDOW_SECONDS
    ]
    if len(recent) >= app.state.max_messages:
        return False
    recent.append(now)
    app.state.message_times[customer_id] = recent
    return True


def _claim_direct_refund_attempt(
    app: FastAPI, customer_id: str, chat_id: str, message: str
) -> bool:
    """Count direct deterministic refund requests against the chat's two-call cap."""
    if not is_direct_refund_request(message):
        return True
    thread_id = f"{customer_id}:{chat_id}"
    attempts = app.state.direct_refund_attempts.get(thread_id, 0)
    if attempts >= 2:
        return False
    app.state.direct_refund_attempts[thread_id] = attempts + 1
    return True


_REFUND_LIMIT_REPLY = (
    "I can't make any more refund requests in this chat. "
    "A support worker can help with another question."
)


def create_app(
    model=None,
    store=None,
    desk=None,
    search=None,
    customers=None,
    log_path="logs/copilot.jsonl",
    frontend_origin=None,
    max_messages=None,
    accounts=None,
) -> FastAPI:
    """Create the customer backend; anything left as None comes from the settings."""
    _load_settings()
    origin = (
        frontend_origin
        if frontend_origin is not None
        else (os.getenv("FRONTEND_ORIGIN") or None)
    )
    if max_messages is None:
        max_messages = int(os.getenv("MAX_MESSAGES_PER_10_MIN", "20"))

    model = model if model is not None else get_model()
    store = store if store is not None else Store(db_path=_default_db_path())
    customers = customers if customers is not None else load_customers()
    accounts = accounts if accounts is not None else CustomerAccounts(_default_db_path())
    customers.update(accounts.load())
    for customer_id, customer in customers.items():
        known = set(customer.get("order_ids", []))
        known.update(store.customer_order_ids(customer_id))
        customer["order_ids"] = sorted(known)
    search = search if search is not None else _default_search()
    desk = desk if desk is not None else _default_desk()

    app = FastAPI(title="QuickBasket Customer Assistant")
    web_dir = Path(__file__).resolve().parent.parent / 'web'
    app.mount('/static', StaticFiles(directory=web_dir), name='web-static')

    @app.get('/')
    def web_chat_page():
        return FileResponse(web_dir / 'index.html')

    app.state.sessions = {}
    app.state.message_times = {}
    app.state.direct_refund_attempts = {}
    app.state.login_failures = {}
    app.state.locked_until = {}
    app.state.max_messages = max_messages
    app.state.store = store
    app.state.desk = desk
    app.state.agent = build_customer_agent(
        model, store, desk, search, customers, log_path=log_path
    )

    if origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[origin],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def current_customer(request: Request) -> str | None:
        token = _bearer_token(request)
        if token is None:
            return None
        return request.app.state.sessions.get(token)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/api/signup", status_code=201)
    def signup(payload: SignupRequest):
        created = accounts.create(payload.name, payload.phone, payload.area)
        if not created["ok"]:
            return JSONResponse(
                status_code=created["status"], content={"detail": created["error"]}
            )
        customer = created["customer"]
        customers[customer["customer_id"]] = customer
        return {"customer_id": customer["customer_id"], "name": customer["name"]}

    @app.post("/api/login")
    def login(payload: LoginRequest):
        customer_id = payload.customer_id.strip()
        now = time.time()
        if app.state.locked_until.get(customer_id, 0) > now:
            log_event(log_path, "login", level="WARNING", customer_id=customer_id, ok=False)
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many wrong logins. Try again in a few minutes."},
            )

        if not check_login(customers, customer_id, payload.last4):
            failures = [
                moment
                for moment in app.state.login_failures.get(customer_id, [])
                if moment > now - WINDOW_SECONDS
            ]
            failures.append(now)
            app.state.login_failures[customer_id] = failures
            if len(failures) >= MAX_LOGIN_FAILURES:
                app.state.locked_until[customer_id] = now + LOCK_SECONDS
            log_event(log_path, "login", level="WARNING", customer_id=customer_id, ok=False)
            return JSONResponse(
                status_code=401, content={"detail": "Wrong customer ID or digits."}
            )

        app.state.login_failures.pop(customer_id, None)
        app.state.locked_until.pop(customer_id, None)
        token = secrets.token_urlsafe(32)
        app.state.sessions[token] = customer_id
        log_event(log_path, "login", customer_id=customer_id, ok=True)
        return {
            "token": token,
            "customer_id": customer_id,
            "name": customers[customer_id]["name"],
        }

    @app.post("/api/logout")
    def logout(request: Request):
        token = _bearer_token(request)
        if token is None or token not in app.state.sessions:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        app.state.sessions.pop(token)
        return {"ok": True}

    @app.post("/api/chat")
    def chat(payload: ChatRequest, request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})

        if not _accept_customer_message(request.app, customer_id):
            log_event(log_path, "rate_limited", level="WARNING", customer_id=customer_id)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many messages. Please wait a few minutes and try again."
                },
            )
        thread_id = f"{customer_id}:{payload.chat_id}"
        log_event(
            log_path,
            "message_in",
            thread_id=thread_id,
            customer_id=customer_id,
            text=payload.message,
            chars=len(payload.message),
        )

        if not _claim_direct_refund_attempt(
            request.app, customer_id, payload.chat_id, payload.message
        ):
            log_event(log_path, "rate_limited", level="WARNING",
                      customer_id=customer_id, thread_id=thread_id, rule="refund_limit")
            return {"chat_id": payload.chat_id, "reply": _REFUND_LIMIT_REPLY,
                    "sources": [], "ticket": None}

        direct_refund = try_direct_refund(
            store, desk, model, log_path, customers, customer_id, payload.message
        )
        if direct_refund is not None:
            result = direct_refund["result"]
            if result["result"] == "paid":
                reply = (f"Your refund for {direct_refund['sku']} on {direct_refund['order_id']} "
                         f"was approved for Rs {result['amount']} ({result['refund_id']}).")
            elif result["result"] == "ticket":
                reply = (f"Your Rs {result['amount']} refund request is with our team. "
                         f"Ticket {result['ticket_id']} is {result['status']}; they reply within 24 hours.")
            else:
                reply = f"I can’t approve that refund: {result['message']}"
            ticket = ({"ticket_id": result["ticket_id"], "status": result["status"]}
                      if result["result"] == "ticket" else None)
            log_event(log_path, "message_out", thread_id=thread_id,
                      customer_id=customer_id, text=reply)
            return {"chat_id": payload.chat_id, "reply": reply, "sources": [], "ticket": ticket}

        ticket = None
        reason = _detect_handover(payload.message)
        if reason:
            triage = _triage_fields(payload.message, model)
            order_id = triage.get("order_id")
            if order_id:
                order = store.get_order(order_id)
                if order is None or order_id not in customers.get(customer_id, {}).get(
                    "order_ids", []
                ):
                    order_id = None
            created = desk.create(
                customer_id=customer_id,
                reason=reason,
                summary=payload.message.strip()[:200] or "Customer needs help",
                category=triage.get("category", "other"),
                priority=triage.get("priority"),
                order_id=order_id,
            )
            if created.get("ok"):
                ticket = {"ticket_id": created["ticket_id"], "status": created["status"]}
                log_event(
                    log_path,
                    "ticket_created",
                    customer_id=customer_id,
                    ticket_id=ticket["ticket_id"],
                    reason=reason,
                    priority=created.get("priority"),
                )
                log_event(
                    log_path,
                    "escalated",
                    customer_id=customer_id,
                    reason=reason,
                    ticket_id=ticket["ticket_id"],
                )

        result = chat_once(app.state.agent, customer_id, payload.chat_id, payload.message)
        reply = result["reply"]
        if result["ticket"]:
            ticket = result["ticket"]
        if ticket and (
            ticket["ticket_id"] not in reply or "24 hours" not in reply.casefold()
        ):
            reply = (
                f"{reply.rstrip()}\n\nTicket {ticket['ticket_id']} is {ticket['status']}. "
                "Our team replies within 24 hours."
            )

        log_event(
            log_path,
            "message_out",
            thread_id=thread_id,
            customer_id=customer_id,
            text=reply,
        )
        return {
            "chat_id": payload.chat_id,
            "reply": reply,
            "sources": result["sources"],
            "ticket": ticket,
        }

    @app.post("/api/chat/stream")
    async def chat_stream(payload: ChatRequest, request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        if not _accept_customer_message(request.app, customer_id):
            log_event(log_path, "rate_limited", level="WARNING", customer_id=customer_id)
            return JSONResponse(status_code=429, content={"detail": "Too many messages. Please wait a few minutes and try again."})
        thread_id = f"{customer_id}:{payload.chat_id}"
        log_event(log_path, "message_in", thread_id=thread_id,
                  customer_id=customer_id, text=payload.message, chars=len(payload.message))

        async def events():
            ticket = None
            response_text = ""
            raw_response_text = ""
            emitted_response_text = ""
            try:
                if not _claim_direct_refund_attempt(
                    request.app, customer_id, payload.chat_id, payload.message
                ):
                    log_event(log_path, "rate_limited", level="WARNING",
                              customer_id=customer_id, thread_id=thread_id,
                              rule="refund_limit")
                    response_text = _REFUND_LIMIT_REPLY
                    yield f"data: {json.dumps({'type': 'delta', 'text': response_text}, ensure_ascii=False)}\n\n"
                    yield f"data: {json.dumps({'type': 'done', 'chat_id': payload.chat_id, 'reply': response_text, 'ticket': None}, ensure_ascii=False)}\n\n"
                    return
                direct_refund = try_direct_refund(
                    store, desk, model, log_path, customers, customer_id, payload.message
                )
                if direct_refund is not None:
                    result = direct_refund["result"]
                    if result["result"] == "paid":
                        response_text = (f"Your refund for {direct_refund['sku']} on {direct_refund['order_id']} "
                                         f"was approved for Rs {result['amount']} ({result['refund_id']}).")
                    elif result["result"] == "ticket":
                        response_text = (f"Your Rs {result['amount']} refund request is with our team. "
                                         f"Ticket {result['ticket_id']} is {result['status']}; they reply within 24 hours.")
                    else:
                        response_text = f"I can’t approve that refund: {result['message']}"
                    ticket = ({"ticket_id": result["ticket_id"], "status": result["status"]}
                              if result["result"] == "ticket" else None)
                    log_event(log_path, "message_out", thread_id=thread_id,
                              customer_id=customer_id, text=response_text)
                    yield f"data: {json.dumps({'type': 'delta', 'text': response_text}, ensure_ascii=False)}\n\n"
                    yield f"data: {json.dumps({'type': 'done', 'chat_id': payload.chat_id, 'reply': response_text, 'ticket': ticket}, ensure_ascii=False)}\n\n"
                    return
                reason = _detect_handover(payload.message)
                if reason:
                    priorities = {"safety": "urgent", "legal": "high"}
                    created = desk.create(
                        customer_id=customer_id,
                        reason=reason,
                        summary=payload.message.strip()[:200] or "Customer needs help",
                        category="other",
                        priority=priorities.get(reason, "normal"),
                    )
                    if created.get("ok"):
                        ticket = {"ticket_id": created["ticket_id"], "status": created["status"]}
                        response_text = "I’ve passed this to our support team."
                        log_event(log_path, "ticket_created", customer_id=customer_id,
                                  ticket_id=ticket["ticket_id"], reason=reason)
                        log_event(log_path, "escalated", customer_id=customer_id,
                                  reason=reason, ticket_id=ticket["ticket_id"])
                else:
                    from copilot.customer_agent import (
                        CustomerContext, _CURRENT_CUSTOMER_ID, _evidence,
                        _reply_text, _turn_messages,
                    )
                    from copilot.customer_replies import safe_stream_text, visible_text

                    token = _CURRENT_CUSTOMER_ID.set(customer_id)
                    final_state = None
                    try:
                        stream = app.state.agent.astream(
                            {"messages": [{"role": "user", "content": payload.message}]},
                            config={"configurable": {"thread_id": thread_id}},
                            context=CustomerContext(customer_id=customer_id),
                            stream_mode=["messages", "values"],
                        )
                        async for mode, chunk in stream:
                            if mode == "messages":
                                message, _metadata = chunk
                                if (message.__class__.__name__.startswith("AIMessage")
                                        and hasattr(message, "content")
                                        and not getattr(message, "tool_call_chunks", None)
                                        and not getattr(message, "tool_calls", None)):
                                    chunk_text = visible_text(message.content)
                                    if chunk_text:
                                        raw_response_text += chunk_text
                                        safe_prefix = safe_stream_text(raw_response_text)
                                        if safe_prefix.startswith(emitted_response_text):
                                            delta = safe_prefix[len(emitted_response_text):]
                                            emitted_response_text = safe_prefix
                                            if delta:
                                                response_text = emitted_response_text
                                                yield f"data: {json.dumps({'type': 'delta', 'text': delta}, ensure_ascii=False)}\n\n"
                            elif mode == "values":
                                final_state = chunk
                    finally:
                        _CURRENT_CUSTOMER_ID.reset(token)

                    if final_state is not None:
                        turn = _turn_messages(final_state.get("messages", []))
                        _sources, ticket = _evidence(turn)
                        response_text = _reply_text(turn)
                if ticket and (ticket["ticket_id"] not in response_text or "24 hours" not in response_text.casefold()):
                    response_text = f"{response_text.rstrip()} Ticket {ticket['ticket_id']} is {ticket['status']}. Our team replies within 24 hours."
                log_event(log_path, "message_out", thread_id=thread_id,
                          customer_id=customer_id, text=response_text)
                yield f"data: {json.dumps({'type': 'done', 'chat_id': payload.chat_id, 'reply': response_text, 'ticket': ticket}, ensure_ascii=False)}\n\n"
            except GeneratorExit:
                raise
            except Exception as error:
                log_event(log_path, "error", where="web_stream",
                          error=type(error).__name__, customer_id=customer_id)
                yield f"data: {json.dumps({'type': 'error', 'detail': 'I could not finish that reply. Check your connection and try again.'})}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.get("/api/tickets")
    def my_tickets(request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        return {"tickets": desk.for_customer(customer_id)}

    @app.get("/api/shop/products")
    def shop_products(request: Request):
        if current_customer(request) is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        return {"products": store.list_products()}

    @app.get("/api/shop/orders")
    def shop_orders(request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        return {"orders": [
            order for order_id in customers.get(customer_id, {}).get("order_ids", [])
            if (order := store.get_order(order_id)) is not None
        ]}

    @app.post("/api/shop/orders", status_code=201)
    def place_shop_order(payload: ShopOrderRequest, request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        result = store.create_customer_order(
            customer_id, customers[customer_id], [line.model_dump() for line in payload.items]
        )
        if not result["ok"]:
            return JSONResponse(status_code=422, content={"detail": result["error"]})
        customers[customer_id]["order_ids"].append(result["order_id"])
        return {"order": store.get_order(result["order_id"])}

    @app.post("/api/shop/orders/{order_id}/cancel")
    def request_shop_order_cancel(order_id: str, request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        known = customers.get(customer_id, {}).get("order_ids", [])
        order = store.get_order(order_id) if store.owns_order(customer_id, order_id, known) else None
        if order is None:
            return JSONResponse(status_code=404, content={"detail": "Order not found."})
        if order["status"] != "placed":
            return JSONResponse(status_code=409, content={"detail": "Only placed orders can be submitted for cancellation."})
        created = desk.create(
            customer_id=customer_id, reason="asked_for_human",
            summary=f"Please cancel order {order['order_id']}",
            category="order_status", priority="normal", order_id=order["order_id"],
        )
        if not created.get("ok"):
            return JSONResponse(status_code=400, content={"detail": "Could not create a cancellation request."})
        return {"ticket_id": created["ticket_id"], "status": created["status"], "order_status": order["status"]}

    return app
