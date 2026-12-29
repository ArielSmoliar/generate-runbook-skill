#!/usr/bin/env python3
"""Validate shared Codex and Claude plugin marketplace metadata."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "generate-runbook"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    codex = load(PLUGIN / ".codex-plugin" / "plugin.json")
    claude = load(PLUGIN / ".claude-plugin" / "plugin.json")
    portable = load(PLUGIN / "plugin.json")
    openai = portable["extensions"]["com.openai"]
    listing = openai["interface"]
    codex_market = load(ROOT / ".agents" / "plugins" / "marketplace.json")
    claude_market = load(ROOT / ".claude-plugin" / "marketplace.json")

    assert SEMVER.fullmatch(version), "VERSION must be strict semver"
    assert codex["name"] == claude["name"] == "generate-runbook"
    assert codex["version"] == claude["version"] == version
    assert (PLUGIN / "skills" / "generate-runbook" / "SKILL.md").is_file()
    assert codex["skills"] == "./skills/"
    assert codex_market["name"] == claude_market["name"] == "ariel-smoliar-tools"
    assert codex_market["plugins"][0]["name"] == "generate-runbook"
    assert claude_market["plugins"][0]["name"] == "generate-runbook"
    assert claude_market["plugins"][0]["version"] == version
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert not {"apps", "mcpServers", "skills", "interface"}.intersection(portable)
    assert "apps" not in openai and not (PLUGIN / ".app.json").exists()
    for field in ("name", "version", "description", "keywords", "author", "license"):
        assert portable[field] == codex[field] == claude[field], field
    assert listing == codex["interface"]
    assert listing["category"] == "Productivity"
    for key, limit in (("displayName", 30), ("shortDescription", 30),
                       ("longDescription", 4000), ("developerName", 80)):
        assert listing[key].strip() and len(listing[key]) <= limit, key
    for key in ("websiteURL", "privacyPolicyURL", "termsOfServiceURL", "supportURL"):
        assert listing[key].startswith("https://") and len(listing[key]) <= 1024, key
    prompts = listing["defaultPrompt"]
    assert len(prompts) == len({" ".join(p.split()) for p in prompts}) == 3
    assert all(p.strip() and len(p) <= 128 and len(p.splitlines()) == 1
               and "@" not in p for p in prompts)
    assert openai["publication"]["release_notes"].strip()
    review = openai["review"]["prompts"]
    assert 1 <= len(review) <= 20 and all(p.strip() and len(p) <= 4000 for p in review)
    print("Plugin and marketplace manifests are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
