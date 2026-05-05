"""Webhooks tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register webhooks tools onto the FastMCP instance."""

    @mcp.tool
    async def get_webhooks(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all webhooks.

        :return: List of webhooks
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all webhooks")
            await ctx.info("Retrieving webhooks list")

        try:
            webhooks = await mcp.jamf_api.get_webhooks()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(webhooks)} webhooks", extra={"webhook_count": len(webhooks)}
                )

            return webhooks
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve webhooks: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting webhooks: {e}")
            return [{"error": "Failed to retrieve webhooks", "message": str(e)}]

    @mcp.tool
    async def get_webhook_details(webhook_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific webhook.

        :param webhook_id: The webhook ID
        :type webhook_id: str
        :return: Detailed webhook information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for webhook {webhook_id}")

        try:
            webhook_id_int = int(webhook_id)

            if ctx:
                await ctx.info(
                    f"Retrieving webhook details for ID {webhook_id_int}",
                    extra={"webhook_id": webhook_id_int},
                )

            result = await mcp.jamf_api.get_webhook_details(webhook_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved webhook details",
                    extra={
                        "webhook_id": webhook_id_int,
                        "webhook_name": result.get("name") if isinstance(result, dict) else None,
                        "webhook_url": result.get("url") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid webhook_id format: {webhook_id}",
                    extra={"webhook_id": webhook_id, "expected": "integer"},
                )

            logger.error(f"Invalid webhook_id format: {webhook_id}")
            return {
                "error": "Invalid webhook_id",
                "message": f"webhook_id must be a valid integer, got: {webhook_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve webhook details for ID {webhook_id}: {str(e)}",
                    extra={"webhook_id": webhook_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting webhook details for ID {webhook_id}: {e}")
            return {
                "error": "Failed to retrieve webhook details",
                "message": str(e),
                "webhook_id": webhook_id,
            }
