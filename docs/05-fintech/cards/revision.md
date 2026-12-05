# Cards — Revision Sheet

## Remember These Concepts

* Four parties: cardholder, merchant, acquirer, issuer; the network connects acquirers and issuers.
* PAN = BIN + account number + Luhn check digit; Luhn catches typos, not fraud.
* Authorize (hold) → capture → clearing → settlement; void before capture, refund after.
* EMV 3-D Secure: 3DS SDK, 3DS Server, Directory Server, ACS; frictionless or challenge.
* Tokens: gateway (vault), network (per merchant, cryptogram), device (wallet, secure hardware).
* PCI DSS scope follows the PAN; keep apps and backends PAN-free; never store CVV.
* Saved cards: consent, CIT for first payment, MIT for renewals, mandates where required.
* Chargebacks are cardholder-initiated disputes with deadlines and evidence.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| PAN | Primary account number (card number) |
| BIN / IIN | First 6–8 digits identifying the issuer |
| Luhn | Check-digit algorithm |
| Authorization / capture | Approve and hold / claim funds |
| 3DS / ACS | Cardholder authentication / issuer's authentication server |
| Liability shift | Fraud liability moving to issuer after authentication (rules vary) |
| Network token | Merchant-specific substitute for a PAN |
| Cryptogram | One-time value proving a token payment is genuine |
| PCI DSS / SAQ | Card data security standard / self-assessment |
| CIT / MIT | Customer- / merchant-initiated transaction |
| Chargeback | Issuer-initiated reversal on a dispute |

## Key Formulas / Rules

```
Luhn: double every 2nd digit from the right, subtract 9 if > 9, sum mod 10 = 0
capture ≤ authorized          Σ refunds ≤ captured
net = gross − fee              (integer minor units)
never store CVV / PIN / track data after authorization
```

## Related Chapters

* [Payment Gateway](../payment-gateway/README.md) — vault, connectors, next actions
* [Payment System](../../08-system-design/payment-system/README.md) — ledgers and reconciliation
* [UPI](../upi/README.md) — India's account-to-account alternative to cards
* [Fraud Detection](../fraud-detection/README.md) — scoring card attempts
* [Payment SDK](../payment-sdk/README.md) — shipping card components to merchants
