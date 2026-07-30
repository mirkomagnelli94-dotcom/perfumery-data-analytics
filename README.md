# Perfumery Data Analytics — Olfactory Analysis of a Fragrance Formula Database

## Overview

A personal data engineering and analytics project applied to perfumery: collection, cleaning, normalization, and olfactory classification of a database of **1,263 raw materials** and **471 fragrance formulas** (415 of which are fine-fragrance/personal-use compositions, after filtering out industrial formulas such as detergents and soaps). The project culminates in an interactive Power BI dashboard for exploring usage patterns, ingredient affinities, and the olfactory composition of formulas.

**Stack**: Python (data collection and cleaning) · PostgreSQL (data modeling and analytical views) · Power BI (dashboard and visualization) · AI-assisted workflow (Claude, Gemini) for chemical name normalization, olfactory classification, and iterative query debugging.

---

## Quick Start

Requirements: Python 3.11+, PostgreSQL (local instance is fine, e.g. via pgAdmin), Power BI Desktop (optional, only needed to open the dashboard).

```bash
pip install -r requirements.txt
```

Pipeline order:

1. Run `python/01_parser.py` → `02_cleaner.py` → `03a_export_names.py` → (LLM normalization step, manual) → `03b_apply_mapping.py` → `04_export.py`. Each step reads the output of the previous one; see Section 1 for what each script does.
2. Create the schema in PostgreSQL by running `sql/schema/create_tables.sql`.
3. Import the resulting CSVs (`formulas.csv`, `ingredients.csv`, `formula_ingredients.csv`) into the corresponding tables — this project used pgAdmin's import feature; there is no automated loader script.
4. Run the view scripts in `sql/views/` to create the analytical views used by the dashboard.
5. Open the Power BI file and point it at your local PostgreSQL instance to explore the dashboard described in Section 6.

**Note on data**: the full raw dataset and generated CSVs are not included in this repo. `data/sample_raw_excerpt.txt` is a representative excerpt showing the source format the parser was built for — enough to understand the pipeline, not to reproduce the full dataset end-to-end.

---

## 1. Data Collection and Cleaning (Python)

The source formulas came from a public reference site that displayed them in plain text, without export functionality. Raw data was collected manually (copy-paste) into a single text file, then processed through a four-step Python pipeline:

| Step | Script | Purpose |
|---|---|---|
| 1 | `01_parser.py` | Parses the raw text file, handling **two distinct source formats** (different separators, decimal notation, and layout) present in the same document. Extracts formula metadata (name, patent/source reference, notes) and ingredient lines (quantity + raw name). |
| 2 | `02_cleaner.py` | Extracts embedded dilution percentages from ingredient names (e.g. `"eugenol 10%"` → name `eugenol`, dilution `10.0`), strips supplier references and registered-trademark symbols, lowercases and normalizes whitespace, and computes `real_amount` (quantity × dilution) and `percentage_in_formula`. |
| 3 | `03a_export_names.py` / `03b_apply_mapping.py` | **Human-in-the-loop chemical normalization**: unique cleaned names are exported as a prompt, submitted to an LLM (acting as a perfumery chemist) to collapse synonyms into IFRA-standard canonical names (e.g. `d-limonene` and `dextro-limonene` → `limonene`), and the resulting mapping is reviewed before being applied back to the dataset. This step was deliberately kept human-supervised rather than fully automated, given the ambiguity of chemical nomenclature in raw industry text. |
| 4 | `04_export.py` | Splits the normalized dataset into the final relational structure: `formulas.csv`, `ingredients.csv` (deduplicated master list), and `formula_ingredients.csv` (many-to-many bridge table). |

**Notable parsing challenges solved**: two structurally different formula layouts interleaved in the same source file; mixed decimal notation (period vs. comma); navigation/boilerplate text (patent numbers, site footers) embedded between formulas; supplier trade names and dilution carriers (IPM, DPG) mixed into ingredient names.

## 2. Data Model (PostgreSQL)

![ER Diagram](docs/images/er_diagram.png)

| Table | Content |
|---|---|
| `formulas` | Formula metadata, including an `is_personal_fragrance` flag distinguishing fine-fragrance compositions from industrial ones (detergents, soaps, fabric softeners) present in the source material |
| `ingredients` | Deduplicated raw-material master list (1,263 entries), enriched with `intensity_factor`, up to three olfactory families (`fam1_id`/`fam2_id`/`fam3_id` with percentages), and `is_bulking` / `is_solvent` flags |
| `formula_ingredients` | Bridge table linking formulas to ingredients with quantity, dilution, and computed real amount |
| `categories` | The 13 olfactory families used for classification, each with a `weight_factor` (see Section 4) |
| `volatilities` | Reference table for ingredient volatility tiers |

## 3. Olfactory Enrichment

The raw dataset carried no information about the olfactory character of each raw material. With AI assistance, each ingredient was enriched with:

- **`intensity_factor`** (0.1–10): an estimate of perceptual potency
- **Up to three olfactory families** with relative percentage weight
- **`is_bulking`**: a flag for structural/diffusive materials (e.g. Hedione, Iso E Super) that add volume and diffusion but are perceptually transparent — deliberately excluded from analyses of a formula's *character*, while still relevant to analyses of *usage volume* (see Section 5, dashboard Page 1)

**Methodological note**: this classification is a chemistry-informed heuristic estimate, not a laboratory measurement or a certified perfumer's evaluation. It was reviewed and corrected through several iterations (see Section 4) but remains, by nature, an approximation — stated as such deliberately rather than presented as ground truth.

