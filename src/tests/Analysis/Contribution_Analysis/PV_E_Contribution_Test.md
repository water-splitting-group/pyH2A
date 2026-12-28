# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Contribution_Analysis

# Methods - Contribution_Analysis

Name | Method Name | Arguments
--- | --- | ---
Levelized cost | contribution_plot | {'path': 'Dependent Variables > Levelized cost contributions > Value', 'name': 'Levelized_Cost', 'save': True, 'pdf': False}
Direct capital costs | contribution_plot | {'path': 'Direct Capital Cost > Contributions > Value', 'name': 'Direct_Capital_Costs', 'save': True, 'pdf': False}
Replacement costs | contribution_plot | {'path': 'Replacement > Contributions > Value', 'name': 'Replacement_Costs', 'save': True, 'pdf': False}
Global warming potential | contribution_plot | {'path': 'Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions', 'unit': 'g[$CO_{2}$-Eq]/kg[H2]', 'name': 'Global_Warming_Potential', 'save': True, 'pdf': False}
