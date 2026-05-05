"""Restricted and licensed software tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register software tools onto the FastMCP instance."""

    @mcp.tool
    async def get_restricted_software(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all restricted software.

        :return: List of restricted software
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all restricted software")
            await ctx.info("Retrieving restricted software list")

        try:
            software = await mcp.jamf_api.get_restricted_software()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(software)} restricted software items",
                    extra={"software_count": len(software)},
                )

            return software
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve restricted software: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting restricted software: {e}")
            return [{"error": "Failed to retrieve restricted software", "message": str(e)}]

    @mcp.tool
    async def get_restricted_software_details(
        software_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about specific restricted software.

        :param software_id: The restricted software ID
        :type software_id: str
        :return: Detailed restricted software information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for restricted software {software_id}")

        try:
            software_id_int = int(software_id)

            if ctx:
                await ctx.info(
                    f"Retrieving restricted software details for ID {software_id_int}",
                    extra={"software_id": software_id_int},
                )

            result = await mcp.jamf_api.get_restricted_software_details(software_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved restricted software details",
                    extra={
                        "software_id": software_id_int,
                        "software_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid software_id format: {software_id}",
                    extra={"software_id": software_id, "expected": "integer"},
                )

            logger.error(f"Invalid software_id format: {software_id}")
            return {
                "error": "Invalid software_id",
                "message": f"software_id must be a valid integer, got: {software_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve restricted software details for ID {software_id}: {str(e)}",
                    extra={"software_id": software_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting restricted software details for ID {software_id}: {e}")
            return {
                "error": "Failed to retrieve restricted software details",
                "message": str(e),
                "software_id": software_id,
            }

    @mcp.tool
    async def get_licensed_software(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all licensed software.

        :return: List of licensed software
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all licensed software")
            await ctx.info("Retrieving licensed software list")

        try:
            software = await mcp.jamf_api.get_licensed_software()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(software)} licensed software items",
                    extra={"software_count": len(software)},
                )

            return software
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve licensed software: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting licensed software: {e}")
            return [{"error": "Failed to retrieve licensed software", "message": str(e)}]

    @mcp.tool
    async def get_licensed_software_details(
        software_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about specific licensed software.

        :param software_id: The licensed software ID
        :type software_id: str
        :return: Detailed licensed software information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for licensed software {software_id}")

        try:
            software_id_int = int(software_id)

            if ctx:
                await ctx.info(
                    f"Retrieving licensed software details for ID {software_id_int}",
                    extra={"software_id": software_id_int},
                )

            result = await mcp.jamf_api.get_licensed_software_details(software_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved licensed software details",
                    extra={
                        "software_id": software_id_int,
                        "software_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid software_id format: {software_id}",
                    extra={"software_id": software_id, "expected": "integer"},
                )

            logger.error(f"Invalid software_id format: {software_id}")
            return {
                "error": "Invalid software_id",
                "message": f"software_id must be a valid integer, got: {software_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve licensed software details for ID {software_id}: {str(e)}",
                    extra={"software_id": software_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting licensed software details for ID {software_id}: {e}")
            return {
                "error": "Failed to retrieve licensed software details",
                "message": str(e),
                "software_id": software_id,
            }
