"""
STEP 4 - EXPORT TO RELATIONAL FORMAT (CSV)
--------------------------------------------
Input:  output/03_normalized.csv
Output: output/formulas.csv
        output/ingredients.csv
        output/formula_ingredients.csv

Creates the final relational structure by separating formula metadata,
the master list of unique normalized ingredients, and the junction table.
"""

import pandas as pd
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

INPUT_FILE          = Path("output/03_normalized.csv")
FORMULAS_OUT        = Path("output/formulas.csv")
INGREDIENTS_OUT     = Path("output/ingredients.csv")
FORMULA_ING_OUT     = Path("output/formula_ingredients.csv")

def run_export():
    if not INPUT_FILE.exists():
        print(f"[ERROR] File non trovato: {INPUT_FILE}")
        print("Esegui prima lo step 03b_apply_mapping.py")
        return

    print('Esportazione file finali in /output...')
    
    # Carica il dataset completo normalizzato
    df = pd.read_csv(INPUT_FILE)

    # -----------------------------------------------------------------------
    # 1. TABELLA: FORMULAS
    # -----------------------------------------------------------------------
    # Raggruppa per formula_id e prendi i metadati unici
    formulas_df = df[[
        "formula_id", "formula_name", "formula_source", 
        "formula_notes", "formula_total"
    ]].drop_duplicates(subset=["formula_id"]).reset_index(drop=True)
    
    # -----------------------------------------------------------------------
    # 2. TABELLA: INGREDIENTS (Master Table)
    # -----------------------------------------------------------------------
    # Isola i nomi canonici unici e assegna un ID progressivo (ingredient_id)
    # Teniamo anche l'ultimo 'ingredient_clean' associato per riferimento
    ingredients_df = df[["canonical_name", "ingredient_clean"]].drop_duplicates(subset=["canonical_name"]).copy()
    ingredients_df = ingredients_df.sort_values(by="canonical_name").reset_index(drop=True)
    ingredients_df.insert(0, "ingredient_id", ingredients_df.index + 1)

    # -----------------------------------------------------------------------
    # 3. TABELLA: FORMULA_INGREDIENTS (Many-to-Many)
    # -----------------------------------------------------------------------
    # Mappa gli ingredienti inserendo l'ingredient_id tramite una join
    mapping_df = df.merge(ingredients_df[["ingredient_id", "canonical_name"]], on="canonical_name", how="left")
    
    formula_ingredients_df = mapping_df[[
        "formula_id", "ingredient_id", "ingredient_raw", 
        "amount", "dilution_pct", "real_amount", "percentage_in_formula"
    ]].copy()
    
    # Genera una Primary Key autoincrementale per la tabella di legame
    formula_ingredients_df.insert(0, "id", formula_ingredients_df.index + 1)

    # -----------------------------------------------------------------------
    # SALVATAGGIO FILE CSV
    # -----------------------------------------------------------------------
    formulas_df.to_csv(FORMULAS_OUT, index=False, encoding="utf-8")
    ingredients_df.to_csv(INGREDIENTS_OUT, index=False, encoding="utf-8")
    formula_ingredients_df.to_csv(FORMULA_ING_OUT, index=False, encoding="utf-8")

    print(f"\n✓ Esportazione completata con successo!")
    print(f"  Formulas            : {FORMULAS_OUT} ({len(formulas_df)} righe)")
    print(f"  Ingredients         : {INGREDIENTS_OUT} ({len(ingredients_df)} voci uniche)")
    print(f"  Formula Ingredients : {FORMULA_ING_OUT} ({len(formula_ingredients_df)} righe di legame)")

if __name__ == '__main__':
    run_export()