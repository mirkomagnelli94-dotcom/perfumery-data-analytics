"""
STEP 1 - PARSER (Bi-Format Engine)
-------------------------------------------------
Input:  data/raw.txt
Output: output/01_parsed.csv

What it does:
  1. Reads the raw unstructured text file containing fragrance formulas.
  2. Detects and handles two different formatting layouts (legacy vs. columnar).
  3. Extracts metadata (formula name, source/references, notes).
  4. Parses ingredient raw names and amounts.
  5. Flushes parsed records into a clean structured CSV.
"""


import re
import csv
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
INPUT_FILE  = Path("data/raw.txt")
OUTPUT_FILE = Path("output/01_parsed.csv")
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# RegEx Formato Vecchio
INGREDIENT_MARKER = "For Fragrance Use"
TOTAL_PATTERN_VECCHIO = re.compile(r"^(\d+[\.,]\d+)\s+Total\s*$", re.IGNORECASE)
ING_PATTERN_VECCHIO   = re.compile(r"^(\d+[\.,]\d+)\s+(.+)$")

# RegEx Formato Nuovo
TOTAL_PATTERN_NUOVO   = re.compile(r"^total\s+(\d+[\.,]?\d*)\s*$", re.IGNORECASE)
# Intercetta: Quantità + Tab/Spazio + Percentuale + Tab/Spazio + Nome Ingrediente
ING_PATTERN_NUOVO     = re.compile(r"^(\d+[\.,]?\d*)\s+\d+[\.,]?\d*%\s+(.+)$")

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def parse_float(s: str) -> float:
    return float(s.replace(",", "."))

def classify_source(line: str) -> str:
    line_lower = line.lower()
    if line_lower.startswith("patent") or any(kw in line_lower for kw in ["edition", "ellis horwood", "pg.", "p.", "demo formula", "accord n°", "accord no"]):
        return line.strip()
    return ""

def classify_notes(line: str) -> str:
    line_lower = line.lower()
    if line_lower.startswith("application:") or line_lower.startswith("the addition"):
        return line.strip()
    return ""

# ---------------------------------------------------------------------------
# PARSER PRINCIPALE
# ---------------------------------------------------------------------------
def parse_raw_file(path: Path) -> list[dict]:
    rows = []
    formula_id = 0

    # Stato accumulo formula
    meta_lines = []
    current_ingredients = []
    formula_total = None
    
    # "vecchio" per blocco For Fragrance Use, "nuovo" per blocco a colonne, None se cerchiamo una nuova formula
    formato_corrente = None 

    def flush_formula():
        nonlocal formula_id
        if not current_ingredients:
            return

        formula_id += 1
        formula_name = meta_lines[0].strip() if meta_lines else f"Formula {formula_id}"
        formula_source = ""
        formula_notes_parts = []

        for line in meta_lines[1:]:
            src = classify_source(line)
            if src and not formula_source:
                formula_source = src
                continue
            note = classify_notes(line)
            if note:
                formula_notes_parts.append(note)

        formula_notes = " | ".join(formula_notes_parts)

        for amount, ingredient_raw in current_ingredients:
            rows.append({
                "formula_id":     formula_id,
                "formula_name":   formula_name,
                "formula_source": formula_source,
                "formula_notes":  formula_notes,
                "formula_total":  formula_total if formula_total is not None else "",
                "ingredient_raw": ingredient_raw,
                "amount":         amount,
            })

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # 1. RILEVAMENTO INIZIO FORMULA / FORMATO
        if formato_corrente is None:
            if stripped == INGREDIENT_MARKER:
                formato_corrente = "vecchio"
                current_ingredients = []
                formula_total = None
                continue
            
            # Se la riga corrisponde a un ingrediente del nuovo formato senza che sia iniziato un blocco,
            # significa che l'ultima riga salvata in meta_lines era in realtà il TITOLO della nuova formula.
            m_ing_nuovo = ING_PATTERN_NUOVO.match(stripped)
            if m_ing_nuovo:
                formato_corrente = "nuovo"
                # L'ultimo elemento estratto dai metadati diventa il nome della formula
                if meta_lines:
                    titolo = meta_lines[-1]
                    meta_lines = [titolo] 
                current_ingredients = [(parse_float(m_ing_nuovo.group(1)), m_ing_nuovo.group(2).strip())]
                continue

            # Altrimenti stiamo accumulando potenziali metadati/titoli
            meta_lines.append(stripped)
            continue

        # 2. ELABORAZIONE FORMATO VECCHIO
        if formato_corrente == "vecchio":
            m_total = TOTAL_PATTERN_VECCHIO.match(stripped)
            if m_total:
                formula_total = parse_float(m_total.group(1))
                flush_formula()
                # Reset
                formato_corrente = None
                meta_lines = []
                current_ingredients = []
                continue

            m_ing = ING_PATTERN_VECCHIO.match(stripped)
            if m_ing:
                current_ingredients.append((parse_float(m_ing.group(1)), m_ing.group(2).strip()))
            else:
                # Se incontra testo spurio mentre è nel vecchio formato, lo accumula come metadati preliminari del blocco successivo
                formato_corrente = None
                meta_lines = [stripped]
            continue

        # 3. ELABORAZIONE FORMATO NUOVO
        if formato_corrente == "nuovo":
            m_total_n = TOTAL_PATTERN_NUOVO.match(stripped)
            if m_total_n:
                formula_total = parse_float(m_total_n.group(1))
                flush_formula()
                # Reset
                formato_corrente = None
                meta_lines = []
                current_ingredients = []
                continue

            m_ing_n = ING_PATTERN_NUOVO.match(stripped)
            if m_ing_n:
                current_ingredients.append((parse_float(m_ing_n.group(1)), m_ing_n.group(2).strip()))
            continue

    # Flush finale di sicurezza
    if current_ingredients:
        flush_formula()

    return rows

# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    if not INPUT_FILE.exists():
        print(f"[ERROR] File non trovato: {INPUT_FILE}")
        return

    print(f"Parsing di {INPUT_FILE} con engine bi-formato...")
    rows = parse_raw_file(INPUT_FILE)

    if not rows:
        print("[ERROR] Nessun dato estratto. Controlla il file.")
        return

    fieldnames = ["formula_id", "formula_name", "formula_source", "formula_notes", "formula_total", "ingredient_raw", "amount"]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    formula_ids = {r["formula_id"] for r in rows}
    print(f"\n✓ Parsing completato con successo!")
    print(f"  Formule totali trovate : {len(formula_ids)} (Dovrebbero essere circa 500)")
    print(f"  Righe di ingredienti   : {len(rows)}")
    print(f"  Output generato        : {OUTPUT_FILE}")

if __name__ == "__main__":
    main()