# Input files to merge

Name | Value | Comment
--- | --- | ---
PV-E Monte Carlo analysis | src/tests/Analysis/Comparative_MC/PV_E_Monte_Carlo.md | Parameters and saved Monte Carlo results
PV-E Base Model | src/tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Development_Distance_Time_Analysis

Name | Value | Comment
--- | --- | ---
Input File | data/PV_E/Historical_Data/PV_E_Historical_Data.csv | Historical PV and electrolyzer data
Log Normalization | True
Base Year | 2020
Extrapolation Limit Year | 2060

# Methods - Development_Distance_Time_Analysis

Name | Method Name | Arguments
--- | --- | ---
Distance histogram | plot_distance_histogram | {'save': True, 'pdf': False, 'show': False, 'table_kwargs': {'colWidths': [0.6, 0.25, 0.07, 0.25]}, 'image_kwargs': {'path': 'pyH2A.Other~PV_E_Clipart.png'}}
Distance response relationship | plot_distance_response_relationship | {'save': True, 'pdf': False, 'show': False, 'image_kwargs': {'path': 'pyH2A.Other~PV_E_Clipart.png'}}
Distance time relationship | plot_distance_time_relationship | {'save': True, 'pdf': False, 'show': False, 'color_future': False, 'target_distances': [0.5, 0.6], 'image_kwargs': {'path': 'pyH2A.Other~PV_E_Clipart.png'}}
