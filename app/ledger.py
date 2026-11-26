from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List
from uuid import uuid4


class LedgerError(Exception):
    """Base error for ledger operations."""


class AccountNotFoundError(LedgerError):
    """Raised when a referenced account does not exist."""


class InsufficientFundsError(LedgerError):
    """Raised when a source account lacks funds for a debit."""


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: str
    transfer_id: str
    account_id: str
    delta: Decimal
    created_at: str


@dataclass(frozen=True)
class Transfer:
    transfer_id: str
    from_account: str
    to_account: str
    amount: Decimal
    currency: str
    idempotency_key: str
    created_at: str


@dataclass
class Account:
    account_id: str
    owner: str
    currency: str
    allow_overdraft: bool = False
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class LedgerService:
    """In-memory double-entry ledger with idempotent transfer execution."""

    def __init__(self) -> None:
        self._accounts: Dict[str, Account] = {}
        self._entries: Dict[str, List[LedgerEntry]] = {}
        self._transfers_by_key: Dict[str, Transfer] = {}

    def create_account(
        self,
        owner: str,
        currency: str = "USD",
        initial_balance: Decimal = Decimal("0"),
        allow_overdraft: bool = False,
    ) -> Account:
        if initial_balance < Decimal("0"):
            raise LedgerError("Initial balance cannot be negative")
        account_id = str(uuid4())
        account = Account(
            account_id=account_id,
            owner=owner.strip(),
            currency=currency.upper(),
            allow_overdraft=allow_overdraft,
        )
        self._accounts[account_id] = account
        self._entries[account_id] = []
        if initial_balance > Decimal("0"):
            self._entries[account_id].append(
                LedgerEntry(
                    entry_id=str(uuid4()),
                    transfer_id="opening-balance",
                    account_id=account_id,
                    delta=initial_balance,
                    created_at=account.created_at,
                )
            )
        return account

    def get_account(self, account_id: str) -> Account:
        account = self._accounts.get(account_id)
        if not account:
            raise AccountNotFoundError(f"Account {account_id} not found")
        return account

    def get_balance(self, account_id: str) -> Decimal:
        self.get_account(account_id)
        return sum((entry.delta for entry in self._entries[account_id]), Decimal("0"))

    def transfer(
        self,
        from_account: str,
        to_account: str,
        amount: Decimal,
        idempotency_key: str,
    ) -> Transfer:
        if idempotency_key in self._transfers_by_key:
            return self._transfers_by_key[idempotency_key]

        if from_account == to_account:
            raise LedgerError("Source and destination accounts must differ")
        if amount <= Decimal("0"):
            raise LedgerError("Transfer amount must be greater than zero")

        source = self.get_account(from_account)
        dest = self.get_account(to_account)
        if source.currency != dest.currency:
            raise LedgerError("Cross-currency transfers require FX settlement")

        current_balance = self.get_balance(from_account)
        if not source.allow_overdraft and current_balance < amount:
            raise InsufficientFundsError("Insufficient funds for transfer")

        now = datetime.now(timezone.utc).isoformat()
        transfer_id = str(uuid4())
        transfer = Transfer(
            transfer_id=transfer_id,
            from_account=from_account,
            to_account=to_account,
            amount=amount,
            currency=source.currency,
            idempotency_key=idempotency_key,
            created_at=now,
        )

        self._entries[from_account].append(
            LedgerEntry(
                entry_id=str(uuid4()),
                transfer_id=transfer_id,
                account_id=from_account,
                delta=-amount,
                created_at=now,
            )
        )
        self._entries[to_account].append(
            LedgerEntry(
                entry_id=str(uuid4()),
                transfer_id=transfer_id,
                account_id=to_account,
                delta=amount,
                created_at=now,
            )
        )
        self._transfers_by_key[idempotency_key] = transfer
        return transfer
