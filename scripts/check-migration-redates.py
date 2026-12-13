#!/usr/bin/env python3
"""Stop an upstream re-date of a shipped migration from reaching a release.

drizzle's migrator re-runs every journal entry whose `when` is newer than a
database's newest applied migration. When upstream re-dates a shipped
migration, or replaces it with another one dated later, every database that
applied the original re-runs the new file on its next start and fails on an
object it already created (issue #11). Nothing can repair that automatically,
so the change must not ship.

Compares the migration journal of the last synced commit with the one about
to be committed, entry by position. A content change, a rename, or a later
timestamp under which the entry still sorts at or before the one it replaces
is fine: the migrator never re-runs such an entry on a database that applied
the original. So is a genuinely inserted entry, which no database has applied.

Usage:
  check-migration-redates.py --previous DIR --current DIR [--allow TAG,...]
  check-migration-redates.py --selftest
"""
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

JOURNAL = os.path.join("meta", "_journal.json")

OK, BLOCKED, ERROR = 0, 1, 2


def read_journal(folder):
    with open(os.path.join(folder, JOURNAL), encoding="utf-8") as handle:
        entries = json.load(handle)["entries"]
    return [{"tag": entry["tag"], "when": int(entry["when"])} for entry in entries]


def same(entry, other):
    return entry["tag"] == other["tag"] and entry["when"] == other["when"]


def redated(previous, current):
    """Entries dated later than the shipped entry they take the place of."""
    found = []
    shipped, upstream = 0, 0
    while shipped < len(previous) and upstream < len(current):
        was, now = previous[shipped], current[upstream]
        if same(was, now):
            shipped, upstream = shipped + 1, upstream + 1
        elif upstream + 1 < len(current) and same(was, current[upstream + 1]):
            upstream += 1  # inserted: no database has applied it
        elif shipped + 1 < len(previous) and same(previous[shipped + 1], now):
            shipped += 1  # removed: no database re-runs it
        else:
            if now["when"] > was["when"]:
                found.append((now, was))
            shipped, upstream = shipped + 1, upstream + 1
    return found


def stamp(when):
    return datetime.fromtimestamp(when / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def check(previous_folder, current_folder, allow):
    """Print what changed and return the exit code for the release."""
    redates = redated(read_journal(previous_folder), read_journal(current_folder))
    if not redates:
        print("No shipped migration was re-dated.")
        return OK
    for now, was in redates:
        state = "RELEASED BY OVERRIDE" if now["tag"] in allow else "BLOCKED"
        print(f"{state}: {now['tag']} is dated {stamp(now['when'])} and takes the place of shipped {was['tag']} dated {stamp(was['when'])}")
    if all(now["tag"] in allow for now, _ in redates):
        return OK
    print(
        "Databases that already applied these migrations would re-run them on "
        "their next start and fail on objects they already created. Nothing "
        "was committed. Releasing anyway (allow_migration_redate=<tag>) stops "
        "those databases from starting until they are repaired by hand."
    )
    return BLOCKED


def selftest():
    base = 1_795_000_000_000
    day = 86_400_000
    first = ("0000_init", base)
    second = ("0042_wise_luckman", base + day)
    third = ("0043_artifact", base + 2 * day)
    shipped = [first, second, third]

    def folder(root, name, entries, sql="CREATE TABLE a;"):
        path = os.path.join(root, name)
        os.makedirs(os.path.join(path, "meta"))
        journal = [{"idx": index, "tag": tag, "when": when} for index, (tag, when) in enumerate(entries)]
        with open(os.path.join(path, JOURNAL), "w", encoding="utf-8") as handle:
            json.dump({"entries": journal}, handle)
        with open(os.path.join(path, "0042_wise_luckman.sql"), "w", encoding="utf-8") as handle:
            handle.write(sql)
        return path

    replaced = [first, ("0042_agent_history_artifacts_and_mcp", base + 9 * day), ("0043_agent_session_head_recovery", base + 9 * day + 1)]
    cases = [
        ("unchanged", shipped, "CREATE TABLE a;", set(), OK),
        ("new migration appended", shipped + [("0044_next", base + 3 * day)], "CREATE TABLE a;", set(), OK),
        # 0042 has shipped in three contents under one timestamp; that
        # must never stop a release.
        ("content edited, same timestamp", shipped, "CREATE TABLE b;", set(), OK),
        ("re-dated later", [first, (second[0], base + 9 * day), third], "CREATE TABLE a;", set(), BLOCKED),
        ("re-dated earlier", [first, (second[0], base - day), third], "CREATE TABLE a;", set(), OK),
        # The 26 November change: both entries renamed and re-dated.
        ("replaced by a later-dated migration", replaced, "CREATE TABLE a;", set(), BLOCKED),
        ("renamed, same timestamp", [first, ("0042_agent_history", second[1]), third], "CREATE TABLE a;", set(), OK),
        ("inserted in the middle", [first, ("0041_inserted", base + 9 * day), second, third], "CREATE TABLE a;", set(), OK),
        ("removed", [first, third], "CREATE TABLE a;", set(), OK),
        ("replaced, allowed by override", replaced, "CREATE TABLE a;", {"0042_agent_history_artifacts_and_mcp", "0043_agent_session_head_recovery"}, OK),
    ]
    failures = []
    with tempfile.TemporaryDirectory() as root, contextlib.redirect_stdout(io.StringIO()):
        previous = folder(root, "shipped", shipped)
        for name, entries, sql, allow, expected in cases:
            if check(previous, folder(root, name.replace(" ", "-"), entries, sql), allow) != expected:
                failures.append(name)
        try:
            check(previous, os.path.join(root, "missing"), set())
            failures.append("a missing baseline is not an error")
        except OSError:
            pass
    if failures:
        print("selftest FAILED: " + "; ".join(failures))
        return ERROR
    print(f"selftest passed ({len(cases) + 1} cases)")
    return OK


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--previous", help="migration folder of the last synced commit")
    parser.add_argument("--current", help="migration folder about to be committed")
    parser.add_argument("--allow", default="", help="comma-separated tags whose re-date was reviewed")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if not (args.previous and args.current):
        parser.error("--previous and --current are required")
    try:
        allow = {tag.strip() for tag in args.allow.split(",") if tag.strip()}
        return check(args.previous, args.current, allow)
    except (OSError, ValueError, KeyError) as error:
        print(f"ERROR: cannot read a migration journal, so the release cannot be checked: {error}")
        return ERROR


if __name__ == "__main__":
    sys.exit(main())
