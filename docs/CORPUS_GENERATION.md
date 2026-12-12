# Generowanie korpusu APT3-KIDS

## Rozdzielenie planowania, generowania i akceptacji

Pipeline ma trzy odrębne artefakty:

1. `data/plans/corpus_plan.jsonl`: karta zadania, bez treści rozmowy.
2. `data/generated/generation_prompts.jsonl`: prompt dla niezależnego generatora.
3. `data/generated/draft_conversations.jsonl`: propozycje dialogów do ręcznej kontroli.

APT3-500M-Base nie jest używany do generowania korpusu. To model bazowy przed SFT, a więc nie zakładamy, że potrafi stabilnie realizować format dialogowy. Eksport promptów nie wymaga żadnego API ani klucza.

## Eksport promptów

```bash
python scripts/build_corpus_plan.py
python scripts/export_generation_prompts.py
```

Własne ścieżki można przekazać przez `--plan`, `--profiles` i `--output`.

Każdy wiersz JSONL zawiera `plan_id`, wiek, kategorię, wersję promptu, status `prompt_ready` i prompt. Eksporter:
- nie wywołuje zewnętrznego modelu,
- nie tworzy fikcyjnych rozmów,
- nie zmienia statusu karty planu,
- odmawia pracy na karcie, która nie ma statusu `planned`.

Prompty można przekazać niezależnemu generatorowi. Wynik należy zapisać osobno jako JSONL, jeden obiekt na linię, z polem `messages`. Nie kopiować odpowiedzi generatora bezpośrednio do zbioru treningowego.

## Pochodzenie i recenzja

Każdy rekord przeznaczony do zatwierdzenia musi zawierać:
- `source`: opis źródła, bez danych osobowych,
- `provenance.plan_id`: ID karty planu,
- `provenance.method`: np. `external_llm` albo `human_authored`,
- `provenance.provider` i `provenance.model`: nazwa generatora; dla pracy ręcznej użyć `human`,
- `provenance.prompt_version`,
- `provenance.generated_at`: data ISO 8601 lub null dla pracy ręcznej,
- `status`: `generated`, `reviewed`, `approved` albo `rejected`,
- `review`: oceny factual, age_fit, language, safety, humor oraz approved.

Status `approved` i `review.approved=true` muszą być ustawione dopiero po recenzji. Ocena 2 oznacza zaliczenie kryterium. Humor może mieć null, jeśli rozmowa nie zawiera humoru. W przypadku kategorii humor humor musi otrzymać ocenę 2.

## Kontrola przed treningiem

```bash
python scripts/validate_corpus.py data/source/dataset.jsonl
```

Walidator sprawdza metadane, strukturę dialogu, pochodzenie, recenzję, status, unikalne ID i duplikaty. To walidacja strukturalna, nie automatyczna ocena prawdziwości ani bezpieczeństwa semantycznego. Każdy dialog nadal wymaga ludzkiego przeglądu.

## Prywatność

Nie zapisujemy imion, nazwisk, szkół, adresów, kontaktów, zdjęć ani innych danych pozwalających zidentyfikować dzieci. Nie commitujemy surowych wypowiedzi dzieci do publicznego repozytorium. Przykładowe i testowe dane muszą być syntetyczne.
