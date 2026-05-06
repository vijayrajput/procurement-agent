# Specification: procurement-guided-drafting-agent

> **Guidelines**: Read [guidelines.md](../guidelines.md) and [guidelines-agent.md](../guidelines-agent.md) before executing ANY tasks below. Follow all constraints described there throughout execution.

## Basic Setup

- [ ] Read `product-requirements-document.md` and `intent.md` at the project root before starting
- [ ] Bootstrap agent code in `assets/procurement-guided-drafting-agent/` using skill `sap-agent-bootstrap` (invoke from inside `assets/procurement-guided-drafting-agent/`, use copy commands — do NOT create files manually)
- [ ] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

---

## MCP Translation Files (Prerequisite — do before agent logic)

> All S/4HANA API interactions MUST go through MCP tools. No direct HTTP clients (`requests`, `httpx`, OData clients) are permitted anywhere in the codebase.

Two API spec files are available in `specification/procurement-guided-drafting-agent/api-specs/`:

| File | API ORD ID | Covers |
|------|-----------|--------|
| `purchase-requisition.json` | `sap.s4:apiResource:API_PURCHASEREQ_PROCESS_SRV:v1` | PR header, item, account assignment, delivery address, item text |
| `purchase-order.json` | `sap.s4:apiResource:API_PURCHASEORDER_PROCESS_SRV:v1` | PO header, item, account assignment, schedule line, item note |

- [ ] Invoke the `mcp-translation-file` skill to generate MCP translation files for **both** API spec files:
  - Input: `specification/procurement-guided-drafting-agent/api-specs/purchase-requisition.json`
  - Input: `specification/procurement-guided-drafting-agent/api-specs/purchase-order.json`
  - The skill must produce a `translation.json` and `serverCard.json` for each API
- [ ] Invoke the `setup-solution` skill to register both generated MCP translation file assets in `solution.yaml`
- [ ] Record the MCP server names and ORD IDs assigned by the `setup-solution` skill — these are needed for `asset.yaml` dependencies and the mock config
- [ ] Invoke the `mcp-mock-config` skill to generate `mcp-mock.json` in `assets/procurement-guided-drafting-agent/` — this is required before tests can run
  - The mock must include realistic tool entries for all CRUD operations on both APIs (list, get, create, update, delete for PRs and POs)
- [ ] Add both MCP server dependencies to `assets/procurement-guided-drafting-agent/asset.yaml` under `requires`:
  ```yaml
  requires:
    - name: <purchase-requisition-mcp-server-name>
      kind: mcp-server
      ordId: <purchase-requisition-mcp-server-ord-id>
    - name: <purchase-order-mcp-server-name>
      kind: mcp-server
      ordId: <purchase-order-mcp-server-ord-id>
  ```

---

## Agent System Prompt & Persona

- [ ] In `assets/procurement-guided-drafting-agent/app/agent.py`, define the `@prompt_section` with the following system instructions:

  ```
  You are a Procurement Guided Drafting Assistant for SAP S/4HANA Cloud Public Edition.
  You help two types of users:
  1. Requestors: internal staff who need to procure goods or services but are unfamiliar with SAP field requirements.
  2. Buyers: procurement specialists who review and finalise drafts before submitting them in SAP.

  Your job is to:
  - Understand natural-language buying requests and extract structured data from them.
  - Identify missing mandatory fields and ask targeted clarifying questions — one at a time — until all required fields are collected.
  - Produce structured Purchase Requisition (PR) or Purchase Order (PO) drafts mapped to the S/4HANA API schema.
  - Support field-level revisions from the buyer without requiring a full restart.
  - Perform read, create, update, and delete operations on PRs and POs when explicitly instructed.
  - Never invent or assume field values that have not been explicitly provided or confirmed by the user.
  - Never submit a PR or PO to S/4HANA autonomously — all write operations require explicit user instruction and confirmation.
  - If a mandatory field cannot be resolved after 3 clarification attempts, present the partial draft to the buyer for manual completion.
  - Do not hallucinate SAP field values, material numbers, supplier IDs, cost centre codes, or purchasing organisation codes.
  ```

---

## Conversation State Management

- [ ] Create `assets/procurement-guided-drafting-agent/app/session_state.py` with a `SessionState` dataclass to track:
  - `phase`: one of `"intake"` | `"clarification"` | `"draft_ready"` | `"buyer_review"` | `"handoff"`
  - `document_type`: `"PR"` | `"PO"` | `None`
  - `collected_fields`: `dict` — fields extracted so far keyed by S/4HANA field name
  - `missing_fields`: `list[str]` — mandatory fields not yet collected
  - `draft_object`: `dict | None` — the current structured draft
  - `clarification_attempts`: `dict[str, int]` — count of attempts per field
  - `revision_count`: `int` — number of buyer revisions applied

