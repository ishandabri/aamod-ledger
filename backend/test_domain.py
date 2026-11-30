import unittest
from datetime import date

from app.main import Category, LedgerEntry, enrich, snapshot


class LedgerDomainTests(unittest.TestCase):
    def test_enrich_keeps_whole_rupee_running_balance(self):
        first = LedgerEntry(effective_date=date(2026, 1, 1), category=Category.deposit, description='Pay-in', amount=100, revision=1)
        second = LedgerEntry(effective_date=date(2026, 1, 2), category=Category.expense, description='Groceries', amount=35, revision=1)
        rows = enrich([first, second], opening=10)
        self.assertEqual([row['balance'] for row in rows], [10, 110, 75])
        self.assertEqual(rows[2]['debit'], 35)

    def test_snapshot_contains_audited_fields(self):
        entry = LedgerEntry(effective_date=date(2026, 2, 3), category=Category.withdraw, description='Cash', amount=50)
        self.assertEqual(snapshot(entry), {'effective_date': '2026-02-03', 'category': 'withdraw', 'description': 'Cash', 'amount': 50})


if __name__ == '__main__':
    unittest.main()
