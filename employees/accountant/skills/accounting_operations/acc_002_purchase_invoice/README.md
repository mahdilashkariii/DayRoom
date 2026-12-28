# ACC-002 — Purchase Invoice Processing (local prototype)

This prototype accepts an already-extracted, normalized invoice as JSON.
It validates arithmetic and required fields, checks duplicates against the supplied
reference list, and prepares a balanced journal-entry draft. It does NOT perform OCR,
connect to accounting software, write to a company ledger, post an entry or pay a supplier.

## Input
Required: company_id, supplier_id, invoice_number, invoice_date, currency,
subtotal_minor, tax_minor, total_minor, expense_account, accounts_payable_account.
Amounts are integer minor units (for example, rial/toman units chosen consistently).
Do not mix currencies or units inside one invoice.

## Run tests
From this folder's parent project root:
`python3 -m unittest discover -s employees/accountant/tests -v`

## Run the sample
`python3 -m employees.accountant.skills.accounting_operations.acc_002_purchase_invoice.example`
