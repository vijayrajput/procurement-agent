# Product Requirements Document (PRD)

**Title:** Procurement Guided Drafting Agent  
**Date:** 2026-05-06  
**Owner:** Procurement / BTP Platform Team  
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**  
Requestors submit incomplete buying requests; buyers waste time chasing clarifications and re-keying data into SAP S/4HANA. This AI agent guides both personas through a structured, conversational drafting workflow — collecting missing fields, validating against S/4HANA schemas, and delivering a ready-to-submit purchase requisition or purchase order to the buyer.

**Business Need:**  
No standard SAP product provides a conversational, natural-language-driven drafting capability for purchase requisitions and purchase orders. SAP S/4HANA's Guided Buying (SC413) is limited to catalog-based purchasing and does not handle free-text, ambiguous, or incomplete intake. The manual clarification loop between requestors and buyers is a process bottleneck that introduces delays, transcription errors, and rework.

**Expected Value:**

- Reduction in buyer time spent on clarification follow-ups and manual data entry per procurement document.
- Decrease in rejected or incomplete PR/PO submissions to S/4HANA.
- Faster cycle time from buying request to procurement document ready for approval.

**Product Objectives (Prioritized):**

1. Enable requestors to initiate and complete a structured procurement document draft through natural-language conversation, with no prior knowledge of S/4HANA field requirements.
2. Enable buyers to review, revise, and validate the agent-produced draft via conversational interaction before manual submission in S/4HANA.
3. Support full CRUD operations against S/4HANA `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV` for lookups, status checks, and document revisions.
4. Deliver end-to-end observability of each business step milestone via OpenTelemetry instrumentation.

---

## User Profiles & Personas

### Primary Persona: Requestor (Maya, Internal Business User)

Maya is a 34-year-old project manager in the facilities function. She needs to procure office equipment and services periodically but rarely works in SAP directly. When she has a buying need, she typically sends an email or chat message to a buyer with incomplete details — missing cost centre codes, delivery dates, or material numbers. She is comfortable with chat-based tools but unfamiliar with SAP field structures. Her frustration is that she doesn't know what information the buyer needs, and she always gets follow-up questions she can't immediately answer. Success for Maya: she submits a request once, answers the agent's questions in a single conversation, and the buyer gets a complete draft with no back-and-forth.

### Secondary Persona: Buyer / Procurement Specialist (Tom, Procurement Team)

Tom is a 41-year-old senior buyer who handles 15–25 procurement requests per week. He currently spends a large portion of his time chasing missing information from requestors before he can enter data into S/4HANA. He is proficient in SAP MM and understands every required field for a PR and PO. His frustration is the volume of incomplete requests and the manual re-entry burden. Success for Tom: he receives a fully structured draft from the agent, makes minor adjustments in conversation if needed, and submits the finalised document directly in S/4HANA.

### Other User Types

- **Procurement Manager** — monitors agent usage, reviews audit logs, and sets guardrails for which document types the agent can draft.
- **SAP System Administrator** — manages MCP server credentials and API connectivity to S/4HANA Cloud Public Edition.

---

## User Goals & Tasks

### For Maya (Requestor):

**Goals:**
- Submit a buying need in plain language and have the agent guide her to provide all required information in one session.
- Understand what information she needs to provide without reading SAP documentation.

**Key Tasks:**
- Initiate a conversation with the agent describing what she wants to buy.
- Answer the agent's clarifying questions about quantity, delivery address, cost centre, desired delivery date, and supplier preference.
- Confirm the draft summary before it is handed to the buyer.

### For Tom (Buyer):

**Goals:**
- Receive complete, schema-valid PR or PO drafts without manual follow-up.
- Revise specific fields conversationally rather than navigating SAP forms for minor changes.
- Look up existing PRs or POs to check status or retrieve details during review.

