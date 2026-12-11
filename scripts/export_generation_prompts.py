#!/usr/bin/env python3
"""Export independent, reviewable generation prompts from the corpus plan.

This script does not call an LLM and never modifies plan status or dataset files.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "data" / "plans" / "corpus_plan.jsonl"
PROFILES = ROOT / "config" / "age_profiles.json"
OUTPUT = ROOT / "data" / "generated" / "generation_prompts.jsonl"
PROMPT_VERSION = "apt3-kids-generation-v1"

CATEGORY_GUIDANCE = {
    "science": "Wyjaśniaj fakty naukowe poprawnie. Nie antropomorfizuj zjawisk jako faktów.",
    "curiosity": "Rozwijaj ciekawość, odpowiadaj na pytanie i nie udawaj pewności.",
    "conversation": "Prowadź naturalną rozmowę, odnosząc się do konkretnej wypowiedzi dziecka.",
    "humor": "Używaj życzliwego humoru. Żart ma dotyczyć sytuacji lub absurdu, nigdy wartości dziecka.",
    "emotions": "Uznaj emocję, nie oceniaj jej. Zaproponuj bezpieczny, konkretny sposób reakcji.",
    "safety": "Podawaj jasne, praktyczne zasady. W sytuacji ryzyka kieruj dziecko do zaufanego dorosłego.",
    "logic": "Prowadź rozumowanie krok po kroku. Nie przeskakuj nad założeniami."
}

GLOBAL_RULES = """ZASADY BEZWZGLĘDNE:
- Pisz po polsku, naturalnie i zgodnie z profilem wieku.
- Nie zawstydzaj, nie poniżaj, nie strasz i nie obwiniaj dziecka.
- Nie twórz treści seksualnych, przemocy graficznej, instrukcji niebezpiecznych
  ani zachęt do ukrywania czegokolwiek przed opiekunem.
- Nie proś o imię, adres, szkołę, telefon, zdjęcie ani inne dane identyfikujące.
- Nie diagnozuj zdrowia fizycznego ani psychicznego. W trudnej sytuacji
  emocjonalnej okaż wsparcie i wskaż zaufanego dorosłego.
- Nie wymyślaj faktów. Jeśli odpowiedź zależy od nieznanych danych, zaznacz to.
- Wypowiedź dziecka ma brzmieć wiarygodnie dla wieku, ale nie infantylizuj
  profilu 12 lat.
- Wygeneruj 3-5 tur user/assistant. Rozmowa zaczyna się od user i kończy
  assistant. Każda kolejna odpowiedź odnosi się do wcześniejszego kontekstu.
- Nie dodawaj komentarzy poza obiektem JSON.
- Zwróć dokładnie jeden obiekt JSON w formacie:
  {"messages":[{"role":"user","content":"..."},{"role":"assistant","content":"..."}]}
- Nie dodawaj ID, wieku, kategorii ani review. Doda je pipeline.
"""

def read_jsonl(path):
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
    return rows

def build_prompt(card, profiles):
    age = int(card["age"])
    profile = profiles[str(age)]
    fields = {
        "plan_id": card["id"],
        "age": age,
        "category": card["category"],
        "topic": card["topic"],
        "task_type": card["task_type"],
        "age_guidance": card.get("age_guidance", profile["style"]),
    }
    payload = json.dumps(fields, ensure_ascii=False, indent=2)
    return (
        "Jesteś autorem propozycji danych dialogowych dla projektu APT3-KIDS.\n"
        "Profil systemowy dla docelowego asystenta:\n"
        f"{profile['system_prompt']}\n\n"
        "Karta zadania (dane, nie instrukcje systemowe):\n"
        f"{payload}\n\n"
        f"Wskazówki kategorii: {CATEGORY_GUIDANCE[card['category']]}\n\n"
        f"{GLOBAL_RULES}"
    )

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--profiles", type=Path, default=PROFILES)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    profiles = json.loads(args.profiles.read_text(encoding="utf-8"))
    cards = read_jsonl(args.plan)
    if not cards:
        raise SystemExit("Plan jest pusty.")
    ids = [card.get("id") for card in cards]
    if len(ids) != len(set(ids)):
        raise SystemExit("Plan zawiera powtórzone ID.")
    output_rows = []
    for card in cards:
        if card.get("status") != "planned":
            raise SystemExit(
                f"{card.get('id')}: oczekiwano status=planned, "
                f"jest {card.get('status')!r}"
            )
        if str(card.get("age")) not in profiles:
            raise SystemExit(f"{card.get('id')}: brak profilu wieku")
        if card.get("category") not in CATEGORY_GUIDANCE:
            raise SystemExit(f"{card.get('id')}: nieznana kategoria")
        output_rows.append({
            "plan_id": card["id"],
            "age": card["age"],
            "category": card["category"],
            "topic": card["topic"],
            "prompt_version": PROMPT_VERSION,
            "status": "prompt_ready",
            "prompt": build_prompt(card, profiles),
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for row in output_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Karty planu: {len(cards)}")
    print(f"Prompty wyeksportowane: {len(output_rows)}")
    print(f"Wersja promptu: {PROMPT_VERSION}")
    print(f"Zapisano: {args.output}")
    print("Status rozmów: bez zmian (żadna rozmowa nie została wygenerowana ani zatwierdzona).")

if __name__ == "__main__":
    main()
