import logging
import os
from typing import Any
from urllib.parse import urlparse

import httpx
from fastmcp import Context

from jamfmcp.jamfsdk import ApiClientCredentialsProvider, AsyncJamfProClient
from jamfmcp.jamfsdk.clients.pro_api.pagination import FilterField
from jamfmcp.jamfsdk.models.pro.apps import IGNORED_APPS

logger = logging.getLogger(__name__)


class JamfApi:
    """
    API client for interacting with Jamf Pro services.

    This class provides methods to interact with Jamf Pro API endpoints including
    computer inventory, user management, policies, configuration profiles, and more.
    All methods are async and use the JamfProClient for authenticated requests.
    """

    def __init__(
        self,
        server: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
    ) -> None:
        """
        Initialize the JamfApi client with authentication.

        Parameters can be provided directly or will be read from environment variables:
        - JAMF_URL: Jamf Pro server URL
        - JAMF_CLIENT_ID: Client ID for OAuth
        - JAMF_CLIENT_SECRET: Client secret for OAuth

        :param server: Jamf Pro server URL
        :type server: str | None
        :param client_id: Client ID for OAuth
        :type client_id: str | None
        :param client_secret: Client secret for OAuth
        :type client_secret: str | None
        :raises ValueError: If required credentials are missing
        """
        raw_server = server or os.getenv("JAMF_URL")
        if not raw_server:
            raise ValueError("Jamf Pro server URL not provided. Set JAMF_URL environment variable.")
        self.server = self._parse_server_url(raw_server)
        self.client_id = client_id or os.getenv("JAMF_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("JAMF_CLIENT_SECRET")

        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Client credentials not provided. "
                "Set JAMF_CLIENT_ID and JAMF_CLIENT_SECRET environment variables."
            )

        self.client = AsyncJamfProClient(
            self.server, ApiClientCredentialsProvider(self.client_id, self.client_secret)
        )

    @staticmethod
    def _parse_server_url(url: str) -> str:
        """
        Parse the Jamf URL to ensure it's in the correct format.

        The jamf-pro-sdk expectes the server parameter to be the FQDN,
        not a full URL.

        :param url: The URL to parse
        :type url: str
        :return: The FQDN or netloc portion of the URL
        :rtype: str
        """
        if not url:
            return ""

        url = url.strip()  # Remove leading/trailing whitespace

        if not url.startswith(("http://", "https://")):
            # If no protocol, assume it's already just the domain
            return url

        parsed = urlparse(url)
        return parsed.netloc or parsed.path

    async def _get_user_id(self, email_address: str) -> str:
        resp = await self.client.async_classic_api_request("get", f"users/email/{email_address}")
        response = resp.json()
        users = response.get("users")
        if not users:
            raise ValueError(f"No user found with email address: {email_address}")

        user_id = users[0].get("id")
        return str(user_id)

    async def get_serial_for_user(
        self, email_address: str, ctx: Context | None = None
    ) -> list | None:
        """
        Retrieve the serial number of a computer assigned to a user by email address.

        .. important::

            Response from Classic API when finding computers by **email address** is not reliable as it
            does not consistently return an array of objects if a user has multiple machines assigned to them.

            We handle this by making an additional call to the Classic API searching by user ID instead, but be sure
            to always double check responses from your AI agents.

        :param email_address: The email address of the user
        :type email_address: str
        :return: The serial number (name) of assigned computer(s), or None if not found
        :rtype: list | None
        :raises ValueError: If email address is invalid or user not found
        :raises ConnectionError: If API request fails
        """
        if ctx:
            await ctx.debug(f"Looking up user by email: {email_address}")

        try:
            user_id = await self._get_user_id(email_address)
        except ValueError:
            raise

        try:
            resp = await self.client.async_classic_api_request("get", f"users/id/{user_id}")
            response = resp.json()

            jss_user = response.get("user")
            links = jss_user.get("links", {})
            computers = links.get("computers", [])
            if not computers:
                # No computers found for user
                if ctx:
                    await ctx.warning(
                        f"No computers assigned to user {email_address}",
                        extra={"email": email_address},
                    )
                logger.warning(f"No assigned computers found for user: {email_address}")
                return None

            # Search for assigned computers -- account for multiple assignments
            serials = []
            for c in computers:
                serial = c.get("name")
                if serial:
                    if ctx:
                        await ctx.debug(
                            f"Found serial {serial} linked to user {email_address}",
                            extra={"serial": serial, "email": email_address},
                        )
                    logger.info(f"Found serial {serial} for user {email_address}")
                    serials.append(serial)

            return serials

        except (httpx.HTTPError, ConnectionError, TimeoutError) as e:
            logger.error(
                "Connection error retrieving serial for email %s: %s",
                email_address,
                str(e),
            )
            raise ConnectionError(f"Failed to connect to Jamf Pro: {str(e)}") from e
        except (ValueError, KeyError, AttributeError) as e:
            logger.error(f"Data processing error for email {email_address}: {str(e)}")
            raise ValueError(f"Error processing user data for {email_address}: {str(e)}") from e

    async def get_computer_inventory(
        self,
        serial: str | None = None,
        computer_id: int | None = None,
        sections: list[str] | None = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """
        Get detailed computer inventory information.

        :param serial: The serial number of the computer
        :type serial: str | None
        :param computer_id: The JSS ID of the computer
        :type computer_id: int | None
        :param sections: Optional list of inventory sections to retrieve
        :type sections: list[str] | None
        :return: Dictionary containing computer inventory data
        :rtype: dict[str, Any]
        :raises ValueError: If neither serial nor computer_id is provided, or if computer not found
        :raises ConnectionError: If API request fails
        """
        if ctx:
            await ctx.debug(f"Fetching computer inventory (serial={serial}, id={computer_id})")

        if serial:
            computers = await self.client.pro_api.get_computer_inventory_v1(
                sections=sections or ["ALL"],
                filter_expression=FilterField("hardware.serialNumber").eq(serial),
                return_generator=False,
            )
            if not computers:
                if ctx:
                    await ctx.error(
                        f"No computer found with serial {serial}", extra={"serial": serial}
                    )
                raise ValueError(f"No computer found with serial number: {serial}")
            if ctx:
                await ctx.debug(
                    f"Found computer inventory for serial {serial}",
                    extra={"serial": serial, "computer_id": computers[0].id},
                )
            return computers[0].model_dump()
        elif computer_id:
            computer_resp = await self.client.async_pro_api_request(
                "get", f"v1/computers-inventory-detail/{computer_id}"
            )
            return computer_resp.json()
        else:
            raise ValueError("Either serial or computer_id must be provided")

    async def get_computer_history(
        self, computer_id: str | int, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get computer history including policy logs and management commands.

        :param computer_id: The JSS ID of the computer
        :type computer_id: str | int
        :return: Dictionary containing computer history data or error information
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails (handled and returned as error dict)
        :raises ValueError: If data processing fails (handled and returned as error dict)
        """
        if ctx:
            await ctx.debug(f"Fetching computer history for ID {computer_id}")

        try:
            history = await self.client.async_classic_api_request(
                "get", f"computerhistory/id/{computer_id}"
            )
            response = history.json()

            if ctx:
                history_data = response.get("computer_history", {})
                await ctx.debug(
                    f"Retrieved history with {len(history_data.get('policies_completed', []))} completed policies",
                    extra={
                        "computer_id": computer_id,
                        "policy_count": len(history_data.get("policies_completed", [])),
                        "command_count": len(history_data.get("commands_completed", [])),
                    },
                )

            return response.get("computer_history", {})

        except (httpx.HTTPError, ConnectionError, TimeoutError) as e:
            logger.error(
                "Connection error getting computer history for computer_id %s: %s",
                computer_id,
                str(e),
            )
            return {
                "error": "Connection Error",
                "message": f"Failed to connect to Jamf Pro: {str(e)}",
                "computer_id": computer_id,
            }
        except (ValueError, KeyError, AttributeError) as e:
            logger.error(f"Data processing error for computer_id {computer_id}: {str(e)}")
            return {
                "error": "Data Error",
                "message": f"Error processing response data: {str(e)}",
                "computer_id": computer_id,
            }

    async def get_compliance_status(
        self, computer_id: str | int, ctx: Context | None = None
    ) -> dict[str, Any]:
        """
        Get compliance status for a computer.

        :param computer_id: The JSS ID of the computer
        :type computer_id: str | int
        :return: Dictionary containing compliance status information or error information
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails (handled and returned as error dict)
        :raises ValueError: If data processing fails (handled and returned as error dict)
        """
        try:
            status = await self.client.async_pro_api_request(
                "get",
                f"v1/conditional-access/device-compliance-information/computer/{computer_id}",
            )
            return status.json()

        except (httpx.HTTPError, ConnectionError, TimeoutError) as e:
            logger.error(
                "Connection error getting compliance for computer_id %s: %s",
                computer_id,
                str(e),
            )
            return {
                "error": "Connection Error",
                "message": f"Failed to connect to Jamf Pro: {str(e)}",
                "computer_id": computer_id,
            }
        except (ValueError, KeyError, AttributeError) as e:
            logger.error(
                "Data processing error for compliance computer_id %s: %s",
                computer_id,
                str(e),
            )
            return {
                "error": "Data Processing Error",
                "message": f"Error processing compliance data: {str(e)}",
                "computer_id": computer_id,
            }

    async def search_computers(
        self,
        filter_expression: FilterField | Any | None = None,
        page_size: int = 100,
        sections: list[str] | None = None,
        ctx: Context | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for computers with optional filtering.

        :param filter_expression: Filter expression for the search
        :type filter_expression: FilterField | Any | None
        :param page_size: Number of results per page
        :type page_size: int
        :param sections: List of sections to retrieve
        :type sections: list[str] | None
        :return: List of computer inventory data
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        if ctx:
            await ctx.debug(
                f"Searching computers with filter={filter_expression is not None}, page_size={page_size}"
            )

        computers = await self.client.pro_api.get_computer_inventory_v1(
            sections=sections or ["GENERAL"],
            filter_expression=filter_expression,
            page_size=page_size,
            return_generator=False,
        )

        if ctx:
            await ctx.debug(
                f"Computer search returned {len(computers)} results",
                extra={"result_count": len(computers), "page_size": page_size},
            )

        return [computer.model_dump() for computer in computers]

    async def get_jcds_files(self) -> list[dict[str, Any]]:
        """
        Get list of files in Jamf Cloud Distribution Service.

        :return: List of JCDS file information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        files = await self.client.pro_api.get_jcds_files_v1()
        return [file.model_dump() for file in files]

    async def get_policies(self) -> list[dict[str, Any]]:
        """
        Get list of all policies.

        :return: List of policy information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "policies")
        data = response.json()
        return data.get("policies", [])

    async def get_policy_details(self, policy_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific policy.

        :param policy_id: ID of the policy
        :type policy_id: int
        :return: Policy details
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """

        response = await self.client.async_classic_api_request("get", f"policies/id/{policy_id}")
        data = response.json()
        return data.get("policy", {})

    async def get_configuration_profiles(self) -> list[dict[str, Any]]:
        """
        Get list of all configuration profiles.

        :return: List of configuration profile information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """

        response = await self.client.async_classic_api_request("get", "osxconfigurationprofiles")
        data = response.json()
        return data.get("os_x_configuration_profiles", [])

    async def get_profile_details(self, profile_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific configuration profile.

        :param profile_id: ID of the configuration profile
        :type profile_id: int
        :return: Profile details
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """

        response = await self.client.async_classic_api_request(
            "get", f"osxconfigurationprofiles/id/{profile_id}"
        )
        data = response.json()
        return data.get("os_x_configuration_profile", {})

    async def get_extension_attributes(self) -> list[dict[str, Any]]:
        """
        Get list of all computer extension attributes.

        :return: List of extension attribute information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "computerextensionattributes")
        data = response.json()
        return data.get("computer_extension_attributes", [])

    async def get_smart_groups(self) -> list[dict[str, Any]]:
        """
        Get list of all smart computer groups.

        :return: List of smart group information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "computergroups")
        data = response.json()
        return data.get("computer_groups", [])

    async def get_group_details(self, group_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific computer group.

        :param group_id: ID of the computer group
        :type group_id: int
        :return: Group details
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"computergroups/id/{group_id}"
        )
        data = response.json()
        return data.get("computer_group", {})

    async def get_scripts(self) -> list[dict[str, Any]]:
        """
        Get list of all scripts.

        :return: List of script information including names, IDs, and basic details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "scripts")
        data = response.json()
        return data.get("scripts", [])

    async def get_script_details(self, script_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific script including script contents.

        :param script_id: ID of the script
        :type script_id: int
        :return: Script details including script contents, parameters, and metadata
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"scripts/id/{script_id}")
        data = response.json()
        return data.get("script", {})

    async def get_packages(self) -> list[dict[str, Any]]:
        """
        Get list of all packages.

        :return: List of package information including names, IDs, categories, and basic details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.pro_api.get_packages_v1()
        return [p.model_dump() for p in response]

    async def get_package_details(self, package_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific package.

        :param package_id: ID of the package
        :type package_id: int
        :return: Package details including deployment settings, requirements, and metadata
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"packages/id/{package_id}")
        data = response.json()
        return data.get("package", {})

    async def get_users(self) -> list[dict[str, Any]]:
        """
        Get list of all users.

        :return: List of user information including names, IDs, email addresses, and basic details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "users")
        data = response.json()
        return data.get("users", [])

    async def get_user_details(self, user_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific user.

        :param user_id: ID of the user
        :type user_id: int
        :return: User details including contact info, groups, device assignments, and settings
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"users/id/{user_id}")
        data = response.json()
        return data.get("user", {})

    async def get_user_groups(self) -> list[dict[str, Any]]:
        """
        Get list of all user groups.

        :return: List of user group information including names, IDs, and membership details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "usergroups")
        data = response.json()
        return data.get("user_groups", [])

    async def get_user_group_details(self, group_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific user group.

        :param group_id: ID of the user group
        :type group_id: int
        :return: User group details including membership, criteria, and settings
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"usergroups/id/{group_id}")
        data = response.json()
        return data.get("user_group", {})

    async def get_buildings(self) -> list[dict[str, Any]]:
        """
        Get list of all buildings.

        :return: List of building information including names, IDs, and location details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "buildings")
        data = response.json()
        return data.get("buildings", [])

    async def get_building_details(self, building_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific building.

        :param building_id: ID of the building
        :type building_id: int
        :return: Building details including location, contact info, and assignments
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"buildings/id/{building_id}")
        data = response.json()
        return data.get("building", {})

    async def get_departments(self) -> list[dict[str, Any]]:
        """
        Get list of all departments.

        :return: List of department information including names, IDs, and organizational details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "departments")
        data = response.json()
        return data.get("departments", [])

    async def get_department_details(self, department_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific department.

        :param department_id: ID of the department
        :type department_id: int
        :return: Department details including members and organizational structure
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"departments/id/{department_id}"
        )
        data = response.json()
        return data.get("department", {})

    async def get_network_segments(self) -> list[dict[str, Any]]:
        """
        Get list of all network segments.

        :return: List of network segment information including names, IDs, and network details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "networksegments")
        data = response.json()
        return data.get("network_segments", [])

    async def get_network_segment_details(self, segment_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific network segment.

        :param segment_id: ID of the network segment
        :type segment_id: int
        :return: Network segment details including IP ranges, settings, and assignments
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"networksegments/id/{segment_id}"
        )
        data = response.json()
        return data.get("network_segment", {})

    async def get_patch_software_titles(self) -> list[dict[str, Any]]:
        """
        Get list of all patch software titles.

        :return: List of patch software title information including names, IDs, and versions
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_pro_api_request(
            "get", "v2/patch-software-title-configurations"
        )
        return response.json()

    async def get_patch_software_title_details(self, title_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific patch software title.

        :param title_id: ID of the patch software title
        :type title_id: int
        :return: Patch software title details including versions, policies, and update status
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"v2/patch-software-title-configurations/{title_id}"
        )
        return response.json()

    async def get_patch_policies(self) -> list[dict[str, Any]]:
        """
        Get list of all patch policies.

        :return: List of patch policy information including names, IDs, and target software
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_pro_api_request("get", "v2/patch-policies")
        data = response.json()
        return data.get("results", [])

    async def get_categories(self) -> list[dict[str, Any]]:
        """
        Get list of all categories.

        :return: List of category information including names, IDs, and organizational details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "categories")
        data = response.json()
        return data.get("categories", [])

    async def get_category_details(self, category_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific category.

        :param category_id: ID of the category
        :type category_id: int
        :return: Category details including associated items and organizational structure
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"categories/id/{category_id}"
        )
        data = response.json()
        return data.get("category", {})

    async def get_sites(self) -> list[dict[str, Any]]:
        """
        Get list of all sites.

        :return: List of site information including names, IDs, and multi-site details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "sites")
        data = response.json()
        return data.get("sites", [])

    async def get_site_details(self, site_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific site.

        :param site_id: ID of the site
        :type site_id: int
        :return: Site details including location, configuration, and administrative settings
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"sites/id/{site_id}")
        data = response.json()
        return data.get("site", {})

    async def get_advanced_computer_searches(self) -> list[dict[str, Any]]:
        """
        Get list of all advanced computer searches.

        :return: List of advanced search information including names, IDs, and criteria
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "advancedcomputersearches")
        data = response.json()
        return data.get("advanced_computer_searches", [])

    async def get_advanced_computer_search_details(self, search_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific advanced computer search.

        :param search_id: ID of the advanced computer search
        :type search_id: int
        :return: Search details including criteria, results, and configuration
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"advancedcomputersearches/id/{search_id}"
        )
        data = response.json()
        return data.get("advanced_computer_search", {})

    async def get_restricted_software(self) -> list[dict[str, Any]]:
        """
        Get list of all restricted software.

        :return: List of restricted software information including names, IDs, and restriction details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "restrictedsoftware")
        data = response.json()
        return data.get("restricted_software", [])

    async def get_restricted_software_details(self, software_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific restricted software item.

        :param software_id: ID of the restricted software
        :type software_id: int
        :return: Restricted software details including restriction criteria and settings
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"restrictedsoftware/id/{software_id}"
        )
        data = response.json()
        return data.get("restricted_software", {})

    async def get_licensed_software(self) -> list[dict[str, Any]]:
        """
        Get list of all licensed software.

        :return: List of licensed software information including names, IDs, and license details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "licensedsoftware")
        data = response.json()
        return data.get("licensed_software", [])

    async def get_licensed_software_details(self, software_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific licensed software item.

        :param software_id: ID of the licensed software
        :type software_id: int
        :return: Licensed software details including license information and usage tracking
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"licensedsoftware/id/{software_id}"
        )
        data = response.json()
        return data.get("licensed_software", {})

    async def get_ldap_servers(self) -> list[dict[str, Any]]:
        """
        Get list of all LDAP servers configured in Jamf Pro.

        :return: List of LDAP server information including server names, IDs, and connection details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "ldapservers")
        data = response.json()
        return data.get("ldap_servers", [])

    async def get_ldap_server_details(self, server_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific LDAP server.

        :param server_id: ID of the LDAP server
        :type server_id: int
        :return: LDAP server details including connection settings, search bases, and authentication
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"ldapservers/id/{server_id}")
        data = response.json()
        return data.get("ldap_server", {})

    async def get_directory_bindings(self) -> list[dict[str, Any]]:
        """
        Get list of all directory bindings configured in Jamf Pro.

        :return: List of directory binding information including binding names, IDs, and domain details
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "directorybindings")
        data = response.json()
        return data.get("directory_bindings", [])

    async def get_directory_binding_details(self, binding_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific directory binding.

        :param binding_id: ID of the directory binding
        :type binding_id: int
        :return: Directory binding details including domain settings, authentication, and user mapping
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request(
            "get", f"directorybindings/id/{binding_id}"
        )
        data = response.json()
        return data.get("directory_binding", {})

    async def get_webhooks(self) -> list[dict[str, Any]]:
        """
        Get list of all webhooks configured in Jamf Pro.

        :return: List of webhook information including names, IDs, URLs, and event types
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", "webhooks")
        data = response.json()
        return data.get("webhooks", [])

    async def get_webhook_details(self, webhook_id: int) -> dict[str, Any]:
        """
        Get detailed information about a specific webhook.

        :param webhook_id: ID of the webhook
        :type webhook_id: int
        :return: Webhook details including URL, events, authentication, and configuration
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        response = await self.client.async_classic_api_request("get", f"webhooks/id/{webhook_id}")
        data = response.json()
        return data.get("webhook", {})

    async def get_device_lock_pin(self, computer_id: int | str) -> dict[str, str]:
        """
        Get the 6-digit PIN code used to lock a device.

        :param computer_id: The JSS ID of the computer that was locked
        :type computer_id: int | str
        :return: The API response containing the pin code used to lock the device
        :rtype: dict[str, str]
        """
        response = await self.client.async_pro_api_request(
            "get", f"v3/computers-inventory/{str(computer_id)}/view-device-lock-pin"
        )
        return response.json()

    async def get_all_applications(
        self,
        ignore_system_apps: bool = True,
        serial_number: str | None = None,
    ) -> list[dict]:
        """
        Get all applications from computer inventory.

        Retrieves application data from all computers or a specific computer
        by serial number. Can optionally filter out system applications.

        :param ignore_system_apps: Whether to exclude system/built-in applications
        :type ignore_system_apps: bool
        :param serial_number: Optional serial number to filter to a specific computer
        :type serial_number: str | None
        :return: List of application information dictionaries
        :rtype: list[dict]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        if serial_number:
            resp = await self.client.pro_api.get_computer_inventory_v1(
                sections=["APPLICATIONS"],
                filter_expression=FilterField("hardware.serialNumber").eq(serial_number),
            )
        else:
            resp = await self.client.pro_api.get_computer_inventory_v1(sections=["APPLICATIONS"])

        apps = []
        for computer in resp:
            for app in computer.applications:
                if ignore_system_apps and app.name in IGNORED_APPS:
                    continue
                apps.append(app.model_dump())

        return apps

    async def get_app_installers_catalog(self) -> list[dict[str, Any]]:
        """
        Get the full catalog of available App Installers from Jamf Pro.

        Retrieves all available app installer titles that can be deployed
        through the Jamf App Installers feature.

        :return: List of app installer catalog entries including titles, IDs, and metadata
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        resp = await self.client.async_pro_api_request(
            "get", "v1/app-installers/titles", query_params={"page-size": 999}
        )
        data = resp.json()
        return data.get("results")

    async def get_app_installer_details(self, app_id: str) -> dict[str, Any]:
        """
        Get detailed information about a specific App Installer title.

        :param app_id: ID of the app installer title
        :type app_id: str
        :return: App installer details including versions, requirements, and metadata
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        resp = await self.client.async_pro_api_request("get", f"v1/app-installers/titles/{app_id}")
        return resp.json()

    async def get_deployed_app_installers(self) -> list[dict[str, Any]]:
        """
        Get list of all deployed App Installers.

        Retrieves all app installer deployments configured in Jamf Pro,
        including their deployment settings and target scope.

        :return: List of app installer deployment information
        :rtype: list[dict[str, Any]]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        resp = await self.client.async_pro_api_request(
            "get", "v1/app-installers/deployments", query_params={"page-size": 999}
        )
        data = resp.json()
        return data.get("results")

    async def get_deployed_app_installer_details(self, deployment_id: str) -> dict[str, Any]:
        """
        Get detailed information about a specific App Installer deployment.

        :param deployment_id: ID of the app installer deployment
        :type deployment_id: str
        :return: Deployment details including scope, settings, and configuration
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        resp = await self.client.async_pro_api_request(
            "get", f"v1/app-installers/deployments/{deployment_id}"
        )
        return resp.json()

    async def get_installation_summary(self, deployment_id: str) -> dict[str, Any]:
        """
        Get installation summary for a specific App Installer deployment.

        Retrieves a summary of installation status across all targeted computers
        for the specified app installer deployment.

        :param deployment_id: ID of the app installer deployment
        :type deployment_id: str
        :return: Installation summary including success, failure, and pending counts
        :rtype: dict[str, Any]
        :raises ConnectionError: If API request fails
        :raises ValueError: If data processing fails
        """
        resp = await self.client.async_pro_api_request(
            "get", f"v1/app-installers/deployments/{deployment_id}/installation-summary"
        )
        return resp.json()

    async def close(self) -> None:
        """
        Close the underlying HTTP client.
        """
        await self.client.close()
