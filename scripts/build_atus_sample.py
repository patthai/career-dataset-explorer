#!/usr/bin/env python3
"""Prepare a compact, anonymous ATUS diary sample for the day explorer."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def age_band(age: int) -> str:
    if age < 30:
        return "15-29"
    if age < 45:
        return "30-44"
    if age < 65:
        return "45-64"
    return "65+"


def stable_order(value: str) -> str:
    return hashlib.sha256(f"atus-2024-explorer:{value}".encode()).hexdigest()


def read_roster(path: Path) -> dict[str, tuple[int, str]]:
    """Return age and reported sex for the survey respondent on each case."""
    result: dict[str, tuple[int, str]] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["TULINENO"] != "1":
                continue
            sex = {"1": "m", "2": "f"}.get(row["TESEX"], "u")
            result[row["TUCASEID"]] = (int(row["TEAGE"]), sex)
    return result


def read_people(respondents: Path, roster: dict[str, tuple[int, str]]) -> dict[str, list]:
    """Keep employed respondents with a valid broad occupation category."""
    people: dict[str, list] = {}
    with respondents.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            case_id = row["TUCASEID"]
            demographics = roster.get(case_id)
            if demographics is None or row["TELFS"] not in {"1", "2"}:
                continue
            try:
                occupation = int(row["TRDTOCC1"])
            except ValueError:
                continue
            if not 1 <= occupation <= 22:
                continue
            age, sex = demographics
            if age < 15:
                continue
            has_child = 1 if row["TROHHCHILD"] == "1" else 0
            day_type = "e" if row["TUDIARYDAY"] in {"1", "7"} else "w"
            # Compact diary schema: occupation, reported sex, age, own child under 18,
            # diary-day type, events. The public case identifier is intentionally omitted.
            people[case_id] = [occupation, sex, age, has_child, day_type, []]
    return people


def add_activities(path: Path, people: dict[str, list]) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            diary = people.get(row["TUCASEID"])
            if diary is None:
                continue
            try:
                duration = int(row["TUACTDUR24"])
                stop = int(row["TUCUMDUR24"])
            except ValueError:
                continue
            start = stop - duration
            if duration <= 0 or start < 0 or stop > 1440:
                continue
            diary[5].append([start, duration, row["TRCODE"]])


def stratified_sample(people: dict[str, list], per_occupation: int) -> list[list]:
    groups: dict[int, list[tuple[str, list]]] = defaultdict(list)
    for case_id, diary in people.items():
        if sum(event[1] for event in diary[5]) == 1440:
            groups[diary[0]].append((case_id, diary))

    selected: list[list] = []
    for occupation in sorted(groups):
        strata: dict[tuple[str, str, int, str], list[tuple[str, list]]] = defaultdict(list)
        for case_id, diary in groups[occupation]:
            key = (diary[1], age_band(diary[2]), diary[3], diary[4])
            strata[key].append((case_id, diary))
        for items in strata.values():
            items.sort(key=lambda item: stable_order(item[0]))

        # Take one diary per demographic stratum before taking a second one.
        picked: list[tuple[str, list]] = []
        depth = 0
        ordered_strata = sorted(strata)
        while len(picked) < per_occupation:
            added = 0
            for key in ordered_strata:
                if depth < len(strata[key]):
                    picked.append(strata[key][depth])
                    added += 1
                    if len(picked) == per_occupation:
                        break
            if not added:
                break
            depth += 1
        selected.extend(diary for _, diary in picked)
    return selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--respondents", type=Path, required=True)
    parser.add_argument("--roster", type=Path, required=True)
    parser.add_argument("--activities", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--fragment", type=Path)
    parser.add_argument("--per-occupation", type=int, default=48)
    args = parser.parse_args()
    if (args.template is None) != (args.fragment is None):
        parser.error("--template and --fragment must be supplied together")

    people = read_people(args.respondents, read_roster(args.roster))
    add_activities(args.activities, people)
    diaries = stratified_sample(people, args.per_occupation)
    payload = {
        "year": 2024,
        "sampleSize": len(diaries),
        "perOccupationLimit": args.per_occupation,
        "diaries": diaries,
    }
    compact_payload = json.dumps(payload, separators=(",", ":"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(compact_payload, encoding="utf-8")
    print(f"Wrote {len(diaries)} diary records to {args.output}")
    if args.template is not None and args.fragment is not None:
        source = args.template.read_text(encoding="utf-8")
        marker = "/*__ATUS_DATA__*/"
        if marker not in source:
            raise ValueError(f"Could not find {marker} in {args.template}")
        args.fragment.parent.mkdir(parents=True, exist_ok=True)
        args.fragment.write_text(source.replace(marker, compact_payload), encoding="utf-8")
        print(f"Wrote visualization fragment to {args.fragment}")


if __name__ == "__main__":
    main()
