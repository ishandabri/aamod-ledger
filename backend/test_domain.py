import unittest
from datetime import date

from app.main import Base, Category, LedgerEntry, OpeningBalance, enrich, monthly_rows, snapshot
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


class LedgerDomainTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)

    def test_enrich_keeps_whole_rupee_running_balance(self):
        first = LedgerEntry(effective_date=date(2026, 1, 1), category=Category.deposit, description='Pay-in', amount=100, revision=1)
        second = LedgerEntry(effective_date=date(2026, 1, 2), category=Category.expense, description='Groceries', amount=35, revision=1)
        rows = enrich([first, second], opening=10)
        self.assertEqual([row['balance'] for row in rows], [10, 110, 75])
        self.assertEqual(rows[2]['debit'], 35)

    def test_snapshot_contains_audited_fields(self):
        entry = LedgerEntry(effective_date=date(2026, 2, 3), category=Category.withdraw, description='Cash', amount=50)
        self.assertEqual(snapshot(entry), {'effective_date': '2026-02-03', 'category': 'withdraw', 'description': 'Cash', 'amount': 50})

    def test_monthly_rows_carry_opening_and_close_forward(self):
        with Session(self.engine) as s:
            s.add(OpeningBalance(id=1, amount=1000, effective_date=date(2026, 1, 15)))
            s.add_all([
                LedgerEntry(effective_date=date(2026, 1, 20), category=Category.deposit, description='Pay-in', amount=200, revision=1, created_by=1, updated_by=1),
                LedgerEntry(effective_date=date(2026, 2, 2), category=Category.expense, description='Food', amount=50, revision=1, created_by=1, updated_by=1),
            ])
            s.commit()
            january = monthly_rows(s, '2026-01')
            february = monthly_rows(s, '2026-02')
            self.assertEqual([row['balance'] for row in january['rows']], [1000, 1200, 1200])
            self.assertEqual(february['rows'][0]['balance'], 1200)
            self.assertEqual(february['rows'][-1]['balance'], 1150)

    def test_future_empty_month_has_opening_without_close(self):
        with Session(self.engine) as s:
            s.add(OpeningBalance(id=1, amount=1000, effective_date=date(2026, 1, 15)))
            s.commit()
            result = monthly_rows(s, '2027-01')
            self.assertFalse(result['has_closing'])
            self.assertEqual(len(result['rows']), 1)

    def test_unconfigured_month_returns_setup_state(self):
        with Session(self.engine) as s:
            s.add(OpeningBalance(id=1, amount=0))
            s.commit()
            result = monthly_rows(s, '2026-12')
            self.assertFalse(result['configured'])
            self.assertIsNone(result['opening_date'])
            self.assertEqual(result['rows'], [])


if __name__ == '__main__':
    unittest.main()
