"""
STEP 3a - EXPORT NAMES FOR MANUAL NORMALIZATION
--------------------------------------------------
Input:   output/02_cleaned.csv
Output:  output/03_names_to_normalize.txt   ← paste this to Claude
         output/03_ingredient_map.csv       ← if it already exists, already mapped names are skipped

Workflow:
  1. Run this script
  2. Open output/03_names_to_normalize.txt
  3. Copy the content and send it to Claude in chat
  4. Claude responds with a JSON  { "cleaned_name": "canonical_name", ... }
  5. Save that response in output/03_mapping_response.json
  6. Run 03b_apply_mapping.py
"""

import csv
from pathlib import Path

INPUT_FILE   = Path("output/02_cleaned.csv")
NAMES_FILE   = Path("output/03_names_to_normalize.txt")
MAP_FILE     = Path("output/03_ingredient_map.csv")

def main():
    if not INPUT_FILE.exists():
        print(f"[ERROR] File non trovato: {INPUT_FILE}")
        print("Esegui prima 02_cleaner.py")
        return

    with INPUT_FILE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    all_names = sorted({r["ingredient_clean"] for r in rows if r["ingredient_clean"]})
    print(f"Nomi puliti unici trovati nel CSV: {len(all_names)}")

    # Carica mapping già esistente per saltare i già fatti
    existing_map: dict[str, str] = {}
    if MAP_FILE.exists():
        with MAP_FILE.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing_map[row["ingredient_clean"]] = row["canonical_name"]
        print(f"Mapping esistente: {len(existing_map)} voci — questi verranno saltati")

    # Solo i nomi non ancora mappati
    new_names = [n for n in all_names if n not in existing_map]
    print(f"Nomi nuovi da esportare effettivamente: {len(new_names)}")

    if not new_names:
        print("Nessun nome nuovo. Puoi procedere direttamente con 03b_apply_mapping.py")
        return

    # Trasforma la lista in stringa (un nome per riga con trattino) per evitare i bug di json.dumps
    names_formatted = "\n".join(f'  "{name}"' for name in new_names)

    # Costruisci il prompt text
    prompt_text = f"""Sei un chimico esperto in profumeria.
Ho una lista di {len(new_names)} nomi di materie prime estratti da formule di profumeria.
Devo normalizzarli in nomi canonici standard.

Regole:
- Rispondi SOLO con un oggetto JSON valido, niente altro (niente markdown, niente spiegazioni)
- Chiave = nome originale (esattamente come scritto), Valore = nome canonico
- Nome canonico: minuscolo, inglese, nome standard industria/IFRA
- Unisci sinonimi: "dextro-limonene" e "d-limonene" diventano entrambi "limonene"
- Rimuovi: origini geografiche (haiti, java, virginia...), gradi purezza standalone (950, 980, 70, 95...), "pure", "natural", "synthetic", "replacer", "imitation", "cp"
- Mantieni: prefissi stereochinici (alpha-, beta-, cis-, trans-, laevo-...), "absolute", "resinoid", "oil", "essence" quando distinguono il tipo
- Se incerto, tieni il nome pulito com'è

Lista nomi:
[\n{names_formatted}\n]
"""

    # Scrittura forzata in UTF-8 per gestire ogni carattere strano
    NAMES_FILE.write_text(prompt_text, encoding="utf-8")

    print(f"\n✓ Prompt salvato con successo in: {NAMES_FILE}")
    print(f"Controlla il file, ora devi vedere tutte le lettere dalla A alla Z.")


if __name__ == "__main__":
    main()