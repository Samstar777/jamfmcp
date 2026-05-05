"""Smart computer groups and user groups tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register groups tools onto the FastMCP instance."""

    @mcp.tool
    async def get_smart_groups(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all smart computer groups.

        :return: List of smart groups
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all smart computer groups")
            await ctx.info("Retrieving smart groups list")

        try:
            groups = await mcp.jamf_api.get_smart_groups()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(groups)} smart groups", extra={"group_count": len(groups)}
                )

            return groups
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve smart groups: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting smart groups: {e}")
            return [{"error": "Failed to retrieve smart groups", "message": str(e)}]

    @mcp.tool
    async def get_group_details(group_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific smart group.

        :param group_id: The smart group ID
        :type group_id: str
        :return: Detailed group information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for smart group {group_id}")

        try:
            group_id_int = int(group_id)

            if ctx:
                await ctx.info(
                    f"Retrieving smart group details for ID {group_id_int}",
                    extra={"group_id": group_id_int},
                )

            result = await mcp.jamf_api.get_group_details(group_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved group details",
                    extra={
                        "group_id": group_id_int,
                        "group_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid group_id format: {group_id}",
                    extra={"group_id": group_id, "expected": "integer"},
                )

            logger.error(f"Invalid group_id format: {group_id}")
            return {
                "error": "Invalid group_id",
                "message": f"group_id must be a valid integer, got: {group_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve group details for ID {group_id}: {str(e)}",
                    extra={"group_id": group_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting group details for ID {group_id}: {e}")
            return {
                "error": "Failed to retrieve group details",
                "message": str(e),
                "group_id": group_id,
            }

    @mcp.tool
    async def get_user_group_details(
        group_id: int | str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific user group.

        :param group_id: The user group ID
        :type group_id: int | str
        :return: Detailed user group information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for user group {group_id}")

        try:
            group_id_int = int(group_id)

            if ctx:
                await ctx.info(
                    f"Retrieving user group details for ID {group_id_int}",
                    extra={"group_id": group_id_int},
                )

            result = await mcp.jamf_api.get_user_group_details(group_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved user group details",
                    extra={
                        "group_id": group_id_int,
                        "group_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid group_id format: {group_id}",
                    extra={"group_id": group_id, "expected": "integer"},
                )

            logger.error(f"Invalid group_id format: {group_id}")
            return {
                "error": "Invalid group_id",
                "message": f"group_id must be a valid integer, got: {group_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve user group details for ID {group_id}: {str(e)}",
                    extra={"group_id": group_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting user group details for ID {group_id}: {e}")
            return {
                "error": "Failed to retrieve user group details",
                "message": str(e),
                "group_id": group_id,
            }
