"""Gujarat data-centre digital twin: interactive dashboard (Streamlit + Plotly on the PySD model).
Run:  streamlit run app.py
Every lever change re-runs the Vensim model (through PySD); nothing on the charts is faked."""
import json
import numpy as np, pandas as pd, streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import model_core as mc

st.set_page_config(page_title='Gujarat data-centre digital twin', layout='wide', page_icon=None)
st.markdown('''<style>.block-container{padding-top:1.4rem}h1{font-size:1.7rem}
div[data-testid="stMetric"]{background:#f4f7fb;border:1px solid #dbe3ee;border-radius:8px;padding:8px 12px}
</style>''', unsafe_allow_html=True)

ZC = {'Z1': '#0072B2', 'Z2': '#E69F00', 'Z3': '#009E73', 'Z4': '#CC79A7', 'Z5': '#D55E00'}
CMP = ['#1f3a5f', '#E69F00', '#009E73', '#CC79A7', '#D55E00', '#56B4E9', '#7f7f7f']
BASE_COL = '#8a8a8a'

@st.cache_data(show_spinner=False)
def run(params_json):
    return mc.simulate(params_json)

DEF = mc.defaults(); BND = mc.bounds()
LABEL = {k: l for k, l, *_ in mc.GLOBAL + mc.POLICY}
LABEL['scen'] = 'Policy package'; LABEL['szones'] = 'Renewable push zones'
for k, l, *_ in mc.ZLEV:
    for z in mc.ZONES: LABEL[f'{k}_{z}'] = f'{l}, {mc.ZSHORT[z]}'

def sim(ui):
    return run(json.dumps(mc.to_params(ui), sort_keys=True))

# ---------------------------------------------------------------- session state
for k, v in DEF.items(): st.session_state.setdefault(k, list(v) if isinstance(v, list) else v)
st.session_state.setdefault('saved', {})
for c in mc.CRITERIA: st.session_state.setdefault(f'imp_{c}', mc.DEFAULT_IMPORTANCE[c])
st.session_state.setdefault('conn', {z: 0.5 for z in mc.ZONES})
st.session_state.setdefault('year', 2036)

def current_ui(): return {k: (list(st.session_state[k]) if k == 'szones' else st.session_state[k]) for k in DEF}
def set_ui(ui):
    for k in DEF: st.session_state[k] = list(ui[k]) if k == 'szones' else ui[k]
def reset_all(): set_ui(DEF)
def clean_ui(raw):
    ui = {k: (list(v) if isinstance(v, list) else v) for k, v in DEF.items()}
    for k, v in raw.items():
        if k not in DEF: continue
        if k == 'scen': ui[k] = v if v in mc.SCEN else 'Baseline'
        elif k == 'szones': ui[k] = [z for z in v if z in mc.ZONES]
        else:
            lo, hi = BND[k]; x = min(max(float(v), lo), hi)
            ui[k] = int(round(x)) if isinstance(DEF[k], int) else x
    return ui
def diff(ui):
    out = []
    for k in DEF:
        if ui[k] != DEF[k] and not (isinstance(DEF[k], float) and abs(ui[k] - DEF[k]) < 1e-9):
            out.append(f'{LABEL[k]}: {DEF[k] if not isinstance(DEF[k], float) else round(DEF[k], 4)} to {ui[k] if not isinstance(ui[k], float) else round(ui[k], 4)}')
    return out

# ---------------------------------------------------------------- sidebar: levers
sb = st.sidebar
sb.title('Levers')
sb.button('Reset all levers to the project values', on_click=reset_all, width='stretch')
sb.selectbox('Policy package', list(mc.SCEN), key='scen',
             help='Baseline: no intervention. The other four switch on one package of the model (project scenarios S1 to S4).')
with sb.expander('Policy package settings', expanded=True):
    st.caption('A setting is active only for its own package; the others are greyed out.')
    for k, l, par, lo, hi, step, who in mc.POLICY:
        off = who != 'all packages' and st.session_state['scen'] != who
        if isinstance(DEF[k], int): st.slider(l, int(lo), int(hi), step=int(step), key=k, disabled=off)
        else: st.slider(l, float(lo), float(hi), step=float(step), key=k, disabled=off)
    st.multiselect('Renewable-led: zones that get the renewable push', mc.ZONES, key='szones',
                   format_func=lambda z: mc.ZNAME[z], disabled=st.session_state['scen'] != 'Renewable-led')
