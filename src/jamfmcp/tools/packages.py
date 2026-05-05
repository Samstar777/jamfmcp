"""Scripts and packages tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register scripts and packages tools onto the FastMCP instance."""

    @mcp.tool
    async def get_scripts(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all scripts.

        :return: List of scripts
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all scripts")
            await ctx.info("Retrieving scripts list")

        try:
            scripts = await mcp.jamf_api.get_scripts()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(scripts)} scripts", extra={"script_count": len(scripts)}
                )

            return scripts
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve scripts: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting scripts: {e}")
            return [{"error": "Failed to retrieve scripts", "message": str(e)}]

    @mcp.tool
    async def get_script_details(script_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific script.

        :param script_id: The script ID
        :type script_id: str
        :return: Detailed script information including content
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for script {script_id}")

        try:
            script_id_int = int(script_id)

            if ctx:
                await ctx.info(
                    f"Retrieving script details for ID {script_id_int}",
                    extra={"script_id": script_id_int},
                )

            result = await mcp.jamf_api.get_script_details(script_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved script details",
                    extra={
                        "script_id": script_id_int,
                        "script_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid script_id format: {script_id}",
                    extra={"script_id": script_id, "expected": "integer"},
                )

            logger.error(f"Invalid script_id format: {script_id}")
            return {
                "error": "Invalid script_id",
                "message": f"script_id must be a valid integer, got: {script_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve script details for ID {script_id}: {str(e)}",
                    extra={"script_id": script_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting script details for ID {script_id}: {e}")
            return {
                "error": "Failed to retrieve script details",
                "message": str(e),
                "script_id": script_id,
            }

    @mcp.tool
    async def get_packages(ctx: Context | None = None) -> dict[str, Any]:
        """
        Get list of all packages.

        :return: List of packages
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug("Fetching all packages")
            await ctx.info("Retrieving packages list")

        try:
            packages = await mcp.jamf_api.get_packages()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(packages)} packages", extra={"package_count": len(packages)}
                )

            return packages
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve packages: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting packages: {e}")
            return [{"error": "Failed to retrieve packages", "message": str(e)}]

    @mcp.tool
    async def get_package_details(package_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific package.

        :param package_id: The package ID
        :type package_id: str
        :return: Detailed package information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for package {package_id}")

        try:
            package_id_int = int(package_id)

            if ctx:
                await ctx.info(
                    f"Retrieving package details for ID {package_id_int}",
                    extra={"package_id": package_id_int},
                )

            result = await mcp.jamf_api.get_package_details(package_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved package details",
                    extra={
                        "package_id": package_id_int,
                        "package_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid package_id format: {package_id}",
                    extra={"package_id": package_id, "expected": "integer"},
                )

            logger.error(f"Invalid package_id format: {package_id}")
            return {
                "error": "Invalid package_id",
                "message": f"package_id must be a valid integer, got: {package_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve package details for ID {package_id}: {str(e)}",
                    extra={"package_id": package_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting package details for ID {package_id}: {e}")
            return {
                "error": "Failed to retrieve package details",
                "message": str(e),
                "package_id": package_id,
            }
