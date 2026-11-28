# Input files to merge

Priority (lowest number means highest priority) | Value
--- | ---
1 | pyH2A.Config~Defaults_TEA.md

# Workflow

Name | Description | Position 
--- | --- | --- 
Solar_Thermal_Plugin | Computes land area required for thermal process | 301 

# Display Parameters

Name | Value 
--- | --- 
Name | Thermal 
Color | darkred 

# Technical Operating Parameters and Specifications

Name | Value | Unit 
--- | --- | --- 
Operating capacity factor | 90% | - 
Plant design capacity | 1,000 | kg[H2]/day
Fraction of output that reaches gate | 100% | -

# Construction

Name | Value | Unit 
--- --- | --- 
Capital spent in 1st year of construction | 100% | - 

# Solar Input

Name | Value | Unit | Comment
--- | --- | --- | --- 
Mean solar input | 6.8 | kWh_per_day/m2 | Typical value in Dagget, CA, USA, with two axis tracking 

# Solar-to-Hydrogen Efficiency

Name | Value | Unit | Comment 
--- | --- | --- | --- 
STH | 20% | - | Based on DOE Technical Targets for Hydrogen Production from Thermochemical Water Splitting - 2020 Target 

# Direct Capital Costs - Equipment

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Chemical tower | 2,300,000 | USD | Equipment costs based on DOE Technical Targets for Hydrogen Production from Thermochemical Water Splitting - 2020 Target 

# Direct Capital Costs - Gas Processing

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Compressor | 526,302.0 | USD | Cost estimate based on Pinaud 2013. Fixed cost of compressor for plant design output (1 ton H2/day). 
Condenser | 13,765.0 | USD 
Intercooler-1 | 15,103.0 | USD 
Intercooler-2 | 15,552.0 | USD 

# Non-Depreciable Capital Costs

Name | Value | Unit | Comment
--- | --- | --- | --- 
Cost of land | 500.0 | USD/acre | Land cost based on Pinaud 2013. 
Additional land area | 30% | - | Additional land area required.  

# Planned Replacement

Name | Frequency_Value | Frequency_Unit | Cost_Value | Cost_Unit | Comment 
--- | --- | --- | --- | --- | --- 
Reaction material | 1 | year | 89,000 | USD | Based on DOE Technical targets for Hydrogen Production from Thermochemical Water Splitting - 2020 Target, replacement of reaction material once every year, with 89,000 USD costs for single replacement

# Fixed Operating Costs

Name | Value | Unit | Comment
--- | --- | --- | --- 
Staff | 7 | - | Number of staff
Hourly labor cost | 50.0  | USD/h | Burdened labor cost, including overhead

# Utilities

Name | Usage_Value | Usage_Path | Usage_Unit | Cost_Value | Cost_Path | Cost_Unit | Price_Conversion_Factor_Value | Price_Conversion_Factor_Unit | Comment 
--- | --- | --- | --- | --- | --- | --- | --- | --- 
Industrial electricity | 0.16 | None | 1/kg[H2] | pyH2A.Lookup_Tables.Utility_Cost~Industrial_Electricity_AEO_2017_Reference_Case.csv | None | USD | 0.0036 | - | Electricity usage based on Pinaud 2013. 
Process water | 2.369 | None | 1/kg[H2] | 0.0023749510945008 | None | USD | 1.0 | - | Seawater reverse osmosis: 2.369 gal/kg H2, at a cost of ca. 0.6 USD/m3 (equal to ca. 0.0023 USD/gal), based on Kibria 2021 and Driess 2021. 
