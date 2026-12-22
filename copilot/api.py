"""FastAPI backend for the QuickBasket customer assistant."""

from __future__ import annotations

import os
import secrets
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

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


class ChatRequest(BaseModel):
    chat_id: str
    message: str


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


def create_app(
    model=None,
    store=None,
    desk=None,
    search=None,
    customers=None,
    log_path="logs/copilot.jsonl",
    frontend_origin=None,
    max_messages=None,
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
    search = search if search is not None else _default_search()
    desk = desk if desk is not None else _default_desk()

    app = FastAPI(title="QuickBasket Customer Assistant")
    app.state.sessions = {}
    app.state.message_times = {}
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

        now = time.time()
        recent = [
            moment
            for moment in app.state.message_times.get(customer_id, [])
            if moment > now - WINDOW_SECONDS
        ]
        if len(recent) >= app.state.max_messages:
            log_event(log_path, "rate_limited", level="WARNING", customer_id=customer_id)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many messages. Please wait a few minutes and try again."
                },
            )
        recent.append(now)
        app.state.message_times[customer_id] = recent

        thread_id = f"{customer_id}:{payload.chat_id}"
        log_event(
            log_path,
            "message_in",
            thread_id=thread_id,
            customer_id=customer_id,
            text=payload.message,
            chars=len(payload.message),
        )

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

    @app.get("/api/tickets")
    def my_tickets(request: Request):
        customer_id = current_customer(request)
        if customer_id is None:
            return JSONResponse(status_code=401, content={"detail": "Not authenticated."})
        return {"tickets": desk.for_customer(customer_id)}

    return app
