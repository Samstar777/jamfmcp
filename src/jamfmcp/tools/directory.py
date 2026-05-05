"""LDAP servers and directory bindings tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register directory tools onto the FastMCP instance."""

    @mcp.tool
    async def get_ldap_servers(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all LDAP servers.

        :return: List of LDAP servers
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all LDAP servers")
            await ctx.info("Retrieving LDAP servers list")

        try:
            servers = await mcp.jamf_api.get_ldap_servers()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(servers)} LDAP servers", extra={"server_count": len(servers)}
                )

            return servers
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve LDAP servers: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting LDAP servers: {e}")
            return [{"error": "Failed to retrieve LDAP servers", "message": str(e)}]

    @mcp.tool
    async def get_ldap_server_details(server_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific LDAP server.

        :param server_id: The LDAP server ID
        :type server_id: str
        :return: Detailed LDAP server information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for LDAP server {server_id}")

        try:
            server_id_int = int(server_id)

            if ctx:
                await ctx.info(
                    f"Retrieving LDAP server details for ID {server_id_int}",
                    extra={"server_id": server_id_int},
                )

            result = await mcp.jamf_api.get_ldap_server_details(server_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved LDAP server details",
                    extra={
                        "server_id": server_id_int,
                        "server_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid server_id format: {server_id}",
                    extra={"server_id": server_id, "expected": "integer"},
                )

            logger.error(f"Invalid server_id format: {server_id}")
            return {
                "error": "Invalid server_id",
                "message": f"server_id must be a valid integer, got: {server_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve LDAP server details for ID {server_id}: {str(e)}",
                    extra={"server_id": server_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting LDAP server details for ID {server_id}: {e}")
            return {
                "error": "Failed to retrieve LDAP server details",
                "message": str(e),
                "server_id": server_id,
            }

    @mcp.tool
    async def get_directory_bindings(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all directory bindings.

        :return: List of directory bindings
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all directory bindings")
            await ctx.info("Retrieving directory bindings list")

        try:
            bindings = await mcp.jamf_api.get_directory_bindings()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(bindings)} directory bindings",
                    extra={"binding_count": len(bindings)},
                )

            return bindings
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve directory bindings: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting directory bindings: {e}")
            return [{"error": "Failed to retrieve directory bindings", "message": str(e)}]

    @mcp.tool
    async def get_directory_binding_details(
        binding_id: str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific directory binding.

        :param binding_id: The directory binding ID
        :type binding_id: str
        :return: Detailed directory binding information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for directory binding {binding_id}")

        try:
            binding_id_int = int(binding_id)

            if ctx:
                await ctx.info(
                    f"Retrieving directory binding details for ID {binding_id_int}",
                    extra={"binding_id": binding_id_int},
                )

            result = await mcp.jamf_api.get_directory_binding_details(binding_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved directory binding details",
                    extra={
                        "binding_id": binding_id_int,
                        "binding_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid binding_id format: {binding_id}",
                    extra={"binding_id": binding_id, "expected": "integer"},
                )

            logger.error(f"Invalid binding_id format: {binding_id}")
            return {
                "error": "Invalid binding_id",
                "message": f"binding_id must be a valid integer, got: {binding_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve directory binding details for ID {binding_id}: {str(e)}",
                    extra={"binding_id": binding_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting directory binding details for ID {binding_id}: {e}")
            return {
                "error": "Failed to retrieve directory binding details",
                "message": str(e),
                "binding_id": binding_id,
            }
