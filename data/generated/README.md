# Generated conversations

Rozmowy wygenerowane na podstawie kart planu nie są automatycznie materiałem treningowym.

Pipeline:
- `generation_prompts.jsonl`: prompty wyeksportowane przez `scripts/export_generation_prompts.py`;
- `draft_conversations.jsonl`: propozycje dialogów z niezależnego generatora, przed recenzją.

Każdy rekord wymaga pochodzenia (provenance), statusu i recenzji. Nic nie jest zatwierdzane automatycznie. Przed promocją do `data/source` wymagane są kontrole merytoryczne, dopasowania do wieku, języka i bezpieczeństwa.

Nie zapisuj tutaj danych osobowych dzieci. Pliki JSONL w tym katalogu są ignorowane przez Git.
