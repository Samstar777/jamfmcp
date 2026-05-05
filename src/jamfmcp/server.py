"""
Jamf Pro MCP Server.

FastMCP server providing tools for interacting with Jamf Pro API.

## Parameter Handling
Many tools accept ID parameters (computer_id, policy_id, etc.) as strings rather than
integers to ensure compatibility across MCP clients. These parameters are converted to
integers internally before API calls. This pattern accommodates clients that serialize
numeric inputs as strings during JSON schema validation.

When calling these tools:
- Accept: "12345" or 12345
- Both formats work identically
"""

import logging
from contextlib import asynccontextmanager

from fastmcp import FastMCP

from jamfmcp.api import JamfApi
from jamfmcp.tools import register_all

# Configure logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastMCP):
    """Initialize resources on startup, cleanup on shutdown."""
    jamf_api = JamfApi()
    app.jamf_api = jamf_api

    try:
        yield
    finally:
        await jamf_api.close()


# Create server and register all tools
mcp = FastMCP(name="Jamf Pro MCP", lifespan=lifespan)
register_all(mcp)


def main():
    """Entry point for MCP server."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
