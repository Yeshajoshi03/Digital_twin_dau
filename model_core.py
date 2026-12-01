"""Model layer for the dashboard: lever definitions, mapping of levers to model parameters,
running the PySD model, and the feasibility score. No Streamlit code here, so it can be tested alone."""
import os, json, threading, warnings
import numpy as np, pandas as pd, pysd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_FILE = os.path.join(HERE, "Gujarat_DC_Twin_PLE_View1_Pipeline.mdl")
ZONES = ['Z1', 'Z2', 'Z3', 'Z4', 'Z5']
ZNAME = {'Z1': 'Z1 Kutch', 'Z2': 'Z2 North Gujarat and Ahmedabad', 'Z3': 'Z3 Saurashtra',
         'Z4': 'Z4 Central Gujarat', 'Z5': 'Z5 South Gujarat'}
ZSHORT = {'Z1': 'Kutch', 'Z2': 'North Guj. & Ahmedabad', 'Z3': 'Saurashtra', 'Z4': 'Central Guj.', 'Z5': 'South Guj.'}
SCEN = {'Baseline': 0, 'Grid-first': 1, 'Incentive-led': 2, 'Renewable-led': 3, 'AI demand surge': 4}

_model = None
_lock = threading.Lock()
def model():
    global _model
    if _model is None:
        _model = pysd.read_vensim(MODEL_FILE)
    return _model

def const(name):
    with _lock:
        return float(model()[name])

# ---------------------------------------------------------------- levers
# (key, label, model parameter, low, high, step, group). Ranges are those used in the project's
# one-at-a-time sensitivity analysis (the 'Test and sensitivity' ranges in the parameter sheet).
GLOBAL = [
 ('growth', 'National demand growth (per year)', 'National demand growth', 0.15, 0.35, 0.01, 'Market and demand'),
 ('share', 'Gujarat share of national intake', 'Base Gujarat share', 0.02, 0.15, 0.005, 'Market and demand'),
 ('attr', 'Effect of attractiveness on Gujarat share', 'Effect of Gujarat attractiveness on share', 0.5, 2.0, 0.1, 'Market and demand'),
 ('sharp', 'Zone share sharpness', 'Zone share sharpness', 1.0, 3.0, 0.1, 'Market and demand'),
 ('chip', 'Chip and hardware availability', 'Base chip availability', 0.5, 1.0, 0.05, 'Market and demand'),
 ('resp', 'Announcement response time (years)', 'Announcement response time', 0.5, 2.0, 0.1, 'Delivery speed'),
 ('constr', 'Construction time (years)', 'Construction time', 0.8, 1.5, 0.05, 'Delivery speed'),
 ('equip', 'Equipment lead time (years)', 'Base equipment lead time', 0.75, 2.0, 0.05, 'Delivery speed'),
 ('life', 'Asset life (years)', 'Asset life', 10, 20, 1, 'Delivery speed'),
 ('pue', 'Power per MW of IT load (PUE)', 'Power per MW', 1.3, 1.7, 0.05, 'Energy'),
 ('firm', 'Firm share of solar capacity', 'Firm factor solar', 0.05, 0.25, 0.01, 'Energy'),
 ('comp', 'Competing electricity load growth (per year)', 'Competing load growth', 0.03, 0.08, 0.005, 'Energy'),
 ('ef', 'Grid emission factor (tCO2/MWh)', 'Grid emission factor', 0.675, 0.727, 0.001, 'Energy'),
 ('gcost', 'Grid cost per MW (Rs crore)', 'Grid cost per MW', 0.4, 1.2, 0.05, 'Energy'),
 ('fiscal', 'Initial fiscal capacity (Rs crore)', 'Initial fiscal capacity', 3000, 12000, 250, 'Public finance'),
 ('inc', 'Base policy incentives (fraction of capex)', 'Base policy incentives', 0.05, 0.40, 0.01, 'Public finance'),
]
GROUPS = ['Market and demand', 'Delivery speed', 'Energy', 'Public finance']
# policy-package levers: key, label, parameter, low, high, step, scenario that uses it.
# Ranges: a documented assumption (zero to about three times the value used in the project).
POLICY = [
 ('start', 'Policy start year', 'Policy start year', 2026, 2032, 1, 'all packages'),
 ('s1', 'Grid-first: dedicated grid budget (Rs crore/year)', 'S1 dedicated grid budget', 0, 3000, 100, 'Grid-first'),
 ('s2', 'Incentive-led: incentive increase (fraction of capex)', 'S2 incentive increase', 0.0, 0.30, 0.01, 'Incentive-led'),
 ('s3', 'Renewable-led: renewable additions factor', 'S3 renewable additions factor', 1.0, 4.0, 0.1, 'Renewable-led'),
 ('s4g', 'AI demand surge: extra demand growth (per year)', 'S4 extra demand growth', 0.0, 0.25, 0.01, 'AI demand surge'),
 ('s4e', 'AI demand surge: last year of surge', 'S4 surge end year', 2027, 2034, 1, 'AI demand surge'),
]
# zone-specific levers: key prefix, label, low, high, step
ZLEV = [
 ('appr', 'Approval delay (years)', 0.5, 1.5, 0.05),
 ('wat', 'Water supply (multiple of base)', 0.5, 1.5, 0.05),
 ('land', 'Land release (multiple of base)', 0.5, 2.0, 0.05),
 ('pipe', 'Initial announced pipeline (MW)', 0, 3048, 50),
]
ZLEV_NOTE = {'appr': 'Range from the sensitivity analysis.', 'wat': 'Range from the sensitivity analysis.',
             'land': 'Documented assumption: half to double the base release.',
             'pipe': 'Upper limit is the full 3,048 MW Jamnagar announcement, the project high case.'}