## 4. Debugging Journey: From Classification Bias to a Stable Model

The most significant analytical challenge was building a query that correctly identifies the dominant olfactory family of a formula. Early attempts produced systematically wrong results:

- **Problem**: a naive aggregation (sum of quantity × intensity per family) always favored families with more raw materials in the catalog — Floral had ~300 entries versus 13 for Marine — regardless of a formula's actual character. A marine fragrance like Acqua di Gio was classified as "Floral."
- **Diagnosis**: confirmed via a direct count query that family distribution across the catalog was heavily skewed, not incidental.
- **Failed intermediate fixes**: family-specific floors, different exponents on quantity, diversity bonuses for multi-ingredient "choruses" — each fixed the test case at hand while breaking another (e.g. a diversity bonus intended to help Aldehydic in Chanel N°5 ended up inflating Woody across nearly every formula, since Woody appears as a *secondary* family on a very large share of the catalog).
- **Root-cause fixes applied to the source data**: several ingredients were found to be misclassified at the family level — e.g. fatty/sweaty acids (isovaleric, valeric) tagged as "Fruity" were reassigned to a newly introduced "Animalic" category; sulfurous fruity materials (grapefruit mercaptan, tropical thiazole/oxathiane) were removed from "Leather"; indole, castoreum, and skatole were moved from "Leather" to "Animalic" to separate true animalic/fecal notes from genuine leather/smoky notes.
- **Final solution**: a manually calibrated `weight_factor` per family (stored in `categories`), tuned against a held-out set of well-known reference formulas with an expected top family (Acqua di Gio → Marine, Chanel N°5 → Aldehydic/Floral, Shalimar → Animalic, Cassis Base → Green, etc.), replacing all the ad-hoc mathematical corrections with a single transparent, adjustable parameter.

## 5. Analytical Views

| View | Purpose |
|---|---|
| `vw_formula_olfactory_profile` | Top-3 dominant olfactory families per formula |
| `vw_formula_family_breakdown` | Full percentage breakdown across all families for a single formula (used for the radar chart) |
| `vw_family_characterizing_ingredients` | Per family, the ingredients that are both purest and most potent according to their technical profile |
| `vw_ingredient_family_exclusivity_reliable` | Per ingredient, which family of formulas it is actually used in most often in practice, restricted to ingredients with a large enough sample (≥5 total formulas) to be statistically meaningful |
| `vw_ingredient_cooccurrence` | Which pairs of ingredients most frequently appear together in the same formula, with mutual affinity percentages |
| `vw_fact_formula_ingredients` | Fact table joining formula-ingredient records restricted to fine-fragrance formulas |

All views consistently filter on `formulas.is_personal_fragrance = true`, excluding industrial formulas from the analysis (final scope: 415 formulas, 1,198 distinct ingredients).

> **Nota**: `vw_family_characterizing_ingredients` è documentata qui ma non risulta nell'albero `sql/views/` fornito — verifica che il file esista nel repo, altrimenti aggiungilo o rimuovi la riga.

## 6. Dashboard (Power BI)

**Page 1 — Family Overview**: family selector, KPIs (formula count, unique ingredients), a pie chart showing the proportion of active vs. structural/bulking materials, and a bar chart toggled via bookmarks between two views:
- **Usage**: total quantity per ingredient in the selected family, *including* structural/bulking materials — answers "how much of this do I typically need if I'm composing in this family?"
- **Exclusivity**: the ingredients most distinctively tied to the selected family, *excluding* bulking materials — answers "what actually defines this family's character?"

![Dashboard Page 1 — Usage view](docs/images/dashboard_page1_usage.png)
![Dashboard Page 1 — Exclusivity view](docs/images/dashboard_page1_exclusivity.png)

**Page 2 — Ingredient Affinity**: select an ingredient, see the ranked list of ingredients it co-occurs with most often, with formula count and affinity percentage.

![Dashboard Page 2 — Ingredient affinity](docs/images/dashboard_page2_affinity.png)

*Implementation note*: `vw_ingredient_cooccurrence` stores each ingredient pair only once (A < B alphabetically), to avoid duplicates. To let the slicer return complete results regardless of which side of the pair the selected ingredient falls on, the table was symmetrized in Power Query — appending a copy of the view with `ingredient_a`/`ingredient_b` (and the corresponding percentage columns) swapped, so that every pair is represented in both directions before reaching the report layer.

**Page 3 — Formula Profile**: select a formula, see its full olfactory breakdown as a radar chart across all 13 families.

![Dashboard Page 3 — Formula radar](docs/images/dashboard_page3_radar.png)

## 7. Key Numbers

- 1,263 raw materials in the master ingredient table; 1,198 actually used across fine-fragrance formulas
- 471 formulas collected in total; 415 retained as fine-fragrance compositions for analysis
- 13 olfactory families, each with a calibrated weight factor

## 8. Limitations

- Olfactory classification (families, percentages, intensity) is an AI-assisted heuristic estimate, not a laboratory measurement or certified perfumer evaluation
- Statistical patterns (exclusivity, co-occurrence) are derived directly from the loaded formulas and remain valid independent of the precision of the olfactory classification
- The project is intended as an exploration and inspiration tool for composition work, not as a regulatory compliance system (e.g. IFRA limits) or a substitute for direct olfactory evaluation

## 9. Possible Future Work

- Nose-verified validation of the olfactory classification for the highest-impact materials in the dataset
- Integration of official IFRA category limits
- Extension of the co-occurrence analysis into a recommendation model ("if you use X, consider also...")
