# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Contribution_Analysis

Name | Path to contributions | Contributions unit | LCA component
--- | --- | --- | ---
GWP100 of electrolysis stacks | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions | kg[$CO_{2}$-Eq]/kg[H2] | LCA - Electrolysis > Electrolysis stacks (lifetime)

# Methods - Contribution_Analysis

Name | Method Name | Arguments
--- | --- | ---
Contribution plot | contribution_plot | {'save': True, 'pdf': False, 'left': 0.5}
