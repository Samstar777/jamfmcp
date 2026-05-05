"""Advanced computer searches tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register advanced computer search tools onto the FastMCP instance."""

    @mcp.tool
    async def get_advanced_computer_searches(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all advanced computer searches.

        :return: List of advanced computer searches
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all advanced computer searches")
            await ctx.info("Retrieving advanced computer searches list")

        try:
            searches = await mcp.jamf_api.get_advanced_computer_searches()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(searches)} advanced computer searches",
                    extra={"search_count": len(searches)},
                )

            return searches
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve advanced computer searches: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting advanced computer searches: {e}")
            return [
                {
                    "error": "Failed to retrieve advanced computer searches",
                    "message": str(e),
                }
            ]

    @mcp.tool
    async def get_advanced_computer_search_details(
        search_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific advanced computer search.

        :param search_id: The advanced computer search ID
        :type search_id: str
        :return: Detailed search information including results
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for advanced computer search {search_id}")

        try:
            search_id_int = int(search_id)

            if ctx:
                await ctx.info(
                    f"Retrieving advanced computer search details for ID {search_id_int}",
                    extra={"search_id": search_id_int},
                )

            result = await mcp.jamf_api.get_advanced_computer_search_details(search_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved advanced computer search details",
                    extra={
                        "search_id": search_id_int,
                        "search_name": result.get("name") if isinstance(result, dict) else None,
                        "result_count": len(result.get("computers", []))
                        if isinstance(result, dict)
                        else 0,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid search_id format: {search_id}",
                    extra={"search_id": search_id, "expected": "integer"},
                )

            logger.error(f"Invalid search_id format: {search_id}")
            return {
                "error": "Invalid search_id",
                "message": f"search_id must be a valid integer, got: {search_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve advanced computer search details for ID {search_id}: {str(e)}",
                    extra={"search_id": search_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting advanced computer search details for ID {search_id}: {e}")
            return {
                "error": "Failed to retrieve advanced computer search details",
                "message": str(e),
                "search_id": search_id,
            }
