"""Organizational data: buildings, departments, sites, and categories tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register organizational tools onto the FastMCP instance."""

    @mcp.tool
    async def get_buildings(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all buildings.

        :return: List of buildings
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all buildings")
            await ctx.info("Retrieving buildings list")

        try:
            buildings = await mcp.jamf_api.get_buildings()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(buildings)} buildings",
                    extra={"building_count": len(buildings)},
                )

            return buildings
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve buildings: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error retrieving buildings: {str(e)}")
            return [{"error": "Failed to retrieve buildings", "message": str(e)}]

    @mcp.tool
    async def get_building_details(
        building_id: int | str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific building.

        :param building_id: The building ID
        :type building_id: int | str
        :return: Detailed building information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for building {building_id}")

        try:
            building_id_int = int(building_id)

            if ctx:
                await ctx.info(
                    f"Retrieving building details for ID {building_id_int}",
                    extra={"building_id": building_id_int},
                )

            result = await mcp.jamf_api.get_building_details(building_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved building details",
                    extra={
                        "building_id": building_id_int,
                        "building_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid building_id format: {building_id}",
                    extra={"building_id": building_id, "expected": "integer"},
                )

            logger.error(f"Invalid building_id format: {building_id}")
            return {
                "error": "Invalid building_id",
                "message": f"building_id must be a valid integer, got: {building_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve building details for ID {building_id}: {str(e)}",
                    extra={"building_id": building_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting building details for ID {building_id}: {e}")
            return {
                "error": "Failed to retrieve building details",
                "message": str(e),
                "building_id": building_id,
            }

    @mcp.tool
    async def get_departments(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all departments.

        :return: List of departments
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all departments")
            await ctx.info("Retrieving departments list")

        try:
            departments = await mcp.jamf_api.get_departments()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(departments)} departments",
                    extra={"department_count": len(departments)},
                )

            return departments
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve departments: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting departments: {str(e)}")
            return [{"error": "Failed to retrieve departments", "message": str(e)}]

    @mcp.tool
    async def get_department_details(
        department_id: int | str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed information about a specific department.

        :param department_id: The department ID
        :type department_id: int | str
        :return: Detailed department information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for department {department_id}")

        try:
            department_id_int = int(department_id)

            if ctx:
                await ctx.info(
                    f"Retrieving department details for ID {department_id_int}",
                    extra={"department_id": department_id_int},
                )

            result = await mcp.jamf_api.get_department_details(department_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved department details",
                    extra={
                        "department_id": department_id_int,
                        "department_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid department_id format: {department_id}",
                    extra={"department_id": department_id, "expected": "integer"},
                )

            logger.error(f"Invalid department_id format: {department_id}")
            return {
                "error": "Invalid department_id",
                "message": f"department_id must be a valid integer, got: {department_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve department details for ID {department_id}: {str(e)}",
                    extra={"department_id": department_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting department details for ID {department_id}: {e}")
            return {
                "error": "Failed to retrieve department details",
                "message": str(e),
                "department_id": department_id,
            }

    @mcp.tool
    async def get_sites(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all sites.

        :return: List of sites
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all sites")
            await ctx.info("Retrieving sites list")

        try:
            sites = await mcp.jamf_api.get_sites()

            if ctx:
                await ctx.info(f"Retrieved {len(sites)} sites", extra={"site_count": len(sites)})

            return sites
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve sites: {str(e)}", extra={"error_type": type(e).__name__}
                )

            logger.error(f"Error getting sites: {e}")
            return [{"error": "Failed to retrieve sites", "message": str(e)}]

    @mcp.tool
    async def get_site_details(site_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific site.

        :param site_id: The site ID
        :type site_id: str
        :return: Detailed site information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for site {site_id}")

        try:
            site_id_int = int(site_id)

            if ctx:
                await ctx.info(
                    f"Retrieving site details for ID {site_id_int}", extra={"site_id": site_id_int}
                )

            result = await mcp.jamf_api.get_site_details(site_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved site details",
                    extra={
                        "site_id": site_id_int,
                        "site_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid site_id format: {site_id}",
                    extra={"site_id": site_id, "expected": "integer"},
                )

            logger.error(f"Invalid site_id format: {site_id}")
            return {
                "error": "Invalid site_id",
                "message": f"site_id must be a valid integer, got: {site_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve site details for ID {site_id}: {str(e)}",
                    extra={"site_id": site_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting site details for ID {site_id}: {e}")
            return {
                "error": "Failed to retrieve site details",
                "message": str(e),
                "site_id": site_id,
            }

    @mcp.tool
    async def get_categories(ctx: Context | None = None) -> list[dict[str, Any]]:
        """
        Get list of all categories.

        :return: List of categories
        :rtype: list[dict[str, Any]]
        """
        if ctx:
            await ctx.debug("Fetching all categories")
            await ctx.info("Retrieving categories list")

        try:
            categories = await mcp.jamf_api.get_categories()

            if ctx:
                await ctx.info(
                    f"Retrieved {len(categories)} categories",
                    extra={"category_count": len(categories)},
                )

            return categories
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve categories: {str(e)}",
                    extra={"error_type": type(e).__name__},
                )

            logger.error(f"Error getting categories: {e}")
            return [{"error": "Failed to retrieve categories", "message": str(e)}]

    @mcp.tool
    async def get_category_details(category_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get detailed information about a specific category.

        :param category_id: The category ID
        :type category_id: str
        :return: Detailed category information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching details for category {category_id}")

        try:
            category_id_int = int(category_id)

            if ctx:
                await ctx.info(
                    f"Retrieving category details for ID {category_id_int}",
                    extra={"category_id": category_id_int},
                )

            result = await mcp.jamf_api.get_category_details(category_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved category details",
                    extra={
                        "category_id": category_id_int,
                        "category_name": result.get("name") if isinstance(result, dict) else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid category_id format: {category_id}",
                    extra={"category_id": category_id, "expected": "integer"},
                )

            logger.error(f"Invalid category_id format: {category_id}")
            return {
                "error": "Invalid category_id",
                "message": f"category_id must be a valid integer, got: {category_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve category details for ID {category_id}: {str(e)}",
                    extra={"category_id": category_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting category details for ID {category_id}: {e}")
            return {
                "error": "Failed to retrieve category details",
                "message": str(e),
                "category_id": category_id,
            }
