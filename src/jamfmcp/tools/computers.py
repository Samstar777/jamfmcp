"""Computer inventory, history, search, health, diagnostics, CVE, compliance, and device lock tools."""

import logging
from typing import Any

from fastmcp import Context, FastMCP

from jamfmcp.health_analyzer import HealthAnalyzer
from jamfmcp.jamfsdk.clients.pro_api.pagination import FilterField

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register computer tools onto the FastMCP instance."""

    @mcp.tool
    async def get_computer_inventory(
        serial: str, sections: list[str] | None = None, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get detailed computer inventory information by serial number.

        :param serial: The serial number of the computer
        :type serial: str
        :param sections: Optional list of inventory sections to retrieve (defaults to ALL).
        :type sections: list[str] | None, optional
        :return: Dictionary containing computer inventory data including hardware details,
                OS information, installed applications, user/location data, and more
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Starting inventory retrieval for serial {serial}")
            await ctx.info(
                f"Fetching computer inventory for {serial}",
                extra={"serial": serial, "sections": sections or ["ALL"]},
            )

        try:
            result = await mcp.jamf_api.get_computer_inventory(
                serial=serial, sections=sections, ctx=ctx
            )

            if ctx:
                await ctx.info(
                    f"Successfully retrieved inventory for {serial}",
                    extra={
                        "serial": serial,
                        "computer_id": result.get("id"),
                        "os_version": result.get("operatingSystem", {}).get("version"),
                    },
                )

            return result
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve inventory for {serial}: {str(e)}",
                    extra={"serial": serial, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting inventory for serial {serial}: {str(e)}")
            return {
                "error": "Failed to retrieve inventory",
                "message": str(e),
                "serial": serial,
            }

    @mcp.tool
    async def get_computer_history(
        computer_id: int | str, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get computer history including policy logs, management commands, and user activity.

        Note: computer_id should be the JSS ID of the computer. The computer_id can be retrieved from
        ``get_computer_inventory`` results.

        :param computer_id: The JSS ID of the computer
        :type computer_id: int | str
        :return: Dictionary containing computer history data
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching computer history for ID {computer_id}")

        try:
            computer_id_int = int(computer_id)

            if ctx:
                await ctx.info(
                    f"Retrieving history for computer {computer_id_int}",
                    extra={"computer_id": computer_id_int},
                )

            result = await mcp.jamf_api.get_computer_history(computer_id_int, ctx=ctx)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved history for computer {computer_id_int}",
                    extra={
                        "computer_id": computer_id_int,
                        "policy_count": len(result.get("policies_completed", []))
                        if isinstance(result, dict)
                        else 0,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid computer_id format: {computer_id}",
                    extra={"computer_id": computer_id, "expected": "integer"},
                )

            logger.error(f"Invalid computer_id format: {computer_id}")
            return {
                "error": "Invalid computer_id",
                "message": f"computer_id must be a valid integer, got: {computer_id} (type: {type(computer_id)})",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve history for computer {computer_id}: {str(e)}",
                    extra={"computer_id": computer_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting history for computer {computer_id}: {str(e)}")
            return {
                "error": "Failed to retrieve history",
                "message": str(e),
                "computer_id": computer_id,
            }

    @mcp.tool
    async def search_computers(
        identifier: str | None = None,
        page_size: str | None = "100",
        sections: list[str] | None = None,
        ctx: Context | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for computers by name or serial number.

        :param identifier: Computer name or serial number to search for
        :type identifier: str | None
        :param page_size: Number of results per page (default: 100)
        :type page_size: str | None
        :param sections: Optional list of inventory sections to retrieve
        :type sections: list[str] | None
        :return: List of computers matching the search criteria
        :rtype: list[dict[str, Any]]
        """
        page_size_int = int(page_size)

        if ctx:
            await ctx.debug(f"Searching for computers with identifier: {identifier}")
            await ctx.info(
                f"Searching computers{' for ' + identifier if identifier else ''}",
                extra={"identifier": identifier, "page_size": page_size_int, "sections": sections},
            )

        filter_expression = None
        if identifier:
            filter_expression = FilterField("general.name").eq(identifier) | FilterField(
                "hardware.SerialNumber"
            ).eq(identifier)

        try:
            results = await mcp.jamf_api.search_computers(
                filter_expression=filter_expression,
                page_size=page_size_int,
                sections=sections,
                ctx=ctx,
            )

            if ctx:
                await ctx.info(
                    f"Found {len(results)} computers{' matching ' + identifier if identifier else ''}",
                    extra={"count": len(results), "identifier": identifier},
                )

            return results
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Computer search failed: {str(e)}",
                    extra={"identifier": identifier, "error_type": type(e).__name__},
                )
            raise

    @mcp.tool
    async def get_health_scorecard(
        serial: str, email_address: str | None = None, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Generate comprehensive health scorecard for a computer.

        :param serial: Computer serial number
        :type serial: str
        :param email_address: Optional email address to lookup serial number
        :type email_address: str | None
        :return: Health scorecard with overall score, grades, and recommendations
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Starting health scorecard generation for serial {serial}")
            if email_address:
                await ctx.info(
                    f"Looking up serial number for email {email_address}",
                    extra={"email_address": email_address},
                )

        try:
            try:
                if email_address:
                    serial = await mcp.jamf_api.get_serial_for_user(email_address, ctx=ctx)
                    if ctx:
                        await ctx.info(
                            f"Found serial {serial} for user {email_address}",
                            extra={"email_address": email_address, "serial": serial},
                        )
            except Exception as e:
                if ctx:
                    await ctx.error(
                        f"Failed to find serial for user {email_address}: {str(e)}",
                        extra={"email_address": email_address, "error_type": type(e).__name__},
                    )
                return {
                    "error": "No serial found",
                    "message": f"Serial was not found for user {email_address}: {e}",
                }

            if ctx:
                await ctx.info(
                    f"Fetching inventory and history for health analysis", extra={"serial": serial}
                )

            computer_inventory = await mcp.jamf_api.get_computer_inventory(
                serial=serial, sections=["ALL"], ctx=ctx
            )

            if "error" in computer_inventory:
                if ctx:
                    await ctx.error(
                        f"Failed to get inventory for health analysis",
                        extra={"serial": serial, "error": computer_inventory.get("error")},
                    )
                return computer_inventory

            computer_id = computer_inventory.get("id")
            if not computer_id:
                if ctx:
                    await ctx.error(
                        "Computer ID not found in inventory data", extra={"serial": serial}
                    )
                return {
                    "error": "Received invalid data",
                    "message": "Computer ID not found in inventory data",
                    "serial": serial,
                }

            computer_history = await mcp.jamf_api.get_computer_history(int(computer_id), ctx=ctx)

            if ctx:
                await ctx.info("Loading SOFA feed for vulnerability analysis")

            logger.info(f"Loading SOFA feed for health scorecard analysis for serial {serial}")
            sofa_feed = await HealthAnalyzer.load_sofa_feed()
            if sofa_feed is None:
                if ctx:
                    await ctx.warning(
                        "SOFA feed unavailable, using fallback security analysis",
                        extra={"serial": serial},
                    )
                logger.warning(
                    "Failed to load SOFA feed - health scorecard will use fallback security analysis"
                )

            analyzer = HealthAnalyzer(
                computer_history=computer_history,
                computer_inventory=computer_inventory,
                sofa_feed=sofa_feed,
            )

            scorecard = analyzer.generate_health_scorecard()

            if ctx:
                await ctx.info(
                    f"Health scorecard generated successfully",
                    extra={
                        "serial": serial,
                        "overall_score": scorecard.overall_score,
                        "grade": scorecard.grade.value,
                        "status": scorecard.status.value,
                        "critical_issues_count": len(scorecard.critical_issues),
                    },
                )

            return scorecard.model_dump()
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Health analysis failed for serial {serial}: {str(e)}",
                    extra={"serial": serial, "error_type": type(e).__name__},
                )

            logger.error(f"Error generating health scorecard for serial {serial}: {str(e)}")
            return {"error": "Health analysis failed", "message": str(e), "serial": serial}

    @mcp.tool
    async def get_basic_diagnostics(serial: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get basic diagnostic information for a computer.

        :param serial: Computer serial number
        :type serial: str
        :return: Dictionary containing diagnostic information including hardware, OS, and security status
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Starting basic diagnostics for serial {serial}")
            await ctx.info(
                f"Retrieving diagnostic information for {serial}", extra={"serial": serial}
            )

        try:
            # Get computer inventory
            computer_inventory = await mcp.jamf_api.get_computer_inventory(
                serial=serial, sections=["ALL"], ctx=ctx
            )

            if "error" in computer_inventory:
                if ctx:
                    await ctx.error(
                        f"Failed to get inventory for diagnostics",
                        extra={"serial": serial, "error": computer_inventory.get("error")},
                    )
                return computer_inventory

            # Use HealthAnalyzer to parse diagnostics
            analyzer = HealthAnalyzer({})  # Empty history, just using parse_diags method
            diagnostics = analyzer.parse_diags(computer_inventory)

            if ctx:
                await ctx.info(
                    f"Diagnostics retrieved successfully",
                    extra={
                        "serial": serial,
                        "os_version": diagnostics.get("os_version"),
                        "last_check_in": diagnostics.get("last_check_in"),
                    },
                )

            return diagnostics

        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Diagnostics failed for serial {serial}: {str(e)}",
                    extra={"serial": serial, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting diagnostics for serial {serial}: {str(e)}")
            return {"error": "Diagnostics failed", "message": str(e), "serial": serial}

    @mcp.tool
    async def get_cves(
        serial: str, include_descriptions: bool = False, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get CVE vulnerability analysis for a computer.

        :param serial: Computer serial number
        :type serial: str
        :param include_descriptions: Include detailed CVE descriptions
        :type include_descriptions: bool
        :return: CVE analysis with vulnerability counts and risk assessment
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Starting CVE vulnerability analysis for serial {serial}")
            await ctx.info(
                f"Analyzing CVE vulnerabilities for {serial}",
                extra={"serial": serial, "include_descriptions": include_descriptions},
            )

        try:
            # Get computer inventory
            computer_inventory = await mcp.jamf_api.get_computer_inventory(
                serial=serial, sections=["ALL"], ctx=ctx
            )

            if "error" in computer_inventory:
                if ctx:
                    await ctx.error(
                        f"Failed to get inventory for CVE analysis",
                        extra={"serial": serial, "error": computer_inventory.get("error")},
                    )
                return computer_inventory

            computer_id = computer_inventory.get("id")
            if not computer_id:
                if ctx:
                    await ctx.error(
                        "Computer ID not found in inventory data", extra={"serial": serial}
                    )
                return {
                    "error": "Invalid Data",
                    "message": "Computer ID not found in inventory data",
                    "serial": serial,
                }

            # Get computer history for HealthAnalyzer
            computer_history = await mcp.jamf_api.get_computer_history(int(computer_id), ctx=ctx)

            # Load SOFA feed for CVE analysis
            if ctx:
                await ctx.info("Loading SOFA feed for vulnerability data")

            logger.info(f"Loading SOFA feed for CVE analysis for serial {serial}")
            sofa_feed = await HealthAnalyzer.load_sofa_feed()

            if sofa_feed is None:
                if ctx:
                    await ctx.error(
                        "Unable to load SOFA feed for CVE analysis", extra={"serial": serial}
                    )
                logger.warning("Failed to load SOFA feed for CVE analysis")
                return {
                    "error": "SOFA Feed Error",
                    "message": "Unable to retrieve security vulnerability data from SOFA feed",
                    "serial": serial,
                }

            # Create HealthAnalyzer instance with SOFA feed support
            analyzer = HealthAnalyzer(
                computer_history=computer_history,
                computer_inventory=computer_inventory,
                sofa_feed=sofa_feed,
            )

            # Get CVE analysis
            cve_analysis = analyzer.get_cve_analysis(include_detailed_cves=include_descriptions)

            if cve_analysis is None:
                if ctx:
                    await ctx.error(
                        "Unable to analyze CVEs for this system", extra={"serial": serial}
                    )
                return {
                    "error": "Analysis Error",
                    "message": "Unable to analyze CVEs for this system",
                    "serial": serial,
                }

            # Add serial number to result
            cve_analysis["serial"] = serial

            total_cves = cve_analysis.get("total_cves_affecting", 0)
            actively_exploited = cve_analysis.get("actively_exploited_cves_count", 0)

            if ctx:
                await ctx.info(
                    f"CVE analysis complete",
                    extra={
                        "serial": serial,
                        "total_cves": total_cves,
                        "actively_exploited_cves": actively_exploited,
                        "critical_cves": cve_analysis.get("critical_cves_count", 0),
                        "high_cves": cve_analysis.get("high_cves_count", 0),
                    },
                )

            logger.info(
                f"CVE analysis complete for serial {serial}: "
                f"{total_cves} total CVEs, "
                f"{actively_exploited} actively exploited"
            )

            return cve_analysis

        except Exception as e:
            if ctx:
                await ctx.error(
                    f"CVE analysis failed for serial {serial}: {str(e)}",
                    extra={"serial": serial, "error_type": type(e).__name__},
                )

            logger.error(f"Error analyzing CVEs for serial {serial}: {e}")
            return {"error": "CVE analysis failed", "message": str(e), "serial": serial}

    @mcp.tool
    async def get_compliance_status(
        computer_id: str | int, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get compliance status for a computer.

        :param computer_id: The JSS ID of the computer
        :type computer_id: str | int
        :return: Compliance status information
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching compliance status for computer {computer_id}")

        try:
            computer_id_int = int(computer_id)

            if ctx:
                await ctx.info(
                    f"Retrieving compliance status for computer {computer_id_int}",
                    extra={"computer_id": computer_id_int},
                )

            result = await mcp.jamf_api.get_compliance_status(computer_id_int, ctx=ctx)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved compliance status",
                    extra={
                        "computer_id": computer_id_int,
                        "compliance_state": result.get("complianceState")
                        if isinstance(result, dict)
                        else None,
                    },
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid computer_id format: {computer_id}",
                    extra={"computer_id": computer_id, "expected": "integer"},
                )

            logger.error(f"Invalid computer_id format: {computer_id}")
            return {
                "error": "Invalid computer_id",
                "message": f"computer_id must be a valid integer, got: {computer_id}",
            }
        except Exception as e:
            if ctx:
                await ctx.error(
                    f"Failed to retrieve compliance status for computer {computer_id}: {str(e)}",
                    extra={"computer_id": computer_id, "error_type": type(e).__name__},
                )

            logger.error(f"Error getting compliance status for computer {computer_id}: {e}")
            return {
                "error": "Failed to retrieve compliance status",
                "message": str(e),
                "computer_id": computer_id,
            }

    @mcp.tool
    async def get_device_lock_pin(computer_id: str, ctx: Context | None = None) -> dict[str, Any]:
        """
        Get device lock PIN for a computer.

        :param computer_id: The JSS ID of the computer
        :type computer_id: str
        :return: Device lock PIN information or error if device not locked
        :rtype: dict[str, Any]
        """
        if ctx:
            await ctx.debug(f"Fetching device lock PIN for computer {computer_id}")

        try:
            computer_id_int = int(computer_id)

            if ctx:
                await ctx.info(
                    f"Retrieving device lock PIN for computer {computer_id_int}",
                    extra={"computer_id": computer_id_int},
                )

            result = await mcp.jamf_api.get_device_lock_pin(computer_id_int)

            if ctx:
                await ctx.info(
                    f"Successfully retrieved device lock PIN",
                    extra={"computer_id": computer_id_int},
                )

            return result
        except ValueError:
            if ctx:
                await ctx.error(
                    f"Invalid computer_id format: {computer_id}",
                    extra={"computer_id": computer_id, "expected": "integer"},
                )

            logger.error(f"Invalid computer_id format: {computer_id}")
            return {
                "error": "Invalid computer_id",
                "message": f"computer_id must be a valid integer, got: {computer_id}",
            }
        except Exception as e:
            error_message = str(e)

            # Check if it's a 404 (device not locked) or 403 (no permission)
            if "404" in error_message:
                if ctx:
                    await ctx.warning(
                        f"Device {computer_id} is not locked or has no recovery PIN",
                        extra={"computer_id": computer_id, "status": "not_locked"},
                    )

                return {
                    "error": "Device not locked",
                    "message": "This device is not currently locked or does not have a recovery PIN available",
                    "computer_id": computer_id,
                }
            elif "403" in error_message:
                if ctx:
                    await ctx.error(
                        f"Permission denied for viewing device lock PIN",
                        extra={"computer_id": computer_id, "error_code": "403"},
                    )

                return {
                    "error": "Permission denied",
                    "message": "You do not have permission to view device lock PINs",
                    "computer_id": computer_id,
                }
            else:
                if ctx:
                    await ctx.error(
                        f"Failed to retrieve device lock PIN for computer {computer_id}: {error_message}",
                        extra={"computer_id": computer_id, "error_type": type(e).__name__},
                    )

                logger.error(f"Error getting device lock PIN for computer {computer_id}: {e}")
                return {
                    "error": "Failed to retrieve device lock PIN",
                    "message": error_message,
                    "computer_id": computer_id,
                }
