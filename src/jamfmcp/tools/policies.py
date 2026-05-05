"""Policies and patch policies tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register policies tools onto the FastMCP instance."""

    @mcp.tool
    async def get_policies(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all policies.

        :return: List of policies with basic information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all policies")
            await ctx.info("Retrieving policies list")

        try:
            policies = await mcp.jamf_api.get_policies()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(policies)} policies", extra={"policy_count": len(policies)}
                )

            return policies
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve policies: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting policies: {e}")
            return [{"error": "Failed to retrieve policies", "message": str(e)}]

    @mcp.tool
    async def get_policy_details(policy_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific policy.

        :param policy_id: The policy ID
        :type policy_id: str
        :return: Detailed policy information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for policy {policy_id}")

        try:
            policy_id_int = int(policy_id)

            if ctx:
                await ctx.info(
                    f"Retrieving policy details for ID {policy_id_int}",
                    extra={"policy_id": policy_id_int},
                )

            result = await mcp.jamf_api.get_policy_details(policy_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved policy details",
                    extra={
                        "policy_id": policy_id_int,
                        "policy_name": result.get("general", {}).get("name")
                        if isinstance(result, dict)
                        else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid policy_id format: {policy_id}",
                    extra={"policy_id": policy_id, "expected": "integer"},
                )

            logger.error(f"Invalid policy_id format: {policy_id}")
            return {
                "error": "Invalid policy_id",
                "message": f"policy_id must be a valid integer, got: {policy_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve policy details for ID {policy_id}: {str(e)}",
                    extra={"policy_id": policy_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting policy details for ID {policy_id}: {e}")
            return {
                "error": "Failed to retrieve policy details",
                "message": str(e),
                "policy_id": policy_id,
            }

    @mcp.tool
    async def get_patch_policies(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all patch policies.

        :return: List of patch policies
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all patch policies")
            await ctx.info("Retrieving patch policies list")

        try:
            policies = await mcp.jamf_api.get_patch_policies()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(policies)} patch policies",
                    extra={"policy_count": len(policies)},
                )

            return policies
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve patch policies: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting patch policies: {e}")
            return [{"error": "Failed to retrieve patch policies", "message": str(e)}]
