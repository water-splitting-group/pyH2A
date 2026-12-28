# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Contribution_Analysis

Name | Path to contributions | Contributions unit
--- | --- | ---
Levelized cost | Dependent Variables > Levelized cost contributions > Value | USD/kg[H2]
Direct capital costs | Direct Capital Cost > Contributions > Value | USD
Replacement costs | Replacement > Contributions > Value | USD
Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions | kg[$CO_{2}$-Eq]/kg[H2]

# Methods - Contribution_Analysis

Name | Method Name | Arguments
--- | --- | ---
Contribution plot | contribution_plot | {'save': True, 'pdf': False}
