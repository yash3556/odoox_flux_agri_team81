from html import escape


def build_invoice_html(view: dict, farmer: dict, payments: list[dict]) -> str:
    pay_rows = "".join(
        f"<tr><td>{escape(p.get('receipt_number',''))}</td>"
        f"<td>{escape(p.get('payment_date') or str(p.get('paid_at',''))[:10])}</td>"
        f"<td>{escape(p.get('method',''))}</td>"
        f"<td>{escape(p.get('reference_number') or '—')}</td>"
        f"<td>₹{p.get('amount_paise',0)/100:.2f}</td></tr>"
        for p in payments
    ) or "<tr><td colspan='5'>No payments recorded yet</td></tr>"
    inv_no = escape(str(view.get("invoice_number") or view["id"][:8]))
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>Invoice {inv_no}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:740px;margin:24px auto;padding:24px;border:1px solid #d4d9d2;border-radius:12px}}
table{{width:100%;border-collapse:collapse;margin:14px 0}}th,td{{padding:8px;border-bottom:1px solid #e5e7eb;text-align:left}}
.total{{font-size:1.2rem;font-weight:700}}@media print{{button{{display:none}}body{{border:none}}}}</style></head>
<body><div style='display:flex;justify-content:space-between'>
<div><h1>Dharti Agri Rentals</h1><p>Near Indore, Madhya Pradesh</p></div>
<div><h2>Tax / Rental Invoice</h2><p><strong>{inv_no}</strong></p><p>Status: {escape(view['status'])} ({escape(view.get('payment_status','unpaid'))})</p></div></div>
<hr><p><strong>Farmer:</strong> {escape(farmer.get('name','Unknown'))} | <strong>Mobile:</strong> {escape(farmer.get('mobile',''))} | <strong>Village:</strong> {escape(farmer.get('village',''))}</p>
<table><tr><th>Service</th><th>Rate</th><th>Basis</th><th>Qty</th><th>Subtotal</th></tr>
<tr><td>{escape(view['rental_type'])}</td><td>₹{view['rate_paise']/100:.2f}</td><td>{escape(view['rate_basis'])}</td>
<td>{view.get('meter_hours') or view.get('actual_area_acres') or 1}</td><td>₹{view['subtotal_paise']/100:.2f}</td></tr></table>
<p>Extra Charges: ₹{view['extra_charges_paise']/100:.2f} | Discount: ₹{view['discount_paise']/100:.2f} | Tax: ₹{view['tax_paise']/100:.2f}</p>
<p class='total'>Total: ₹{view['amount_paise']/100:.2f} | Paid: ₹{view['paid_paise']/100:.2f} | Balance Due: ₹{view['balance_paise']/100:.2f}</p>
<h3>Payment History</h3><table><tr><th>Receipt</th><th>Date</th><th>Method</th><th>Ref</th><th>Amount</th></tr>{pay_rows}</table>
<button onclick='window.print()'>Print / Save PDF</button></body></html>"""


def build_payment_receipt_html(payment: dict, bill: dict, farmer: dict) -> str:
    rcp = escape(str(payment.get("receipt_number", "")))
    inv_no = escape(str(bill.get("invoice_number") or bill.get("id", "")[:8]))
    paid_amt = payment.get("amount_paise", 0) / 100
    bal_amt = max(0, int(bill.get("amount_paise", 0)) - int(bill.get("paid_paise", 0))) / 100
    return f"""<!doctype html><html><head><meta charset='utf-8'><title>Receipt {rcp}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:640px;margin:24px auto;padding:28px;border:1px solid #d4d9d2;border-radius:12px}}
.row{{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #edf0ec}}
.amt{{font-size:1.5rem;font-weight:800;color:#123b2b;margin:16px 0}}@media print{{button{{display:none}}body{{border:none}}}}</style></head>
<body><h1>Dharti Agri Rentals</h1><p>Official Payment Receipt</p><hr>
<div class='row'><span>Receipt Number</span><strong>{rcp}</strong></div>
<div class='row'><span>Invoice Number</span><strong>{inv_no}</strong></div>
<div class='row'><span>Farmer</span><strong>{escape(farmer.get('name','Unknown'))} ({escape(farmer.get('mobile',''))})</strong></div>
<div class='row'><span>Village</span><strong>{escape(farmer.get('village',''))}</strong></div>
<div class='row'><span>Payment Date</span><strong>{escape(payment.get('payment_date') or str(payment.get('paid_at',''))[:10])}</strong></div>
<div class='row'><span>Method</span><strong>{escape(payment.get('method','').replace('_',' '))}</strong></div>
<div class='row'><span>Reference / UTR</span><strong>{escape(payment.get('reference_number') or '—')}</strong></div>
<div class='row'><span>Received By</span><strong>{escape(payment.get('recorded_by_name') or 'Staff')}</strong></div>
<p class='amt'>Amount Received: ₹{paid_amt:.2f}</p>
<p>Remaining Invoice Balance: <strong>₹{bal_amt:.2f}</strong></p>
<button onclick='window.print()'>Print / Save PDF Receipt</button></body></html>"""