for g in mc.GROUPS:
    with sb.expander(g):
        for k, l, par, lo, hi, step, grp in mc.GLOBAL:
            if grp != g: continue
            if isinstance(DEF[k], float) and not float(DEF[k]).is_integer() or isinstance(step, float):
                st.slider(l, float(lo), float(hi), step=float(step), key=k)
            else: st.slider(l, int(lo), int(hi), step=int(step), key=k)
with sb.expander('Zone-specific levers'):
    tabs = st.tabs([mc.ZSHORT[z] for z in mc.ZONES])
    for z, tb in zip(mc.ZONES, tabs):
        with tb:
            for k, l, lo, hi, step in mc.ZLEV:
                if k == 'pipe': st.slider(l, int(lo), int(hi), step=int(step), key=f'{k}_{z}', help=mc.ZLEV_NOTE[k])
                else: st.slider(l, float(lo), float(hi), step=float(step), key=f'{k}_{z}', help=mc.ZLEV_NOTE[k])
sb.caption('Ranges come from the project sensitivity analysis, or are documented assumptions (see the Model and method tab).')

UI = current_ui(); BASE_UI = clean_ui({}); df = sim(UI); dfb = sim(BASE_UI)
changed = diff(UI)

# ---------------------------------------------------------------- header
st.title('Gujarat data-centre digital twin: decision-support dashboard')
c1, c2 = st.columns([3, 1])
c1.caption('2026 to 2036, five zones. Every lever re-runs the system dynamics model (Vensim equations through PySD). '
           'Dashed grey lines show the Baseline with the project values.')
c2.slider('Snapshot year (zone and constraint views)', 2026, 2036, key='year')
YEAR = st.session_state['year']
if changed: st.info(f'{len(changed)} lever(s) differ from the Baseline: ' + '; '.join(changed[:6]) + (' ...' if len(changed) > 6 else ''))

def fig_base(h=330, title=None, yt=None):
    f = go.Figure(); f.update_layout(template='plotly_white', height=h, margin=dict(l=10, r=10, t=40, b=10),
                                     title=dict(text=title, font=dict(size=14)), yaxis_title=yt,
                                     legend=dict(orientation='h', y=-0.2), hovermode='x unified')
    return f
def show(f, key=None): st.plotly_chart(f, width='stretch', key=key)
def annual(d): return d[d.index % 1 == 0]

tab1, tab2, tab3, tab4, tab5 = st.tabs(['State overview', 'Zone analysis', 'What limits Gujarat', 'Scenario comparison', 'Model and method'])

