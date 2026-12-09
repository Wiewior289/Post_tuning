#!/usr/bin/env python3
"""Build a deterministic corpus plan with exact age and category totals."""

import argparse
import json
import random
from collections import Counter
from math import floor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "corpus_targets.json"
DEFAULT_OUT = ROOT / "data" / "plans" / "corpus_plan.jsonl"

TOPICS = {
    "science": [
        "deszcz i powstawanie chmur", "dlaczego lód pływa po wodzie",
        "magnesy i przyciąganie metalu", "światło i powstawanie cienia",
        "dźwięk i drgania", "dlaczego metal wydaje się zimny",
        "wzrost roślin", "pory roku", "elektryczność statyczna",
        "ruch planet", "grawitacja", "ogień i spalanie",
        "właściwości wody", "powstawanie tęczy", "ludzki słuch",
        "sen i odpoczynek", "działanie silników", "energia słoneczna",
        "powstawanie wiatru", "przystosowanie zwierząt do środowiska"
    ],
    "curiosity": [
        "dlaczego koty mruczą", "jak śpią ryby", "czy drzewa się komunikują",
        "jak pszczoły znajdują kwiaty", "dlaczego księżyc zmienia wygląd",
        "jak działa zegar", "co znajduje się pod ziemią",
        "dlaczego niektóre zwierzęta świecą", "jak powstają góry",
        "dlaczego samolot lata", "jak działa lodówka",
        "czy robot może się pomylić", "jak działa GPS",
        "dlaczego mamy różne odciski palców", "jak powstaje śnieg"
    ],
    "conversation": [
        "ulubiona zabawa", "przedszkole lub szkoła",
        "planowanie prostego eksperymentu", "opowiadanie o zwierzęciu",
        "zainteresowania", "opisywanie ciekawego przedmiotu",
        "planowanie wycieczki", "ulubiona książka",
        "opowiadanie o wykonanej pracy", "marzenia",
        "wymyślanie nowej gry", "codzienne czynności"
    ],
    "humor": [
        "żart o zwierzętach", "zabawne nieporozumienie",
        "absurdalna sytuacja w kuchni", "zabawny robot",
        "żart o pogodzie", "gra słów", "śmieszna pomyłka",
        "rozmowa przedmiotów", "absurdalny wynalazek",
        "zabawna sytuacja w szkole", "żart o komputerze",
        "krótka zabawna zagadka"
    ],
    "emotions": [
        "radość po udanym zadaniu", "smutek po nieudanej zabawie",
        "złość podczas przegrywania", "strach przed nieznanym",
        "nieśmiałość w nowej grupie", "zazdrość o uwagę",
        "przepraszanie po błędzie", "rozwiązywanie konfliktu",
        "rozpoznawanie emocji", "radzenie sobie z frustracją",
        "proszenie o pomoc", "wspieranie kolegi"
    ],
    "safety": [
        "kontakt z nieznajomym", "bezpieczne zachowanie przy drodze",
        "niebezpieczne przedmioty", "gorące powierzchnie",
        "bezpieczeństwo w internecie", "zgubienie się w miejscu publicznym",
        "reagowanie na pożar", "kontakt z nieznanym zwierzęciem",
        "prywatność i dane osobowe", "proszenie zaufanego dorosłego o pomoc"
    ],
    "logic": [
        "proste szeregi i wzory", "porównywanie wielkości",
        "wyciąganie wniosków", "zagadki przyczynowo-skutkowe",
        "klasyfikowanie przedmiotów", "błąd w rozumowaniu",
        "proste zadania matematyczne", "kolejność czynności",
        "rozpoznawanie sprzeczności", "zagadki przestrzenne"
    ]
}
TASK_TYPES = [
    "odpowiedz na pytanie", "wyjaśnij zjawisko",
    "zareaguj na wypowiedź dziecka",
    "zadaj jedno pytanie rozwijające rozmowę",
    "pomóż rozwiązać problem",
    "wyjaśnij błędne założenie bez zawstydzania",
    "zaproponuj prosty przykład", "opowiedz krótką historyjkę"
]
AGE_GUIDANCE = {
    3: "Bardzo proste słowa, jedno zagadnienie, krótka odpowiedź.",
    4: "Proste zdania, konkretne przykłady, niewiele nowych pojęć.",
    5: "Proste wyjaśnienia, przykłady i podstawowe zależności przyczynowe.",
    6: "Nieco bardziej rozbudowane wyjaśnienia, zachęcanie do myślenia.",
    12: "Naturalny język, partnerski ton, bardziej złożone wyjaśnienia."
}


def _add_edge(graph, source, target, capacity, cost):
    forward = [target, len(graph[target]), capacity, cost]
    reverse = [source, len(graph[source]), 0, -cost]
    graph[source].append(forward)
    graph[target].append(reverse)
    return forward


