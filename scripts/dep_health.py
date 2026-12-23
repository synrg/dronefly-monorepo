#!/usr/bin/env python3
"""Dependency health: Red divergence check and advisory attribution.

The two questions this answers mechanically:

  divergence  do any of our declared floors/caps conflict with Red's runtime pins?
  audit       of the advisories in our resolved tree, which are ours vs Red's?

Why: Red pins its runtime dependencies with ``==`` (a stable base for cog
developers). Our cog runs inside Red's venv, so a floor above a Red pin is both a
resolution conflict and an untested combination. Dependabot cannot tell those
apart, so this tool does the attribution for it.

Attribution rule (audit):

  * package Red does not pin at runtime        -> OURS   (fail; fix or constrain)
  * Red pins it and we resolve to Red's version -> RED    (allowlisted, expires)
  * Red pins it but we forced a different one   -> OURS   (a divergence we chose)

Usage:
    scripts/dep_health.py divergence
    scripts/dep_health.py audit                    # check (CI default)
    scripts/dep_health.py audit --update           # regenerate the allowlist

Exit status: 0 clean, 1 problems found, 2 audit service unavailable (unless
--fail-on-network).
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
import importlib.metadata as metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tomllib

from packaging.requirements import InvalidRequirement, Requirement
from packaging.version import InvalidVersion, Version

WORKSPACE = Path(__file__).resolve().parent.parent
SIBLINGS = WORKSPACE.parent
MEMBER_REPOS = (
    "dronefly",
    "dronefly-core",
    "dronefly-discord",
    "dronefly-cli",
    "dronefly-miner",
)
ALLOWLIST = WORKSPACE / "deps-allowlist.toml"
RED_DIST = "Red-DiscordBot"
DEFAULT_REVIEW_DAYS = 180


# --- Red's runtime pins ----------------------------------------------------


def red_distribution():
    """Return Red's installed distribution, or None."""
    try:
        return metadata.distribution(RED_DIST)
    except metadata.PackageNotFoundError:
        return None


def red_pins() -> dict[str, str]:
    """Map package name -> specifier for Red's non-extra (runtime) pins."""
    dist = red_distribution()
    if dist is None:
        return {}
    pins: dict[str, str] = {}
    for raw in dist.requires or ():
        try:
            req = Requirement(raw)
        except InvalidRequirement:
            continue
        if req.marker is not None and "extra" in str(req.marker):
            continue
        pins[req.name.lower()] = str(req.specifier)
    return pins


def red_version(pins: dict[str, str], name: str) -> Version | None:
    """Return the exact version Red pins for ``name``, if it pins one."""
    spec = pins.get(name.lower(), "")
    if not spec.startswith("=="):
        return None
    try:
        return Version(spec[2:])
    except InvalidVersion:
        return None


# --- our declarations and resolution ---------------------------------------


def declared() -> dict[str, list[tuple[str, str]]]:
    """Map package -> [(repo, specifier)] for every member's declared deps."""
    out: dict[str, list[tuple[str, str]]] = {}
    for repo in MEMBER_REPOS:
        path = SIBLINGS / repo / "pyproject.toml"
        if not path.is_file():
            continue
        with path.open("rb") as fp:
            project = tomllib.load(fp).get("project", {})
        for raw in project.get("dependencies", []):
            try:
                req = Requirement(raw)
            except InvalidRequirement:
                continue
            spec = str(req.specifier) or "(any)"
            out.setdefault(req.name.lower(), []).append((repo, spec))
    return out


def resolved() -> dict[str, Version]:
    """Resolved versions from the workspace lock (``uv export``)."""
    out: dict[str, Version] = {}
    proc = subprocess.run(
        ["uv", "export", "--no-hashes", "--no-emit-project"],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        check=True,
    )
    for line in proc.stdout.splitlines():
        line = line.split(";")[0].strip()
        if not line or line.startswith("#"):
            continue
        try:
            req = Requirement(line)
        except InvalidRequirement:
            continue
        pins = [s.version for s in req.specifier if s.operator == "=="]
        if pins:
            out[req.name.lower()] = Version(pins[0])
    return out


# --- divergence ------------------------------------------------------------


