import json
from .processor import process_purchase_invoice

sample = {
    "company_id": "DAYROOM-DEMO",
    "supplier_id": "SUP-001",
    "invoice_number": "INV-2026-001",
    "invoice_date": "2026-12-27",
    "currency": "IRR",
    "subtotal_minor": 1000000,
    "tax_minor": 100000,
    "total_minor": 1100000,
    "expense_account": "EXPENSE-GENERAL",
    "input_tax_account": "INPUT-VAT",
    "accounts_payable_account": "AP-TRADE"
}
print(json.dumps(process_purchase_invoice(sample), ensure_ascii=False, indent=2))
