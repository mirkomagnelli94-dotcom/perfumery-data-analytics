"""
STEP 2 - CLEANER (Updated with Normalization)
-------------------------------------------------
Input:  output/01_parsed.csv
Output: output/02_cleaned.csv

What it does:
  1. Extracts dilution from raw name       (e.g. "eugenol 10%" → name="eugenol", dilution=10.0)
  2. Removes supplier from name            (e.g. "linalool (IFF)" → "linalool")
  3. Removes trademark symbols             (® ™ °)
  4. Normalizes casing and whitespace      (all lowercase, strip spaces)
  5. Chemically normalizes the name        (e.g. "linalol" → "linalool", "phenyl ethyl alc" → "phenethyl alcohol")
  6. Calculates real_amount                (amount * dilution_pct / 100)
  7. Calculates percentage_in_formula      (amount / formula_total * 100)
"""

import re
import csv
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

INPUT_FILE  = Path("output/01_parsed.csv")
OUTPUT_FILE = Path("output/02_cleaned.csv")

# ---------------------------------------------------------------------------
# DIZIONARIO DI NORMALIZZAZIONE LOCALE (Mappature certe)
# ---------------------------------------------------------------------------
CHEMICAL_MAPPING = {
    "linalol": "linalool",
    "phenyl ethyl alc": "phenethyl alcohol",
    "phenyl ethyl alcohol": "phenethyl alcohol",
    "pea": "phenethyl alcohol",
    "vertofix": "vertofix coeur",
    "iso e super": "iso e super",
    # Aggiungi qui gli altri casi frequenti riscontrati nei tuoi test
}

# ---------------------------------------------------------------------------
# PATTERN per estrazione diluizione
# ---------------------------------------------------------------------------

DILUTION_PATTERN = re.compile(
    r"\s+(\d+(?:[.,]\d+)?)\s*%(?:\s*\w+)*",
    re.IGNORECASE,
)

