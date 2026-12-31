# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Battery

Name | Value | Unit | Comment
--- | --- | --- | ---
Design capacity | 0.0001 | MWh | Setting battery to very small capacity

# Dependent variable

Name | Path to variable | Variable unit | Target range
--- | --- | --- | ---
Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2] | 1.5; 1.6

# Monte_Carlo_Analysis

Name | Value | Comment
--- | --- | ---
Samples | 2000 | Number of samples in the saved results
Random seed | 2026 | Seed of the saved results
Input File | src/tests/Analysis/Comparative_MC/PV_E_Monte_Carlo_Results.npz | Rename to "Output File" to calculate the results again

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values | Comment
--- | --- | --- | --- | ---
\$ / kW(PV) | Direct Capital Costs - PV > PV CAPEX > Value | value | Base; 220 | Based on Waldau 2021 PV CAPEX projection for 2050
\$ / kW(Electrolyzer) | Direct Capital Costs - Electrolyzer > Electrolyzer CAPEX > Value | value | Base; 200 | Based on IRENA Green Hydrogen 2020 and Waldau 2021
kg($H_{2}$) / kWh(Electricity) | Electrolyzer > Hydrogen yield per unit energy > Value | value | Base; 0.025 | Close to the maximum efficiency of 0.02538 kg[H2]/kWh, Chang 2020
Stack repl. (fr. E-CAPEX) | Planned Replacement > Electrolyzer stack replacement > Cost_Value | value | Base; 0.2 | Decreasing stack replacement cost to 20% of electrolyzer CAPEX
