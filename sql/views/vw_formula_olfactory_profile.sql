-- View: public.vw_formula_olfactory_profile

-- DROP VIEW public.vw_formula_olfactory_profile;

CREATE OR REPLACE VIEW public.vw_formula_olfactory_profile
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
            sum(wc.raw_impact) * COALESCE(c.weight_factor, 1.0) AS final_score
           FROM weightedcontributions wc
             JOIN categories c ON wc.family_id = c.category_id
          GROUP BY wc.formula_id, wc.family_id, c.weight_factor
        ), rankedfamilies AS (
         SELECT aggregatedimpact.formula_id,
            aggregatedimpact.family_id,
            row_number() OVER (PARTITION BY aggregatedimpact.formula_id ORDER BY aggregatedimpact.final_score DESC) AS rank
           FROM aggregatedimpact
        )
 SELECT f.formula_id,
    f.formula_name,
    c1.category_name AS top1_family,
    c2.category_name AS top2_family,
    c3.category_name AS top3_family
   FROM formulas f
     LEFT JOIN rankedfamilies r1 ON f.formula_id = r1.formula_id AND r1.rank = 1
     LEFT JOIN categories c1 ON r1.family_id = c1.category_id
     LEFT JOIN rankedfamilies r2 ON f.formula_id = r2.formula_id AND r2.rank = 2
     LEFT JOIN categories c2 ON r2.family_id = c2.category_id
     LEFT JOIN rankedfamilies r3 ON f.formula_id = r3.formula_id AND r3.rank = 3
     LEFT JOIN categories c3 ON r3.family_id = c3.category_id
  WHERE f.is_personal_fragrance = true;

ALTER TABLE public.vw_formula_olfactory_profile
    OWNER TO postgres;