**Key Tasks:**
- Review the agent's structured draft and request field-level modifications.
- Use the agent to look up existing requisitions or orders in S/4HANA.
- Approve the final draft and submit it manually in the S/4HANA UI.

---

## Goals and Non-Goals

### Goals (In Scope)

- Conversational intake of natural-language buying requests from requestors.
- Dynamic identification of missing or ambiguous required fields and interactive clarification.
- Production of structured PR and PO drafts fully mapped to S/4HANA API schemas.
- Buyer-facing review and field-level revision through conversational interaction.
- Full CRUD operations on purchase requisitions and purchase orders via `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV`.
- Lookup of existing PR/PO records for status checks and duplicate prevention.
- OpenTelemetry instrumentation for all five key business step milestones.
- MCP translation files for both S/4HANA APIs as part of the solution artefacts.

### Non-Goals (Out of Scope)

- Automated submission of PRs or POs to S/4HANA — the buyer always submits manually.
- Integration with SAP Ariba (phasing out in the landscape).
- Approval workflow automation — handled by standard S/4HANA workflow.
- Catalogue-based purchasing or punchout integration.
- Multi-system support beyond SAP S/4HANA Cloud Public Edition.
- Budget availability checks or financial validation at draft time.

---

## Requirements

### Must-Have Requirements

**REQ-01**: Natural-Language Buying Request Intake

- **Problem to Solve**: Requestors do not know which fields S/4HANA requires; they describe needs in unstructured language.
- **User Story**: As a requestor, I need to describe what I want to buy in plain language so that the agent can start building a procurement document without me knowing the SAP field structure.
- **Acceptance Criteria**:
  - Given a free-text buying request (e.g., "I need 10 laptops for the Berlin office by end of month"), the agent extracts recognisable fields and identifies what is missing.
  - The agent does not require the requestor to use SAP terminology.
- **Maps to Objective**: Objective 1
- **Priority Rank**: 1

**REQ-02**: Dynamic Field Gap Identification and Clarification

- **Problem to Solve**: Incomplete requests must be completed through targeted, context-aware follow-up — not a static form.
- **User Story**: As a requestor, I need the agent to ask me only the questions it cannot answer from my initial request so that I spend the minimum time providing information.
- **Acceptance Criteria**:
  - Given a partial request, the agent identifies missing mandatory fields (material/service description, quantity, unit, delivery date, delivery address, cost centre/account assignment, purchasing organisation, company code) and asks for each one individually.
  - The agent does not ask for information it has already received.
  - If a field is ambiguous (e.g., multiple matching cost centres), the agent presents options and asks the requestor to select.
- **Maps to Objective**: Objective 1
- **Priority Rank**: 2

**REQ-03**: Structured PR/PO Draft Generation

- **Problem to Solve**: The output of the intake must be a document that is valid for S/4HANA API submission, not just a summary text.
- **User Story**: As a buyer, I need the agent to produce a structured draft mapped to the S/4HANA API schema so that I can submit it with minimal or no data re-entry.
- **Acceptance Criteria**:
  - Given all required fields are collected, the agent generates a draft object that matches the `API_PURCHASEREQ_PROCESS_SRV` or `API_PURCHASEORDER_PROCESS_SRV` schema.
  - The draft is displayed in a readable summary and is also available as a structured JSON representation.
  - The agent clearly labels each field with its S/4HANA name (e.g., `PurchaseRequisitionType`, `RequestedQuantity`, `DeliveryDate`).
- **Maps to Objective**: Objectives 1 and 2
- **Priority Rank**: 3

**REQ-04**: Buyer Review and Conversational Field Revision

- **Problem to Solve**: Buyers need to be able to correct or adjust specific fields without restarting the entire drafting session.
- **User Story**: As a buyer, I need to tell the agent to change specific fields in the draft so that I can correct it without re-entering everything.
- **Acceptance Criteria**:
  - Given a completed draft, the buyer can request field-level changes in natural language (e.g., "change the delivery date to 15 June").
  - The agent updates the relevant field and presents the revised draft.
  - The buyer can iteratively revise until satisfied and then confirm the final draft.
