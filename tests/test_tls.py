"""
Unit tests for shared TLS trust configuration.

Tests verify that JAMF_CA_BUNDLE is resolved and validated consistently, and that the
resulting httpx ``verify`` value augments the certifi trust store rather than replacing it.
"""

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

import certifi
import pytest

from jamfmcp.tls import httpx_verify, resolve_ca_cert_bundle

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

BUNDLE_MARKER = "-----BEGIN CERTIFICATE-----\n# corp-root-ca\n"


@pytest.fixture(autouse=True)
def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Ensure a real JAMF_CA_BUNDLE in the developer's environment cannot leak into tests.

    :param monkeypatch: Pytest monkeypatch fixture
    :type monkeypatch: pytest.MonkeyPatch
    """
    monkeypatch.delenv("JAMF_CA_BUNDLE", raising=False)


def _write_bundle(directory: Path, name: str = "corp-ca.pem") -> Path:
    """
    Write a placeholder CA bundle file.

    :param directory: Directory to write into
    :type directory: Path
    :param name: File name to use
    :type name: str
    :return: Path to the written file
    :rtype: Path
    """
    bundle = directory / name
    bundle.write_text(BUNDLE_MARKER)
    return bundle


class TestResolveCaCertBundle:
    """
    Tests for path resolution and validation.
    """

    def test_returns_none_when_unset(self) -> None:
        """
        Test that no configured bundle resolves to None.
        """
        assert resolve_ca_cert_bundle() is None

    def test_reads_env_var(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """
        Test that JAMF_CA_BUNDLE is used when no argument is passed.

        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = _write_bundle(tmp_path)
        monkeypatch.setenv("JAMF_CA_BUNDLE", str(bundle))

        assert resolve_ca_cert_bundle() == bundle.resolve()

    def test_argument_overrides_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """
        Test that an explicit path takes precedence over the environment variable.

        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        env_bundle = _write_bundle(tmp_path, "env-ca.pem")
        arg_bundle = _write_bundle(tmp_path, "arg-ca.pem")
        monkeypatch.setenv("JAMF_CA_BUNDLE", str(env_bundle))

        assert resolve_ca_cert_bundle(arg_bundle) == arg_bundle.resolve()

    def test_blank_value_is_ignored(self) -> None:
        """
        Test that a whitespace-only value is treated as unset.
        """
        assert resolve_ca_cert_bundle("   ") is None

    def test_expands_user_path(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """
        Test that a ``~``-prefixed path is expanded.

        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        monkeypatch.setenv("HOME", str(tmp_path))
        bundle = _write_bundle(tmp_path)

        assert resolve_ca_cert_bundle("~/corp-ca.pem") == bundle.resolve()

    def test_missing_path_raises(self, tmp_path: Path) -> None:
        """
        Test that a nonexistent path raises ValueError naming the environment variable.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        with pytest.raises(ValueError, match="CA cert bundle not found"):
            resolve_ca_cert_bundle(tmp_path / "nope.pem")

    def test_directory_raises(self, tmp_path: Path) -> None:
        """
        Test that a directory path raises ValueError.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        with pytest.raises(ValueError, match="not a file"):
            resolve_ca_cert_bundle(tmp_path)

    def test_unreadable_raises(self, tmp_path: Path) -> None:
        """
        Test that an unreadable file raises ValueError.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = _write_bundle(tmp_path, "locked-ca.pem")
        bundle.chmod(0o000)

        try:
            with pytest.raises(ValueError, match="not readable"):
                resolve_ca_cert_bundle(bundle)
        finally:
            bundle.chmod(0o600)


class TestHttpxVerify:
    """
    Tests for the httpx ``verify`` value produced from a configured bundle.
    """

    def test_returns_true_when_unset(self) -> None:
        """
        Test that the default trust store is used when no bundle is configured.
        """
        assert httpx_verify() is True

    def test_combined_store_contains_both_sources(self, tmp_path: Path) -> None:
        """
        Test that the trust store augments certifi instead of replacing it.

        A bare bundle path passed to httpx would drop the default roots and break
        verification for any host not behind the inspecting proxy.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = _write_bundle(tmp_path, "combined-source-ca.pem")

        verify = httpx_verify(bundle)

        assert isinstance(verify, str)
        combined = Path(verify).read_text()
        assert BUNDLE_MARKER in combined
        assert certifi.contents() in combined
        assert len(combined) > len(certifi.contents())

    def test_result_is_cached_per_bundle(self, tmp_path: Path) -> None:
        """
        Test that repeated calls for the same bundle reuse one temporary file.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = _write_bundle(tmp_path, "cached-ca.pem")

        assert httpx_verify(bundle) == httpx_verify(bundle)

    def test_distinct_bundles_get_distinct_stores(self, tmp_path: Path) -> None:
        """
        Test that different bundles produce different trust stores.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        first = _write_bundle(tmp_path, "first-ca.pem")
        second = _write_bundle(tmp_path, "second-ca.pem")

        assert httpx_verify(first) != httpx_verify(second)

    def test_invalid_path_raises(self, tmp_path: Path) -> None:
        """
        Test that an invalid configured path surfaces as ValueError.

        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        with pytest.raises(ValueError, match="CA cert bundle not found"):
            httpx_verify(tmp_path / "missing-ca.pem")


class TestSofaFeedUsesConfiguredTrust:
    """
    Tests that the SOFA feed client honors the configured trust store.
    """

    @pytest.mark.asyncio
    async def test_sofa_client_receives_verify(
        self, mocker: "MockerFixture", monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """
        Test that get_sofa_feed passes the combined trust store to httpx.

        This guards the original defect: the SOFA client built its own httpx client with
        default trust, so the feed failed behind a TLS-inspecting proxy even when
        JAMF_CA_BUNDLE was configured.

        :param mocker: Pytest mocker fixture
        :type mocker: MockerFixture
        :param monkeypatch: Pytest monkeypatch fixture
        :type monkeypatch: pytest.MonkeyPatch
        :param tmp_path: Pytest temporary directory fixture
        :type tmp_path: Path
        """
        bundle = _write_bundle(tmp_path, "sofa-ca.pem")
        monkeypatch.setenv("JAMF_CA_BUNDLE", str(bundle))

        response = MagicMock()
        response.json.return_value = {"OSVersions": []}
        response.raise_for_status = MagicMock()

        client = MagicMock()
        client.get = AsyncMock(return_value=response)
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)

        client_class = mocker.patch("jamfmcp.sofa.httpx.AsyncClient", return_value=client)

        from jamfmcp.sofa import get_sofa_feed

        await get_sofa_feed()

        verify = client_class.call_args.kwargs["verify"]
        assert isinstance(verify, str)
        assert BUNDLE_MARKER in Path(verify).read_text()