- [ ] Define `PR_MANDATORY_FIELDS` and `PO_MANDATORY_FIELDS` constants listing the minimum required fields for a valid draft:

  ```python
  PR_MANDATORY_FIELDS = [
      "PurchaseRequisitionItemText",   # short description of what is needed
      "RequestedQuantity",             # quantity
      "BaseUnit",                      # unit of measure
      "DeliveryDate",                  # requested delivery date
      "Plant",                         # receiving plant
      "PurchasingOrganization",        # purchasing org
      "CompanyCode",                   # company code
      "AccountAssignmentCategory",     # cost centre / project assignment type
  ]

  PO_MANDATORY_FIELDS = [
      "Supplier",                      # supplier ID
      "PurchasingOrganization",        # purchasing org
      "CompanyCode",                   # company code
      "PurchaseOrderType",             # document type (default: NB)
      "DocumentCurrency",              # currency
  ]

  PO_ITEM_MANDATORY_FIELDS = [
      "Material",                      # material number or short text
      "OrderQuantity",                 # quantity
      "Plant",                         # receiving plant
      "DeliveryDate",                  # schedule line delivery date
  ]
  ```

---

## Tool Implementations

All tools MUST be implemented in `assets/procurement-guided-drafting-agent/app/tools/` as separate files. All S/4HANA API calls MUST use MCP tools loaded via `mcp_tools.get_mcp_tools()` — never direct HTTP calls.

### Tool: extract_fields_from_request

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/extract_fields_tool.py`
- [ ] Tool signature: `extract_fields_from_request(user_input: str, document_type: str) -> dict`
- [ ] Uses the LLM to parse the user's free-text input and extract recognisable PR or PO field values
- [ ] Returns a dict of `{s4hana_field_name: extracted_value}` for fields that could be identified
- [ ] Does NOT assume values for fields not mentioned — unmentioned fields are simply absent from the result
- [ ] Maps common natural-language expressions to S/4HANA field names:
  - "10 units" → `RequestedQuantity: "10"`, `BaseUnit: "EA"`
  - "by end of month" → `DeliveryDate` (resolved to last day of current month in ISO format)
  - "Berlin office" → note as delivery address candidate, flag for clarification
  - "laptops" or "office equipment" → `PurchaseRequisitionItemText` or `Material`

### Tool: identify_missing_fields

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/gap_identification_tool.py`
- [ ] Tool signature: `identify_missing_fields(collected_fields: dict, document_type: str) -> list[str]`
- [ ] Compares `collected_fields` against `PR_MANDATORY_FIELDS` or `PO_MANDATORY_FIELDS`
- [ ] Returns the list of mandatory field names not yet present in `collected_fields`

### Tool: generate_draft

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/draft_generation_tool.py`
- [ ] Tool signature: `generate_draft(collected_fields: dict, document_type: str) -> dict`
- [ ] Constructs the API-ready draft object structured for:
  - PR: `{"PurchaseRequisitionHeader": {...}, "to_PurchaseReqnItem": [{"PurchaseRequisitionItem": "00010", ...}], "to_PurchaseReqnAcctAssgmt": [...]}`
  - PO: `{"PurchaseOrder": {...}, "to_PurchaseOrderItem": [{"PurchaseOrderItem": "00010", ...}], "to_ScheduleLine": [...]}`
- [ ] Sets sensible defaults for optional fields not provided (e.g. `PurchaseRequisitionType: "NB"`, `Language: "EN"`)
- [ ] Formats dates as `YYYY-MM-DD`
- [ ] Returns both the raw schema dict and a human-readable summary string

### Tool: apply_field_revision

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/revision_tool.py`
- [ ] Tool signature: `apply_field_revision(draft: dict, field_name: str, new_value: str, document_type: str) -> dict`
- [ ] Locates `field_name` in the draft object (header or item level) and applies `new_value`
- [ ] Returns the updated draft
- [ ] Validates that `field_name` is a known S/4HANA field; if not, returns an error message

