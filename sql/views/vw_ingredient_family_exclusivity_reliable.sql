-- View: public.vw_ingredient_family_exclusivity_reliable

-- DROP VIEW public.vw_ingredient_family_exclusivity_reliable;

CREATE OR REPLACE VIEW public.vw_ingredient_family_exclusivity_reliable
 AS
 WITH formula_top_family AS (
         SELECT vfop.formula_id,
            vfop.top1_family
           FROM vw_formula_olfactory_profile vfop
        ), ingredient_usage_by_top_family AS (
         SELECT fi.ingredient_id,
            i.canonical_name,
            ftf.top1_family,
            count(DISTINCT fi.formula_id) AS n_formulas
           FROM formula_ingredients fi
             JOIN ingredients i ON fi.ingredient_id = i.ingredient_id
             JOIN formula_top_family ftf ON fi.formula_id = ftf.formula_id
          WHERE NOT i.is_bulking AND i.is_solvent IS NOT TRUE
          GROUP BY fi.ingredient_id, i.canonical_name, ftf.top1_family
        ), ingredient_total AS (
         SELECT ingredient_usage_by_top_family.ingredient_id,
            sum(ingredient_usage_by_top_family.n_formulas) AS total_formulas
           FROM ingredient_usage_by_top_family
          GROUP BY ingredient_usage_by_top_family.ingredient_id
        )
 SELECT iu.canonical_name,
    iu.top1_family,
    iu.n_formulas,
    it.total_formulas,
    round(100.0 * iu.n_formulas::numeric / it.total_formulas, 1) AS exclusivity_pct,
    iu.ingredient_id
   FROM ingredient_usage_by_top_family iu
     JOIN ingredient_total it ON iu.ingredient_id = it.ingredient_id
  WHERE it.total_formulas >= 5::numeric
  ORDER BY iu.top1_family, (round(100.0 * iu.n_formulas::numeric / it.total_formulas, 1)) DESC, iu.n_formulas DESC;

ALTER TABLE public.vw_ingredient_family_exclusivity_reliable
    OWNER TO postgres;

