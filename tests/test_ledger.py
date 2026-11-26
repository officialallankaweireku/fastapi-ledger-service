import unittest
from decimal import Decimal

from app.ledger import InsufficientFundsError, LedgerError, LedgerService


class LedgerServiceTests(unittest.TestCase):
    def test_double_entry_transfer_conserves_total_balance(self) -> None:
        ledger = LedgerService()
        alice = ledger.create_account("Alice", "USD", Decimal("250.00"))
        bob = ledger.create_account("Bob", "USD", Decimal("50.00"))

        transfer = ledger.transfer(
            from_account=alice.account_id,
            to_account=bob.account_id,
            amount=Decimal("75.50"),
            idempotency_key="req-001",
        )

        self.assertEqual(transfer.amount, Decimal("75.50"))
        self.assertEqual(ledger.get_balance(alice.account_id), Decimal("174.50"))
        self.assertEqual(ledger.get_balance(bob.account_id), Decimal("125.50"))

    def test_idempotent_replay_returns_same_transfer_without_double_debit(self) -> None:
        ledger = LedgerService()
        alice = ledger.create_account("Alice", "USD", Decimal("100.00"))
        bob = ledger.create_account("Bob", "USD", Decimal("0.00"))

        first = ledger.transfer(alice.account_id, bob.account_id, Decimal("40.00"), "idem-xyz")
        second = ledger.transfer(alice.account_id, bob.account_id, Decimal("40.00"), "idem-xyz")

        self.assertEqual(first.transfer_id, second.transfer_id)
        self.assertEqual(ledger.get_balance(alice.account_id), Decimal("60.00"))
        self.assertEqual(ledger.get_balance(bob.account_id), Decimal("40.00"))

    def test_rejects_insufficient_funds_and_non_positive_amounts(self) -> None:
        ledger = LedgerService()
        alice = ledger.create_account("Alice", "USD", Decimal("20.00"))
        bob = ledger.create_account("Bob", "USD", Decimal("0.00"))

        with self.assertRaises(InsufficientFundsError):
            ledger.transfer(alice.account_id, bob.account_id, Decimal("50.00"), "idem-fail")

        with self.assertRaises(LedgerError):
            ledger.transfer(alice.account_id, bob.account_id, Decimal("-5.00"), "idem-neg")


if __name__ == "__main__":
    unittest.main()
