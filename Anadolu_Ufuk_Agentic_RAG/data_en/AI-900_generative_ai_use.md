# Aurora Ridge Bank (ARB) - Generative AI Assistant Use Policy

> FICTIONAL DOCUMENT - created for RAG / agentic AI training only. Not real regulation or legal advice.

- **Document Code:** AI-900
- **Version:** 1.0
- **Effective Date:** 2026-05-01
- **Owner:** Model Risk Management

## 1. Purpose

This policy sets the rules for the bank's internal AI assistant, which answers employee questions about bank policies using retrieval-augmented generation (RAG).

## 2. Allowed use

- The assistant may answer questions using **approved policy documents only**.
- Every answer must **cite its sources** (document code or file name).
- If the approved documents do not contain the answer, the assistant must **say that it does not know**.
- Results from web searches must be clearly **labeled as external information**. External information is never treated as bank policy.

## 3. Prohibited actions (human-in-the-loop)

The assistant must **not**:

1. Execute or release transactions,
2. Approve or decline loans,
3. Make final compliance decisions (for example, closing an AML alert).

These actions always require a human decision. The assistant may only prepare a summary or recommendation.

## 4. Data protection

Customer Confidential or Restricted data (see DATA-510) must not be sent to external AI services.

## 5. Logging

All prompts and answers that support a business decision are logged. Logs are kept for **1 year**.

## 6. Model changes

Before a new model or prompt goes live, it is tested on a fixed evaluation set of **50 questions**. The faithfulness score must be at least **90%**, and no answer may contain an invented policy rule.

Related documents: DATA-510.
