import unittest
from employees.accountant.skills.accounting_operations.acc_002_purchase_invoice.processor import process_purchase_invoice

BASE = {
    "company_id": "C1",
    "supplier_id": "S1",
    "invoice_number": "INV-1",
    "invoice_date": "2026-12-27",
    "currency": "IRR",
    "subtotal_minor": 1000,
    "tax_minor": 100,
    "total_minor": 1100,
    "expense_account": "EXP",
    "input_tax_account": "VAT-IN",
    "accounts_payable_account": "AP",
}


class TestPurchaseInvoice(unittest.TestCase):
    def test_valid_invoice_creates_balanced_draft(self):
        result = process_purchase_invoice(BASE)
        self.assertEqual(result["status"], "PARTIALLY_COMPLETED")
        draft = result["journal_entry_draft"]
        self.assertIsNotNone(draft)
        self.assertEqual(draft["debit_total_minor"], draft["credit_total_minor"])
        self.assertEqual(draft["posting_state"], "DRAFT")
        self.assertEqual(result["execution_status"], "DRAFT_ONLY_NOT_POSTED")

    def test_arithmetic_mismatch_is_rejected(self):
        result = process_purchase_invoice({**BASE, "total_minor": 1200})
        self.assertEqual(result["status"], "NEEDS_REVIEW")
        self.assertIsNone(result["journal_entry_draft"])

    def test_duplicate_is_flagged_case_insensitively(self):
        refs = [{"company_id": "c1", "supplier_id": "s1", "invoice_number": "inv-1"}]
        result = process_purchase_invoice(BASE, refs)
        self.assertEqual(result["status"], "NEEDS_REVIEW")
        self.assertTrue(any("duplicate" in e.lower() for e in result["errors"]))

    def test_missing_currency_is_rejected(self):
        result = process_purchase_invoice({**BASE, "currency": ""})
        self.assertEqual(result["status"], "NEEDS_REVIEW")

    def test_invalid_date_is_rejected(self):
        result = process_purchase_invoice({**BASE, "invoice_date": "27-12-2026"})
        self.assertTrue(any("ISO date" in e for e in result["errors"]))
        self.assertIsNone(result["journal_entry_draft"])

    def test_invalid_currency_code_is_rejected(self):
        result = process_purchase_invoice({**BASE, "currency": "RIAL"})
        self.assertTrue(any("3-letter" in e for e in result["errors"]))

    def test_boolean_amount_is_rejected(self):
        result = process_purchase_invoice({**BASE, "tax_minor": True, "total_minor": 1001})
        self.assertTrue(any("tax_minor" in e for e in result["errors"]))

    def test_negative_amount_is_rejected(self):
        result = process_purchase_invoice({**BASE, "tax_minor": -1, "total_minor": 999})
        self.assertTrue(any("cannot be negative" in e for e in result["errors"]))

    def test_missing_tax_account_uses_review_placeholder(self):
        invoice = {key: value for key, value in BASE.items() if key != "input_tax_account"}
        result = process_purchase_invoice(invoice)
        self.assertEqual(result["status"], "PARTIALLY_COMPLETED")
        self.assertEqual(result["journal_entry_draft"]["lines"][1]["account"], "INPUT_TAX_REVIEW_REQUIRED")
        self.assertTrue(result["warnings"])

    def test_zero_total_is_flagged_with_warning(self):
        invoice = {**BASE, "subtotal_minor": 0, "tax_minor": 0, "total_minor": 0}
        result = process_purchase_invoice(invoice)
        self.assertEqual(result["status"], "PARTIALLY_COMPLETED")
        self.assertTrue(any("zero" in warning.lower() for warning in result["warnings"]))

    def test_invoice_is_never_posted(self):
        result = process_purchase_invoice(BASE)
        self.assertEqual(result["execution_status"], "DRAFT_ONLY_NOT_POSTED")
        self.assertEqual(result["journal_entry_draft"]["posting_state"], "DRAFT")


if __name__ == "__main__":
    unittest.main()