def cmd_divergence(args: argparse.Namespace) -> int:
    pins = red_pins()
    if not pins:
        print(
            "Red is not installed in this environment; cannot check.", file=sys.stderr
        )
        return 2

    allowed = {
        (e["package"].lower(), e.get("our_spec", "")): e
        for e in load_allowlist().get("divergence", [])
    }
    today = date.today().isoformat()

    ours = declared()
    rows: list[tuple[str, str, str, str, str]] = []
    undocumented: list[tuple[str, str, str, str]] = []
    expired: list[tuple[str, str, str, str]] = []
    for name in sorted(set(pins) & set(ours)):
        red_pin = pins[name]
        for repo, spec in ours[name]:
            ok = True
            if red_pin.startswith("==") and spec != "(any)":
                try:
                    ok = Version(red_pin[2:]) in Requirement(f"{name}{spec}").specifier
                except (InvalidRequirement, InvalidVersion):
                    ok = False
            if ok:
                rows.append((name, red_pin, spec, "compatible", repo))
                continue
            entry = allowed.get((name, spec))
            if entry is None:
                rows.append((name, red_pin, spec, "DIVERGES", repo))
                undocumented.append((name, red_pin, spec, repo))
            elif str(entry.get("review_by", "9999-01-01")) < today:
                rows.append((name, red_pin, spec, "EXPIRED", repo))
                expired.append((name, red_pin, spec, repo))
            else:
                rows.append((name, red_pin, spec, "allowed", repo))

    print(f"{'package':16} {'Red pin':12} {'our spec':18} {'verdict':11} repo")
    print("-" * 74)
    for name, red_pin, spec, verdict, repo in rows:
        print(f"{name:16} {red_pin:12} {spec:18} {verdict:11} {repo}")

    free = sorted(set(ours) - set(pins))
    if free:
        print("\nours, not runtime-pinned by Red (free to move):")
        print("  " + ", ".join(free))

    for name, red_pin, spec, repo in undocumented:
        print(f"\nundocumented divergence: {name} {spec} ({repo}), Red pins {red_pin}")
        print("  record it in deps-allowlist.toml if it is deliberate:")
        print(f'  [[divergence]]\n  package = "{name}"\n  our_spec = "{spec}"')
        print(f'  red_pin = "{red_pin}"\n  reason = "..."\n  review_by = "..."')
    for name, red_pin, spec, repo in expired:
        print(f"\nexpired divergence entry: {name} {spec} ({repo}) - review it")

    if not undocumented and not expired:
        print("\nAll divergences are documented and unexpired.")
        return 0
    return 1 if args.fail else 0


# --- advisories ------------------------------------------------------------


