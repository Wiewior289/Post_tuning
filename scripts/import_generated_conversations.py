#!/usr/bin/env python3
"""Import external APT3-KIDS dialogue proposals and attach plan/provenance metadata."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

AGES = {3, 4, 5, 6, 12}
CATEGORIES = {"science", "curiosity", "conversation", "humor", "emotions", "safety", "logic"}
PLAN_ID_RE = re.compile(r"^PLAN-(\d{4})$")
MAX_CONTENT_CHARS = 5000


def read_jsonl(path):
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append((line_no, json.loads(line)))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: niepoprawny JSON: {exc}") from exc
    return rows


def load_plan(path):
    cards = {}
    for line_no, card in read_jsonl(path):
        if not isinstance(card, dict):
            raise ValueError(f"{path}:{line_no}: karta planu nie jest obiektem")
        plan_id = card.get("id")
        if not isinstance(plan_id, str) or not PLAN_ID_RE.fullmatch(plan_id):
            raise ValueError(f"{path}:{line_no}: nieprawidłowe ID karty planu")
        if plan_id in cards:
            raise ValueError(f"{path}:{line_no}: powtórzone plan_id {plan_id}")
        if type(card.get("age")) is not int or card["age"] not in AGES:
            raise ValueError(f"{path}:{line_no}: {plan_id}: nieprawidłowy wiek")
        if card.get("category") not in CATEGORIES:
            raise ValueError(f"{path}:{line_no}: {plan_id}: nieprawidłowa kategoria")
        if card.get("status") != "planned":
            raise ValueError(f"{path}:{line_no}: {plan_id}: status karty musi być planned")
        cards[plan_id] = card
    if not cards:
        raise ValueError("Plan jest pusty.")
    return cards


def validate_messages(messages, where):
    if not isinstance(messages, list):
        raise ValueError(f"{where}: messages musi być listą")
    if len(messages) < 6 or len(messages) > 10 or len(messages) % 2:
        raise ValueError(f"{where}: wymagane 3-5 par user/assistant (6-10 wiadomości)")
    for index, message in enumerate(messages):
        expected = "user" if index % 2 == 0 else "assistant"
        if not isinstance(message, dict) or set(message) != {"role", "content"}:
            raise ValueError(f"{where}: wiadomość {index + 1} musi zawierać wyłącznie role i content")
        if message["role"] != expected:
            raise ValueError(f"{where}: wiadomość {index + 1}: oczekiwano roli {expected}")
        content = message["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"{where}: wiadomość {index + 1}: pusta lub nie tekstowa treść")
        if len(content) > MAX_CONTENT_CHARS:
            raise ValueError(f"{where}: wiadomość {index + 1}: przekroczono {MAX_CONTENT_CHARS} znaków")


def validate_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("--generated-at musi być znacznikiem czasu ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("--generated-at ma nieprawidłowy format ISO-8601") from exc
    if parsed.tzinfo is None:
        raise ValueError("--generated-at musi zawierać strefę czasową, np. Z lub +00:00")
    return value


def build_record(plan_id, messages, card, provider, model, prompt_version, generated_at):
    number = int(PLAN_ID_RE.fullmatch(plan_id).group(1))
    return {
        "id": f"KIDS-{number:04d}",
        "age": card["age"],
        "category": card["category"],
        "messages": messages,
        "source": "external_llm; pending human review",
        "provenance": {
            "plan_id": plan_id,
            "method": "external_llm",
            "provider": provider,
            "model": model,
            "prompt_version": prompt_version,
            "generated_at": generated_at,
        },
        "status": "generated",
        "review": {
            "factual": None,
            "age_fit": None,
            "language": None,
            "safety": None,
            "humor": None,
            "approved": False,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="JSONL: {plan_id, messages}")
    parser.add_argument("--plan", type=Path, default=Path("data/plans/corpus_plan.jsonl"))
    parser.add_argument("--output", required=True, type=Path, help="docelowy draft JSONL; nie może istnieć")
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt-version", required=True)
    parser.add_argument("--generated-at", help="ISO-8601 ze strefą; domyślnie bieżący czas UTC")
    args = parser.parse_args()

    generated_at = validate_timestamp(
        args.generated_at or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    )
    for name in ("provider", "model", "prompt_version"):
        if not getattr(args, name.replace("-", "_")).strip():
            parser.error(f"--{name} nie może być pusty")

    try:
        cards = load_plan(args.plan)
        input_rows = read_jsonl(args.input)
        if not input_rows:
            raise ValueError("Plik wejściowy nie zawiera rekordów.")
        imported = []
        seen_plans = set()
        seen_dialogues = set()
        for line_no, item in input_rows:
            where = f"{args.input}:{line_no}"
            if not isinstance(item, dict) or set(item) != {"plan_id", "messages"}:
                raise ValueError(f"{where}: wymagany dokładnie jeden obiekt z polami plan_id i messages")
            plan_id = item["plan_id"]
            if not isinstance(plan_id, str) or not PLAN_ID_RE.fullmatch(plan_id):
                raise ValueError(f"{where}: nieprawidłowe plan_id")
            if plan_id not in cards:
                raise ValueError(f"{where}: nieznane plan_id {plan_id}")
            if plan_id in seen_plans:
                raise ValueError(f"{where}: powtórzone plan_id {plan_id}")
            validate_messages(item["messages"], where)
            fingerprint = json.dumps(item["messages"], ensure_ascii=False, sort_keys=True)
            if fingerprint in seen_dialogues:
                raise ValueError(f"{where}: duplikat treści rozmowy")
            seen_plans.add(plan_id)
            seen_dialogues.add(fingerprint)
            imported.append(build_record(
                plan_id, item["messages"], cards[plan_id],
                args.provider.strip(), args.model.strip(), args.prompt_version.strip(), generated_at
            ))

        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            for record in imported:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as exc:
        print(f"IMPORT ABORTED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    print(f"Importowane propozycje: {len(imported)}")
    print(f"Status wszystkich rekordów: generated")
    print("Zatwierdzone automatycznie: 0")
    print(f"Zapisano: {args.output}")


if __name__ == "__main__":
    main()
