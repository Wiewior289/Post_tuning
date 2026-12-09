#!/usr/bin/env python3
"""Validate JSONL, create deterministic splits and inspect assistant loss masks."""

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGES = {3, 4, 5, 6, 12}
CATEGORIES = {
    "science", "curiosity", "conversation", "humor",
    "emotions", "safety", "logic"
}
AGE_PROFILES = ROOT / "config" / "age_profiles.json"


def load_jsonl(path):
    records = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}")
    return records


def validate_records(records):
    errors = []
    seen_ids = set()
    seen_hashes = set()

    for index, record in enumerate(records, 1):
        rid = record.get("id", f"INDEX-{index}")
        if not isinstance(rid, str) or not rid:
            errors.append(f"{rid}: brak ID")
        elif rid in seen_ids:
            errors.append(f"{rid}: powtórzone ID")
        seen_ids.add(rid)

        age = record.get("age")
        if type(age) is not int or age not in AGES:
            errors.append(f"{rid}: nieprawidłowy age={age!r}")
        if record.get("category") not in CATEGORIES:
            errors.append(f"{rid}: nieprawidłowa kategoria")

        messages = record.get("messages")
        if not isinstance(messages, list) or len(messages) < 2:
            errors.append(f"{rid}: messages wymaga co najmniej 2 wpisów")
            continue

        expected = "user"
        valid = True
        for message in messages:
            if not isinstance(message, dict):
                errors.append(f"{rid}: message nie jest obiektem")
                valid = False
                continue
            role = message.get("role")
            content = message.get("content")
            if role != expected:
                errors.append(f"{rid}: oczekiwano {expected}, otrzymano {role}")
                valid = False
            if role not in {"user", "assistant"}:
                errors.append(f"{rid}: nieznana rola {role}")
                valid = False
            else:
                expected = "assistant" if role == "user" else "user"
            if not isinstance(content, str) or not content.strip():
                errors.append(f"{rid}: pusta treść")
                valid = False

        if valid and messages[-1].get("role") != "assistant":
            errors.append(f"{rid}: ostatnia wiadomość musi być assistant")

        digest = hashlib.sha256(json.dumps(
            messages, ensure_ascii=False, sort_keys=True
        ).encode("utf-8")).hexdigest()
        if digest in seen_hashes:
            errors.append(f"{rid}: duplikat rozmowy")
        seen_hashes.add(digest)

    if errors:
        raise ValueError("Błędy walidacji:\n- " + "\n- ".join(errors))


def load_system_prompts(path=AGE_PROFILES):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {int(age): item["system_prompt"] for age, item in raw.items()}


def build_text(record, system_prompts):
    parts = []
    spans = []
    position = 0

    system = f"<|system|>\n{system_prompts[record['age']]}\n"
    parts.append(system)
    position += len(system)

    for message in record["messages"]:
        header = f"<|{message['role']}|>\n"
        parts.append(header)
        position += len(header)
        start = position
        content = message["content"]
        parts.append(content)
        position += len(content)
        end = position
        if message["role"] == "assistant":
            spans.append((start, end))
        parts.append("\n")
        position += 1

    eos_span = (position, position + len("</s>"))
    parts.append("</s>")
    return "".join(parts), spans, eos_span


def make_labels(tokenizer, text, assistant_spans, eos_span):
    encoded = tokenizer(
        text, add_special_tokens=False,
        return_offsets_mapping=True, truncation=False
    )
    input_ids = list(encoded["input_ids"])
    offsets = list(encoded["offset_mapping"])

    if tokenizer.bos_token_id is not None:
        input_ids.insert(0, tokenizer.bos_token_id)
        offsets.insert(0, (0, 0))

    if tokenizer.eos_token_id is not None:
        if not input_ids or input_ids[-1] != tokenizer.eos_token_id:
            input_ids.append(tokenizer.eos_token_id)
            offsets.append(eos_span)
        else:
            offsets[-1] = eos_span

    labels = [-100] * len(input_ids)
    for index, (start, end) in enumerate(offsets):
        if start == end:
            continue
        assistant_token = any(
            start < span_end and end > span_start
            for span_start, span_end in assistant_spans
        )
        eos_token = start < eos_span[1] and end > eos_span[0]
        if assistant_token or eos_token:
            labels[index] = input_ids[index]

    return input_ids, labels