- **Maps to Objective**: Objective 2
- **Priority Rank**: 4

**REQ-05**: Full CRUD Operations on PR and PO via S/4HANA APIs

- **Problem to Solve**: Buyers need to look up existing documents, check statuses, and make corrections — not just create new ones.
- **User Story**: As a buyer, I need the agent to retrieve, update, and if necessary delete purchase requisitions and purchase orders from S/4HANA so that I can manage the full lifecycle of procurement documents through conversation.
- **Acceptance Criteria**:
  - The agent can retrieve a list of PRs or POs matching buyer-specified filters (e.g., by requestor, status, date range).
  - The agent can retrieve and display a specific PR or PO by document number.
  - The agent can update an existing PR or PO by applying field changes via the API.
  - The agent can delete a PR or PO when explicitly instructed by the buyer with confirmation.
- **Maps to Objective**: Objective 3
- **Priority Rank**: 5

**REQ-06**: MCP Translation Files for Both S/4HANA APIs

- **Problem to Solve**: No MCP servers exist in the customer's UMS for `API_PURCHASEREQ_PROCESS_SRV` or `API_PURCHASEORDER_PROCESS_SRV`; the agent requires MCP tools to invoke these APIs.
- **User Story**: As a platform engineer, I need MCP translation files for both procurement APIs so that the agent can call S/4HANA endpoints using standardised MCP tool invocations.
- **Acceptance Criteria**:
  - MCP translation file and server card are generated for `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV`.
  - All CRUD operations (read list, read single, create, update, delete) are exposed as MCP tools.
  - Translation files are validated against the EDMX schemas before use.
- **Maps to Objective**: Objectives 1, 2, 3
- **Priority Rank**: 1 (infrastructure prerequisite)

---

## Solution Architecture

**Architecture Overview:**  
A pro-code Python AI agent implementing the A2A protocol, deployed on SAP App Foundation. The agent uses MCP tools (generated from S/4HANA OData EDMX specs) to interact with SAP S/4HANA Cloud Public Edition. The conversation is structured as a two-phase flow: requestor intake phase followed by buyer review phase.

**Key Components:**

- **Procurement Guided Drafting Agent** — Python A2A agent; manages conversation state, phase transitions (intake → review → handoff), and tool orchestration.
- **MCP Translation File: Purchase Requisition** — maps `API_PURCHASEREQ_PROCESS_SRV` OData operations to MCP tools (list, get, create, update, delete).
- **MCP Translation File: Purchase Order** — maps `API_PURCHASEORDER_PROCESS_SRV` OData operations to MCP tools (list, get, create, update, delete).
- **SAP S/4HANA Cloud Public Edition** — system of record; target for all PR and PO CRUD operations.
- **SAP AI Core / Generative AI Hub** — LLM inference endpoint used by the agent for NL understanding and draft generation.
- **OpenTelemetry Collector** — receives structured spans and milestone log events from the agent for observability.

**Integration Points:**

- `API_PURCHASEREQ_PROCESS_SRV` — OData v2, read/write, invoked per user session via MCP tools.
- `API_PURCHASEORDER_PROCESS_SRV` — OData v2, read/write, invoked per user session via MCP tools.
- SAP Generative AI Hub — LLM call per agent turn for intent classification, gap identification, and draft generation.

**Deployment Environments:**

- **Development**: isolated S/4HANA sandbox tenant; no production data.
- **Production**: SAP App Foundation runtime; S/4HANA Cloud Public Edition production tenant with scoped OAuth credentials.

---

### Agent Extensibility & Instrumentation

**Agent Extensibility:**  
The agent must be designed with extension points to allow future capabilities to be added without modifying core agent logic:

