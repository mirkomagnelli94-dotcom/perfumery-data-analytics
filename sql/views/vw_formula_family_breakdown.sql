-- View: public.vw_formula_family_breakdown

-- DROP VIEW public.vw_formula_family_breakdown;

CREATE OR REPLACE VIEW public.vw_formula_family_breakdown
 AS
 WITH weightedcontributions AS (
         SELECT fi.formula_id,
            i.fam1_id AS family_id,
            power(fi.real_amount, 0.3) * i.intensity_factor AS raw_impact
           FROM formula_ingredients fi
             JOIN ingredients i ON fi.ingredient_id = i.ingredient_id
          WHERE i.fam1_id > 0 AND NOT i.is_bulking AND i.is_solvent IS NOT TRUE
        ), aggregatedimpact AS (
         SELECT wc.formula_id,
            wc.family_id,
            sum(wc.raw_impact) * COALESCE(c_1.weight_factor, 1.0) AS weighted_score
           FROM weightedcontributions wc
             JOIN categories c_1 ON wc.family_id = c_1.category_id
          GROUP BY wc.formula_id, wc.family_id, c_1.weight_factor
        ), formula_totals AS (
         SELECT aggregatedimpact.formula_id,
            sum(aggregatedimpact.weighted_score) AS total_score
           FROM aggregatedimpact
          GROUP BY aggregatedimpact.formula_id
        )
 SELECT f.formula_id,
    f.formula_name,
    c.category_name AS family_name,
    round(ai.weighted_score, 2) AS weighted_score,
    round(100.0 * ai.weighted_score / ft.total_score, 1) AS pct_of_formula,
    row_number() OVER (PARTITION BY f.formula_id ORDER BY ai.weighted_score DESC) AS family_rank
   FROM formulas f
     JOIN aggregatedimpact ai ON f.formula_id = ai.formula_id
     JOIN formula_totals ft ON f.formula_id = ft.formula_id
     JOIN categories c ON ai.family_id = c.category_id
  WHERE f.is_personal_fragrance = true
  ORDER BY f.formula_id, (row_number() OVER (PARTITION BY f.formula_id ORDER BY ai.weighted_score DESC));

ALTER TABLE public.vw_formula_family_breakdown
    OWNER TO postgres;

