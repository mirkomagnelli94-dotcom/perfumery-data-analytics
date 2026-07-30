-- View: public.vw_ingredient_cooccurrence

-- DROP VIEW public.vw_ingredient_cooccurrence;

CREATE OR REPLACE VIEW public.vw_ingredient_cooccurrence
 AS
 WITH pairs AS (
         SELECT fi1.ingredient_id AS ingredient_id_a,
            fi2.ingredient_id AS ingredient_id_b,
            fi1.formula_id
           FROM formula_ingredients fi1
             JOIN formula_ingredients fi2 ON fi1.formula_id = fi2.formula_id AND fi1.ingredient_id < fi2.ingredient_id
             JOIN formulas f ON fi1.formula_id = f.formula_id
             JOIN ingredients ia_1 ON fi1.ingredient_id = ia_1.ingredient_id
             JOIN ingredients ib_1 ON fi2.ingredient_id = ib_1.ingredient_id
          WHERE NOT ia_1.is_bulking AND NOT ib_1.is_bulking AND ia_1.is_solvent IS NOT TRUE AND ib_1.is_solvent IS NOT TRUE AND f.is_personal_fragrance = true
        ), pair_counts AS (
         SELECT pairs.ingredient_id_a,
            pairs.ingredient_id_b,
            count(DISTINCT pairs.formula_id) AS n_cooccur
           FROM pairs
          GROUP BY pairs.ingredient_id_a, pairs.ingredient_id_b
        ), ingredient_counts AS (
         SELECT fi.ingredient_id,
            count(DISTINCT fi.formula_id) AS n_formulas
           FROM formula_ingredients fi
             JOIN formulas f ON fi.formula_id = f.formula_id
          WHERE f.is_personal_fragrance = true
          GROUP BY fi.ingredient_id
        )
 SELECT ia.canonical_name AS ingredient_a,
    ib.canonical_name AS ingredient_b,
    pc.n_cooccur,
    ca.n_formulas AS n_formulas_a,
    cb.n_formulas AS n_formulas_b,
    round(100.0 * pc.n_cooccur::numeric / ca.n_formulas::numeric, 1) AS pct_of_a_with_b,
    round(100.0 * pc.n_cooccur::numeric / cb.n_formulas::numeric, 1) AS pct_of_b_with_a
   FROM pair_counts pc
     JOIN ingredients ia ON pc.ingredient_id_a = ia.ingredient_id
     JOIN ingredients ib ON pc.ingredient_id_b = ib.ingredient_id
     JOIN ingredient_counts ca ON pc.ingredient_id_a = ca.ingredient_id
     JOIN ingredient_counts cb ON pc.ingredient_id_b = cb.ingredient_id
  WHERE pc.n_cooccur >= 5
  ORDER BY pc.n_cooccur DESC;

ALTER TABLE public.vw_ingredient_cooccurrence
    OWNER TO postgres;