def split_records(records, seed=42, holdout_minimum=10):
    rng = random.Random(seed)
    train, validation, test = [], [], []

    for age in sorted(AGES):
        group = [r for r in records if r["age"] == age]
        rng.shuffle(group)
        if len(group) < holdout_minimum:
            train.extend(group)
            continue

        n_test = max(1, round(len(group) * 0.15))
        n_val = max(1, round(len(group) * 0.15))
        while n_test + n_val >= len(group):
            if n_test >= n_val:
                n_test -= 1
            else:
                n_val -= 1

        test.extend(group[:n_test])
        validation.extend(group[n_test:n_test + n_val])
        train.extend(group[n_test + n_val:])

    return train, validation, test


def write_jsonl(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def inspect_tokenizer(records, tokenizer, prompts, max_length):
    lengths, active_counts, too_long = [], [], []
    for record in records:
        text, spans, eos_span = build_text(record, prompts)
        input_ids, labels = make_labels(tokenizer, text, spans, eos_span)
        if len(input_ids) != len(labels):
            raise RuntimeError(f"{record['id']}: input/label length mismatch")
        active = sum(label != -100 for label in labels)
        if active == 0:
            raise RuntimeError(f"{record['id']}: brak etykiet assistant")
        lengths.append(len(input_ids))
        active_counts.append(active)
        if len(input_ids) > max_length:
            too_long.append((record["id"], len(input_ids)))

    print("\n=== TOKENIZER REPORT ===")
    print(f"Średnia długość: {sum(lengths) / len(lengths):.2f}")
    print(f"Maksymalna długość: {max(lengths)}")
    print(
        "Średnia aktywnych tokenów assistant: "
        f"{sum(active_counts) / len(active_counts):.2f}"
    )
    if too_long:
        for rid, length in too_long:
            print(f"ZA DŁUGI: {rid} ({length} tokenów)")
        raise SystemExit(1)
    print("Maskowanie etykiet: OK")
    print(f"Limit sekwencji: {max_length}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path,
        default=ROOT / "data" / "source" / "dataset.jsonl")
    parser.add_argument("--output-dir", type=Path,
        default=ROOT / "data" / "processed")
    parser.add_argument("--tokenizer", type=Path, default=None)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    records = load_jsonl(args.input)
    if not records:
        raise SystemExit("Dataset jest pusty.")
    validate_records(records)

    print("=== DATASET VALID ===")
    print(f"Liczba przykładów: {len(records)}")
    print("\nAGE DISTRIBUTION")
    for age, count in sorted(Counter(r["age"] for r in records).items()):
        print(f"Wiek {age}: {count}")
    print("\nCATEGORY DISTRIBUTION")
    for category, count in sorted(
        Counter(r["category"] for r in records).items()
    ):
        print(f"{category}: {count}")

    train, validation, test = split_records(records, args.seed)
    write_jsonl(args.output_dir / "train.jsonl", train)
    write_jsonl(args.output_dir / "validation.jsonl", validation)
    write_jsonl(args.output_dir / "test.jsonl", test)

    print("\n=== SPLIT ===")
    print(f"train: {len(train)}")
    print(f"validation: {len(validation)}")
    print(f"test: {len(test)}")

    if args.tokenizer:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(
            str(args.tokenizer), use_fast=True
        )
        inspect_tokenizer(
            records, tokenizer, load_system_prompts(), args.max_length
        )
    print("\nDATASET PREPARATION COMPLETED")


if __name__ == "__main__":
    main()