KNOWN_CARRIER_SUFFIXES = re.compile(
    r"\s+(\d+(?:[.,]\d+)?)\s+(?:ipm|dpg|tec|bb|tpg|castor oil)\s*$",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# PATTERN per rimozione fornitore e junk
# ---------------------------------------------------------------------------

SUPPLIER_PARENS = re.compile(r"\s*\([A-Z][a-zA-Z\s]+\)\s*$")

SUPPLIER_WORDS = re.compile(
    r"\b(givaudan|firmenich|iff|bedoukian|symrise|basf|dsm|ias|sab|sa)\b",
    re.IGNORECASE,
)

TRADEMARK_SYMBOLS = re.compile(r"[®™°]")
TRAILING_JUNK = re.compile(r"[\s\-/,]+$")

# ---------------------------------------------------------------------------
# PIPELINE DI PULIZIA E NORMALIZZAZIONE
# ---------------------------------------------------------------------------

def extract_dilution(name: str) -> tuple[str, float]:
    """Cerca una percentuale di diluizione nel nome."""
    m = DILUTION_PATTERN.search(name)
    if m:
        dilution = float(m.group(1).replace(",", "."))
        name_clean = name[:m.start()] + name[m.end():]
        return name_clean.strip(), dilution

    m2 = KNOWN_CARRIER_SUFFIXES.search(name)
    if m2:
        dilution = float(m2.group(1).replace(",", "."))
        name_clean = name[:m2.start()]
        return name_clean.strip(), dilution

    return name, 100.0


def remove_supplier(name: str) -> str:
    """Rimuove riferimenti a fornitori dal nome."""
    name = SUPPLIER_PARENS.sub("", name)
    name = SUPPLIER_WORDS.sub("", name)
    return name.strip()


def clean_name(raw: str) -> str:
    """Pipeline standard di pulizia testo (rimozione junk e formattazione)."""
    name = raw
    name = TRADEMARK_SYMBOLS.sub("", name)
    name = remove_supplier(name)
    name = name.lower()
    name = re.sub(r"\s+", " ", name)
    name = TRAILING_JUNK.sub("", name)
    return name.strip()


def normalize_chemical_name(clean_name: str) -> str:
    """
    Prende il nome pulito e applica la normalizzazione chimica.
    Controlla prima il dizionario locale, poi (opzionale) chiama l'LLM.
    """
    # 1. Controllo nel dizionario locale (veloce e deterministico)
    if clean_name in CHEMICAL_MAPPING:
        return CHEMICAL_MAPPING[clean_name]
    
    # 2. Qui puoi inserire la chiamata al tuo sistema LLM se il nome non è nel dizionario
    # per ora restituisce il clean_name se non trova match
    return clean_name


def process_row(row: dict) -> dict:
    raw = row["ingredient_raw"]

    # Step 1: estrai diluizione
    name_no_dilution, dilution_pct = extract_dilution(raw)

    # Step 2: pulisci il testo del nome
    ingredient_clean_text = clean_name(name_no_dilution)

    # Step 2.5: Normalizzazione Chimica (Nuovo)
    ingredient_clean = normalize_chemical_name(ingredient_clean_text)

    # Step 3: calcola real_amount
    try:
        amount = float(row["amount"])
    except (ValueError, TypeError):
        amount = 0.0

    real_amount = round(amount * dilution_pct / 100, 6)

    # Step 4: percentuale in formula
    try:
        formula_total = float(row["formula_total"])
        percentage_in_formula = round(amount / formula_total * 100, 4) if formula_total else ""
    except (ValueError, TypeError):
        percentage_in_formula = ""

    return {
        "formula_id":           row["formula_id"],
        "formula_name":         row["formula_name"],
        "formula_source":       row["formula_source"],
        "formula_notes":        row["formula_notes"],
        "formula_total":        row["formula_total"],
        "ingredient_raw":       raw,
        "ingredient_clean":     ingredient_clean,  # Ora contiene il nome normalizzato
        "amount":               amount,
        "dilution_pct":         dilution_pct,
        "real_amount":          real_amount,
        "percentage_in_formula": percentage_in_formula,
    }

# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    if not INPUT_FILE.exists():
        print(f"[ERROR] File non trovato: {INPUT_FILE}")
        print("Esegui prima 01_parser.py")
        return

    with INPUT_FILE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"Cleaning e Normalizzazione di {len(rows)} righe ...")

    cleaned = [process_row(r) for r in rows]

    fieldnames = [
        "formula_id", "formula_name", "formula_source", "formula_notes",
        "formula_total", "ingredient_raw", "ingredient_clean",
        "amount", "dilution_pct", "real_amount", "percentage_in_formula",
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned)

    # Report di qualità
    diluted = [r for r in cleaned if float(r["dilution_pct"]) < 100.0]
    unique_clean = {r["ingredient_clean"] for r in cleaned}
    unique_raw   = {r["ingredient_raw"]   for r in cleaned}

    print(f"\n✓ Processo completato.")
    print(f"  Righe processate          : {len(cleaned)}")
    print(f"  Ingredienti con diluizione: {len(diluted)}")
    print(f"  Nomi grezzi unici         : {len(unique_raw)}")
    print(f"  Nomi normalizzati unici   : {len(unique_clean)}")
    print(f"  Output                    : {OUTPUT_FILE}")

    if diluted:
        print(f"\n  Campione diluizioni estratte (prime 10):")
        seen = set()
        count = 0
        for r in diluted:
            key = r["ingredient_raw"]
            if key not in seen:
                seen.add(key)
                print(f"    '{r['ingredient_raw']}' → '{r['ingredient_clean']}' @ {r['dilution_pct']}%")
                count += 1
                if count >= 10:
                    break

    short = [r for r in cleaned if len(r["ingredient_clean"]) < 3]
    if short:
        print(f"\n  [WARN] {len(short)} nomi normalizzati molto corti (< 3 caratteri) — controlla:")
        for r in short[:5]:
            print(f"    formula {r['formula_id']}: '{r['ingredient_raw']}' → '{r['ingredient_clean']}'")


if __name__ == "__main__":
    main()