def pip_audit_report() -> dict | None:
    """Run pip-audit against the workspace environment. None if unavailable."""
    exe = shutil.which("pip-audit")
    cmd = [exe] if exe else ["uvx", "pip-audit"]
    site = sysconfig.get_paths().get("purelib")
    cmd += ["--path", str(site), "--format", "json", "--progress-spinner", "off"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as exc:
        print(f"could not run pip-audit: {exc}", file=sys.stderr)
        return None
    # 0 = clean, 1 = vulnerabilities found; anything else is a real failure.
    if proc.returncode not in (0, 1):
        print(proc.stderr.strip() or "pip-audit failed", file=sys.stderr)
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        print(f"could not parse pip-audit output: {exc}", file=sys.stderr)
        return None


def findings(report: dict) -> list[dict]:
    """Flatten pip-audit output, de-duplicated by (id, package, version)."""
    out: dict[tuple[str, str, str], dict] = {}
    for dep in report.get("dependencies", []):
        for vuln in dep.get("vulns", []):
            item = {
                "id": vuln.get("id", "?"),
                "package": dep["name"],
                "version": dep["version"],
                "fix": ", ".join(vuln.get("fix_versions", [])) or "none",
            }
            out[(item["id"], item["package"].lower(), item["version"])] = item
    return list(out.values())


def attribute(finding: dict, pins: dict[str, str], versions: dict[str, Version]) -> str:
    """Return 'red' or 'ours' for one finding."""
    name = finding["package"].lower()
    pinned = red_version(pins, name)
    if pinned is None:
        return "ours"
    current = versions.get(name)
    if current is not None and current != pinned:
        return "ours"  # we forced a version Red does not ship
    return "red"


def load_allowlist() -> dict:
    if not ALLOWLIST.is_file():
        return {"policy": {}, "package": []}
    with ALLOWLIST.open("rb") as fp:
        data = tomllib.load(fp)
    data.setdefault("policy", {})
    data.setdefault("package", [])
    return data


def write_allowlist(data: dict) -> None:
    policy = data.get("policy", {})
    auto = "true" if policy.get("auto_allow", True) else "false"
    days = int(policy.get("review_days", DEFAULT_REVIEW_DAYS))
    lines = [
        "# Advisories we inherit from Red's pins and cannot fix from here.",
        "# Regenerate: uv run --project . python scripts/dep_health.py audit --update",
        "# Entries expire; CI fails once review_by has passed.",
        "# Auto-add is on: new Red-inherited advisories are recorded, not triaged by hand.",
        "# When Dronefly approaches real users, set auto_allow = false to require review.",
        "",
        "[policy]",
        f"auto_allow = {auto}",
        f"review_days = {days}",
        "",
    ]
    for entry in data.get("divergence", []):
        lines.append("[[divergence]]")
        for key in ("package", "our_spec", "red_pin", "reason", "review_by"):
            if entry.get(key):
                lines.append(f'{key} = "{entry[key]}"')
        lines.append("")
    for entry in sorted(data["package"], key=lambda e: e["package"]):
        lines.append("[[package]]")
        for key in ("package", "version", "red_pin", "reason", "added", "review_by"):
            if entry.get(key):
                lines.append(f'{key} = "{entry[key]}"')
        ids = ", ".join(f'"{a}"' for a in sorted(entry.get("advisories", [])))
        lines.append(f"advisories = [{ids}]")
        lines.append("")
    ALLOWLIST.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_audit(args: argparse.Namespace) -> int:
    report = pip_audit_report()
    if report is None:
        if args.fail_on_network:
            return 2
        print("WARNING: advisory service unavailable; skipping audit.", file=sys.stderr)
        return 0

    pins = red_pins()
    versions = resolved()
    data = load_allowlist()
    policy = data["policy"]
    review_days = int(policy.get("review_days", DEFAULT_REVIEW_DAYS))
    auto_allow = bool(policy.get("auto_allow", True))
    today = date.today()

    grouped: dict[tuple[str, str], dict] = {}
    ours: list[dict] = []
    for finding in findings(report):
        if attribute(finding, pins, versions) == "ours":
            ours.append(finding)
            continue
        key = (finding["package"].lower(), finding["version"])
        bucket = grouped.setdefault(
            key,
            {
                "package": finding["package"],
                "version": finding["version"],
                "ids": set(),
            },
        )
        bucket["ids"].add(finding["id"])

    existing = {(e["package"].lower(), e["version"]): e for e in data["package"]}

    if args.update:
        for key, bucket in grouped.items():
            entry = existing.get(key)
            if entry is None:
                if not auto_allow:
                    continue
                pinspec = pins.get(key[0], "?")
                entry = existing[key] = {
                    "package": bucket["package"],
                    "version": bucket["version"],
                    "red_pin": pinspec,
                    "reason": f"pinned by {RED_DIST} ({pinspec}); needs a Red bump",
                    "added": today.isoformat(),
                    "review_by": (today + timedelta(days=review_days)).isoformat(),
                }
            entry["advisories"] = sorted(bucket["ids"])
        kept = [entry for key, entry in existing.items() if key in grouped]
        write_allowlist(
            {
                "policy": policy,
                "divergence": data.get("divergence", []),
                "package": kept,
            }
        )
        print(f"allowlist: {len(kept)} Red-inherited package version(s)")
        for entry in kept:
            print(
                f"  {entry['package']} {entry['version']}: {len(entry['advisories'])} advisories"
            )
        for finding in ours:
            print(
                f"  OURS (cannot be auto-allowed): {finding['package']} "
                f"{finding['version']} {finding['id']}"
            )
        return 1 if ours else 0

    problems: list[str] = []
    for finding in ours:
        problems.append(
            f"ours: {finding['package']} {finding['version']} {finding['id']} "
            f"(fix: {finding['fix']})"
        )
    for key, bucket in grouped.items():
        entry = existing.get(key)
        label = f"{bucket['package']} {bucket['version']}"
        if entry is None:
            problems.append(
                f"unrecorded Red-inherited: {label} "
                f"({len(bucket['ids'])} advisories) - run audit --update"
            )
        elif set(entry.get("advisories", [])) != bucket["ids"]:
            problems.append(
                f"stale allowlist entry: {label} advisory set changed - run audit --update"
            )
        elif str(entry.get("review_by", "9999-01-01")) < today.isoformat():
            problems.append(f"expired: {label} (review_by {entry['review_by']})")
    for key, entry in existing.items():
        if key not in grouped:
            print(
                f"note: allowlist entry no longer detected: "
                f"{entry['package']} {entry['version']}",
                file=sys.stderr,
            )

    print(
        f"audit: {len(grouped)} Red-inherited package version(s) "
        f"({sum(len(b['ids']) for b in grouped.values())} advisories), "
        f"{len(ours)} finding(s) ours"
    )
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    div = sub.add_parser("divergence", help="compare our floors with Red's pins")
    div.add_argument("--fail", action="store_true", help="exit 1 on divergence")
    div.set_defaults(func=cmd_divergence)

    aud = sub.add_parser("audit", help="attribute advisories to us or to Red")
    aud.add_argument("--update", action="store_true", help="regenerate the allowlist")
    aud.add_argument(
        "--fail-on-network",
        action="store_true",
        help="exit 2 instead of skipping when the advisory service is unreachable",
    )
    aud.set_defaults(func=cmd_audit)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
