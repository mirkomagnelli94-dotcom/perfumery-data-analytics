-- ============================================================================
-- Perfumery Data Analytics — Base schema (tables only, no views)
-- ============================================================================
-- Creation order matters due to foreign key dependencies:
--   1. categories, volatilities  (no dependencies)
--   2. ingredients                (depends on categories, volatilities)
--   3. formulas                   (no dependencies)
--   4. formula_ingredients        (depends on formulas, ingredients)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Olfactory family reference table
-- ----------------------------------------------------------------------------
CREATE TABLE public.categories (
    category_id     integer PRIMARY KEY,
    category_name   varchar(50) NOT NULL,
    weight_factor   numeric DEFAULT 1.0
);

COMMENT ON TABLE public.categories IS 'The 13 olfactory families used to classify ingredients and formulas.';
COMMENT ON COLUMN public.categories.weight_factor IS 'Manually calibrated weight compensating for uneven family representation in the ingredient catalog (see project debugging notes).';

-- ----------------------------------------------------------------------------
-- 2. Volatility tier reference table
-- ----------------------------------------------------------------------------
CREATE TABLE public.volatilities (
    volatility_id   integer PRIMARY KEY,
    description     varchar(100) NOT NULL
);

-- ----------------------------------------------------------------------------
-- 3. Raw material master table
-- ----------------------------------------------------------------------------
CREATE TABLE public.ingredients (
    ingredient_id       integer PRIMARY KEY,
    canonical_name      text NOT NULL UNIQUE,
    ingredient_clean    text,

    intensity_factor    numeric,               -- perceptual potency, scale 0.1–10

    fam1_id             integer REFERENCES public.categories(category_id),
    fam1_pct            integer,               -- 0–100, primary olfactory family weight
    fam2_id             integer REFERENCES public.categories(category_id),
    fam2_pct            integer,               -- secondary family weight
    fam3_id             integer REFERENCES public.categories(category_id),
    fam3_pct            integer,               -- tertiary family weight

    is_bulking          boolean DEFAULT false, -- structural/diffusive material, perceptually transparent
    is_solvent          boolean DEFAULT false, -- pure solvent/carrier, no olfactory contribution

    volatility_id       integer REFERENCES public.volatilities(volatility_id)
);

COMMENT ON TABLE public.ingredients IS 'Deduplicated raw material catalog, enriched with AI-assisted olfactory classification.';
COMMENT ON COLUMN public.ingredients.is_bulking IS 'True for materials that add volume/diffusion but do not characterize a formula''s olfactory identity (e.g. Hedione, Iso E Super).';

-- ----------------------------------------------------------------------------
-- 4. Formula master table
-- ----------------------------------------------------------------------------
CREATE TABLE public.formulas (
    formula_id              integer PRIMARY KEY,
    formula_name            text NOT NULL,
    formula_source          text,               -- patent number / reference source, if any
    formula_notes           text,
    formula_total           numeric,            -- declared total quantity of the formula
    is_personal_fragrance   boolean DEFAULT true -- false for industrial formulas (detergents, soaps, etc.)
);

COMMENT ON COLUMN public.formulas.is_personal_fragrance IS 'Distinguishes fine-fragrance compositions from industrial formulas present in the source material; all analytical views filter on this flag.';

-- ----------------------------------------------------------------------------
-- 5. Formula–ingredient bridge table (many-to-many)
-- ----------------------------------------------------------------------------
CREATE TABLE public.formula_ingredients (
    id                      integer PRIMARY KEY,
    formula_id              integer REFERENCES public.formulas(formula_id),
    ingredient_id           integer REFERENCES public.ingredients(ingredient_id),
    ingredient_raw          text,               -- original, unprocessed ingredient name as scraped
    amount                  numeric,            -- as declared in the source formula
    dilution_pct            numeric,            -- extracted dilution percentage, if any
    real_amount             numeric,            -- amount * dilution_pct / 100
    percentage_in_formula   numeric             -- amount / formula_total * 100
);

COMMENT ON TABLE public.formula_ingredients IS 'Bridge table linking formulas to ingredients, carrying quantity and dilution data computed by the Python cleaning pipeline.';