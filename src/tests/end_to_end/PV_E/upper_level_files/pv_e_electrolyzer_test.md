# Input files to merge

Priority (lowest number means highest priority) | Value
--- | ---
1 | pyH2A.Config~Defaults_TEA.md
2 | src/tests/end_to_end/PV_E_Base_test.md

# Electrolyzer

Name | Value | Unit | Comment
--- | --- | --- | --- 
Nominal power | 10,500 | kW | 1.91× change from reference value (Production of ca. 1 t of H2 per day to compare with PEC and photocatalytic models)
Power requirement increase per year | 0.9% | - | 3× change from reference value (Based on Chang 2020)
Minimum capacity | 20% | - | 2× change from reference value (Based on Chang 2020, minimum capacity for electrolyzer to operate)
Hydrogen yield per unit energy | 0.009 | kg/kWh | 0.49× change from reference value (Based on Chang 2020)
Replacement time | 160,000 | h | 2× change from reference value (Based on Chang 2020, operating time after which electrolyzer stacks have to be replaced)