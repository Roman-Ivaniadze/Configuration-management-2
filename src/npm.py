"""Read direct dependencies from npm registry JSON metadata."""

import json
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

REQUEST_TIMEOUT = 15


class RegistryError(Exception):
    """Represent a registry request or metadata error."""


def package_url(repository, package):
    """Build a metadata URL, including support for scoped packages."""
    return f"{repository.rstrip('/')}/{quote(package, safe='')}"


def fetch_metadata(repository, package):
    """Request package metadata using only the Python standard library."""
    request = Request(
        package_url(repository, package),
        headers={"Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return json.load(response)
    except (URLError, OSError, ValueError) as error:
        message = f"cannot read package {package}: {error}"
        raise RegistryError(message) from error


def latest_manifest(metadata):
    """Select the manifest referenced by the registry's latest tag."""
    try:
        latest = metadata["dist-tags"]["latest"]
        manifest = metadata["versions"][latest]
    except (KeyError, TypeError) as error:
        raise RegistryError("missing latest version metadata") from error
    if not isinstance(manifest, dict):
        raise RegistryError("invalid package manifest")
    return manifest


def direct_dependencies(repository, package):
    """Return the latest version's direct runtime dependency mapping."""
    manifest = latest_manifest(fetch_metadata(repository, package))
    dependencies = manifest.get("dependencies", {})
    if not isinstance(dependencies, dict):
        raise RegistryError("invalid dependencies metadata")
    if not all(isinstance(value, str) for value in dependencies.values()):
        raise RegistryError("invalid dependency version constraint")
    return dependencies