# ================================================================ TAB 1
with tab1:
    K, KB = mc.kpis(df), mc.kpis(dfb)
    cols = st.columns(6)
    inverse = {'Cumulative CO2 (Mt)', 'Cumulative public spending (Rs crore)', 'Public spending per MW (Rs crore)'}
    for col, (name, v) in zip(cols, K.items()):
        d = v - KB[name]
        col.metric(name, f'{v:,.1f}' if v < 100 else f'{v:,.0f}', None if abs(d) < 1e-9 else f'{d:+,.1f} vs Baseline',
                   delta_color='inverse' if name in inverse else 'normal')
    a, b = st.columns(2)
    f = fig_base(title='Operating capacity by zone (MW)', yt='MW')
    for z in mc.ZONES:
        f.add_trace(go.Scatter(x=df.index, y=df[f'Operating capacity {z}'], name=mc.ZSHORT[z], stackgroup='one',
                               line=dict(width=0.5, color=ZC[z])))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Gujarat operating capacity'], name='Baseline total',
                           line=dict(color=BASE_COL, dash='dash')))
    with a: show(f, 'cap')
    f = fig_base(title='Pipeline stages, Gujarat total (MW)', yt='MW')
    for n, pre, col in [('Announced', 'Announced pipeline', '#E69F00'), ('Under construction', 'Under construction capacity', '#56B4E9'),
                        ('Operating', 'Operating capacity', '#1f3a5f')]:
        s = sum(df[f'{pre} {z}'] for z in mc.ZONES); sb_ = sum(dfb[f'{pre} {z}'] for z in mc.ZONES)
        f.add_trace(go.Scatter(x=df.index, y=s, name=n, line=dict(color=col)))
        f.add_trace(go.Scatter(x=dfb.index, y=sb_, name=n + ' (Baseline)', line=dict(color=col, dash='dash', width=1), opacity=.6, showlegend=False))
    with b: show(f, 'pipe')
    a, b = st.columns(2)
    f = fig_base(title='National demand and what Gujarat attracts (MW per year)', yt='MW')
    f.add_trace(go.Scatter(x=df.index, y=df['Digital demand'], name='National digital demand', line=dict(color='#1f3a5f')))
    f.add_trace(go.Scatter(x=df.index, y=df['Gujarat intake'], name='Gujarat intake', line=dict(color='#009E73')))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Gujarat intake'], name='Gujarat intake (Baseline)', line=dict(color=BASE_COL, dash='dash')))
    with a: show(f, 'dem')
    f = fig_base(title='Fiscal capacity (Rs crore)', yt='Rs crore')
    f.add_trace(go.Scatter(x=df.index, y=df['Fiscal capacity'], name='Current', line=dict(color='#1f3a5f')))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Fiscal capacity'], name='Baseline', line=dict(color=BASE_COL, dash='dash')))
    with b: show(f, 'fisc')
    a, b = st.columns(2)
    f = fig_base(title='Cumulative CO2 emissions (Mt)', yt='Mt')
    f.add_trace(go.Scatter(x=df.index, y=df['Cumulative carbon emissions'] / 1e6, name='Current', line=dict(color='#D55E00')))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Cumulative carbon emissions'] / 1e6, name='Baseline', line=dict(color=BASE_COL, dash='dash')))
    with a: show(f, 'co2')
    f = fig_base(title='Cumulative public spending and economic benefit (Rs crore)', yt='Rs crore')
    f.add_trace(go.Scatter(x=df.index, y=df['Cumulative public spending'], name='Public spending', line=dict(color='#CC79A7')))
    f.add_trace(go.Scatter(x=df.index, y=df['Cumulative economic benefit'], name='Economic benefit', line=dict(color='#009E73')))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Cumulative public spending'], name='Spending (Baseline)', line=dict(color='#CC79A7', dash='dash', width=1)))
    f.add_trace(go.Scatter(x=dfb.index, y=dfb['Cumulative economic benefit'], name='Benefit (Baseline)', line=dict(color='#009E73', dash='dash', width=1)))
    with b: show(f, 'spend')
    st.subheader('Zone totals in the snapshot year')
    row = mc.zone_table(df, YEAR, st.session_state['conn'])
    show_t = pd.DataFrame({'Zone': [mc.ZNAME[z] for z in mc.ZONES], 'Operating (MW)': row['Operating capacity (MW)'].round(0).values,
        'Under construction (MW)': [df.loc[float(YEAR), f'Under construction capacity {z}'] for z in mc.ZONES],
        'Announced (MW)': [df.loc[float(YEAR), f'Announced pipeline {z}'] for z in mc.ZONES],
        'Grid headroom (MW)': row['Electricity availability'].values, 'Water margin (ML/day)': row['Water availability'].values,
        'Land available (ha)': row['Land availability'].values}).round(0)
    st.dataframe(show_t, hide_index=True, width='stretch')

