# Mirror Lab: Enquiry-to-Sale Control Tower

Sample-data simulation by Sarvesh Kommawar, AI Analyst. No real customers and no fake client results.

## Problem
Businesses lose enquiries between channels: WhatsApp, Instagram, website, missed calls. Replies come late, duplicates get answered twice, complaints wait like normal questions, and follow-up depends on memory.

## System
One control tower: intake from every channel, deduplication by person, intent scoring, 5-minute first reply, guarded price answers, booking with reminders, follow-up ladder, human escalation for complaint and urgent cases, and a full audit log.

## Measured on sample data
126 fictional enquiries across a sample dental clinic, coaching institute and realty business, same enquiries through both paths:

| Path | Leakage | Median first reply | Booked in simulation | Escalated to human |
|---|---:|---:|---:|---:|
| Manual baseline | 39.2% | 163 min | 17 | 0 |
| Control tower | 0.0% | 5 min | 27 | 14 |

5 duplicates merged. 126 audit events.

## Honest limits
Fictional sample enquiries and author-designed rules. Booking conversion is simulated, not measured from a real business. Production needs real channel webhooks, consent, human approval rules, and a pilot on one real business before any revenue claim.

## Run
```bash
PYTHONPATH=src python3 -m mirror_lab
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
