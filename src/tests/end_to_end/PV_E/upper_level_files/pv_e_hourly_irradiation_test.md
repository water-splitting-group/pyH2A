# Input files to merge

Priority (lowest number means highest priority) | Value
--- | ---
1 | pyH2A.Config~Defaults_TEA.md
2 | src/tests/end_to_end/PV_E_Base_test.md

# Irradiance Area Parameters

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Module tilt | 0 | deg | New Component (Panel laid flat on the floor)
Array azimuth | 90 | deg | 0.5× change from reference value 
Nominal operating temperature | 75 | degC | 1.67× change from reference value 
Mismatch derating | 48% | - | 0.49× change from reference value (Based on Chang 2020)
Dirt derating | 48% | - | 0.49× change from reference value (Based on Chang 2020)
Temperature coefficient | -0.9% | 1/delta_degC | 2.25× change from reference value (Based on Chang 2020)