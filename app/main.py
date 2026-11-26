from __future__ import annotations

from decimal import Decimal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .ledger import (
    AccountNotFoundError,
    InsufficientFundsError,
    LedgerError,
    LedgerService,
)

app = FastAPI(title="FastAPI Double-Entry Ledger Service", version="1.0.0")
ledger = LedgerService()


class CreateAccountRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=120)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    initial_balance: Decimal = Field(default=Decimal("0"), ge=0)


class TransferRequest(BaseModel):
    from_account: str
    to_account: str
    amount: Decimal = Field(gt=0)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/accounts", status_code=201)
def create_account(payload: CreateAccountRequest) -> dict[str, str]:
    account = ledger.create_account(
        owner=payload.owner,
        currency=payload.currency,
        initial_balance=payload.initial_balance,
    )
    balance = ledger.get_balance(account.account_id)
    return {
        "account_id": account.account_id,
        "owner": account.owner,
        "currency": account.currency,
        "balance": str(balance),
    }


@app.get("/v1/accounts/{account_id}")
def get_account(account_id: str) -> dict[str, str]:
    try:
        account = ledger.get_account(account_id)
        balance = ledger.get_balance(account_id)
    except AccountNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "account_id": account.account_id,
        "owner": account.owner,
        "currency": account.currency,
        "balance": str(balance),
    }


@app.post("/v1/transfers", status_code=201)
def create_transfer(
    payload: TransferRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
) -> dict[str, str]:
    try:
        transfer = ledger.transfer(
            from_account=payload.from_account,
            to_account=payload.to_account,
            amount=payload.amount,
            idempotency_key=idempotency_key,
        )
    except AccountNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InsufficientFundsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except LedgerError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "transfer_id": transfer.transfer_id,
        "from_account": transfer.from_account,
        "to_account": transfer.to_account,
        "amount": str(transfer.amount),
        "currency": transfer.currency,
        "idempotency_key": transfer.idempotency_key,
    }
