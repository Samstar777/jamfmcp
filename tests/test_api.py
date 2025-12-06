"""
Unit tests for the JamfApi shared client pattern.

Tests verify that the JamfApi class properly manages
a shared AsyncJamfProClient instance for connection reuse.
"""

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

import pytest

if TYPE_CHECKING:
    from pytest_mock import MockerFixture


class TestJamfApiClientLifecycle:
    """
    Tests for JamfApi client lifecycle management.

    Verifies that the shared client pattern works correctly:
    - Client is created once during initialization
    - Multiple API calls reuse the same client
    - close() properly cleans up resources
    """

    def test_jamf_api_creates_client_on_init(self, mocker: "MockerFixture") -> None:
        """
        Test that JamfApi creates AsyncJamfProClient during initialization.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        # Mock the AsyncJamfProClient
        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mock_credentials_class = mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        # Verify client was created with correct parameters
        mock_credentials_class.assert_called_once_with("test-client-id", "test-client-secret")
        mock_client_class.assert_called_once()
        assert api.client == mock_client_class.return_value

    def test_jamf_api_reads_credentials_from_env(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """
        Test that JamfApi reads credentials from environment variables.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.setenv("JAMF_URL", "env.jamfcloud.com")
        monkeypatch.setenv("JAMF_CLIENT_ID", "env-client-id")
        monkeypatch.setenv("JAMF_CLIENT_SECRET", "env-client-secret")

        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mock_credentials_class = mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi()

        assert api.server == "env.jamfcloud.com"
        mock_credentials_class.assert_called_once_with("env-client-id", "env-client-secret")

    def test_jamf_api_raises_on_missing_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """
        Test that JamfApi raises ValueError when URL is missing.

        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.delenv("JAMF_URL", raising=False)

        from jamfmcp.api import JamfApi

        with pytest.raises(ValueError, match="Jamf Pro server URL not provided"):
            JamfApi()

    def test_jamf_api_raises_on_missing_credentials(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """
        Test that JamfApi raises ValueError when credentials are missing.

        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.setenv("JAMF_URL", "test.jamfcloud.com")
        monkeypatch.delenv("JAMF_CLIENT_ID", raising=False)
        monkeypatch.delenv("JAMF_CLIENT_SECRET", raising=False)

        from jamfmcp.api import JamfApi

        with pytest.raises(ValueError, match="Client credentials not provided"):
            JamfApi()

    @pytest.mark.asyncio
    async def test_jamf_api_close_calls_client_close(self, mocker: "MockerFixture") -> None:
        """
        Test that JamfApi.close() properly closes the underlying client.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mock_client = AsyncMock()
        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mock_client_class.return_value = mock_client
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        await api.close()

        mock_client.close.assert_called_once()


class TestJamfApiClientReuse:
    """
    Tests verifying that multiple API calls reuse the same client instance.
    """

    @pytest.mark.asyncio
    async def test_multiple_api_calls_reuse_client(self, mocker: "MockerFixture") -> None:
        """
        Test that multiple API calls use the same underlying client.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"policies": []}
        mock_client.async_classic_api_request.return_value = mock_response

        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mock_client_class.return_value = mock_client
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        # Make multiple API calls
        await api.get_policies()
        await api.get_scripts()
        await api.get_categories()

        # Client should only be created once
        mock_client_class.assert_called_once()

        # All calls should use the same client instance
        assert mock_client.async_classic_api_request.call_count == 3

    @pytest.mark.asyncio
    async def test_client_persists_across_different_api_methods(
        self, mocker: "MockerFixture"
    ) -> None:
        """
        Test that client instance persists across different types of API methods.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mock_client = AsyncMock()

        # Mock Classic API response
        mock_classic_response = MagicMock()
        mock_classic_response.json.return_value = {"scripts": []}
        mock_client.async_classic_api_request.return_value = mock_classic_response

        # Mock Pro API response
        mock_pro_response = MagicMock()
        mock_pro_response.json.return_value = {"results": []}
        mock_client.async_pro_api_request.return_value = mock_pro_response

        # Mock Pro API pagination method
        mock_client.pro_api.get_packages_v1 = AsyncMock(return_value=[])

        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mock_client_class.return_value = mock_client
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        # Call methods that use different API types
        await api.get_scripts()  # Classic API
        await api.get_packages()  # Pro API with pagination
        await api.get_patch_policies()  # Pro API direct

        # Verify the same client instance is used
        assert api.client == mock_client


class TestJamfApiUrlParsing:
    """
    Tests for URL parsing in JamfApi.
    """

    def test_parse_server_url_strips_protocol(self, mocker: "MockerFixture") -> None:
        """
        Test that server URL is parsed to FQDN only.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="https://test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        assert api.server == "test.jamfcloud.com"

    def test_parse_server_url_handles_plain_fqdn(self, mocker: "MockerFixture") -> None:
        """
        Test that plain FQDN is preserved.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        assert api.server == "test.jamfcloud.com"

    def test_parse_server_url_handles_http(self, mocker: "MockerFixture") -> None:
        """
        Test that http:// protocol is stripped.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="http://test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        assert api.server == "test.jamfcloud.com"

    def test_parse_server_url_strips_whitespace(self, mocker: "MockerFixture") -> None:
        """
        Test that whitespace is stripped from URL.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="  https://test.jamfcloud.com  ",
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

        assert api.server == "test.jamfcloud.com"


class TestMCPServerLifespan:
    """
    Tests for MCP server lifespan management of JamfApi.
    """

    @pytest.mark.asyncio
    async def test_lifespan_creates_and_closes_jamf_api(self, mocker: "MockerFixture") -> None:
        """
        Test that server lifespan properly creates and closes JamfApi.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mock_jamf_api = AsyncMock()
        mock_jamf_api_class = mocker.patch("jamfmcp.server.JamfApi")
        mock_jamf_api_class.return_value = mock_jamf_api

        # Mock FastMCP
        mock_app = MagicMock()

        from jamfmcp.server import lifespan

        # Test the lifespan context manager
        async with lifespan(mock_app):
            # JamfApi should be created and attached to app
            mock_jamf_api_class.assert_called_once()
            assert mock_app.jamf_api == mock_jamf_api

        # After exiting, close should be called
        mock_jamf_api.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_closes_on_exception(self, mocker: "MockerFixture") -> None:
        """
        Test that JamfApi is closed even if an exception occurs.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        """
        mock_jamf_api = AsyncMock()
        mock_jamf_api_class = mocker.patch("jamfmcp.server.JamfApi")
        mock_jamf_api_class.return_value = mock_jamf_api

        mock_app = MagicMock()

        from jamfmcp.server import lifespan

        with pytest.raises(RuntimeError):
            async with lifespan(mock_app):
                raise RuntimeError("Simulated error")

        # close should still be called
        mock_jamf_api.close.assert_called_once()
