"""Miscellaneous tools: JCDS files, extension attributes, and ping."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register miscellaneous tools onto the FastMCP instance."""

    @mcp.tool
    async def get_jcds_files(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of files in Jamf Cloud Distribution Service.

        :return: Dictionary containing files list and count
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching JCDS files list")
            await ctx.info("Retrieving Jamf Cloud Distribution Service files")

        try:
            files = await mcp.jamf_api.get_jcds_files()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(files)} JCDS files", extra={"file_count": len(files)}
                )

            return {"files": files, "count": len(files)}
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve JCDS files: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting JCDS files: {e}")
            return {"error": "Failed to retrieve JCDS files", "message": str(e)}

    @mcp.tool
    async def get_extension_attributes(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all extension attributes.

        :return: List of extension attributes
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all extension attributes")
            await ctx.info("Retrieving extension attributes list")

        try:
            attributes = await mcp.jamf_api.get_extension_attributes()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(attributes)} extension attributes",
                    extra={"attribute_count": len(attributes)},
                )

            return attributes
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve extension attributes: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting extension attributes: {e}")
            return [{"error": "Failed to retrieve extension attributes", "message": str(e)}]

    @mcp.tool
    async def ping(ctx: Context | None = None) -> dict[str, str]:
        """
        Simple ping test to verify the MCP server is responding.

        :return: Dictionary containing a simple ping response
        """
        if ctx:
            await ctx.debug("Ping request received")
            await ctx.info("MCP server is responding")

        return {"message": "pong", "status": "ok"}
