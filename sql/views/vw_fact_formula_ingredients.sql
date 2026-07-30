-- View: public.vw_fact_formula_ingredients

-- DROP VIEW public.vw_fact_formula_ingredients;

CREATE OR REPLACE VIEW public.vw_fact_formula_ingredients
 AS
 SELECT fi.id,
    fi.formula_id,
    fi.ingredient_id,
    fi.ingredient_raw,
    fi.amount,
    fi.dilution_pct,
    fi.real_amount,
    fi.percentage_in_formula
   FROM formula_ingredients fi
     JOIN vw_formula_olfactory_profile dim ON fi.formula_id = dim.formula_id
     JOIN ingredients i ON fi.ingredient_id = i.ingredient_id
  WHERE i.is_solvent IS NOT TRUE;

ALTER TABLE public.vw_fact_formula_ingredients
    OWNER TO postgres;

