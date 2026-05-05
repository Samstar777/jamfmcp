"""Jamf Pro users tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register users tools onto the FastMCP instance."""

    @mcp.tool
    async def get_users(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all Jamf Pro users.

        :return: List of users
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all Jamf Pro users")
            await ctx.info("Retrieving users list")

        try:
            users = await mcp.jamf_api.get_users()

            if ctx:
                await ctx.info(f"Retrieved {len(users)} users", extra={"user_count": len(users)})

            return users
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve users: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting users: {e}")
            return [{"error": "Failed to retrieve users", "message": str(e)}]

    @mcp.tool
    async def get_user_details(user_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific user.

        :param user_id: The user ID
        :type user_id: str
        :return: Detailed user information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for user {user_id}")

        try:
            user_id_int = int(user_id)

            if ctx:
                await ctx.info(
                    f"Retrieving user details for ID {user_id_int}", extra={"user_id": user_id_int}
                )

            result = await mcp.jamf_api.get_user_details(user_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved user details",
                    extra={
                        "user_id": user_id_int,
                        "username": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid user_id format: {user_id}",
                    extra={"user_id": user_id, "expected": "integer"},
                )

            logger.error(f"Invalid user_id format: {user_id}")
            return {
                "error": "Invalid user_id",
                "message": f"user_id must be a valid integer, got: {user_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve user details for ID {user_id}: {str(e)}",
                    extra={"user_id": user_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting user details for ID {user_id}: {e}")
            return {
                "error": "Failed to retrieve user details",
                "message": str(e),
                "user_id": user_id,
            }
