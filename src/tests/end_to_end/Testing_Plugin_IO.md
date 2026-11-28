# Input files to merge

Priority (lowest number means highest priority) | Value
--- | ---
1 | pyH2A.Config~Defaults_TEA.md

# Workflow

Name | Position
--- |  ---
Test_Plugin_A | 201
Test_Plugin_B | 202

# Plugin A - Photovoltaic Input

Name | Value | Unit
--- | --- | ---
Nominal Power | 8250 | kW

# Plugin A Input

Name | Value | Path | Unit
--- | --- | --- | ---
Power | 10 | {Plugin A - Photovoltaic Input > Nominal Power > Value, kW} | kW

# Input X - Sum Testing

Name | Value | Sum Path | Unit
--- | --- | --- | ---
Compressor | 100 | None | USD
Adsorber | 500 | None | EUR

# Input Y - Sum Testing

Name | Value | Sum Path | Unit
--- | --- | --- | ---
Reactor | 20% | {Input X - Sum Testing > Summed Total > Value, USD} | USD
Pumps | 30% | {Input X - Sum Testing > Compressor > Value, USD} | USD

# Sum Testing

Name | Value | Sum Path | Unit
--- | --- | --- | ---
Other | 100 | None | USD

# Input Z - Indirect Testing

Name | Value | Path | Unit
--- | --- | --- | ---
Design | 10% | {Sum Testing > Summed Group Total > Value, USD} | USD

# Individual Table Sum

Name | Value | Path | Unit
--- | --- | --- | ---
Entry A | 1 | None | USD
Entry B | 2 | None | USD

# Simple Unprocessed Input - read by Plugin B

Name | Value | Unit
--- | --- | ---
Energy density | 4 | kg/J

# Layer 1 Unprocessed Input

Name | Value | Unit
--- | --- | ---
Layer 1 Test | 0.25 | kg/J

# Layer 2 Unprocessed Input

Name | Usage_Value | Usage_Path | Usage_Unit
--- | --- | --- | ---
Layer 2 Test | 2 | {Layer 1 Unprocessed Input > Layer 1 Test > Value, kg/J} | kg/J

# Unused Input - not read by any plugin

Name | Value | Unit | Comment
--- | --- | --- | ---
Unused entry | 1 | USD | Only "Value" should be reported by check_processing, "Unit" and "Comment" need no processing

# Plugin B Input

Name | Value | Path | Unit | Comment
--- | --- | --- | --- | ---
Mass | 2 | {Plugin A Output > Energy > Value, J} * {Individual Table Sum > Entry A > Value, USD} | kg | Value "2" is in unit kg/J, multiplying by "Plugin A Output > Energy > Value" (which is dimension energy, used in unit "J") gives kg, second path just for testing
Mass per energy | {Simple Unprocessed Input - read by Plugin B > Energy density > Value, kg/J} | {Layer 2 Unprocessed Input > Layer 2 Test > Usage_Value, kg/J} | kg/J | Retrieving two different paths, one nested, one not

# Plugin B - Value/Unit pairs

Name | Usage_Value | Usage_Path | Usage_Unit | Cost_Value | Cost_Unit
--- | --- | --- | --- | --- | ---
Test Input | {Plugin A Input > Power > Value, kW} | {Individual Table Sum > Entry A > Value, USD} | kW | {Individual Table Sum > Entry B > Value, EUR} | EUR

# Display Parameters

Name | Value
--- | ---
Name | PV + E
Color | darkblue

# Technical Operating Parameters and Specifications

Name | Value | Unit | Comment
--- | --- | --- | ---
Plant design capacity | 1000 | kg[H2]/day | Placeholder
Operating capacity factor | 100% | - | Placeholder
Fraction of output that reaches gate | 100% | - | Placeholder

# Construction

Name | Full Name | Value | Unit
--- | --- | --- | ---
capital perc 1st | % of capital spent in 1st year of construction | 100% | -

# Non-Depreciable Capital Costs

Name | Value | Unit | Comment
--- | --- | --- | ---
Land required | 100 | acre | Placeholder
Cost of land | 500.0 | USD/acre | Same as PEC and Photocatalytic model, based on Pinaud 2013.

# Fixed Operating Costs

Name | Full Name | Value | Unit | Comment
--- | --- | --- | ---
Hourly labor cost | Burdened labor cost, including overhead ($ per man-hr) | 50.0 | USD/h | Same as PEC and photocatalytic model.
Staff | Staff needed | 3 | - |Placeholder

# Utilities

Name | Usage_Value | Usage_Unit | Cost_Value | Cost_Unit | Price_Conversion_Factor_Value | Price_Conversion_Factor_Unit | Comment
--- | --- | --- | --- | --- | --- | --- | ---
Process water | 10 | 1/kg[H2] | 0.0006 | USD | 1.0 | - | Seawater reverse osmosis cost ca. 0.6 $/m3 (equal to 0.0006 $/L), based on Kibria 2021 and Driess 2021.

# Planned Replacement
