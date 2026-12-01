"""Checks: the Baseline reproduces Phase 1, and levers move the model output."""
import json, model_core as mc
def run(**kw):
    ui = mc.defaults(); ui.update(kw)
    return mc.kpis(mc.simulate(json.dumps(mc.to_params(ui))))
b = run()
ref = {'Grid-first': (1300, 19855), 'Incentive-led': (1291, 10849), 'Renewable-led': (1283, 10856), 'AI demand surge': (1384, 10919)}
assert round(b['Operating capacity in 2036 (MW)']) == 1283 and round(b['Cumulative public spending (Rs crore)']) == 10849
for s, (cap, sp) in ref.items():
    k = run(scen=s); assert round(k['Operating capacity in 2036 (MW)']) == cap and round(k['Cumulative public spending (Rs crore)']) == sp, s
assert run(growth=0.30)['Operating capacity in 2036 (MW)'] > b['Operating capacity in 2036 (MW)']
assert run(ef=0.675)['Cumulative CO2 (Mt)'] < b['Cumulative CO2 (Mt)']
assert run(fiscal=12000)['Lowest fiscal capacity (Rs crore)'] > b['Lowest fiscal capacity (Rs crore)']
print('all dashboard checks passed')
