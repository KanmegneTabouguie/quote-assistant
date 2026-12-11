"""Generate the system-design diagram (docs/architecture.png) with icons.

Reproduce: uv run --with diagrams python docs/architecture_diagram.py
Needs the graphviz 'dot' binary (brew install graphviz).
"""

from diagrams import Cluster, Diagram, Edge
from diagrams.onprem.client import Users
from diagrams.onprem.compute import Server
from diagrams.onprem.monitoring import Grafana
from diagrams.onprem.network import Internet, Nginx
from diagrams.programming.language import Python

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
    gateway = Nginx("LiteLLM gateway\nClaude tiers (EU)")
    trace = Grafana("Langfuse\ntracing")

    with Cluster("Project #1 (MCP server, read-only)"):
        mcp = Server("underwriting-tools\n8 typed tools")
        upstreams = Internet("Public upstreams\nBAN . SIRENE . GLEIF . yente . GDELT")
        mcp >> Edge(label="read-only") >> upstreams

    host >> Edge(label="quote request") >> agent
    agent >> Edge(label="MCP stdio: list / call tools") >> mcp
    agent >> Edge(label="forced tool-call schema (temp 0)") >> gateway
    agent >> Edge(style="dashed", label="spans / tokens") >> trace
    agent >> Edge(label="grounded, cited QuoteContext") >> host