# ================================================================ TAB 2
with tab2:
    st.subheader('Zone analysis')
    with st.expander('Feasibility score: weights, normalisation and connectivity (all configurable)', expanded=False):
        st.markdown('Score for zone z: **F = 100 x sum(w_k n_zk) / sum(w_k)**, where n_zk is the zone value of criterion k scaled to 0 to 1 '
                    'and w_k is the importance you set below. The criteria values come from the simulated model in the snapshot year.')
        cA, cB = st.columns([2, 1])
        with cA:
            for c in mc.CRITERIA:
                st.slider(f'Importance: {c}  ({mc.CRIT_UNIT[c]})', 0, 10, key=f'imp_{c}')
        with cB:
            method = st.radio('Normalisation', ['Share of best zone', 'Min-max across zones'],
                              help='Share of best zone: value divided by the best zone (negative margins count as 0). '
                                   'Min-max: best zone 1, worst zone 0.')
            st.markdown('**Connectivity score (0 to 1)**')
            st.caption('The project files hold no connectivity data (roads, rail, ports, fibre). Enter your own scores '
                       'and give Connectivity a weight above 0 to include it. Weight 0 by default.')
            ed = pd.DataFrame({'Zone': [mc.ZSHORT[z] for z in mc.ZONES], 'Score': [st.session_state['conn'][z] for z in mc.ZONES]})
            ed = st.data_editor(ed, hide_index=True, disabled=['Zone'], key='conn_ed',
                                column_config={'Score': st.column_config.NumberColumn(min_value=0.0, max_value=1.0, step=0.05)})
            st.session_state['conn'] = {z: float(s) for z, s in zip(mc.ZONES, ed['Score'])}
    IMP = {c: st.session_state[f'imp_{c}'] for c in mc.CRITERIA}
    T = mc.zone_table(df, YEAR, st.session_state['conn'])
    score, N, W, limiting = mc.feasibility(T, IMP, method)
    rank = score.rank(ascending=False).astype(int)
    zsel = st.selectbox('Zone', mc.ZONES, format_func=lambda z: mc.ZNAME[z])
    r = T.loc[zsel]
    st.markdown(f'#### {mc.ZNAME[zsel]} in {YEAR}')
    m = st.columns(3)
    m[0].metric('Data-centre capacity (MW)', f'{r["Operating capacity (MW)"]:,.0f}')
    m[1].metric('Electricity availability: grid headroom (MW)', f'{r["Electricity availability"]:,.0f}')
    m[2].metric('Renewable energy potential (MW installed)', f'{r["Renewable potential"]:,.0f}',
                f'{r["Firm renewable supply (MW)"]:,.0f} MW firm', delta_color='off')
    m = st.columns(3)
    m[0].metric('Water availability: margin (ML/day)', f'{r["Water availability"]:,.1f}')
    m[1].metric('Land availability (ha)', f'{r["Land availability"]:,.0f}')
    m[2].metric('Connectivity score', f'{r["Connectivity"]:.2f}' if IMP['Connectivity'] > 0 else 'no data (weight 0)')
    m = st.columns(3)
    m[0].metric('Skilled workforce (persons)', f'{r["Skilled workforce"]:,.0f}')
    m[1].metric('Investment attractiveness (0 to 1)', f'{r["Investment attractiveness"]:.2f}')
    m[2].metric('Overall feasibility score (0 to 100)', f'{score[zsel]:.1f}', f'rank {rank[zsel]} of 5; weakest: {limiting[zsel]}', delta_color='off')
    # zone time series
    cc = st.columns(3)
    spec = [('Capacity stages (MW)', [('Operating', 'Operating capacity'), ('Under construction', 'Under construction capacity'), ('Announced', 'Announced pipeline')]),
            ('Grid headroom (MW)', [('Headroom', 'Grid headroom')]), ('Water margin (ML/day)', [('Margin', 'Water margin')]),
            ('Land available (ha)', [('Land', 'Land available')]), ('Skilled workforce (persons)', [('Workforce', 'Skilled workforce')]),
            ('Zone attractiveness (0 to 1)', [('Attractiveness', 'Zone attractiveness')])]
    for i, (ttl, ser) in enumerate(spec):
        f = fig_base(240, ttl)
        for n, v in ser:
            f.add_trace(go.Scatter(x=df.index, y=df[f'{v} {zsel}'], name=n))
            f.add_trace(go.Scatter(x=dfb.index, y=dfb[f'{v} {zsel}'], name=n + ' (Baseline)', line=dict(dash='dash', color=BASE_COL, width=1), showlegend=False))
        if 'headroom' in ttl.lower() or 'margin' in ttl.lower(): f.add_hline(y=0, line_color='#b00020', line_width=1)
        f.update_layout(showlegend=len(ser) > 1)
        with cc[i % 3]: show(f, f'zt{i}')
    st.markdown('#### Comparing the five zones')
    order = score.sort_values(ascending=False).index
    a, b = st.columns([1, 1])
    f = fig_base(380, f'Feasibility score by zone, {YEAR}')
    f.add_trace(go.Bar(x=[mc.ZSHORT[z] for z in order], y=score[order].round(1), marker_color=[ZC[z] for z in order],
                       text=score[order].round(1), textposition='outside'))
    f.update_layout(yaxis_range=[0, 110], showlegend=False, hovermode='closest')
    with a: show(f, 'feas')
    f = go.Figure(); f.update_layout(template='plotly_white', height=380, margin=dict(l=30, r=30, t=40, b=10),
                                     title=dict(text=f'Criteria profile (0 to 1), {YEAR}', font=dict(size=14)), polar=dict(radialaxis=dict(range=[0, 1])))
    act = [c for c in mc.CRITERIA if IMP[c] > 0] or mc.CRITERIA
    for z in mc.ZONES:
        f.add_trace(go.Scatterpolar(r=[N.loc[z, c] for c in act] + [N.loc[z, act[0]]], theta=act + [act[0]], name=mc.ZSHORT[z],
                                    line=dict(color=ZC[z], width=3 if z == zsel else 1), opacity=1 if z == zsel else .6))
    with b: show(f, 'radar')
    a, b = st.columns([1, 1])
    hm = N[act].copy(); hm.index = [mc.ZSHORT[z] for z in hm.index]
    f = go.Figure(go.Heatmap(z=hm.values, x=act, y=list(hm.index), colorscale='Blues', zmin=0, zmax=1,
                             text=hm.round(2).values, texttemplate='%{text}', showscale=False))
    f.update_layout(template='plotly_white', height=330, margin=dict(l=10, r=10, t=40, b=10), title=dict(text='Normalised criteria (1 = best zone)', font=dict(size=14)))
    f.update_yaxes(autorange='reversed')
    with a: show(f, 'heat')
    yrs = list(range(2026, 2037)); ev = {z: [] for z in mc.ZONES}
    for y in yrs:
        s_, *_ = mc.feasibility(mc.zone_table(df, y, st.session_state['conn']), IMP, method)
        for z in mc.ZONES: ev[z].append(s_[z])
    f = fig_base(330, 'Feasibility score over time')
    for z in mc.ZONES: f.add_trace(go.Scatter(x=yrs, y=ev[z], name=mc.ZSHORT[z], line=dict(color=ZC[z])))
    with b: show(f, 'feasT')
    st.markdown('#### Which zones are most feasible?')
    rt = pd.DataFrame({'Rank': rank, 'Zone': [mc.ZNAME[z] for z in mc.ZONES], 'Feasibility score': score.round(1),
                       'Weakest criterion': limiting, 'Operating capacity (MW)': T['Operating capacity (MW)'].round(0),
                       'Grid headroom (MW)': T['Electricity availability'].round(0), 'Water margin (ML/day)': T['Water availability'].round(1),
                       'Land (ha)': T['Land availability'].round(0)}).sort_values('Rank')
    blocked = [mc.ZSHORT[z] for z in mc.ZONES if T.loc[z, 'Electricity availability'] <= 0 or T.loc[z, 'Water availability'] <= 0 or T.loc[z, 'Land availability'] <= 0]
    st.dataframe(rt, hide_index=True, width='stretch')
    if blocked: st.warning('Zones with an exhausted resource (grid headroom, water or land at or below zero) in this year: ' + ', '.join(blocked) + '. The score does not hide this: check the table.')
    st.markdown('#### Map')
    coords = {'Z1': (23.25, 69.67, 'Bhuj'), 'Z2': (23.02, 72.57, 'Ahmedabad'), 'Z3': (22.47, 70.07, 'Jamnagar'),
              'Z4': (22.31, 73.18, 'Vadodara'), 'Z5': (21.17, 72.83, 'Surat')}
    f = go.Figure(go.Scattermap(lat=[coords[z][0] for z in mc.ZONES], lon=[coords[z][1] for z in mc.ZONES], mode='markers+text',
        marker=dict(size=[18 + 0.35 * score[z] for z in mc.ZONES], color=[ZC[z] for z in mc.ZONES], opacity=.85),
        text=[f'{mc.ZSHORT[z]}  {score[z]:.0f}' for z in mc.ZONES], textposition='top right',
        hovertext=[f'{mc.ZNAME[z]}<br>Feasibility {score[z]:.1f}<br>Capacity {T.loc[z, "Operating capacity (MW)"]:,.0f} MW' for z in mc.ZONES], hoverinfo='text'))
    f.update_layout(map=dict(style='open-street-map', center=dict(lat=22.3, lon=71.4), zoom=5.6), height=480, margin=dict(l=0, r=0, t=0, b=0))
    show(f, 'map')
    st.caption('Each marker sits on one anchor city of its zone (Bhuj, Ahmedabad, Jamnagar, Vadodara, Surat) and its size shows the feasibility score. '
               'The project files define the zones by name and do not contain district boundaries, so none are drawn. '
               'The anchor cities for Z4 and Z5 are a display choice. The map tiles need an internet connection.')

