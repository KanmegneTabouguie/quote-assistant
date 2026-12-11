"""Generate the system-design diagram (docs/architecture.png) with icons.

Reproduce: uv run --with diagrams python docs/architecture_diagram.py
Needs the graphviz 'dot' binary (brew install graphviz).
"""

import os

from diagrams import Cluster, Diagram, Edge
from diagrams.custom import Custom
from diagrams.onprem.client import Users
from diagrams.onprem.compute import Server
from diagrams.onprem.network import Internet
from diagrams.programming.language import Python

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

graph_attr = {
    "bgcolor": "white",
    "fontname": "Helvetica",
    "fontsize": "11",
    "pad": "0.5",
    "nodesep": "0.7",
    "ranksep": "1.0",
}
node_attr = {"fontname": "Helvetica", "fontsize": "11", "fontcolor": "#202124"}
edge_attr = {"fontname": "Helvetica", "fontsize": "10", "color": "#5f6368", "fontcolor": "#5f6368"}

with Diagram(
    "quote-assistant: system design",
    filename="docs/architecture",
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    host = Users("Underwriter\nStreamlit UI")
    agent = Python("Quote Assistant\nLangGraph agent")
    gateway = Custom("LiteLLM gateway\nClaude tiers (EU)", os.path.join(ASSETS, "litellm.png"))
    trace = Custom("Langfuse\ntracing", os.path.join(ASSETS, "langfuse.png"))

    with Cluster("Project #1 (MCP server, read-only)"):
        mcp = Server("underwriting-tools\n8 typed tools")
        upstreams = Internet("Public upstreams\nBAN . SIRENE . GLEIF . yente . GDELT")
        mcp >> Edge(label="read-only") >> upstreams

    host >> Edge(label="quote request") >> agent
    agent >> Edge(label="MCP stdio: list / call tools") >> mcp
    agent >> Edge(label="forced tool-call schema (temp 0)") >> gateway
    agent >> Edge(style="dashed", label="spans / tokens") >> trace
    agent >> Edge(label="grounded, cited QuoteContext") >> host
