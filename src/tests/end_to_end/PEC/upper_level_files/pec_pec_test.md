# Input files to merge

Priority (lowest number means highest priority) | Value
--- | ---
1 | src/tests/end_to_end/PEC_Base_test.md
2 | pyH2A.Config~Defaults_TEA.md

# Technical Operating Parameters and Specifications

Name | Value | Path | Unit | Comment
--- | --- | --- | --- | --- 
Plant design capacity | 2,500 | None | kg[H2]/day | (2.50× the reference value.)

# Solar-to-Hydrogen Efficiency

Name | Value | Unit | Comment 
--- | --- | --- | --- 
STH | 26% | - | Reference Kistler 2020, 26% STH (Note: vapor-fed device used in reference, techno-economic analysis assumes liquid phase design, no solar concentration); alternative reference: Idriss 2020, 18% STH at 15 suns, 13% STH at 200 suns (triple junction III-V cell based system).  (1.86× the reference value.)

# PEC Cells

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Cell cost | 42,000 | USD/m2 | Price of III-V solar cells as reference, approximate USD/W to USD/m2 conversion formula: Cost (USD/W) _ conversion_efficiency (%) _ 1000 W/m2 = Cost (USD/m2), Reference: Horowitz 2018 (NREL), 70 USD/W, assuming 30% efficiency = 42,000 USD/m2. (2.00× the reference value.)
Lifetime | 0.95 | year | Should consider operational lifetime (irradiation for only 8 h per day), baseline 1000 h operation time (reference: Kistler 2020), 3000 h total, 0.3 years (2.88× the reference value.)
Length | 14 | m | Based on sizing in Pinaud 2013 (2.33× the reference value.)
Width | 1.4 | m | Based on sizing in Pinaud 2013 (4.67× the reference value.)

# Land Area Requirement

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Cell angle | 63 | deg | Used for total land area calculation. (1.80× the reference value.)
South spacing | 14.71 | m | (2.19× the reference value.)
East/West spacing | 28.3 | m | (1.64× the reference value.)