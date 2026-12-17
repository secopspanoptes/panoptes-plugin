#!/usr/bin/env python3
"""Validate and package the portable OpenAI Agent Plugins build of the Panoptes plugin.

The public OpenAI submission is the portable layout at the plugin root:
plugin.json, mcp.json, skills/, assets/, README.md and LICENSE. The Claude and Cursor
manifests and the legacy .mcp.json stay in the branch for those clients but are left out of
the uploaded ZIP.

Usage:
  python3 scripts/openai_package.py            # validate only
  python3 scripts/openai_package.py --out /tmp/panoptes-openai-plugin.zip
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:[-+].+)?$")
HTTPS = re.compile(r"^https://\S+$")
INCLUDE = ("plugin.json", "mcp.json", "README.md", "LICENSE")
IGNORE_PARTS = {"__pycache__", ".DS_Store"}


def load_json(path: Path, errors: list[str]) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"missing {path.relative_to(ROOT)}")
        return {}
    except json.JSONDecodeError as exc:
        errors.append(f"{path.relative_to(ROOT)} is not valid JSON: {exc}")
        return {}
    if not isinstance(data, dict):
        errors.append(f"{path.relative_to(ROOT)} must be a JSON object")
        return {}
    return data


def check_https(value: object, label: str, errors: list[str], *, required: bool = False) -> None:
    if value is None:
        if required:
            errors.append(f"{label} is required")
        return
    if not isinstance(value, str) or not HTTPS.match(value):
        errors.append(f"{label} must be an absolute https:// URL")


def check_string(mapping: dict, key: str, label: str, errors: list[str], *, limit: int) -> None:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label}.{key} is required")
        return
    if len(value) > limit:
        errors.append(f"{label}.{key} exceeds {limit} characters ({len(value)})")


def check_asset(root: Path, rel: object, label: str, errors: list[str], *, required: bool) -> None:
    if rel is None:
        if required:
            errors.append(f"{label} is required")
        return
    if not isinstance(rel, str) or not rel.startswith("./"):
        errors.append(f"{label} must be a ./-prefixed relative path")
        return
    path = (root / rel).resolve()
    if root.resolve() not in path.parents or not path.is_file():
        errors.append(f"{label} does not point to a file inside the plugin: {rel}")
        return
    if path.stat().st_size > 5 * 1024 * 1024:
        errors.append(f"{label} is larger than 5 MiB: {rel}")
    suffix = path.suffix.lower()
    if suffix == ".png":
        head = path.read_bytes()[:24]
        if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
            errors.append(f"{label} is not a valid PNG: {rel}")
            return
        width, height = struct.unpack(">II", head[16:24])
        if width != height or width < 48 or width > 4096:
            errors.append(f"{label} PNG must be square, 48..4096 px (got {width}x{height})")
    elif suffix == ".svg":
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "<svg" not in text:
            errors.append(f"{label} is not a valid SVG: {rel}")
    elif suffix not in {".jpg", ".jpeg", ".webp"}:
        errors.append(f"{label} has an unsupported image format: {rel}")


def check_skill(path: Path, rel: str, errors: list[str]) -> None:
    if not path.is_file():
        errors.append(f"skill file is missing: {rel}")
        return
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append(f"{rel} must start with YAML frontmatter")
        return
    end = text.find("\n---", 4)
    if end == -1:
        errors.append(f"{rel} frontmatter is not closed")
        return
    front = text[4:end]
    for key in ("name", "description"):
        match = re.search(rf"^{key}:\s*\S", front, re.M)
        if not match:
            errors.append(f"{rel} frontmatter is missing {key}")


def validate_plugin(root: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    plugin = load_json(root / "plugin.json", errors)
    if plugin.get("$schema") != PLUGIN_SCHEMA:
        errors.append(f"plugin.json $schema must be {PLUGIN_SCHEMA}")
    name = plugin.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", name):
        errors.append("plugin.json name must be lowercase kebab-case")
    version = plugin.get("version")
    if not isinstance(version, str) or not SEMVER.match(version):
        errors.append("plugin.json version must be strict semver")
    if not isinstance(plugin.get("description"), str) or not plugin["description"].strip():
        errors.append("plugin.json description is required")
    author = plugin.get("author") or {}
    if not isinstance(author, dict) or not isinstance(author.get("name"), str):
        errors.append("plugin.json author.name is required")
    check_https(author.get("url") if isinstance(author, dict) else None, "author.url", errors)
    check_https(plugin.get("homepage"), "homepage", errors)
    keywords = plugin.get("keywords", [])
    if not isinstance(keywords, list) or len(keywords) > 25:
        errors.append("plugin.json keywords must be an array of at most 25 items")

    openai = (plugin.get("extensions") or {}).get("com.openai")
    if not isinstance(openai, dict):
        errors.append("plugin.json extensions.com.openai is required")
        openai = {}
    interface = openai.get("interface")
    if not isinstance(interface, dict):
        errors.append("extensions.com.openai.interface is required")
        interface = {}
    limits = {
        "displayName": 30,
        "shortDescription": 30,
        "longDescription": 4000,
        "developerName": 80,
        "category": 40,
    }
    for key, limit in limits.items():
        check_string(interface, key, "interface", errors, limit=limit)
    if interface.get("category") != "Developer Tools":
        errors.append("interface.category must be the dashboard category title 'Developer Tools'")
    capabilities = interface.get("capabilities")
    if not isinstance(capabilities, list) or len(capabilities) > 20 or not all(
        isinstance(c, str) and 0 < len(c) <= 120 for c in capabilities
    ):
        errors.append("interface.capabilities must be at most 20 strings of up to 120 characters")
    for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        check_https(interface.get(key), f"interface.{key}", errors, required=True)
    prompts = interface.get("defaultPrompt")
    if isinstance(prompts, str):
        prompts = [prompts]
    if not isinstance(prompts, list) or len(prompts) > 3 or not all(
        isinstance(p, str) and 0 < len(p) <= 128 for p in prompts
    ):
        errors.append("interface.defaultPrompt must be at most 3 strings of up to 128 characters")
    brand = interface.get("brandColor")
    if brand is not None and not (isinstance(brand, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", brand)):
        errors.append("interface.brandColor must be #RRGGBB")
    for key, required in (("composerIcon", True), ("composerIconDark", False), ("logo", True), ("logoDark", False)):
        check_asset(root, interface.get(key), f"interface.{key}", errors, required=required)

    onboarding = openai.get("onboardingSkill")
    if isinstance(onboarding, str):
        check_skill((root / onboarding).resolve(), onboarding, errors)
    elif onboarding is not None:
        errors.append("extensions.com.openai.onboardingSkill must be a path string")

    review = openai.get("review") or {}
    cases = review.get("test_cases") or {}
    positive = cases.get("positive") or []
    negative = cases.get("negative") or []
    if not isinstance(positive, list) or len(positive) < 5:
        errors.append("review.test_cases.positive needs at least 5 cases for MCP review")
    if not isinstance(negative, list) or len(negative) < 3:
        errors.append("review.test_cases.negative needs at least 3 cases for MCP review")
    for index, case in enumerate(positive):
        if not isinstance(case, dict) or not all(isinstance(case.get(k), str) and case[k].strip() for k in ("description", "prompt", "tools_triggered", "expected_behavior")):
            errors.append(f"review.test_cases.positive[{index}] needs description, prompt, tools_triggered and expected_behavior")
    for index, case in enumerate(negative):
        if not isinstance(case, dict) or not all(isinstance(case.get(k), str) and case[k].strip() for k in ("description", "prompt")):
            errors.append(f"review.test_cases.negative[{index}] needs description and prompt")
    if not isinstance(review.get("demo_recording_url"), str) or not HTTPS.match(review["demo_recording_url"]):
        warnings.append("review.demo_recording_url is not set; record the walkthrough and add it (or enter it in the portal) before submitting")

    mcp = load_json(root / "mcp.json", errors)
    if mcp.get("$schema") != MCP_SCHEMA:
        errors.append(f"mcp.json $schema must be {MCP_SCHEMA}")
    servers = mcp.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        errors.append("mcp.json must declare exactly one server")
        servers = {}
    for server_name, server in servers.items():
        if server.get("type") != "streamable-http":
            errors.append(f"mcpServers.{server_name}.type must be streamable-http")
        check_https(server.get("url"), f"mcpServers.{server_name}.url", errors, required=True)
        auth = ((server.get("extensions") or {}).get("com.openai") or {}).get("auth")
        if not isinstance(auth, dict) or auth.get("type") != "oauth":
            errors.append(f"mcpServers.{server_name}.extensions.com.openai.auth.type must be oauth")
            continue
        for key in ("authorizationUrl", "tokenUrl"):
            check_https(auth.get(key), f"auth.{key}", errors, required=True)
        client = auth.get("client") or {}
        mode = client.get("mode") if isinstance(client, dict) else None
        if mode not in {"provided", "dcr", "cimd"}:
            errors.append("auth.client.mode must be provided, dcr or cimd")
        if mode == "dcr":
            check_https(auth.get("registrationUrl"), "auth.registrationUrl", errors, required=True)
        if mode == "provided" and not isinstance(client.get("clientId"), str):
            errors.append("auth.client.clientId is required for provided mode")

    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        check_skill(skill, str(skill.relative_to(root)), errors)
    if not list((root / "skills").glob("*/SKILL.md")):
        errors.append("skills/ needs at least one <skill>/SKILL.md")
    return errors, warnings


def build_zip(root: Path, out: Path) -> list[str]:
    files: list[Path] = []
    for name in INCLUDE:
        path = root / name
        if path.is_file():
            files.append(path)
    for folder in ("skills", "assets"):
        base = root / folder
        if base.is_dir():
            files.extend(p for p in sorted(base.rglob("*")) if p.is_file())
    entries = []
    for path in files:
        rel = path.relative_to(root)
        if any(part in IGNORE_PARTS for part in rel.parts):
            continue
        entries.append((rel.as_posix(), path))
    entries.sort(key=lambda item: item[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, path in entries:
            zf.write(path, arcname)
    return [arcname for arcname, _ in entries]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the submission ZIP to this path")
    args = parser.parse_args()
    errors, warnings = validate_plugin(ROOT)
    for warning in warnings:
        print(f"WARN {warning}")
    if errors:
        print("OpenAI package validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("OpenAI package validation passed")
    if args.out:
        names = build_zip(ROOT, args.out.resolve())
        print(f"wrote {args.out} ({len(names)} files)")
        for name in names:
            print(f"  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
