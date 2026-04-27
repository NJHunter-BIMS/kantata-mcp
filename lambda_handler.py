"""
AWS Lambda entry point for the Kantata MCP server.

The MCP client connects via HTTP. FastMCP exposes an ASGI app
which Mangum adapts to the Lambda event/context interface.
"""

from mangum import Mangum
from src.server import mcp

# Wrap the FastMCP ASGI app for Lambda
_app = mcp.get_asgi_app()
handler = Mangum(_app, lifespan="off")
