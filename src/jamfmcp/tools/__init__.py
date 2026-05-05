"""
MCP tool registrations grouped by Jamf Pro domain.

Each submodule exposes ``register(mcp)`` that attaches its tools to the
passed-in ``FastMCP`` instance. The aggregate ``register_all(mcp)`` below is
called once from ``server.py`` during startup.
"""

from fastmcp import FastMCP

from jamfmcp.tools import (
    computers,
    directory,
    groups,
    misc,
    network,
    org,
    packages,
    patch,
    policies,
    profiles,
    searches,
    software,
    users,
    webhooks,
)


def register_all(mcp: FastMCP) -> None:
    """Register every tool module onto the given FastMCP instance."""
    computers.register(mcp)
    policies.register(mcp)
    profiles.register(mcp)
    packages.register(mcp)
    groups.register(mcp)
    users.register(mcp)
    org.register(mcp)
    network.register(mcp)
    patch.register(mcp)
    searches.register(mcp)
    software.register(mcp)
    directory.register(mcp)
    webhooks.register(mcp)
    misc.register(mcp)
