"""
Shared TLS trust configuration.

Networks that inspect TLS re-sign traffic with an internal root CA that is trusted by
the OS but absent from the ``certifi`` store used by ``httpx``. ``JAMF_CA_BUNDLE`` lets
operators supply those extra certificates. Both the Jamf Pro client and the SOFA feed
client need to honor it, so the resolution logic lives here rather than in either one.
"""

import functools
import logging
import os
import tempfile
from pathlib import Path

import certifi

CA_BUNDLE_ENV_VAR = "JAMF_CA_BUNDLE"

logger = logging.getLogger(__name__)


def resolve_ca_cert_bundle(ca_cert_bundle: str | Path | None = None) -> Path | None:
    """
    Validate and normalize a CA cert bundle path.

    Validation happens up front so a bad path surfaces as a clear configuration error at
    startup rather than an opaque ``OSError`` raised later while an HTTP client is being
    built. Falls back to the ``JAMF_CA_BUNDLE`` environment variable when no path is given.

    :param ca_cert_bundle: Path to a PEM file of additional CA certificates, or None to
        read ``JAMF_CA_BUNDLE`` from the environment
    :type ca_cert_bundle: str | Path | None
    :return: The expanded, absolute path, or None if no bundle was configured
    :rtype: Path | None
    :raises ValueError: If the path does not exist, is not a file, or is not readable
    """
    raw_value = ca_cert_bundle if ca_cert_bundle is not None else os.getenv(CA_BUNDLE_ENV_VAR)
    if raw_value is None:
        return None

    raw_path = str(raw_value).strip()
    if not raw_path:
        return None

    path = Path(raw_path).expanduser()

    if not path.exists():
        raise ValueError(
            f"CA cert bundle not found: {path}. Check the {CA_BUNDLE_ENV_VAR} environment variable."
        )
    if not path.is_file():
        raise ValueError(
            f"CA cert bundle is not a file: {path}. "
            f"{CA_BUNDLE_ENV_VAR} must point to a PEM file, not a directory."
        )
    if not os.access(path, os.R_OK):
        raise ValueError(f"CA cert bundle is not readable: {path}. Check the file permissions.")

    return path.resolve()


@functools.lru_cache(maxsize=None)
def _combined_trust_store(ca_cert_bundle: Path) -> str:
    """
    Build a trust store containing both the certifi roots and the supplied bundle.

    Passing a bare path to ``httpx`` would *replace* the default roots, which breaks
    verification for any host not behind the inspecting proxy. Concatenating keeps both
    sets valid. The result is cached so repeated clients reuse one temporary file.

    :param ca_cert_bundle: Path to a PEM file of additional CA certificates
    :type ca_cert_bundle: Path
    :return: Path to the combined PEM file
    :rtype: str
    """
    temp_dir = tempfile.mkdtemp(prefix="jamfmcp-ca-")
    combined = Path(temp_dir) / "cacert.pem"
    combined.write_text(
        Path(certifi.where()).read_text() + "\n" + ca_cert_bundle.read_text(),
    )
    logger.debug("Built combined trust store at %s", combined)
    return str(combined)


def httpx_verify(ca_cert_bundle: str | Path | None = None) -> str | bool:
    """
    Build the ``verify`` argument for an ``httpx`` client.

    :param ca_cert_bundle: Path to a PEM file of additional CA certificates, or None to
        read ``JAMF_CA_BUNDLE`` from the environment
    :type ca_cert_bundle: str | Path | None
    :return: Path to a combined trust store, or True to use the default roots
    :rtype: str | bool
    :raises ValueError: If a configured bundle path is invalid
    """
    resolved = resolve_ca_cert_bundle(ca_cert_bundle)
    if resolved is None:
        return True
    return _combined_trust_store(resolved)
