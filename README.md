# APT3 Post-Tuning

Projekt eksperymentalnego post-treningu modelu **Azurro/APT3-500M-Base** do prowadzenia naturalnych, bezpiecznych rozmów po polsku.

## Status

**Etap:** infrastruktura danych i przygotowanie SFT.  
**Model bazowy:** APT3-500M-Base, architektura LlamaForCausalLM.  
**Metoda początkowa:** LoRA, następnie ewentualne DPO po zebraniu preferencji.  
**Docelowe profile:** 3, 4, 5, 6 i 12 lat.

Repozytorium zawiera kod, konfiguracje, schematy i testy. Nie zawiera wag modelu ani środowiska uruchomieniowego.

## Założenia techniczne

- Bazowy checkpoint HF pozostaje niezmieniony.
- Trening odbywa się na wagach HF, nie na GGUF.
- Format dialogu jest jawnie serializowany przez projekt:
  `<|system|>`, `<|user|>`, `<|assistant|>`.
- Te znaczniki są tekstem tokenizowanym przez tokenizer modelu, nie nowymi tokenami specjalnymi.
- Ten sam formatter musi być używany w treningu i inferencji.
- Loss jest liczony dla treści odpowiedzi asystenta i tokenu EOS; system i wypowiedzi użytkownika są maskowane.
- Profile wieku są oddzielne. Nie tworzymy pięciu checkpointów tylko po to, by różnić długość zdań.
- Małe próbki demonstracyjne służą do testowania pipeline'u, nie do właściwego treningu.

## Struktura

- `config/` – profile wieku i parametry projektu.
- `schemas/` – kontrakty JSON dla danych i planów korpusu.
- `data/source/` – źródłowy, ręcznie zatwierdzany dataset.
- `data/plans/` – karty planowania korpusu.
- `data/generated/` – wygenerowane rozmowy przed akceptacją.
- `scripts/` – walidacja, planowanie i przygotowanie danych.
- `training/` – trening i ewaluacja.
- `tests/` – testy jednostkowe.
- `reports/` – raporty walidacji i benchmarków.
- `output/` – lokalne artefakty treningowe, ignorowane przez Git.

## Uruchomienie

Minimalne narzędzia planowania i walidacji używają standardowej biblioteki Pythona:

```bash
python scripts/build_corpus_plan.py
python scripts/prepare_dataset.py --input data/source/dataset.jsonl --output-dir data/processed
python -m unittest discover -s tests -v
```

Walidacja tokenizera wymaga zainstalowanych `transformers` oraz lokalnego katalogu modelu HF:

```bash
python scripts/prepare_dataset.py \
  --input data/source/dataset.jsonl \
  --output-dir data/processed \
  --tokenizer /path/to/apt3-hf \
  --max-length 512
```

## Bezpieczeństwo i jakość

To projekt dla odbiorców niepełnoletnich. Każda rozmowa musi przejść kontrolę:
- poprawności merytorycznej,
- dopasowania języka do wieku,
- naturalności języka polskiego,
- bezpieczeństwa,
- jakości humoru, jeśli występuje.

Automatyczna ocena modelu nie jest równoznaczna z zatwierdzeniem treści. Nie umieszczamy w datasetach danych osobowych dzieci.

## Wykluczenia z repozytorium

Nie commitujemy:
- `.safetensors`, `.gguf`, checkpointów ani adapterów,
- cache modeli i środowisk `venv`,
- plików swap,
- tokenów API, haseł ani sekretów,
- surowych danych osobowych.

Szczegóły w `.gitignore`.
