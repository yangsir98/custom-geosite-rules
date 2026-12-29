#!/usr/bin/env python3
"""Expand the five custom-tw-* geosite categories into flat Caddy host lists.

Contract (see README, "naiveproxy / Caddy 消费契约"):
- bare / domain: entries -> "<domain>", "*.<domain>", "*.*.<domain>"
  and "*.*.*.<domain>" (Caddy host wildcards match exactly one label,
  so deeper hosts such as ios.chat.openai.com need the extra levels)
- full: entries -> "<domain>" only
- include: entries are expanded recursively from the upstream
  v2fly/domain-list-community data directory; @attributes are stripped
- output is lowercase, deduplicated, sorted, no comments, no timestamps
- unknown regexp:/keyword: entries, missing categories, cycles and
  malformed lines fail the build instead of silently producing a
  partial or empty list
"""

import argparse
import re
import sys
from pathlib import Path

CATEGORIES = [
    "custom-tw-ai",
    "custom-tw-crypto",
    "custom-tw-local",
    "custom-tw-media",
    "custom-tw-shortvideo",
]

# Upstream regexp entries with an explicitly reviewed domain: equivalent.
# Keys are compared after collapsing doubled backslashes, because the
# upstream file escapes them. Anything not listed here fails the build.
REGEXP_REPLACEMENTS = {
    r"regexp:^chatgpt-async-webps-prod-\S+-\d+\.webpubsub\.azure\.com$": (
        "webpubsub.azure.com"
    ),
}

HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)"
    r"(\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
CATEGORY_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def fail(message):
    print(f"expand-tw: error: {message}", file=sys.stderr)
    raise SystemExit(1)


def add_domain(out_lines, host):
    out_lines.add(host)
    out_lines.add("*." + host)
    out_lines.add("*.*." + host)
    out_lines.add("*.*.*." + host)


def check_hostname(value, where):
    host = value.strip().lower().rstrip(".")
    if not HOSTNAME_RE.match(host):
        fail(f"{where}: not a valid hostname: {value!r}")
    return host


def expand_file(path, upstream_data, out_lines, visited, stack):
    if path in stack:
        fail(f"include cycle: {' -> '.join(str(p) for p in stack + [path])}")
    if path in visited:
        return
    if not path.is_file():
        fail(f"category file missing: {path}")
    visited.add(path)
    stack.append(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        fail(f"cannot read {path}: {exc}")
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tokens = line.split()
        entry, attrs = tokens[0], tokens[1:]
        for attr in attrs:
            if attr.startswith("#"):
                break
            if not attr.startswith("@"):
                fail(f"{path}:{lineno}: unexpected token {attr!r} in {raw!r}")
        where = f"{path}:{lineno}"
        if entry.startswith("include:"):
            name = entry[len("include:"):].lower()
            if not CATEGORY_RE.match(name):
                fail(f"{where}: invalid include category {name!r}")
            expand_file(upstream_data / name, upstream_data, out_lines,
                        visited, stack)
        elif entry.startswith("full:"):
            out_lines.add(check_hostname(entry[len("full:"):], where))
        elif entry.startswith("domain:"):
            host = check_hostname(entry[len("domain:"):], where)
            add_domain(out_lines, host)
        elif entry.startswith("regexp:"):
            normalized = entry.replace("\\\\", "\\")
            replacement = REGEXP_REPLACEMENTS.get(normalized)
            if replacement is None:
                fail(f"{where}: unmapped regexp entry {entry!r}; "
                     "add a reviewed domain:/full: approximation instead")
            add_domain(out_lines, replacement)
        elif entry.startswith("keyword:"):
            fail(f"{where}: keyword entry {entry!r} cannot be expressed "
                 "as a Caddy host matcher")
        elif ":" in entry:
            fail(f"{where}: unknown entry type {entry!r}")
        else:
            host = check_hostname(entry, where)
            add_domain(out_lines, host)
    stack.pop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-data", required=True,
                        help="v2fly/domain-list-community data/ directory")
    parser.add_argument("--custom-data", required=True,
                        help="this repository's custom-data/ directory")
    parser.add_argument("--out", required=True,
                        help="output directory for the .txt lists")
    args = parser.parse_args()

    upstream_data = Path(args.upstream_data)
    custom_data = Path(args.custom_data)
    out_dir = Path(args.out)
    if not upstream_data.is_dir():
        fail(f"upstream data directory missing: {upstream_data}")
    if not custom_data.is_dir():
        fail(f"custom data directory missing: {custom_data}")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_lines = set()
    for category in CATEGORIES:
        lines = set()
        expand_file(custom_data / category, upstream_data, lines, set(), [])
        if not lines:
            fail(f"{category}: expansion produced an empty list")
        for line in lines:
            if line != line.lower() or line.startswith(("regexp", "^")):
                fail(f"{category}: contract violation in output line {line!r}")
        text = "\n".join(sorted(lines)) + "\n"
        (out_dir / f"{category}.txt").write_text(text, encoding="utf-8")
        print(f"{category}.txt: {len(lines)} lines")
        all_lines |= lines

    required = {
        "chatgpt.com",
        "*.chatgpt.com",
        "webpubsub.azure.com",
        "*.webpubsub.azure.com",
    }
    ai_lines = set((out_dir / "custom-tw-ai.txt")
                   .read_text(encoding="utf-8").splitlines())
    missing = required - ai_lines
    if missing:
        fail(f"custom-tw-ai.txt missing required lines: {sorted(missing)}")

    if not all_lines:
        fail("custom-tw-all.txt: expansion produced an empty list")
    (out_dir / "custom-tw-all.txt").write_text(
        "\n".join(sorted(all_lines)) + "\n", encoding="utf-8")
    print(f"custom-tw-all.txt: {len(all_lines)} lines")


if __name__ == "__main__":
    main()