def defaults():
    d = {'scen': 'Baseline', 'szones': ['Z1', 'Z3']}
    for k, _, par, *_ in GLOBAL + POLICY: d[k] = const(par)
    for z in ZONES:
        d[f'appr_{z}'] = const(f'Base approval delay {z}'); d[f'wat_{z}'] = 1.0; d[f'land_{z}'] = 1.0
        d[f'pipe_{z}'] = const(f'Initial announced pipeline {z}')
        if const(f'Renewable push zones {z}') < 0.5 and z in d['szones']: d['szones'].remove(z)
    d['szones'] = [z for z in ZONES if const(f'Renewable push zones {z}') > 0.5]
    for k in ('start', 's1', 's4e'): d[k] = int(round(d[k]))
    return d

def bounds():
    b = {k: (lo, hi) for k, _, _, lo, hi, *_ in GLOBAL + POLICY}
    for k, _, lo, hi, _ in ZLEV:
        for z in ZONES: b[f'{k}_{z}'] = (lo, hi)
    return b

_base = {}
def base_zone_values():
    if not _base:
        for z in ZONES:
            _base[f'water_{z}'] = const(f'Water supply {z}'); _base[f'rel_{z}'] = const(f'Base land release {z}')
    return _base

def to_params(ui):
    bz = base_zone_values()
    p = {'Scenario number': SCEN[ui['scen']]}
    for k, _, par, *_ in GLOBAL + POLICY: p[par] = float(ui[k])
    for z in ZONES:
        p[f'Base approval delay {z}'] = float(ui[f'appr_{z}'])
        p[f'Water supply {z}'] = bz[f'water_{z}'] * float(ui[f'wat_{z}'])
        p[f'Base land release {z}'] = bz[f'rel_{z}'] * float(ui[f'land_{z}'])
        p[f'Initial announced pipeline {z}'] = float(ui[f'pipe_{z}'])
        p[f'Renewable push zones {z}'] = 1.0 if z in ui['szones'] else 0.0
    return p

ZVARS = ['Operating capacity', 'Announced pipeline', 'Under construction capacity', 'Grid capacity', 'Grid headroom',
         'Land available', 'Water margin', 'Reliable renewable supply', 'Solar capacity', 'Wind capacity',
         'Hydro capacity', 'Skilled workforce', 'Zone attractiveness', 'Infrastructure margin', 'Electricity cost',
         'Ecosystem maturity', 'Zone allocated demand']
SVARS = ['Gujarat operating capacity', 'Cumulative carbon emissions', 'Cumulative economic benefit',
         'Cumulative public spending', 'Public spending per MW', 'Fiscal capacity', 'Digital demand', 'Gujarat intake',
         'Gujarat attractiveness']
COLS = SVARS + [f'{v} {z}' for v in ZVARS for z in ZONES]

