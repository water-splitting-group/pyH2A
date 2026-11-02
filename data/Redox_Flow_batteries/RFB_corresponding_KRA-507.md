# Input files to merge

Name | Value
--- | ---
Default LCA | pyH2A.Config~Defaults_LCA.md

# Functional Unit

Name | Unit | Comment
--- | --- | ---
Functional Unit | kWh[consumed] | kWh of consumed electricity is functional unit

# Workflow

Name | Position 
--- | --- 
Hourly_Irradiation_Plugin | 101 
Photovoltaic_Plugin | 102
Wind_Plugin | 103 
Electricity_Consumer_Plugin | 104 |
Battery_Calculation_Plugin | 105 |
Power_Management_Hourly_Plugin | 106 |
RFB_Plugin | 107 | 

# Technical Operating Parameters and Specifications

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Design output by year | {Power Demand > Main consumer yearly consumption > Value, kWh} | kWh[consumed] | Main consumer yearly consumption
Operating capacity factor | 100% | - | Set to 100%
Fraction of output that reaches gate | 100% | -

# Hourly Irradiation

Name | Value | Comment 
--- | --- | --- 
File | src/pyH2A/Lookup_Tables/Hourly_Irradiation_Wind_Data/tmy_36.184_-5.609_2005_2023_south_Spain.csv | Location: Spain

# Hourly Wind

Name | Value | Comment 
--- | --- | --- 
File | src/pyH2A/Lookup_Tables/Hourly_Irradiation_Wind_Data/tmy_36.184_-5.609_2005_2023_south_Spain.csv | Location: Spain

# Hourly Main Consumer Profile

Name | Value  
--- | --- 
File | src/pyH2A/Lookup_Tables/Hourly_Consumption/Constant_consumption_10MW.csv

# Irradiance Area Parameters

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Array azimuth | 180 | deg 
Nominal operating temperature | 45 | degC 
Mismatch derating | 98% | - | Based on Chang 2020
Dirt derating | 98% | - | Based on Chang 2020
Temperature coefficient | -0.4% | 1/delta_degC | Based on Chang 2020

# Irradiation Used

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Data | {Hourly Irradiation > Horizontal single axis tracking > Value, kWh/m2} | kWh/m2 | Single axis tracking based on Chang 2020

# Construction

Name | Value | Unit 
--- | --- | --- 
Capital spent in 1st year of construction | 100% | - 

# Photovoltaic

Name | Value | Path | Unit | Comment
--- | --- | --- | --- | --- 
Nominal power | 100 | None | MW | 
Power loss per year | 0.5% | None | - | Based on Chang 2020
Efficiency | 22% | None | - | Only used for area calculation

# Wind Turbine

Name | Value | Unit | Comment 
--- | --- | --- | --- 
Installed wind capacity | 40 | MW
Power per wind turbine | 4.5 | MW | corresponds to ecoinvent entry
Power loss per year | 0.5% | -

# Battery

Name | Value | Unit | Comment
--- | --- | --- | ---
Gross capacity | 1000 | MWh | 
Lowest charge level | 20% | - | Lowest level to which battery can be discharged
Capacity loss per year | 0% | - | No loss of capacity: regeneration
Capacity loss per full charge | 0% | - | No loss of capacity: regeneration
Round trip efficiency | 80% | - | 
Highest charge level | 80% | - | 
Power | 100 | MW | 
Charging threshold | 20% | -
Storage capacity per battery module | 150 | MWh
Areal energy capacity | 32 | kWh/m2

# Battery Cell Stack

Name | Value | Unit | comment
--- | --- | --- | ---
Area | 6.25 | m2 | 
Current density | 800 | A/m2 | in OLCA KRA 507 we want 5 kW, from the excel of kra 495 we need 6.25 m² at 80 mA/cm² and 1 V
Discharge voltage | 1. | V | 
Lifetime | 20 | year | 

# Battery Electrolyte

Name | Value | Unit
--- | --- | ---
Energy density | 20 | Wh/kg
Fraction of electrolyte to replace per year | 10% | -
Fraction of recyclable electrolyte | 20% | -
Electrolyte density | 1400 | kg/m3

# Battery Periphery

Name | Value | Unit
--- | --- | ---
Pumps lifetime | 10 | year

# RFB Specific Impacts

Name | GWP_Value | GWP_Unit | Energy_Value | Energy_Unit | Toxicity_Value | Toxicity_Unit | Resource_use_Value | Resource_use_Unit
--- | --- | --- | --- | --- | --- | --- | --- | --- 
Electrolyte | 2 | kg/kg | 100 | kWh/kg | 12 | 1/kg | 2 | kg/kg

# Grid Electricity

Name | Value | Unit
--- | --- | ---
Cost | 2.12 | USD/kWh

# Planned Replacement

Name | Cost_Value | Cost_Path | Cost_Unit | Frequency_Value | Frequency_Unit | Comment
--- | --- | --- | --- | --- | ---

# Life Cycle Assessment

Name | Value 
--- | ---
Matrix Folder | data/RFB_KRA_507
UUID of product | ce929fcf-eb94-467e-a316-db10209d9d21

# LCA - Photovoltaics

Name | Value | Unit | UUID
--- | --- | --- | ---
PV Modules (by area) | {Photovoltaic > Module area > Value, m2} | m2 | 8f0e6658-3ffc-3c37-b92a-b2cd0b369b46

# LCA - Wind turbine

Name | Value | Unit | UUID
--- | --- | --- | ---
Wind turbine | {Wind Turbine > Number of wind turbines > Value, -} | - | 40e8d79e-5ce5-3356-a28d-b25c9654086f

# LCA - Battery

Name | Value | Unit | UUID
--- | --- | --- | ---
Cell stack | {Battery Cell Stack > Number of cell stacks over lifetime > Value, -} | - | d9201251-c0eb-4063-a095-583ddf9ea862
Electrolyte proxy | {RFB Lifetime Impacts > Electrolyte > GWP_Value, kg} | kg | 2a183e56-7fb2-407f-b1ef-c4fbf481c68c
Electrolyte tank | {Battery Tank > Tank material amount > Value, kg} | kg | f46548b2-9623-4cd1-b44c-328b7117ca1d
Periphery subsystem | {Battery Periphery > Number of periphery items > Value, -} | - | 16fd49e0-7383-4e20-8732-399082e059c7
Battery pumps | {Battery Periphery > Number of pumps over lifetime > Value, -} | - | a0b3d1e2-a6eb-3240-9885-fdb018da4d10

# LCA - Grid 

Name | Value | Unit | UUID
--- | --- | --- | ---
Grid electricity | {Grid Electricity > Total used grid electricity > Value, MJ} | MJ | fd24e555-7db7-398e-834d-f0a9b00387ae

# Utilities
