"""InvestAI v2: duomenų ir validavimo pagrindas multibagger modeliui.

Senoji sistema (mb_data, mb_score, mb_model, mb_run) lieka nepakeista ir veikia toliau.
v2 naudoja tas pačias požymių funkcijas (mb_score.features), bet:
  - istorinė įmonių visata iš SEC Submissions (ne šiandienos sąrašas),
  - kapitalizacija iš faktinės (nepakoreguotos dividendams) kainos, grąža – iš Adj Close,
  - 3 m. embargo walk-forward, nepriklausomas 2022 m. holdout,
  - automatiniai apsaugos testai, versijų ir eksperimentų registras.
"""
