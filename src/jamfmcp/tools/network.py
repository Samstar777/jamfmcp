"""Network segments tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register network tools onto the FastMCP instance."""

    @mcp.tool
    async def get_network_segments(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all network segments.

        :return: List of network segments
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all network segments")
            await ctx.info("Retrieving network segments list")

        try:
            segments = await mcp.jamf_api.get_network_segments()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(segments)} network segments",
                    extra={"segment_count": len(segments)},
                )

            return segments
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve network segments: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting network segments: {e}")
            return [{"error": "Failed to retrieve network segments", "message": str(e)}]

    @mcp.tool
    async def get_network_segment_details(
        segment_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific network segment.

        :param segment_id: The network segment ID
        :type segment_id: str
        :return: Detailed network segment information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for network segment {segment_id}")

        try:
            segment_id_int = int(segment_id)

            if ctx:
                await ctx.info(
                    f"Retrieving network segment details for ID {segment_id_int}",
                    extra={"segment_id": segment_id_int},
                )

            result = await mcp.jamf_api.get_network_segment_details(segment_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved network segment details",
                    extra={
                        "segment_id": segment_id_int,
                        "segment_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid segment_id format: {segment_id}",
                    extra={"segment_id": segment_id, "expected": "integer"},
                )

            logger.error(f"Invalid segment_id format: {segment_id}")
            return {
                "error": "Invalid segment_id",
                "message": f"segment_id must be a valid integer, got: {segment_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve network segment details for ID {segment_id}: {str(e)}",
                    extra={"segment_id": segment_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting network segment details for ID {segment_id}: {e}")
            return {
                "error": "Failed to retrieve network segment details",
                "message": str(e),
                "segment_id": segment_id,
            }
