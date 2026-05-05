"""Patch software titles tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register patch tools onto the FastMCP instance."""

    @mcp.tool
    async def get_patch_software_titles(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all patch software titles.

        :return: List of patch software titles
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all patch software titles")
            await ctx.info("Retrieving patch software titles list")

        try:
            titles = await mcp.jamf_api.get_patch_software_titles()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(titles)} patch software titles",
                    extra={"title_count": len(titles)},
                )

            return titles
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve patch software titles: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting patch software titles: {e}")
            return [{"error": "Failed to retrieve patch software titles", "message": str(e)}]

    @mcp.tool
    async def get_patch_software_title_details(
        title_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific patch software title.

        :param title_id: The patch software title ID
        :type title_id: str
        :return: Detailed patch software title information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for patch software title {title_id}")

        try:
            title_id_int = int(title_id)

            if ctx:
                await ctx.info(
                    f"Retrieving patch software title details for ID {title_id_int}",
                    extra={"title_id": title_id_int},
                )

            result = await mcp.jamf_api.get_patch_software_title_details(title_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved patch software title details",
                    extra={
                        "title_id": title_id_int,
                        "title_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid title_id format: {title_id}",
                    extra={"title_id": title_id, "expected": "integer"},
                )

            logger.error(f"Invalid title_id format: {title_id}")
            return {
                "error": "Invalid title_id",
                "message": f"title_id must be a valid integer, got: {title_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve patch software title details for ID {title_id}: {str(e)}",
                    extra={"title_id": title_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting patch software title details for ID {title_id}: {e}")
            return {
                "error": "Failed to retrieve patch software title details",
                "message": str(e),
                "title_id": title_id,
            }