def simulate(params_json):
    params = json.loads(params_json)
    with _lock:
        r = model().run(params=params, return_columns=COLS, reload=True)
    r.index.name = 'Year'
    return r

def kpis(df):
    e = df.iloc[-1]
    return {'Operating capacity in 2036 (MW)': e['Gujarat operating capacity'],
            'Cumulative CO2 (Mt)': e['Cumulative carbon emissions'] / 1e6,
            'Cumulative public spending (Rs crore)': e['Cumulative public spending'],
            'Cumulative economic benefit (Rs crore)': e['Cumulative economic benefit'],
            'Public spending per MW (Rs crore)': e['Public spending per MW'],
            'Lowest fiscal capacity (Rs crore)': df['Fiscal capacity'].min()}

# ---------------------------------------------------------------- zone indicators and feasibility score
CRITERIA = ['Electricity availability', 'Renewable potential', 'Water availability', 'Land availability',
            'Connectivity', 'Skilled workforce', 'Investment attractiveness']
CRIT_UNIT = {'Electricity availability': 'MW grid headroom', 'Renewable potential': 'MW installed solar, wind, hydro',
             'Water availability': 'ML/day water margin', 'Land availability': 'ha land available',
             'Connectivity': 'score 0 to 1 (user input)', 'Skilled workforce': 'persons',
             'Investment attractiveness': 'zone attractiveness, 0 to 1'}
DEFAULT_IMPORTANCE = {c: 5 for c in CRITERIA}; DEFAULT_IMPORTANCE['Connectivity'] = 0

def zone_table(df, year, connectivity):
    row = df.loc[float(year)]
    t = pd.DataFrame(index=ZONES)
    t['Operating capacity (MW)'] = [row[f'Operating capacity {z}'] for z in ZONES]
    t['Electricity availability'] = [row[f'Grid headroom {z}'] for z in ZONES]
    t['Renewable potential'] = [row[f'Solar capacity {z}'] + row[f'Wind capacity {z}'] + row[f'Hydro capacity {z}'] for z in ZONES]
    t['Firm renewable supply (MW)'] = [row[f'Reliable renewable supply {z}'] for z in ZONES]
    t['Water availability'] = [row[f'Water margin {z}'] for z in ZONES]
    t['Land availability'] = [row[f'Land available {z}'] for z in ZONES]
    t['Connectivity'] = [connectivity[z] for z in ZONES]
    t['Skilled workforce'] = [row[f'Skilled workforce {z}'] for z in ZONES]
    t['Investment attractiveness'] = [row[f'Zone attractiveness {z}'] for z in ZONES]
    return t

def normalise(t, method):
    n = pd.DataFrame(index=t.index)
    for c in CRITERIA:
        x = t[c].astype(float).clip(lower=0) if method == 'Share of best zone' else t[c].astype(float)
        if method == 'Share of best zone':
            n[c] = x / x.max() if x.max() > 0 else 0.0
        else:
            n[c] = (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else 0.0
    return n

def feasibility(t, importance, method):
    n = normalise(t, method)
    w = pd.Series({c: float(importance[c]) for c in CRITERIA})
    if w.sum() <= 0: w = pd.Series({c: 1.0 for c in CRITERIA})
    score = 100 * (n * w).sum(axis=1) / w.sum()
    active = [c for c in CRITERIA if w[c] > 0]
    limiting = n[active].idxmin(axis=1)
    return score, n, w / w.sum(), limiting

def scaled_margins(df, year):
    """The three scaled margins the model itself uses for 'Infrastructure margin' (min of the three)."""
    row = df.loc[float(year)]; ref = const('Reference headroom fraction'); out = {}
    for z in ZONES:
        sup = row[f'Grid capacity {z}'] + row[f'Reliable renewable supply {z}']
        hf = row[f'Grid headroom {z}'] / sup if sup > 0 else 0.0
        out[z] = {'Electricity': min(1, max(0, hf / ref)),
                  'Water': min(1, max(0, row[f'Water margin {z}'] / const(f'Reference water margin {z}'))),
                  'Land': min(1, max(0, row[f'Land available {z}'] / const(f'Reference land {z}')))}
    return pd.DataFrame(out).T

def first_year_exhausted(df, var):
    out = {}
    for z in ZONES:
        s = df[f'{var} {z}']; hit = s[s <= 0]
        out[z] = float(hit.index[0]) if len(hit) else None
    return out
