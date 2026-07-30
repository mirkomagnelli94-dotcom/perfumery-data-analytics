"""
STEP 3b - APPLY MAPPING
--------------------------
Input:  output/02_cleaned.csv
        output/03_mapping_response.json   ← JSON response received from Claude in chat
        output/03_ingredient_map.csv      ← accumulated mapping from previous sessions (optional)
Output: output/03_ingredient_map.csv      ← updated with new mappings
        output/03_normalized.csv          ← complete CSV with canonical_name

Run this after saving Claude's JSON response in output/03_mapping_response.json
"""

import csv
import json
import re
from pathlib import Path

INPUT_FILE    = Path("output/02_cleaned.csv")
RESPONSE_FILE = Path("output/03_mapping_response.json")
MAP_FILE      = Path("output/03_ingredient_map.csv")
OUTPUT_FILE   = Path("output/03_normalized.csv")


def load_json_response(path: Path) -> dict[str, str]:
    """
    Carica il JSON dalla risposta di Claude.
    Gestisce il caso in cui Claude abbia aggiunto backtick markdown.
    """
    raw = path.read_text(encoding="utf-8").strip()

    # Rimuovi eventuali ```json ... ```
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Il JSON non è un oggetto {chiave: valore}")
        return data
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[ERROR] Impossibile leggere il JSON: {e}")
        print(f"Controlla il file {path} — deve contenere solo il JSON, es:")
        print('  { "linalool": "linalool", "d-limonene": "limonene", ... }')
        return {}


def main():
    # Verifica input
    for f in [INPUT_FILE, RESPONSE_FILE]:
        if not f.exists():
            print(f"[ERROR] File non trovato: {f}")
            return

    # Carica mapping esistente
    existing_map: dict[str, str] = {}
    if MAP_FILE.exists():
        with MAP_FILE.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing_map[row["ingredient_clean"]] = row["canonical_name"]
        print(f"Mapping esistente caricato: {len(existing_map)} voci")

    # Carica nuova risposta da Claude
    new_mapping = load_json_response(RESPONSE_FILE)
    if not new_mapping:
        return
    print(f"Nuovi mapping da risposta Claude: {len(new_mapping)}")

    # Merge (il nuovo sovrascrive l'esistente in caso di conflitto)
    full_mapping = {**existing_map, **new_mapping}

    # Salva mapping aggiornato
    with MAP_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["ingredient_clean", "canonical_name"])
        writer.writeheader()
        for clean, canonical in sorted(full_mapping.items()):
            writer.writerow({"ingredient_clean": clean, "canonical_name": canonical})
    print(f"✓ Mapping aggiornato salvato: {MAP_FILE} ({len(full_mapping)} voci totali)")

    # Carica CSV pulito e applica mapping
    with INPUT_FILE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    fieldnames_out = list(rows[0].keys()) + ["canonical_name"]

    missing = []
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames_out)
        writer.writeheader()
        for row in rows:
            clean = row["ingredient_clean"]
            canonical = full_mapping.get(clean)
            if canonical is None:
                missing.append(clean)
                canonical = clean  # fallback: usa il nome pulito
            row["canonical_name"] = canonical
            writer.writerow(row)

    # Report
    unique_clean     = {r["ingredient_clean"] for r in rows}
    unique_canonical = {full_mapping.get(r["ingredient_clean"], r["ingredient_clean"]) for r in rows}
    changed = sum(
        1 for r in rows
        if full_mapping.get(r["ingredient_clean"], r["ingredient_clean"]) != r["ingredient_clean"]
    )

    print(f"\n✓ Normalizzazione applicata.")
    print(f"  Nomi puliti unici    : {len(unique_clean)}")
    print(f"  Nomi canonici unici  : {len(unique_canonical)}")
    print(f"  Righe modificate     : {changed}")
    print(f"  Sinonimi collassati  : {len(unique_clean) - len(unique_canonical)}")
    print(f"  Output               : {OUTPUT_FILE}")

    if missing:
        missing_unique = sorted(set(missing))
        print(f"\n  [WARN] {len(missing_unique)} nomi senza mapping — usato nome pulito come fallback:")
        for n in missing_unique[:10]:
            print(f"    '{n}'")
        if len(missing_unique) > 10:
            print(f"    ... e altri {len(missing_unique) - 10}")
        print(f"  → Riesegui 03a_export_names.py per mandarli a Claude")

    # Campione modifiche
    print(f"\n  Campione modifiche (prime 15):")
    seen = set()
    count = 0
    for r in rows:
        clean = r["ingredient_clean"]
        canonical = full_mapping.get(clean, clean)
        if clean != canonical and clean not in seen:
            seen.add(clean)
            print(f"    '{clean}' → '{canonical}'")
            count += 1
            if count >= 15:
                break


if __name__ == "__main__":
    main()
