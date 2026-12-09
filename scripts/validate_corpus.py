#!/usr/bin/env python3
"""Check review metadata before generated records are accepted."""

import argparse
import json
from pathlib import Path

REQUIRED = ("factual", "age_fit", "language", "safety")


def validate_review(record):
    review = record.get("review")
    if not isinstance(review, dict):
        return False, "brak review"
    for field in REQUIRED:
        if review.get(field) != 2:
            return False, f"{field} musi mieć ocenę 2"
    humor = review.get("humor")
    if humor is not None and humor != 2:
        return False, "humor musi mieć ocenę 2 lub null"
    if review.get("approved") is not True:
        return False, "approved musi być true"
    return True, "approved"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    total = approved = 0
    errors = []

    with args.input.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            total += 1
            record = json.loads(line)
            ok, reason = validate_review(record)
            if ok:
                approved += 1
            else:
                errors.append(
                    f"linia {line_no} ({record.get('id')}): {reason}"
                )

    print(f"Rekordy: {total}")
    print(f"Zatwierdzone: {approved}")
    print(f"Odrzucone/niedokończone: {total - approved}")
    if errors:
        print("\nProblemy:")
        for error in errors:
            print("-", error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
