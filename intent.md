# Procurement Guided Drafting Agent

AI agent that converts incomplete or ambiguous buying requests into structured purchase requisitions and purchase orders via a two-persona conversational workflow, using SAP S/4HANA Cloud Public Edition standard APIs.

## Business challenge

Requestors frequently submit incomplete or ambiguous buying requests. Buyers must manually interpret those requests, follow up for clarifications, and re-enter data as structured purchase requisitions or purchase orders in SAP S/4HANA. This process is time-consuming, error-prone, and delays procurement cycles. A guided AI agent can bridge the gap by leading both the requestor and buyer through a structured drafting workflow, producing a validated document ready for manual submission.

## Key Milestones

1. **Request Intake** — Requestor submits a natural-language buying request (partial or full) to the agent.
2. **Gap Identification & Clarification** — Agent identifies missing or ambiguous fields (material, quantity, delivery date, cost centre, supplier, etc.) and prompts the requestor for the required information.
3. **Draft Generation** — Agent produces a fully structured PR or PO draft, mapping all fields to the S/4HANA API schema.
4. **Buyer Review & Revision** — Buyer is handed the draft, can ask the agent to modify specific fields, and confirms the document is correct.
5. **Handoff** — Final structured document (JSON/display) is delivered to the buyer for manual submission in S/4HANA; agent also supports CRUD lookups on existing PRs/POs.

## Business Architecture (RBA)

### End-to-End Process

Source to Pay for Indirect Products and Services

### Process Hierarchy

```
Source to Pay for Indirect Products and Services
└── Procure to Receipt (indirect)
    └── Purchase products and services (indirect)
        └── Manage purchasing requisitions (BA-2920_002)
        └── Manage purchase order (BA-2922_002)
```

### Summary

Incomplete buying requests being manually converted into structured PRs and POs maps directly to the "Purchase products and services (indirect)" sub-process within "Source to Pay for Indirect Products and Services", covering both Manage Purchasing Requisitions and Manage Purchase Order business activities via SAP S/4HANA Cloud Public Edition standard OData APIs.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | Gap? | Notes / assumptions |
| ---------------------- | ----------------------- | ---------- | ----------------- | ---- | ------------------- |
| Create and manage purchase requisitions (header, item, account assignment, delivery address) | SAP S/4HANA Cloud Public – Purchase Requirements Processing (SC430) | `sap.s4:apiResource:API_PURCHASEREQ_PROCESS_SRV:v1` | — | Yes — no MCP server | MCP translation file must be generated for this API |
| Create and manage purchase orders (header, item, partner, schedule lines) | SAP S/4HANA Cloud Public – Purchase Order Processing (SC416) | `sap.s4:apiResource:API_PURCHASEORDER_PROCESS_SRV:v1` | — | Yes — no MCP server | MCP translation file must be generated for this API |
| Guided, conversational drafting of procurement documents from natural language | SAP S/4HANA Cloud Public – Guided Buying (SC413) covers catalog-based guided buying; no conversational AI drafting | — | — | Yes | Standard Guided Buying does not support open-ended NL intake; custom AI agent required |
| PR-to-PO alignment and lookup | Alignment API available (`OP_API_ALIGN_PURREQN_SRV_0001`) | `sap.s4:apiResource:OP_API_ALIGN_PURREQN_SRV_0001:v1` | — | Partial | Full CRUD on both objects is covered by the two primary APIs |
| Buyer review, field-level revision, and structured handoff | S/4HANA UI (manual submission) | — | — | No | Buyer submits manually in S/4HANA; agent produces the validated draft only |

### Key findings

- SAP S/4HANA Cloud Public Edition (active, fully appropriate, perfect functional fit) is the confirmed target; both `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV` provide full CRUD coverage for the required objects.
- No MCP servers exist in the customer's UMS for either API; MCP translation files must be generated as part of the solution to allow the agent to invoke them.
- S/4HANA's standard Guided Buying (SC413) is limited to catalog-based purchasing and does not support free-text, conversational, or AI-driven drafting — a custom AI agent is required.
- SAP Ariba is phasing out in the landscape; the solution should rely solely on S/4HANA APIs without Ariba dependency.
- Both requestor and buyer interact with the agent — a two-phase conversation pattern (intake + review) must be designed into the agent's logic.
- The scope is scoped to draft production and CRUD lookups; the actual document submission remains a human step in the S/4HANA UI, reducing integration risk.

## Recommendations

### Procurement Guided Drafting AI Agent

#### Executive Summary

Python A2A agent with MCP tools for S/4HANA PR and PO APIs, guided two-persona drafting.

#### Recommended Solution

A pro-code Python AI agent (A2A protocol) deployed on SAP App Foundation that accepts natural-language buying requests, identifies missing fields through dynamic clarification, and produces structured purchase requisition or purchase order drafts mapped to S/4HANA Cloud Public Edition API schemas. The agent exposes MCP tools generated from `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV` translation files, supports full CRUD operations for lookups and revisions, and hands off the validated draft to the buyer for manual submission in S/4HANA. OpenTelemetry instrumentation is included for observability of each milestone step.

#### Problem Statement

Buyers spend significant time converting incomplete, free-text buying requests into the precise field structures required by SAP S/4HANA PRs and POs. The manual clarification loop between requestors and buyers introduces delays and risks of data entry errors. No standard SAP product provides a conversational, NL-driven guided drafting capability for this task.

#### Affected User Roles

- **Requestor** — submits buying needs in natural language; guided by the agent to provide all required fields.
- **Buyer / Procurement Specialist** — reviews the agent-produced draft, requests revisions, and submits the finalised document in S/4HANA.

#### Important factors

##### Eliminates the manual clarification loop between requestors and buyers
The agent autonomously identifies missing or ambiguous fields and interactively collects them, replacing ad hoc email or chat-based follow-ups with a structured, auditable conversation.

##### Zero risk of unauthorised submission
By keeping the final submission step in S/4HANA, the solution avoids any automated write-through to the system of record. The buyer retains full control and approval authority.

##### Standard-API-first, no proprietary extensions
Both APIs are public, versioned S/4HANA Cloud APIs, ensuring long-term supportability and alignment with SAP's API lifecycle commitments.

#### Potential risks

##### MCP translation file quality
The accuracy of field mappings in the generated MCP translation files directly impacts draft quality. Incorrect or incomplete mappings may produce drafts that fail S/4HANA validation. Mitigation: review and test translation files against the EDMX schema before production use.

##### Ambiguity in free-text input
Highly ambiguous or domain-specific requests (e.g., internal part codes, custom account assignments) may require additional context the agent cannot resolve autonomously. Mitigation: design the clarification loop to escalate to the buyer when confidence is below a threshold.

#### Recommended solution category

AI Agent

#### Intent fit
88%