# ================================================================ TAB 3
with tab3:
    st.subheader(f'What limits Gujarat, {YEAR}')
    sm = mc.scaled_margins(df, YEAR); sm['Binding resource'] = sm[['Electricity', 'Water', 'Land']].idxmin(axis=1)
    sm.loc[sm[['Electricity', 'Water', 'Land']].min(axis=1) >= 0.999, 'Binding resource'] = 'None (all above reference)'
    tt = mc.zone_table(df, YEAR, st.session_state['conn'])
    msgs = []
    for z in mc.ZONES:
        for lab, c in [('grid headroom', 'Electricity availability'), ('water margin', 'Water availability'), ('land', 'Land availability')]:
            if tt.loc[z, c] <= 0: msgs.append(f'{mc.ZSHORT[z]}: {lab} is exhausted ({tt.loc[z, c]:,.0f}).')
    st.markdown('**Reading the model:** ' + (' '.join(msgs) if msgs else 'no zone has an exhausted resource in this year.'))
    a, b = st.columns([1, 1])
    f = fig_base(330, 'Scaled margin per resource (1 = at or above the reference level, 0 = exhausted)')
    for res, col in [('Electricity', '#E69F00'), ('Water', '#56B4E9'), ('Land', '#009E73')]:
        f.add_trace(go.Bar(x=[mc.ZSHORT[z] for z in mc.ZONES], y=sm[res].values, name=res, marker_color=col))
    f.update_layout(barmode='group', yaxis_range=[0, 1.05], hovermode='closest')
    with a: show(f, 'marg')
    tab = pd.DataFrame({'Zone': [mc.ZNAME[z] for z in mc.ZONES], 'Electricity margin': sm['Electricity'].round(2).values,
                        'Water margin': sm['Water'].round(2).values, 'Land margin': sm['Land'].round(2).values,
                        'Binding resource': sm['Binding resource'].values,
                        'Infrastructure margin (model)': [df.loc[float(YEAR), f'Infrastructure margin {z}'] for z in mc.ZONES]}).round(2)
    with b:
        st.markdown('The model scales grid headroom, water margin and land to a reference level and takes the smallest of the three as the zone infrastructure margin. The smallest one is the binding resource.')
        st.dataframe(tab, hide_index=True, width='stretch')
    cc = st.columns(3)
    for i, (ttl, v) in enumerate([('Grid headroom (MW)', 'Grid headroom'), ('Water margin (ML/day)', 'Water margin'), ('Land available (ha)', 'Land available')]):
        f = fig_base(300, ttl)
        for z in mc.ZONES: f.add_trace(go.Scatter(x=df.index, y=df[f'{v} {z}'], name=mc.ZSHORT[z], line=dict(color=ZC[z])))
        f.add_hline(y=0, line_color='#b00020', line_width=1)
        with cc[i]: show(f, f'lim{i}')
    ex = pd.DataFrame({'Zone': [mc.ZNAME[z] for z in mc.ZONES]})
    for lab, v in [('Grid headroom', 'Grid headroom'), ('Water margin', 'Water margin'), ('Land', 'Land available')]:
        h = mc.first_year_exhausted(df, v); ex[f'{lab}: first year at or below 0'] = [f'{h[z]:.2f}'.rstrip('0').rstrip('.') if h[z] else 'not by 2036' for z in mc.ZONES]
    st.markdown('**When does each resource run out?**'); st.dataframe(ex, hide_index=True, width='stretch')
    st.markdown('#### Which levers matter most?')
    st.caption('Each lever is moved to its minimum and then its maximum while everything else stays as set in the sidebar. '
               'Each point is a full model run (about 40 runs, a few seconds). Zone-specific levers are moved in all five zones together.')
    outcome = st.selectbox('Outcome', ['Operating capacity in 2036 (MW)', 'Cumulative CO2 (Mt)', 'Cumulative public spending (Rs crore)'])
    if st.button('Run lever-impact analysis'):
        rows = []; base_k = mc.kpis(df)
        levers = [(l, [k], lo, hi) for k, l, par, lo, hi, *_ in mc.GLOBAL]
        for k, l, par, lo, hi, step, who in mc.POLICY:
            if who in ('all packages', UI['scen']) and UI['scen'] != 'Baseline': levers.append((l, [k], lo, hi))
        for k, l, lo, hi, step in mc.ZLEV: levers.append((l + ' (all zones)', [f'{k}_{z}' for z in mc.ZONES], lo, hi))
        prog = st.progress(0.0)
        for i, (l, keys, lo, hi) in enumerate(levers):
            res = {}
            for tag, val in (('low', lo), ('high', hi)):
                u = current_ui()
                for k in keys:
                    u[k] = int(round(val)) if isinstance(DEF[k], int) else float(val)
                res[tag] = mc.kpis(sim(u))
            rows.append({'Lever': l, 'low': lo, 'high': hi, **{f'{o}|low': res['low'][o] for o in base_k}, **{f'{o}|high': res['high'][o] for o in base_k}})
            prog.progress((i + 1) / len(levers))
        prog.empty(); st.session_state['tornado'] = (json.dumps(UI, sort_keys=True), pd.DataFrame(rows), base_k)
    tor = st.session_state.get('tornado')
    if tor and tor[0] == json.dumps(UI, sort_keys=True):
        _, R, base_k = tor
        R = R.copy(); R['dl'] = R[f'{outcome}|low'] - base_k[outcome]; R['dh'] = R[f'{outcome}|high'] - base_k[outcome]
        R['span'] = (R['dh'] - R['dl']).abs(); R = R.sort_values('span').tail(12)
        f = go.Figure()
        f.add_trace(go.Bar(y=R['Lever'], x=R['dl'], orientation='h', name='Lever at its minimum', marker_color='#56B4E9',
                           customdata=R['low'], hovertemplate='%{y}<br>at minimum (%{customdata}): %{x:+,.1f}<extra></extra>'))
        f.add_trace(go.Bar(y=R['Lever'], x=R['dh'], orientation='h', name='Lever at its maximum', marker_color='#D55E00',
                           customdata=R['high'], hovertemplate='%{y}<br>at maximum (%{customdata}): %{x:+,.1f}<extra></extra>'))
        f.update_layout(template='plotly_white', barmode='overlay', height=480, margin=dict(l=10, r=10, t=40, b=10),
                        title=dict(text=f'Change in {outcome} versus the current setting (top 12 levers)', font=dict(size=14)),
                        legend=dict(orientation='h', y=-0.12), xaxis_title='Change')
        show(f, 'tor')
    elif tor: st.info('Levers changed since the last analysis. Press the button to refresh it.')

