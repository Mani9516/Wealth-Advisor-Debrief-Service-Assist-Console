"""Read-only MCP tools. Run: python -m app.mcp_server (no approve tool, on purpose)."""
from mcp.server.fastmcp import FastMCP
from . import agent, db
mcp = FastMCP("portfolio")

@mcp.tool()
def get_portfolio(client_id: str) -> dict:
    """Look up a mock client portfolio."""
    return agent.get_portfolio(client_id)

if __name__ == "__main__":
    db.init()
    mcp.run()