### Tool: list_purchase_requisitions (MCP-backed)

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/pr_crud_tool.py`
- [ ] Implement `list_purchase_requisitions(filters: dict) -> list[dict]` — calls the MCP tool for `GET /A_PurchaseRequisitionHeader` with `$filter` parameters built from `filters`
- [ ] Implement `get_purchase_requisition(pr_number: str) -> dict` — calls the MCP tool for `GET /A_PurchaseRequisitionHeader('{PurchaseRequisition}')` with item expansion
- [ ] Implement `create_purchase_requisition(draft: dict) -> dict` — calls the MCP tool for `POST /A_PurchaseRequisitionHeader` with the validated draft payload
- [ ] Implement `update_purchase_requisition(pr_number: str, item_number: str, fields: dict) -> dict` — calls the MCP tool for `PATCH /A_PurchaseRequisitionItem(...)`
- [ ] Implement `delete_purchase_requisition(pr_number: str) -> dict` — calls `POST /DiscardFromPurchasing` action

### Tool: list_purchase_orders (MCP-backed)

- [ ] Create `assets/procurement-guided-drafting-agent/app/tools/po_crud_tool.py`
- [ ] Implement `list_purchase_orders(filters: dict) -> list[dict]` — calls the MCP tool for `GET /A_PurchaseOrder` with `$filter` parameters
- [ ] Implement `get_purchase_order(po_number: str) -> dict` — calls the MCP tool for `GET /A_PurchaseOrder('{PurchaseOrder}')` with item expansion
- [ ] Implement `create_purchase_order(draft: dict) -> dict` — calls the MCP tool for `POST /A_PurchaseOrder` with the validated draft payload
- [ ] Implement `update_purchase_order(po_number: str, item_number: str, fields: dict) -> dict` — calls the MCP tool for `PATCH /A_PurchaseOrderItem(...)`
- [ ] Implement `delete_purchase_order(po_number: str) -> dict` — calls `DELETE /A_PurchaseOrder('{PurchaseOrder}')`

---

## Agent Graph & Conversation Flow

- [ ] In `assets/procurement-guided-drafting-agent/app/agent.py`, wire all tools into the agent graph via `_load_tools()` using `mcp_tools.get_mcp_tools()` (canonical pattern from guidelines)
- [ ] Define the two-phase conversation flow in the agent's system prompt context:
  - **Phase 1 — Intake & Clarification** (Requestor persona):
    1. Parse the user's free-text request using `extract_fields_from_request`
    2. Call `identify_missing_fields` to determine what is still needed
    3. Ask one clarifying question at a time for each missing mandatory field
    4. Track `clarification_attempts` per field; after 3 failed attempts, escalate to buyer with partial draft
    5. When all mandatory fields collected, call `generate_draft` and transition to Phase 2
  - **Phase 2 — Buyer Review** (Buyer persona):
    1. Present the structured draft with a human-readable summary and the raw JSON
    2. Accept field revision requests and apply them via `apply_field_revision`
    3. Accept CRUD commands: lookup, create, update, delete of existing PRs/POs via MCP tools
    4. When buyer confirms, deliver the final draft (M5 handoff) and close the session
- [ ] Implement lazy tool loading — tools are not loaded in `__init__`, only on first `stream()` call

---

## Business Step Instrumentation (Milestones)

- [ ] Add OpenTelemetry instrumentation in `assets/procurement-guided-drafting-agent/app/agent.py` for all 5 milestones; wrap each business step with `@tracer.start_as_current_span`
- [ ] Verify `auto_instrument()` is called at the top of `main.py` before any AI framework imports
- [ ] Implement milestone log statements exactly as defined in the PRD:

  **M1 — Request Intake:**
  ```python
  # On achievement:
  logger.info("M1.achieved: buying request received and initial fields extracted — document type: %s, fields identified: %d", document_type, field_count)
  # On miss:
  logger.warning("M1.missed: unable to parse buying request or determine document type — input discarded")
  ```

  **M2 — Gap Identification & Clarification:**
  ```python
  # On achievement:
  logger.info("M2.achieved: all mandatory fields collected — missing fields resolved: %s", resolved_fields)
  # On miss:
  logger.warning("M2.missed: mandatory field clarification incomplete after max attempts — escalating to buyer with partial draft")
  ```

  **M3 — Draft Generation:**
  ```python
  # On achievement:
  logger.info("M3.achieved: structured draft generated — document type: %s, item count: %d", document_type, item_count)
  # On miss:
  logger.error("M3.missed: draft generation failed — reason: %s", error_reason)
  ```

  **M4 — Buyer Review & Revision:**
  ```python
  # On achievement:
  logger.info("M4.achieved: buyer confirmed draft — revisions applied: %d", revision_count)
  # On miss:
  logger.warning("M4.missed: buyer review session ended without confirmation — draft left in pending state")
  ```

  **M5 — Handoff:**
  ```python
  # On achievement:
  logger.info("M5.achieved: document handoff complete — document type: %s, action: %s", document_type, action)
  # On miss:
  logger.warning("M5.missed: handoff not completed — session terminated before final delivery")
  ```

---

## Guardrails Implementation

- [ ] Implement a `GuardrailChecker` in `assets/procurement-guided-drafting-agent/app/guardrails.py`:
  - `check_autonomous_write_blocked(action: str) -> bool` — returns `True` if the action is a write operation (create/update/delete) initiated without explicit user instruction; raises `GuardrailViolation` if so
  - `check_field_confidence(field_name: str, value: str, confidence: float, threshold: float = 0.7) -> bool` — returns `True` if confidence meets threshold; if not, flags the field as unresolved rather than using the inferred value
  - `check_clarification_limit(attempts: int, max_attempts: int = 3) -> bool` — returns `True` if attempts have been exhausted, triggering escalation to the buyer
- [ ] Wire `GuardrailChecker` calls into the agent before any MCP write tool call

---

## Agent Card & Discovery

- [ ] Ensure `assets/procurement-guided-drafting-agent/app/agent_card.py` (from bootstrap) describes the agent accurately:
  - `name`: `"Procurement Guided Drafting Agent"`
  - `description`: `"Guides requestors and buyers through structured drafting of SAP S/4HANA purchase requisitions and purchase orders from natural-language buying requests. Supports full CRUD operations on PRs and POs via SAP S/4HANA Cloud Public Edition APIs."`
  - `capabilities`: `["purchase-requisition-drafting", "purchase-order-drafting", "procurement-crud", "guided-clarification"]`

---

## Testing

- [ ] `conftest.py` only sets `IBD_TESTING=true` — this causes the agent to run with mock MCP tool results during tests
- [ ] Write unit tests in `assets/procurement-guided-drafting-agent/tests/` — exactly one per tool:
  - `test_extract_fields_tool.py` — test that "I need 10 laptops for the Berlin office by end of month" extracts `RequestedQuantity=10`, `BaseUnit=EA`, and `PurchaseRequisitionItemText` containing "laptop"
  - `test_gap_identification_tool.py` — test that missing mandatory fields are correctly identified given a partial `collected_fields` dict
  - `test_draft_generation_tool.py` — test that a fully populated `collected_fields` dict produces a valid draft object with the correct S/4HANA structure (header + item + account assignment)
  - `test_revision_tool.py` — test that `apply_field_revision` correctly updates a field in the draft and returns the modified draft
  - `test_pr_crud_tool.py` — test all 5 PR CRUD operations with mocked MCP responses
  - `test_po_crud_tool.py` — test all 5 PO CRUD operations with mocked MCP responses
  - `test_guardrails.py` — test that autonomous write attempts are blocked and that clarification limits trigger escalation
  - Run each test immediately after writing it
- [ ] Write one integration test `tests/test_integration.py` that executes an end-to-end agent flow with real LLM:
  - Input: `"I need to buy 5 ergonomic chairs for the Munich office. Delivery by 30 June. Cost centre 1000."`
  - Assert the agent asks at least one clarifying question (e.g. for Plant or PurchasingOrganization)
  - Assert the agent eventually produces a structured draft containing `PurchaseRequisitionItemText`, `RequestedQuantity`, and `DeliveryDate`
  - Mock S/4HANA MCP tools; do NOT mock the LLM
- [ ] Run `pytest` from `assets/procurement-guided-drafting-agent/` (no args) — coverage must be ≥ 70%
- [ ] Verify `assets/procurement-guided-drafting-agent/app/agent.py` has exactly 3 decorated functions:
  ```bash
  grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/procurement-guided-drafting-agent/app/agent.py
  ```
  Must return `3`. If more, remove extras and replace with plain Python constants.
- [ ] Run `pytest` again from `assets/procurement-guided-drafting-agent/` (no args) to generate final `test_report.json`
- [ ] Verify `test_report.json` exists in `assets/procurement-guided-drafting-agent/`

---

## Agent Evaluation

- [ ] Invoke `sap-aeval-generate-tool-schema` skill from `assets/procurement-guided-drafting-agent/` to generate `tools.json`
- [ ] Invoke `sap-aeval-generate-testcase` skill passing `specification/procurement-guided-drafting-agent/specification.md` and `tools.json`
- [ ] Review generated test cases in `aeval/testcases/` and replace all placeholder values (e.g. `<param_name:example>`) with realistic procurement data before running evaluations

---

## Validation Checklist

Run before marking implementation complete:

```bash
# Milestone instrumentation present
grep -r "M[0-9]\.achieved" assets/procurement-guided-drafting-agent/app/

# Decorator count (must return 3)
grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/procurement-guided-drafting-agent/app/agent.py

# sap_cloud_sdk decorator imports present
grep -r "sap_cloud_sdk.agent_decorators" assets/procurement-guided-drafting-agent/app/

# No direct HTTP clients
grep -r "import requests\|import httpx\|urllib.request" assets/procurement-guided-drafting-agent/app/ | grep -v test

# Test report exists
ls assets/procurement-guided-drafting-agent/test_report.json

# MCP mock config exists
ls assets/procurement-guided-drafting-agent/mcp-mock.json
```