# ================================================================ TAB 4
with tab4:
    st.subheader('Save, modify and compare scenarios')
    a, b, c = st.columns([2, 1, 1])
    name = a.text_input('Name for the current lever settings', placeholder='for example: Grid-first with fast approvals')
    if b.button('Save current settings', width='stretch'):
        if name.strip(): st.session_state['saved'][name.strip()] = current_ui(); st.success(f'Saved "{name.strip()}".')
        else: st.warning('Type a name first.')
    if c.button('Add the five project scenarios', width='stretch'):
        for n in mc.SCEN:
            u = clean_ui({}); u['scen'] = n; st.session_state['saved'][n] = u
    saved = st.session_state['saved']
    if saved:
        d1, d2, d3 = st.columns([2, 1, 1])
        pick = d1.selectbox('Saved scenarios', list(saved))
        d2.button('Load into the sidebar to modify', on_click=lambda: set_ui(clean_ui(saved[pick])), width='stretch')
        def _del():
            saved.pop(pick, None)
        d3.button('Delete', on_click=_del, width='stretch')
        d1.download_button('Download saved scenarios (JSON)', json.dumps(saved, indent=1), 'gujarat_dc_scenarios.json', 'application/json')
    up = st.file_uploader('Load scenarios from a JSON file', type='json')
    if up is not None and st.button('Import uploaded scenarios'):
        try:
            for n, u in json.load(up).items(): saved[str(n)] = clean_ui(u)
            st.success('Imported.'); st.rerun()
        except Exception as e: st.error(f'Could not read the file: {e}')
    choices = ['Current settings'] + list(saved)
    sel = st.multiselect('Scenarios to compare (the Baseline is always shown)', choices, default=['Current settings'] + list(saved)[:3])
    runs = {'Baseline': (BASE_UI, dfb)}
    for n in sel:
        u = UI if n == 'Current settings' else clean_ui(saved[n]); runs[n] = (u, sim(u))
    f1 = fig_base(330, 'Gujarat operating capacity (MW)'); f2 = fig_base(330, 'Cumulative CO2 emissions (Mt)'); f3 = fig_base(330, 'Cumulative public spending (Rs crore)')
    for i, (n, (u, d)) in enumerate(runs.items()):
        kw = dict(name=n, line=dict(color=BASE_COL if n == 'Baseline' else CMP[i % len(CMP)], dash='dash' if n == 'Baseline' else 'solid'))
        f1.add_trace(go.Scatter(x=d.index, y=d['Gujarat operating capacity'], **kw))
        f2.add_trace(go.Scatter(x=d.index, y=d['Cumulative carbon emissions'] / 1e6, showlegend=False, **kw))
        f3.add_trace(go.Scatter(x=d.index, y=d['Cumulative public spending'], showlegend=False, **kw))
    cc = st.columns(3)
    for col, f, k in zip(cc, (f1, f2, f3), ('c1', 'c2', 'c3')):
        with col: show(f, k)
    rows = []
    kb = mc.kpis(dfb)
    for n, (u, d) in runs.items():
        k = mc.kpis(d); row = {'Scenario': n, 'Package': u['scen']}
        for key, v in k.items():
            row[key] = round(v, 1)
            if n != 'Baseline': row[key.split(' (')[0] + ' vs Baseline'] = f'{v - kb[key]:+,.1f} ({100 * (v - kb[key]) / kb[key]:+.1f}%)' if kb[key] else 'n/a'
        rows.append(row)
    st.markdown('**KPI comparison**')
    st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')
    st.markdown('**What differs from the Baseline settings**')
    for n, (u, d) in runs.items():
        if n != 'Baseline': st.markdown(f'- **{n}** ({u["scen"]}): ' + ('; '.join(diff(u)) if diff(u) else 'same as Baseline'))