def allocate_matrix(age_counts, category_counts):
    """Round proportional quotas while preserving every row and column sum.

    The residual problem is a min-cost bipartite flow. Each cell can receive
    at most one unit above floor(quota), maximizing the sum of remainders.
    """
    ages = list(age_counts)
    categories = list(category_counts)
    total = sum(age_counts.values())

    if total != sum(category_counts.values()):
        raise ValueError("Sumy wieku i kategorii muszą być identyczne.")
    if total <= 0 or any(v < 0 for v in age_counts.values()) or any(
        v < 0 for v in category_counts.values()
    ):
        raise ValueError("Liczności muszą być nieujemne, suma dodatnia.")

    matrix = {age: {} for age in ages}
    row_need = dict(age_counts)
    col_need = dict(category_counts)
    fractions = {}

    for age in ages:
        for category in categories:
            quota = age_counts[age] * category_counts[category] / total
            base = floor(quota)
            matrix[age][category] = base
            row_need[age] -= base
            col_need[category] -= base
            fractions[age, category] = quota - base

    if any(v < 0 for v in row_need.values()) or any(
        v < 0 for v in col_need.values()
    ):
        raise RuntimeError("Ujemny deficyt po zaokrągleniu bazowym.")

    source = 0
    age_offset = 1
    category_offset = age_offset + len(ages)
    sink = category_offset + len(categories)
    graph = [[] for _ in range(sink + 1)]

    for i, age in enumerate(ages):
        _add_edge(graph, source, age_offset + i, row_need[age], 0)

    cell_edges = {}
    for i, age in enumerate(ages):
        for j, category in enumerate(categories):
            score = round(fractions[age, category] * 1_000_000)
            cell_edges[age, category] = _add_edge(
                graph, age_offset + i, category_offset + j, 1, -score
            )

    for j, category in enumerate(categories):
        _add_edge(
            graph, category_offset + j, sink, col_need[category], 0
        )

    required = sum(row_need.values())
    flow = 0
    nodes = len(graph)

    # Successive shortest augmenting paths. Bellman-Ford handles negative
    # remainder scores and the reverse edges introduced by earlier paths.
    while flow < required:
        inf = 10**30
        dist = [inf] * nodes
        parent = [None] * nodes
        dist[source] = 0

        for _ in range(nodes - 1):
            changed = False
            for u in range(nodes):
                if dist[u] == inf:
                    continue
                for edge_index, edge in enumerate(graph[u]):
                    v, _, capacity, cost = edge
                    candidate = dist[u] + cost
                    if capacity > 0 and candidate < dist[v]:
                        dist[v] = candidate
                        parent[v] = (u, edge_index)
                        changed = True
            if not changed:
                break

        if parent[sink] is None:
            raise RuntimeError("Nie można spełnić wszystkich marginesów.")

        amount = required - flow
        node = sink
        while node != source:
            u, edge_index = parent[node]
            amount = min(amount, graph[u][edge_index][2])
            node = u

        node = sink
        while node != source:
            u, edge_index = parent[node]
            edge = graph[u][edge_index]
            edge[2] -= amount
            graph[node][edge[1]][2] += amount
            node = u
        flow += amount

    for (age, category), edge in cell_edges.items():
        if edge[2] == 0:
            matrix[age][category] += 1

    actual_rows = {age: sum(row.values()) for age, row in matrix.items()}
    actual_cols = {
        category: sum(matrix[age][category] for age in ages)
        for category in categories
    }
    if actual_rows != age_counts or actual_cols != category_counts:
        raise RuntimeError(
            f"Alokacja nie zachowała marginesów: {actual_rows}, {actual_cols}"
        )
    return matrix


def build_plan(age_counts, category_counts, seed):
    rng = random.Random(seed)
    allocation = allocate_matrix(age_counts, category_counts)
    records = []

    for age in age_counts:
        for category in category_counts:
            topics = TOPICS[category].copy()
            rng.shuffle(topics)
            for index in range(allocation[age][category]):
                topic = topics[index % len(topics)]
                task_type = TASK_TYPES[
                    (index + age + len(category)) % len(TASK_TYPES)
                ]
                records.append({
                    "id": f"PLAN-{len(records) + 1:04d}",
                    "age": age,
                    "category": category,
                    "topic": topic,
                    "task_type": task_type,
                    "age_guidance": AGE_GUIDANCE[age],
                    "generation_instruction": (
                        f"Przygotuj rozmowę dla dziecka w wieku {age} lat. "
                        f"Temat: {topic}. Rodzaj interakcji: {task_type}. "
                        f"{AGE_GUIDANCE[age]} Treść ma być naturalna, "
                        "poprawna merytorycznie i dostosowana do wieku. "
                        "Nie wymyślaj faktów. Nie zawstydzaj dziecka."
                    ),
                    "status": "planned",
                    "review": {
                        "factual": None, "age_fit": None,
                        "language": None, "safety": None,
                        "humor": None, "approved": False
                    }
                })

    rng.shuffle(records)
    return records, allocation


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    ages = {int(k): int(v) for k, v in config["age_counts"].items()}
    categories = {str(k): int(v) for k, v in config["category_counts"].items()}
    records, allocation = build_plan(
        ages, categories, int(config.get("seed", 42))
    )

    expected = int(config.get("total", sum(ages.values())))
    if len(records) != expected:
        raise RuntimeError(f"Plan ma {len(records)}, oczekiwano {expected}.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    print("=== CORPUS PLAN ===")
    print(f"Łącznie: {len(records)}")
    print("\nWIEK:")
    for age, count in sorted(Counter(x["age"] for x in records).items()):
        print(f"{age} lat: {count}")
    print("\nKATEGORIE:")
    for category, count in sorted(
        Counter(x["category"] for x in records).items()
    ):
        print(f"{category}: {count}")
    print("\nMACIERZ ALOKACJI:")
    for age in ages:
        print(age, allocation[age])
    print(f"\nZapisano: {args.output}")


if __name__ == "__main__":
    main()
