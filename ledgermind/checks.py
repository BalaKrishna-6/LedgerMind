"""Deterministic three-way match (PO, goods receipt, invoice). No LLM does arithmetic here."""

ACTIONS = ("approve", "short_pay", "hold", "reject")


def find_exceptions(inv, seen_numbers=()):
    found = []
    if inv["invoice_no"] in seen_numbers:
        found.append(("duplicate_invoice", f"Invoice number {inv['invoice_no']} was already processed"))
    if inv["unit_price"] > inv["po_unit_price"]:
        pct = (inv["unit_price"] / inv["po_unit_price"] - 1) * 100
        found.append(("price_variance", f"Unit price is {pct:.1f}% above the PO"))
    if inv["qty_billed"] > inv["qty_received"]:
        short = inv["qty_billed"] - inv["qty_received"]
        found.append(("quantity_short", f"Billed {inv['qty_billed']}, received {inv['qty_received']} ({short} short)"))
    if inv.get("freight", 0) > 0 and not inv.get("po_allows_freight", False):
        found.append(("unplanned_freight", f"Freight of Rs {inv['freight']:,} is not on the PO"))
    if inv["gst_rate"] != inv["po_gst_rate"]:
        found.append(("tax_mismatch", f"GST {inv['gst_rate']}% on invoice, {inv['po_gst_rate']}% on PO"))
    if inv["bank_account"] != inv["vendor_bank_on_file"]:
        found.append(("bank_change", "Bank account differs from the vendor master"))
    return [{"type": t, "detail": d} for t, d in found]


def guardrail(exceptions):
    """Controls that memory and the LLM are never allowed to override."""
    types = {e["type"] for e in exceptions}
    if "duplicate_invoice" in types:
        return "reject", "Control: a duplicate invoice is never paid."
    if "bank_change" in types:
        return "hold", "Control: verify a changed bank account by calling a known vendor contact."
    return None
