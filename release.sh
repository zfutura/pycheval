#!/usr/bin/env bash

# Release script for Python packages.
#
# Checks the version and pushes a release tag. The actual build and upload
# to PyPI is done by the "Release" GitHub workflow (trusted publishing).

set -e -o pipefail

if test "$(git rev-parse --abbrev-ref HEAD)" != "main"; then
    echo -e "\033[0;33m*** Please switch to the main branch\033[0m"
    exit 1
fi

MODE=$(test "$1" = "-f" && echo run || echo test)

if test "$MODE" != "run"; then
    echo -e "\033[0;33m*** Running in test mode, use '-f' to tag the release\033[0m"
    echo
fi

if test $(git status --porcelain | wc -l) -ne 0; then
    echo -e "\033[0;31m*** Working directory is not clean, aborting\033[0m"
    exit 1
fi

VERSION=$(grep -e '## [0-9].*–' CHANGELOG.md | head -1 | cut -d " " -f 2)
PKG_VERSION=$(uv version --short)

if test "$VERSION" == "Unreleased"; then
    echo -e "\033[0;31m*** Please update version in CHANGELOG.md\033[0m"
    exit 1
fi

if test "$VERSION" != "$PKG_VERSION"; then
    echo -e "\033[0;31m*** Versions in CHANGELOG.md and pyproject.toml don't match, aborting\033[0m"
    exit 1
fi

if [[ "$PKG_VERSION" == *dev* ]]; then
    echo -e "\033[0;31m*** Refusing to release dev version ${PKG_VERSION}\033[0m"
    exit 1
fi

if test "${MODE}" = "run"; then
    echo -e "\033[0;34m*** Tagging version ${VERSION}\033[0m"
    git tag "v${VERSION}" -m "Release ${VERSION}"
    git push origin "v${VERSION}"
    echo
    echo -e "\033[0;36m*** The release workflow will publish the package to PyPI\033[0m"
    echo -e "\033[0;36m*** Create a new GitHub release\033[0m"
    echo -e "\033[0;36m*** Add '## Unreleased' header to CHANGELOG.md\033[0m"
    echo -e "\033[0;36m*** Bump version in pyproject.toml and add .dev0\033[0m"
else
    echo -e "\033[0;33m*** Checks passed for version ${VERSION}, rerun with '-f' to tag the release\033[0m"
fi
