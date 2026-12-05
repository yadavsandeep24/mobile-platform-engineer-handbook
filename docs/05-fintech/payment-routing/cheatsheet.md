# Payment Routing — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Constraints | Filters, never scores |
| Score | P(approve) × net amount |
| Estimates | Per segment, minimum samples, fallbacks |
| Exploration | Small, bounded share |
| Outages | Breakers per route |
| Failover | Only if not sent |
| Follow-ups | Sticky to original route |
| Clients | See method health, not routes |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Eligibility filter | O(r) | Check *r* routes |
| Stats lookup | O(r) | Hash lookup per route |
| Rank | O(r log r) | Sort eligible routes |
| EWMA update | O(1) | One multiply-add |
| Window update | O(1) | Ring buffer slot |

## Failover Rules

| First attempt result | Action |
| -------------------- | ------ |
| Not sent / breaker open | Next route now |
| Timeout after send | Inquire first |
| Route-related soft decline | Cascade at most once |
| Hard decline | Stop |

## Production Checklist

- [ ] Route registry with capabilities, fees and contracts
- [ ] Segment stats with minimum samples and fallbacks
- [ ] Expected-value scoring with integer fees
- [ ] Bounded exploration; breakers override scores
- [ ] Safe-failover classification; cascade allow-list
- [ ] Route stored on every attempt; follow-ups sticky
- [ ] Decision logs, experiments, kill switch to static rules
