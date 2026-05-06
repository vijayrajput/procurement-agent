# Procurement Guided Drafting Agent

Guides requestors and buyers through structured drafting of SAP S/4HANA purchase requisitions and purchase orders from natural-language buying requests. Supports full CRUD operations on PRs and POs via SAP S/4HANA Cloud Public Edition APIs.

## Overview

Uses A2A Protocol, LangGraph, LiteLLM, and Application Foundation SDK.

## Structure

- `app/main.py` - A2A server entry
- `app/agent_executor.py` - Request handling
- `app/agent.py` - Agent logic