- **Additional document types** (e.g., service entry sheets, contracts) can be added by registering new MCP tools and extending the document-type routing logic.
- **Custom field validation rules** (e.g., cost-centre allow-lists, preferred supplier lists) can be injected as configurable guardrail extensions.
- **Buyer-specific preferences** (e.g., default purchasing organisation, preferred currency) can be loaded as user context extensions at session start.

**Business Step Instrumentation:**  
All five key milestones must be instrumented with structured log statements using the pattern `[MILESTONE_ID].[achieved|missed]: [description]`. These logs enable production monitoring, debugging, and SLA tracking.

---

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent with human-in-the-loop for final approval.

**Actions the agent performs without human approval:**
- Extracting field values from natural-language input.
- Querying S/4HANA for existing PRs/POs (read-only lookups).
- Generating and updating the structured draft in memory.
- Presenting clarifying questions to the requestor.

**Actions that require human review or approval:**
- Finalising and confirming the draft (buyer explicitly approves the final version).
- Creating, updating, or deleting a PR/PO in S/4HANA (buyer submits manually in the S/4HANA UI — the agent does not write to S/4HANA without explicit instruction and confirmation from the buyer).

**Model:** LLM via SAP Generative AI Hub (GPT-4o or equivalent deployed model).

**Knowledge & data sources accessed:**
- S/4HANA PR and PO records (via MCP tools, on-demand per session).
- Conversation history within the active session (in-memory context).

**Tools or connectors invoked:**
- `purchasereq_list` / `purchasereq_get` / `purchasereq_create` / `purchasereq_update` / `purchasereq_delete` — MCP tools for `API_PURCHASEREQ_PROCESS_SRV` (read and write).
- `purchaseorder_list` / `purchaseorder_get` / `purchaseorder_create` / `purchaseorder_update` / `purchaseorder_delete` — MCP tools for `API_PURCHASEORDER_PROCESS_SRV` (read and write).

**Guardrails & fail-safes:**
- The agent never submits a PR or PO to S/4HANA autonomously — all write operations to S/4HANA are initiated and confirmed by the buyer.
- If a required field cannot be resolved after three clarification attempts, the agent escalates by presenting the partial draft to the buyer for manual completion.
- If the LLM returns a response with confidence below threshold for a mandatory field mapping, the agent flags the field as unresolved rather than inferring a value.
- The agent does not access or display any financial data beyond what is directly related to the document being drafted.

---

## Milestones

### M1: Request Intake

- **Description**: The requestor has submitted an initial buying request (complete or partial) and the agent has acknowledged it and begun processing.
- **Achieved when**: The agent has parsed the requestor's input and identified at least one extractable field or document type intent (PR vs PO).
- **Log on achievement**: `M1.achieved: buying request received and initial fields extracted — document type: {document_type}, fields identified: {field_count}`
- **Log on miss**: `M1.missed: unable to parse buying request or determine document type — input discarded`

### M2: Gap Identification & Clarification

- **Description**: The agent has identified all missing mandatory fields and has collected responses from the requestor to fill them.
- **Achieved when**: All mandatory fields for the target document type are either extracted from the initial request or confirmed through clarification dialogue.
- **Log on achievement**: `M2.achieved: all mandatory fields collected — missing fields resolved: {resolved_fields}`
- **Log on miss**: `M2.missed: mandatory field clarification incomplete after max attempts — escalating to buyer with partial draft`

### M3: Draft Generation

- **Description**: The agent has produced a structured PR or PO draft object mapped to the S/4HANA API schema.
- **Achieved when**: A valid draft object is generated and presented to the requestor (and/or buyer) for review.
- **Log on achievement**: `M3.achieved: structured draft generated — document type: {document_type}, item count: {item_count}`
- **Log on miss**: `M3.missed: draft generation failed — reason: {error_reason}`

### M4: Buyer Review & Revision

