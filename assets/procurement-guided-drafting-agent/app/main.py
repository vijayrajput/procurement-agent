# CRITICAL: Initialize telemetry BEFORE importing AI frameworks
from sap_cloud_sdk.aicore import set_aicore_config
from sap_cloud_sdk.core.telemetry import auto_instrument

set_aicore_config()
auto_instrument()

import logging
import os

import click
import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

from agent_executor import AgentExecutor
from opentelemetry.instrumentation.starlette import StarletteInstrumentor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))


@click.command()
@click.option("--host", default=HOST)
@click.option("--port", default=PORT)
def main(host: str, port: int):
    skill = AgentSkill(
        id="procurement-guided-drafting-agent",
        name="procurement-guided-drafting-agent",
        description="Guides requestors and buyers through structured drafting of SAP S/4HANA purchase requisitions and purchase orders from natural-language buying requests. Supports full CRUD operations on PRs and POs via SAP S/4HANA Cloud Public Edition APIs.",
        tags=["procurement", "guided-drafting", "purchase-requisition", "purchase-order", "s4hana"],
        examples=["I need to buy 10 laptops for the Berlin office by end of month", "Show me all open purchase requisitions for cost centre 1000"],
    )
    agent_card = AgentCard(
        name="procurement-guided-drafting-agent",
        description="Guides requestors and buyers through structured drafting of SAP S/4HANA purchase requisitions and purchase orders from natural-language buying requests. Supports full CRUD operations on PRs and POs via SAP S/4HANA Cloud Public Edition APIs.",
        url=os.environ.get("AGENT_PUBLIC_URL", f"http://{host}:{port}/"),
        version="1.0.0",
        default_input_modes=["text", "text/plain"],
        default_output_modes=["text", "text/plain"],
        capabilities=AgentCapabilities(streaming=True, push_notifications=False),
        skills=[skill],
    )
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=DefaultRequestHandler(
            agent_executor=AgentExecutor(),
            task_store=InMemoryTaskStore(),
        ),
    )
    app = server.build()
    StarletteInstrumentor().instrument_app(app)

    logger.info(f"Starting A2A server at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
