#!/usr/bin/env python3
"""Resolve the latest stable PdfCraft Linux x86_64 tarball and pin it.

Source of truth: GitHub API for storytold/pdfcraft releases/latest (nightly
builds are published as prereleases, so `latest` is the newest stable tag).
The release tarball carries the GUI, pdfcraft-cli and the OCR models; it is
pinned as extra-data by URL, SHA-256 and size. When the version or URL
changes (or --force is passed), rewrite the managed block, VERSION and the
AppStream release entry.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import urllib.request

UPSTREAM = "storytold/pdfcraft"
API_URL = f"https://api.github.com/repos/{UPSTREAM}/releases/latest"
BEGIN = "      # BEGIN MANAGED EXTRA-DATA"
END = "      # END MANAGED EXTRA-DATA"
USER_AGENT = "pdfcraft-flatpak-publisher"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": USER_AGENT,
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    HEADERS["Authorization"] = f"Bearer {token}"


def set_output(key: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")
    print(f"{key}={value}")


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_block(version: str, asset: dict) -> str:
    url = asset["browser_download_url"]
    size = int(asset["size"])
    digest = asset.get("digest") or ""
    if not digest.startswith("sha256:"):
        raise SystemExit(f"resolve-release: no sha256 digest for {asset.get('name')}")
    sha256 = digest.split(":", 1)[1]
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise SystemExit(f"resolve-release: invalid sha256 digest: {digest!r}")
    if not url.startswith("https://") or size <= 0:
        raise SystemExit(f"resolve-release: invalid metadata for {asset.get('name')}")
    return "\n".join(
        [
            BEGIN,
            "      # Managed by scripts/resolve-release.py from the publish workflow: official",
            "      # PdfCraft Linux x86_64 tarball (GUI + CLI + MCP + OCR models), URL + SHA-256 + size pinned.",
            "      - type: extra-data",
            "        filename: pdfcraft.tar.gz",
            "        only-arches:",
            "          - x86_64",
            f"        url: {url}",
            f"        sha256: {sha256}",
            f"        size: {size}",
            END,
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="ai.storyteller.pdfcraft.yml")
    parser.add_argument("--version-file", default="VERSION")
    parser.add_argument("--metainfo", default="ai.storyteller.pdfcraft.metainfo.xml")
    parser.add_argument("--api-url", default=API_URL)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    release = fetch_json(args.api_url)
    if release.get("draft") or release.get("prerelease"):
        raise SystemExit("resolve-release: latest release is a draft/prerelease")
    tag = str(release.get("tag_name", "")).strip()
    version = tag[1:] if tag.startswith("v") else tag
    if not re.fullmatch(r"\d+(?:\.\d+)+", version):
        raise SystemExit(f"resolve-release: unexpected release tag: {tag!r}")

    asset_name = f"pdfcraft-{version}-linux-x86_64.tar.gz"
    assets = {a.get("name"): a for a in release.get("assets", []) if isinstance(a, dict)}
    asset = assets.get(asset_name)
    if asset is None:
        raise SystemExit(f"resolve-release: {tag} has no {asset_name} asset")
    new_block = render_block(version, asset)

    manifest_path = pathlib.Path(args.manifest)
    manifest = manifest_path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(manifest):
        raise SystemExit(f"resolve-release: managed block not found in {manifest_path}")
    updated_manifest = pattern.sub(lambda _m: new_block, manifest, count=1)

    version_path = pathlib.Path(args.version_file)
    current = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else ""
    set_output("version", version)
    if version == current and updated_manifest == manifest and not args.force:
        set_output("changed", "false")
        print(f"PdfCraft {version} is already pinned; nothing to do.")
        return 0

    manifest_path.write_text(updated_manifest, encoding="utf-8")
    version_path.write_text(version + "\n", encoding="utf-8")

    published = (release.get("published_at") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
        published = ""
    metainfo_path = pathlib.Path(args.metainfo)
    if metainfo_path.exists() and published:
        metainfo = metainfo_path.read_text(encoding="utf-8")
        updated_meta = re.sub(
            r'<release version="[^"]*" date="[^"]*"/>',
            f'<release version="{version}" date="{published}"/>',
            metainfo,
            count=1,
        )
        if updated_meta != metainfo:
            metainfo_path.write_text(updated_meta, encoding="utf-8")

    set_output("changed", "true")
    print(f"Pinned PdfCraft {version} ({published or 'date in metainfo unchanged'})")
    print(f"url={asset['browser_download_url']}")
    print(f"size={asset['size']} digest={asset.get('digest')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
