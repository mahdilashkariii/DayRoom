from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import re
from typing import Any


@dataclass
class InvoiceResult:
    status: str
    invoice: dict[str, Any]
    errors: list[str]
    warnings: list[str]
    journal_entry_draft: dict[str, Any] | None
    execution_status: str = "DRAFT_ONLY_NOT_POSTED"


def _clean_text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _valid_iso_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def _invoice_key(ref: dict[str, Any]) -> tuple[str, str, str]:
    return tuple(
        _clean_text(ref.get(field)).casefold()
        for field in ("company_id", "supplier_id", "invoice_number")
    )  # type: ignore[return-value]


def process_purchase_invoice(
    invoice: dict[str, Any],
    known_invoice_refs: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Validate normalized purchase-invoice data and build a draft journal entry.

    This function never posts entries, changes accounting records, or initiates payments.
    Monetary values must be integer minor units (for example, rial minor units as
    represented by the upstream system); currency-specific scale is not inferred here.
    """
    if not isinstance(invoice, dict):
        invoice = {}

    errors: list[str] = []
    warnings: list[str] = []
    known_invoice_refs = known_invoice_refs or []

    required_text = (
        "company_id",
        "supplier_id",
        "invoice_number",
        "invoice_date",
        "currency",
        "expense_account",
        "accounts_payable_account",
    )
    for field in required_text:
        if not _clean_text(invoice.get(field)):
            errors.append(f"Missing or invalid required field: {field}")

    invoice_date = _clean_text(invoice.get("invoice_date"))
    if invoice_date and not _valid_iso_date(invoice_date):
        errors.append("invoice_date must be a valid ISO date in YYYY-MM-DD format.")

    currency = _clean_text(invoice.get("currency"))
    if currency and not re.fullmatch(r"[A-Za-z]{3}", currency):
        errors.append("currency must be a 3-letter currency code, such as IRR or USD.")

    amount_fields = ("subtotal_minor", "tax_minor", "total_minor")
    amounts_valid = True
    for field in amount_fields:
        value = invoice.get(field)
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{field} must be an integer minor-unit amount.")
            amounts_valid = False
        elif value < 0:
            errors.append(f"{field} cannot be negative.")
            amounts_valid = False

    if amounts_valid:
        subtotal = invoice["subtotal_minor"]
        tax = invoice["tax_minor"]
        total = invoice["total_minor"]
        if subtotal + tax != total:
            errors.append("Arithmetic mismatch: subtotal_minor + tax_minor must equal total_minor.")
        if total == 0:
            warnings.append("Invoice total is zero; review the source document.")
        if subtotal == 0 and tax > 0:
            errors.append("Tax cannot be greater than zero when subtotal is zero.")

    if not errors:
        key = _invoice_key(invoice)
        for ref in known_invoice_refs:
            if not isinstance(ref, dict):
                continue
            ref_key = _invoice_key(ref)
            if all(key) and key == ref_key:
                errors.append(
                    "Possible duplicate invoice: matching company, supplier and invoice number."
                )
                break

    draft: dict[str, Any] | None = None
    status = "NEEDS_REVIEW"

    if not errors:
        tax_account = _clean_text(invoice.get("input_tax_account"))
        if invoice["tax_minor"] > 0 and not tax_account:
            tax_account = "INPUT_TAX_REVIEW_REQUIRED"
            warnings.append(
                "Input-tax account is missing; a placeholder was used. Map and verify it before posting."
            )

        lines = [
            {
                "account": _clean_text(invoice["expense_account"]),
                "debit_minor": invoice["subtotal_minor"],
                "credit_minor": 0,
            }
        ]
        if invoice["tax_minor"] > 0:
            lines.append(
                {"account": tax_account, "debit_minor": invoice["tax_minor"], "credit_minor": 0}
            )
        lines.append(
            {
                "account": _clean_text(invoice["accounts_payable_account"]),
                "debit_minor": 0,
                "credit_minor": invoice["total_minor"],
            }
        )

        debit_total = sum(line["debit_minor"] for line in lines)
        credit_total = sum(line["credit_minor"] for line in lines)
        if debit_total != credit_total:
            errors.append("Generated journal draft is not balanced.")
        else:
            draft = {
                "entry_type": "purchase_invoice",
                "company_id": _clean_text(invoice["company_id"]),
                "date": invoice_date,
                "currency": currency.upper(),
                "description": f"Purchase invoice {_clean_text(invoice['invoice_number'])}",
                "source_invoice": {
                    "supplier_id": _clean_text(invoice["supplier_id"]),
                    "invoice_number": _clean_text(invoice["invoice_number"]),
                },
                "lines": lines,
                "debit_total_minor": debit_total,
                "credit_total_minor": credit_total,
                "posting_state": "DRAFT",
            }
            status = "PARTIALLY_COMPLETED"

    return asdict(
        InvoiceResult(
            status=status,
            invoice=dict(invoice),
            errors=errors,
            warnings=warnings,
            journal_entry_draft=draft,
        )
    )