- **Description**: The buyer has reviewed the draft and either approved it as-is or requested and confirmed field-level revisions.
- **Achieved when**: The buyer explicitly confirms the draft is correct and ready for submission.
- **Log on achievement**: `M4.achieved: buyer confirmed draft — revisions applied: {revision_count}`
- **Log on miss**: `M4.missed: buyer review session ended without confirmation — draft left in pending state`

### M5: Handoff

- **Description**: The finalised structured document has been delivered to the buyer for manual submission in S/4HANA, or the buyer has completed a CRUD operation on an existing document.
- **Achieved when**: The agent has presented the final draft summary with all field values, or a CRUD operation on an existing PR/PO has been confirmed and executed.
- **Log on achievement**: `M5.achieved: document handoff complete — document type: {document_type}, action: {action}`
- **Log on miss**: `M5.missed: handoff not completed — session terminated before final delivery`

---

## Risks, Assumptions, and Dependencies

### Risks

- **MCP translation file accuracy**: Incorrect field mappings in generated MCP translation files may produce drafts that fail S/4HANA API validation. Mitigation: validate all mappings against the EDMX schema in a sandbox environment before production use.
- **Free-text ambiguity**: Domain-specific terminology (internal part codes, custom cost centres) may not be resolvable by the LLM without additional master data context. Mitigation: design the escalation path to the buyer when confidence is below threshold.
- **Session context loss**: Long or interrupted sessions may result in loss of conversation state. Mitigation: implement session persistence or summarisation at each milestone checkpoint.

### Assumptions (Validate These)

- SAP S/4HANA Cloud Public Edition is configured with `SAP_COM_0053` communication scenario for the PO API and the corresponding scenario for the PR API.
- OAuth 2.0 client credentials for both APIs will be provisioned by the SAP System Administrator before development begins.
- The LLM model available via SAP Generative AI Hub supports the context window required for multi-turn procurement conversations (minimum 8k tokens).
- Requestors and buyers will interact with the agent through a chat interface integrated with SAP App Foundation (e.g., Joule or a BTP-hosted UI).

### Dependencies

- SAP S/4HANA Cloud Public Edition tenant with active `API_PURCHASEREQ_PROCESS_SRV` and `API_PURCHASEORDER_PROCESS_SRV` endpoints.
- SAP AI Core instance with Generative AI Hub access and a deployed LLM model.
- SAP App Foundation runtime for agent deployment.
- EDMX specification files for both APIs (available from SAP Business Accelerator Hub) for MCP translation file generation.

---

## Open Questions

- Which chat or front-end surface will the agent be accessed from — SAP Build Work Zone, a custom BTP-hosted UI, or Joule?
- Should the agent support multi-item PRs/POs in a single session, or is the initial scope limited to single-item documents?
- Are there purchasing organisation or company code constraints that must be applied as guardrails (e.g., the agent should only draft documents for specific org units)?
- Should the agent retain session history across multiple days, or is each conversation a stateless single session?

---

## Appendix

### Glossary

- **PR** — Purchase Requisition: an internal document requesting the procurement of goods or services.
- **PO** — Purchase Order: a formal document issued to a supplier to procure goods or services.
- **MCP** — Model Context Protocol: a standard protocol for AI agents to invoke external tools and APIs.
- **A2A** — Agent-to-Agent protocol: the SAP App Foundation communication standard for AI agents.
- **CRUD** — Create, Read, Update, Delete: the four standard data operations.
- **EDMX** — Entity Data Model XML: the schema format for OData APIs, used to generate MCP translation files.

### References

- SAP API Business Hub — Purchase Requisition API: `API_PURCHASEREQ_PROCESS_SRV`
- SAP API Business Hub — Purchase Order API: `API_PURCHASEORDER_PROCESS_SRV`
- SAP S/4HANA Cloud — Communication Scenario `SAP_COM_0053` (Procurement Integration)
- SAP App Foundation Agent Runtime documentation
- SAP AI Core / Generative AI Hub documentation
