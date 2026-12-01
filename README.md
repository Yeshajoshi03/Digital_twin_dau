# Gujarat data-centre digital twin: interactive dashboard

An interactive front end for the Phase 1 model. Every lever change re-runs the Vensim model (`Gujarat_DC_Twin_PLE_View1_Pipeline.mdl`) through PySD, so the charts always come from the model equations.

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
Open the address Streamlit prints (normally http://localhost:8501). One model run takes under a second. The map tiles need an internet connection; everything else works offline.

## What is in the dashboard
| Tab | Content |
|---|---|
| State overview | Six KPIs with change against the Baseline, capacity by zone, pipeline stages, demand and intake, fiscal capacity, CO2, spending and benefit, zone table |
| Zone analysis | Zone selector with the nine indicators (capacity, electricity, renewables, water, land, connectivity, workforce, attractiveness, feasibility score), time series, five-zone comparison (bar, radar, heatmap, score over time), ranking, map |
| What limits Gujarat | Binding resource per zone, grid, water and land margins over time, year each resource runs out, lever-impact (tornado) analysis |
| Scenario comparison | Save the current levers, load a saved set back into the sidebar to modify it, compare against the Baseline, import and export as JSON |
| Model and method | How levers map to the model, ranges, feasibility formula |

## Levers (sidebar)
Policy package (Baseline, Grid-first, Incentive-led, Renewable-led, AI demand surge) and its settings, 16 market, delivery, energy and finance parameters, and four zone-specific levers (approval delay, water supply, land release, announced pipeline). Ranges come from the sensitivity analysis in the parameter sheet; policy-package ranges and the land-release range are documented assumptions.

## Feasibility score
`F = 100 * sum(w_k * n_k) / sum(w_k)` over seven criteria read from the model in the snapshot year. Weights (0 to 10), the normalisation method and the connectivity scores are configurable in the Zone analysis tab. Defaults: equal weights; Connectivity has weight 0 because the project files hold no connectivity data.

## Files
- `app.py`: the dashboard
- `model_core.py`: lever definitions, mapping to model parameters, model runs, feasibility score
- `Gujarat_DC_Twin_PLE_View1_Pipeline.mdl`: the model (same file as in the Phase 1 package)
- `test_dashboard.py`: `python test_dashboard.py` checks that the Baseline reproduces the Phase 1 results and that levers change the results
