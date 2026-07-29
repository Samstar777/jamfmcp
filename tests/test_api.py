"""
Unit tests for the JamfApi shared client pattern.

Tests verify that the JamfApi class properly manages
a shared AsyncJamfProClient instance for connection reuse.
"""

from pathlib import Path
from typing import TYPE_CHECKING, Any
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


class TestJamfApiCaCertBundle:
    """
    Tests for CA cert bundle configuration in JamfApi.

    Verifies that an additional CA trust bundle can be supplied either directly or via
    the ``JAMF_CA_BUNDLE`` environment variable, and that invalid paths are rejected
    with a clear error at initialization.
    """

    @staticmethod
    def _make_api(mocker: "MockerFixture", **kwargs: Any) -> tuple[Any, MagicMock]:
        """
        Build a JamfApi with the SDK client patched out.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param kwargs: Extra keyword arguments forwarded to JamfApi
        :return: The constructed JamfApi and the patched client class
        :rtype: tuple[Any, MagicMock]
        """
        mock_client_class = mocker.patch("jamfmcp.api.AsyncJamfProClient")
        mocker.patch("jamfmcp.api.ApiClientCredentialsProvider")

        from jamfmcp.api import JamfApi

        api = JamfApi(
            server="test.jamfcloud.com",
            client_id="test-client-id",
            client_secret="test-client-secret",
            **kwargs,
        )
        return api, mock_client_class

    def test_no_bundle_passes_no_session_config(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """
        Test that omitting a CA bundle leaves the SDK session config at its default.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.delenv("JAMF_CA_BUNDLE", raising=False)

        api, mock_client_class = self._make_api(mocker)

        assert api.ca_cert_bundle is None
        assert mock_client_class.call_args.kwargs["session_config"] is None

    def test_explicit_bundle_is_passed_to_session_config(
        self, mocker: "MockerFixture", tmp_path: Path
    ) -> None:
        """
        Test that an explicit CA bundle path reaches the SDK session config.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = tmp_path / "corp-ca.pem"
        bundle.write_text("-----BEGIN CERTIFICATE-----\n")

        api, mock_client_class = self._make_api(mocker, ca_cert_bundle=str(bundle))

        assert api.ca_cert_bundle == bundle.resolve()
        session_config = mock_client_class.call_args.kwargs["session_config"]
        assert session_config is not None
        assert session_config.ca_cert_bundle == bundle.resolve()
        assert session_config.verify is True

    def test_bundle_read_from_env(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """
        Test that JAMF_CA_BUNDLE is honored when no path is passed directly.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = tmp_path / "corp-ca.pem"
        bundle.write_text("-----BEGIN CERTIFICATE-----\n")
        monkeypatch.setenv("JAMF_CA_BUNDLE", str(bundle))

        api, mock_client_class = self._make_api(mocker)

        assert api.ca_cert_bundle == bundle.resolve()
        assert (
            mock_client_class.call_args.kwargs["session_config"].ca_cert_bundle == bundle.resolve()
        )

    def test_explicit_bundle_overrides_env(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """
        Test that an explicit path takes precedence over JAMF_CA_BUNDLE.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        env_bundle = tmp_path / "env-ca.pem"
        env_bundle.write_text("-----BEGIN CERTIFICATE-----\n")
        arg_bundle = tmp_path / "arg-ca.pem"
        arg_bundle.write_text("-----BEGIN CERTIFICATE-----\n")
        monkeypatch.setenv("JAMF_CA_BUNDLE", str(env_bundle))

        api, _ = self._make_api(mocker, ca_cert_bundle=str(arg_bundle))

        assert api.ca_cert_bundle == arg_bundle.resolve()

    def test_empty_env_value_is_ignored(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """
        Test that a blank JAMF_CA_BUNDLE is treated as unset rather than an error.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.setenv("JAMF_CA_BUNDLE", "   ")

        api, mock_client_class = self._make_api(mocker)

        assert api.ca_cert_bundle is None
        assert mock_client_class.call_args.kwargs["session_config"] is None

    def test_missing_bundle_raises(self, mocker: "MockerFixture", tmp_path: Path) -> None:
        """
        Test that a nonexistent CA bundle path raises a clear ValueError.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        missing = tmp_path / "nope.pem"

        with pytest.raises(ValueError, match="CA cert bundle not found"):
            self._make_api(mocker, ca_cert_bundle=str(missing))

    def test_directory_bundle_raises(self, mocker: "MockerFixture", tmp_path: Path) -> None:
        """
        Test that pointing JAMF_CA_BUNDLE at a directory raises a ValueError.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        with pytest.raises(ValueError, match="not a file"):
            self._make_api(mocker, ca_cert_bundle=str(tmp_path))

    def test_unreadable_bundle_raises(self, mocker: "MockerFixture", tmp_path: Path) -> None:
        """
        Test that an unreadable CA bundle raises a ValueError.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = tmp_path / "locked-ca.pem"
        bundle.write_text("-----BEGIN CERTIFICATE-----\n")
        bundle.chmod(0o000)

        try:
            with pytest.raises(ValueError, match="not readable"):
                self._make_api(mocker, ca_cert_bundle=str(bundle))
        finally:
            bundle.chmod(0o600)

    def test_user_path_is_expanded(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """
        Test that a ``~``-prefixed CA bundle path is expanded to the user's home.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        monkeypatch.setenv("HOME", str(tmp_path))
        bundle = tmp_path / "corp-ca.pem"
        bundle.write_text("-----BEGIN CERTIFICATE-----\n")

        api, _ = self._make_api(mocker, ca_cert_bundle="~/corp-ca.pem")

        assert api.ca_cert_bundle == bundle.resolve()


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
