"""Configuration profiles tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register profiles tools onto the FastMCP instance."""

    @mcp.tool
    async def get_configuration_profiles(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all configuration profiles.

        :return: List of configuration profiles
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all configuration profiles")
            await ctx.info("Retrieving configuration profiles list")

        try:
            profiles = await mcp.jamf_api.get_configuration_profiles()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(profiles)} configuration profiles",
                    extra={"profile_count": len(profiles)},
                )

            return profiles
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve configuration profiles: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting configuration profiles: {e}")
            return [{"error": "Failed to retrieve configuration profiles", "message": str(e)}]

    @mcp.tool
    async def get_profile_details(profile_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific configuration profile.

        :param profile_id: The profile ID
        :type profile_id: str
        :return: Detailed profile information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for profile {profile_id}")

        try:
            profile_id_int = int(profile_id)

            if ctx:
                await ctx.info(
                    f"Retrieving configuration profile details for ID {profile_id_int}",
                    extra={"profile_id": profile_id_int},
                )

            result = await mcp.jamf_api.get_profile_details(profile_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved profile details",
                    extra={
                        "profile_id": profile_id_int,
                        "profile_name": result.get("general", {}).get("name")
                        if isinstance(result, dict)
                        else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid profile_id format: {profile_id}",
                    extra={"profile_id": profile_id, "expected": "integer"},
                )

            logger.error(f"Invalid profile_id format: {profile_id}")
            return {
                "error": "Invalid profile_id",
                "message": f"profile_id must be a valid integer, got: {profile_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve profile details for ID {profile_id}: {str(e)}",
                    extra={"profile_id": profile_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting profile details for ID {profile_id}: {e}")
            return {
                "error": "Failed to retrieve profile details",
                "message": str(e),
                "profile_id": profile_id,
            }
