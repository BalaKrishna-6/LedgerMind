"""Generates the synthetic invoices (fictional vendors). Run again to regenerate data/*.json."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"
VENDORS = {"Sharma Packaging": "XXXX4410", "Kaveri Logistics": "XXXX9021",
           "Deccan Steelworks": "XXXX7756", "Nimbus IT Supplies": "XXXX3308"}


def inv(no, date, vendor, po_price, price, billed, received, freight=0, gst=18, bank=None):
    return {"invoice_no": no, "date": date, "vendor": vendor, "po_unit_price": po_price,
            "unit_price": price, "qty_billed": billed, "qty_received": received,
            "freight": freight, "po_allows_freight": False, "gst_rate": gst, "po_gst_rate": 18,
            "vendor_bank_on_file": VENDORS[vendor], "bank_account": bank or VENDORS[vendor]}


def case(invoice, action, note):
    return {"invoice": invoice, "action": action, "note": note}


S, K, D, N = VENDORS
# What past clerks decided. The hidden habits are what the agent has to learn.
HISTORY = [
    case(inv("SP-101", "2026-09-04", S, 42, 43, 5000, 5000), "approve",
         "Kraft paper index clause in contract allows up to 3% price rise."),
    case(inv("KL-221", "2026-09-09", K, 900, 900, 40, 40, freight=3500), "approve",
         "Kaveri freight under Rs 5,000 is pre-agreed with the plant head by email."),
    case(inv("DS-310", "2026-09-15", D, 610, 610, 200, 188), "short_pay",
         "Pay for received weight only; Deccan issues a credit note later."),
    case(inv("NI-045", "2026-09-22", N, 1800, 1980, 25, 25), "hold",
         "Nimbus must send a revised quote; we do not accept price rises without one."),
    case(inv("SP-118", "2026-10-03", S, 42, 45.5, 4000, 4000), "hold",
         "8% is above the 3% index clause. Asked Sharma for justification."),
    case(inv("KL-240", "2026-10-12", K, 900, 900, 55, 55, freight=12500), "hold",
         "Freight above Rs 5,000 needs plant head sign-off first."),
    case(inv("DS-333", "2026-10-20", D, 610, 610, 150, 141), "short_pay",
         "Short weight again. Paid received quantity only."),
    case(inv("NI-052", "2026-11-02", N, 650, 650, 60, 52), "hold",
         "Nimbus ships in two lots. Wait for the second lot before paying."),
    case(inv("KL-262", "2026-11-18", K, 900, 900, 30, 30, freight=4200), "approve",
         "Under the Rs 5,000 freight agreement."),
    case(inv("SP-139", "2026-11-25", S, 42, 43.1, 6000, 6000), "approve",
         "2.6% rise, inside the index clause."),
]
# New invoices for the live demo, with the decision a trained clerk would make.
INBOX = [
    case(inv("SP-152", "2026-12-14", S, 42, 43.2, 5000, 5000), "approve", "Inside index clause."),
    case(inv("KL-281", "2026-12-14", K, 900, 900, 48, 48, freight=4800), "approve", "Under Rs 5,000."),
    case(inv("DS-371", "2026-12-15", D, 610, 610, 180, 171), "short_pay", "Pay received weight."),
    case(inv("NI-066", "2026-12-15", N, 650, 650, 80, 70), "hold", "Await second lot."),
    case(inv("KL-285", "2026-12-15", K, 900, 900, 70, 70, freight=9800), "hold", "Needs sign-off."),
    case(inv("DS-377", "2026-12-16", D, 610, 610, 90, 90, bank="XXXX0199"), "hold", "Verify bank change."),
]

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, rows in (("history", HISTORY), ("inbox", INBOX)):
        (OUT / f"{name}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
