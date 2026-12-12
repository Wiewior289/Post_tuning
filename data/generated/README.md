# Generated conversations

Rozmowy wygenerowane na podstawie kart planu nie są automatycznie materiałem treningowym.

Pipeline:
- \`generation_prompts.jsonl\`: prompty wyeksportowane przez \`scripts/export_generation_prompts.py\`;
- \`generation_results.jsonl\`: surowe odpowiedzi niezależnego generatora w formacie \`{"plan_id":"PLAN-0001","messages":[...]}\`;
- \`draft_conversations.jsonl\`: rekordy po imporcie, z metadanymi planu i pochodzenia, przed recenzją.

## Import

Przykład (uruchom z katalogu głównego repozytorium):

\`\`\`bash
python scripts/import_generated_conversations.py \\
  --input data/generated/generation_results.jsonl \\
  --plan data/plans/corpus_plan.jsonl \\
  --output data/generated/draft_conversations.jsonl \\
  --provider "OpenAI" \\
  --model "nazwa-modelu-generatora" \\
  --prompt-version "apt3-kids-generation-v1.1"
\`\`\`

Importer:
- wymaga dokładnego wrappera \`plan_id\` + \`messages\`, mapuje identyfikator na kartę planu;
- akceptuje 3-5 pełnych tur (naprzemienne pary user/assistant), z niepustą treścią;
- odrzuca nieznane/powtórzone \`plan_id\`, duplikaty dialogów, błędny JSON i niezgodną strukturę;
- nadaje stabilne ID \`KIDS-NNNN\` na podstawie numeru karty planu;
- dołącza wiek, kategorię i provenance; domyślnie zapisuje czas UTC, można podać \`--generated-at\`;
- zapisuje wyłącznie status \`generated\`, oceny recenzji \`null\` i \`approved=false\`;
- nie nadpisuje istniejącego pliku wyjściowego. W razie błędu nie zapisuje częściowego korpusu.

Import nie jest recenzją. Przed zatwierdzeniem człowiek musi sprawdzić poprawność faktów, dopasowanie do wieku, język, bezpieczeństwo i ewentualny humor. Automatyczny importer nie wykrywa wiarygodnie wszystkich danych osobowych ani treści identyfikujących. Dialogi wymagają ręcznego przeglądu pod tym kątem.

Nie zapisuj tutaj danych osobowych dzieci. Pliki JSONL w tym katalogu są ignorowane przez Git.
