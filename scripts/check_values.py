"""Offline Kubernetes input checks; no cluster or Helm actions."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

COMPONENTS = ("api", "worker", "web", "admin", "portal", "gateway")
ROLES = ("migration", "api", "worker", "web")
FIELDS = {"schemaVersion", "version", "coreRevision", "descriptorSha256", "images", "siteUrl", "secretRefs", "contentClaim", "migrationPolicy"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def match(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII) is not None

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result

def dns_label(value):
    return isinstance(value, str) and len(value) <= 63 and match(r"[a-z0-9]([-a-z0-9]*[a-z0-9])?", value)

def check(data):
    require(isinstance(data, dict) and set(data) == FIELDS, "Unexpected planning fields")
    require(type(data["schemaVersion"]) is int and data["schemaVersion"] == 1, "Unsupported schema")
    require(match(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", data["version"]), "Expected stable version")
    require(match(r"[a-f0-9]{40}", data["coreRevision"]) and match(r"[a-f0-9]{64}", data["descriptorSha256"]), "Missing release pins")
    images = data["images"]
    require(isinstance(images, dict) and set(images) == set(COMPONENTS), "Expected six component images")
    for name, image in images.items():
        require(match(r"ghcr\.io/vibress/" + name + r"@sha256:[a-f0-9]{64}", image), "Expected exact component digest")
    url = data["siteUrl"]
    require(isinstance(url, str) and not any(ord(c) <= 32 or ord(c) == 127 for c in url), "Invalid HTTPS origin")
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname and parsed.username is None and parsed.password is None and
            parsed.path in ("", "/") and not parsed.query and not parsed.fragment and "?" not in url and "#" not in url and "\\" not in url,
            "Expected HTTPS origin")
    if parsed.port is not None:
        require(1 <= parsed.port <= 65535, "Invalid origin port")
    refs = data["secretRefs"]
    require(isinstance(refs, dict) and set(refs) == set(ROLES) and all(dns_label(v) for v in refs.values()), "Expected existing Secret names only")
    require(len(set(refs.values())) == len(ROLES), "Separate role Secret references required")
    require(dns_label(data["contentClaim"]), "Existing content claim required")
    require(data["migrationPolicy"] == "offline-quiesced-operator", "Unsupported migration policy")
    return {"configurationLint": "pass", "deployable": False, "releaseVerified": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("values", type=Path)
    args = parser.parse_args()
    try:
        with args.values.open("rb") as handle:
            raw = handle.read(1048577)
        require(0 < len(raw) <= 1048576, "Values size limit")
        print(json.dumps(check(json.loads(raw, object_pairs_hook=unique))))
    except (ValueError, OSError, RecursionError) as error:
        print(f"Planning check failed: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