# ================================================================ TAB 5
with tab5:
    st.subheader('Model and method')
    st.markdown('''**How the dashboard works.** The dashboard holds no result tables. Each lever sets a constant or a switch of the Vensim model
`Gujarat_DC_Twin_PLE_View1_Pipeline.mdl`; PySD then simulates the full 62-equation model from 2026 to 2036 (step 0.25 year) and the charts plot the output.
One run takes under a second. With the project values and the Baseline package, the dashboard reproduces the Phase 1 numbers (1,283 MW and 10,849 Rs crore in 2036).

**Levers and ranges.** Sliders marked from the sensitivity analysis use the low and high values of the project parameter sheet.
The policy-package settings run from zero to about three times the project value, and the land-release multiple from 0.5 to 2: these ranges are documented assumptions, not data.
The Jamnagar pipeline can be raised to 3,048 MW, the project high case.''')
    st.markdown('**Feasibility score** (Zone analysis tab). Seven criteria, each read from the simulated model in the snapshot year:')
    st.latex(r'F_z = 100\,\frac{\sum_k w_k\, n_{z,k}}{\sum_k w_k}, \qquad n_{z,k}=\frac{\max(x_{z,k},0)}{\max_j \max(x_{j,k},0)} \;\text{(share of best zone)}')
    st.latex(r'\text{or}\quad n_{z,k}=\frac{x_{z,k}-\min_j x_{j,k}}{\max_j x_{j,k}-\min_j x_{j,k}} \;\text{(min-max)}')
    st.dataframe(pd.DataFrame({'Criterion': mc.CRITERIA,
        'Indicator x': ['Grid headroom (MW)', 'Installed solar + wind + hydro (MW)', 'Water margin (ML/day) = supply - demand', 'Land available (ha)',
                        'User score 0 to 1 (no project data)', 'Skilled workforce (persons)', 'Zone attractiveness, the model weighted index (0 to 1)'],
        'Default weight': [mc.DEFAULT_IMPORTANCE[c] for c in mc.CRITERIA]}), hide_index=True, width='stretch')
    st.markdown('''Default weights are equal (5 each, so no criterion is favoured); Connectivity has weight 0 because the project holds no data for it.
Weights are divided by their sum, so only their ratios matter. The score ranks the zones against each other in the chosen year; it is not an absolute measure, and it does not replace the exhausted-resource warning.
Data-centre capacity is shown for each zone but left out of the score, because it is an outcome of the other criteria.

**Limits.** The model is deterministic. The skilled workforce in each zone follows its operating capacity with a lag (3 workers per MW), so zones with no capacity start with no workforce.
Parameter values are the team's estimates from the sources in the parameter sheet; see the Test Report for the validation tests.''')
