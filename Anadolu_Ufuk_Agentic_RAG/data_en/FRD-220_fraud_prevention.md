# Aurora Ridge Bank (ARB) - Fraud Prevention Playbook

> FICTIONAL DOCUMENT - created for RAG / agentic AI training only. Not real regulation or legal advice.

- **Document Code:** FRD-220
- **Version:** 3.0
- **Effective Date:** 2026-04-01
- **Owner:** Fraud Risk Management

## 1. Purpose

This playbook explains how digital banking transactions are scored for fraud risk and what happens at each risk level.

## 2. Risk score bands

Every online and mobile transaction receives a fraud risk score from 0 to 100.

| Score | Action |
|---|---|
| 0 - 39 | Approved automatically |
| 40 - 69 | Step-up authentication: the customer must enter a one-time password (OTP) |
| 70 - 100 | Transaction is held and the fraud team calls the customer on the phone number on file |

## 3. High-risk combinations

A transaction is always held, regardless of score, when **all three** of these are true:

1. It is made from a device registered less than 24 hours ago,
2. It is sent to a new payee, and
3. The amount is above 5,000 USD.

## 4. Unauthorized transaction reports

- When a customer reports an unauthorized transaction, the card or digital access is blocked with a target time of **15 minutes**.
- The fraud case must include the transaction ID, device ID, IP address, authentication method and the customer statement.

## 5. Travel notices

A registered travel notice lowers the geographic anomaly part of the score by **20 points**. It does **not** disable new-device or new-payee checks.

## 6. Example scenario

A customer logs in from a new phone and, 10 minutes later, tries to send 7,500 USD to a new payee. The risk score is 62. Because the high-risk combination rule applies, the transaction is held even though the score is below 70. It is released only after the fraud team confirms with the customer by phone.

Related documents: AML-201, CARD-310, WIRE-330.
