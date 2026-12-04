# UPI — Revision Sheet

## Remember These Concepts

* UPI: real-time account-to-account payments through NPCI's switch, launched 2016.
* Parties: payer PSP, remitter bank, NPCI switch, beneficiary bank, payee PSP.
* UPI ID (VPA) = handle-based address mapped to an account by a PSP.
* Device binding (SIM + phone) + UPI PIN (NPCI common library, verified by remitter bank).
* Flows: push/pay, intent, QR (static or dynamic), collect (restricted).
* The UPI app's return string is a hint; trust PSP callbacks and check-status.
* Pending and deemed transactions resolve via check-status, callbacks, reconciliation, reversals.
* AutoPay mandates for recurring payments with pre-debit notifications.
* Android: `<queries>` for `upi`; iOS: app-specific schemes, no result.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| NPCI | Operator of UPI |
| PSP / TPAP | Payment service provider / third-party app provider |
| VPA / UPI ID | Virtual payment address |
| Remitter / beneficiary bank | Payer's / payee's bank |
| Common library | NPCI component that captures and encrypts the PIN |
| Intent / collect | Merchant opens UPI app / payee requests money |
| `tr` | Merchant transaction reference in the URI |
| RRN / UTR | Reference used for support and reconciliation |
| Deemed | Debited, credit unconfirmed |
| Mandate | Authorization for recurring debits |

## Key Formulas / Rules

```
am = paise / 100 "." (paise % 100, two digits)     (never from a Double)
polls ≈ number of backoff steps until the cap + (remaining time / cap interval)
pending ⇒ check-status (capped backoff) ⇒ final, else reconciliation
tr = attempt id  ⇒  exact matching in callbacks and settlement files
```

## Related Chapters

* [Payment Gateway](../payment-gateway/README.md) — orders, attempts, next actions
* [Cards](../cards/README.md) — the other major method
* [Retry](../retry/README.md) — backoff schedules and retry budgets
* [Payment System](../../08-system-design/payment-system/README.md) — webhooks and reconciliation
