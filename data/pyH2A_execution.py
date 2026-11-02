from pyH2A.run_pyH2A import pyH2A
from pyH2A.Discounted_Cash_Flow import discounted_cash_flow_function
from scipy.stats import ttest_ind
import numpy as np

np.set_printoptions(suppress=True)
import matplotlib.pyplot as plt
import pprint


def optimization_test():
	result = pyH2A('data/PV_E/Base/PV_E_Base_Optimization.md', 'data/PV_E/Base')

def dcf_test():

	values = np.linspace(0.2, 3, 200)

	parameter = ['Photovoltaic', 'Nominal Power (kW)', 'Value']

	results = discounted_cash_flow_function('data/PV_E/Base/PV_E_Base.md', values, parameter)

	plt.plot(values, results)
	plt.show()



def pv_e_base():
	
	result = pyH2A('data/PV_E/Base/PV_E_Base.md', 'data/PV_E/Base')

	pprint.pprint(result.base_case.inp['Direct Capital Costs - Reverse Osmosis'])

	#pprint.pprint(result.base_case.inp['Technical Operating Parameters and Specifications']['Output per Year']['Value'])

	#pprint.pprint(result.base_case.inp['Technical Operating Parameters and Specifications'])

	#pprint.pprint(result.meta_modules['Monte_Carlo_Analysis']['Module'].shortest_target_distance)

	#pprint.pprint(result.__dict__)

	#pprint.pprint(result.base_case.inp)

	#pprint.pprint(result.base_case.inp['Direct Capital Costs - Electrolyzer'])
	#pprint.pprint(result.base_case.inp['Planned Replacement'])

def pv_e_limit():
	result = pyH2A('data/PV_E/Limit/PV_E_Limit.md', 'data/PV_E/Limit')

def pv_e_distance_time():
	result = pyH2A('data/PV_E/Historical_Data/PV_E_Distance_Time.md', 'data/PV_E/Historical_Data')

	print(result.meta_modules['Development_Distance_Time_Analysis']['Module'].p_linear)

def pec_base():

	result = pyH2A('data/PEC/Base/PEC_Base.md', 'data/PEC/Base')
	#pprint.pprint(result.base_case.inp['Non-Depreciable Capital Costs'])
	pprint.pprint(result.meta_modules['Monte_Carlo_Analysis']['Module'].shortest_target_distance)

def pec_limit():
	
	result = pyH2A('data/PEC/Limit/PEC_Limit.md', 'data/PEC/Limit')

	pprint.pprint(result.base_case.plugs['PEC_Plugin'].mol_H2_per_m2_per_day*3/24.)
	pprint.pprint(result.base_case.plugs['PEC_Plugin'].mol_H2_per_m2_per_day)
	pprint.pprint(result.base_case.plugs['PEC_Plugin'].total_solar_collection_area)


	#pprint.pprint(result.base_case.inp['Direct Capital Costs - Solar Concentrator'])
	#pprint.pprint(result.base_case.inp['Non-Depreciable Capital Costs'])
	#pprint.pprint(result.base_case.inp['PEC Cells']['Number'])

def pec_limit_no_concentration():

	result = pyH2A('data/PEC/No_Conc/PEC_Limit_No_Concentration.md', 'data/PEC/No_Conc')

	#pprint.pprint(result.base_case.inp['Non-Depreciable Capital Costs'])

def photocatalytic_base():
	#225.15652501997127 $/kg
	
	result = pyH2A('data/Photocatalytic/Base/Photocatalytic_Base.md', 'data/Photocatalytic/Base')
	

	pprint.pprint(result.meta_modules['Monte_Carlo_Analysis']['Module'].shortest_target_distance)
	#pprint.pprint(result.base_case.plugs['Photocatalytic_Plugin'].catalyst_amount_kg)
	#pprint.pprint(result.base_case.inp['Reactor Baggies'])
	#pprint.pprint(result.base_case.inp['Direct Capital Costs - Reactor Baggies'])
	#pprint.pprint(result.base_case.inp['Direct Capital Costs - Control System']['Hydrogen Area Sensors ($ per baggie)'])


	# from pyH2A.Discounted_Cash_Flow import discounted_cash_flow_function
	# import matplotlib.pyplot as plt
	# import numpy as np
	# data_points = np.arange(100, 10000, 100)
	# results = discounted_cash_flow_function('data/Photocatalytic/Base/Photocatalytic_Base.md', 
	# 										data_points,
	# 										np.array(['Reactor Baggies', 'Length (m)', 'Value']))
	# plt.plot(data_points, results, 'o-')
	# plt.show()

def photocatalytic_limit():

	result = pyH2A('data/Photocatalytic/Limit/Photocatalytic_Limit.md', 'data/Photocatalytic/Limit')
	pprint.pprint(result.base_case.plugs['Photocatalytic_Plugin'].catalyst_properties)

def technology_comparison():
	pec = pyH2A('data/PEC/Base/PEC_Base.md', 'data/PEC/Base')
	pc =  pyH2A('data/Photocatalytic/Base/Photocatalytic_Base.md', 'data/Photocatalytic/Base')
	pv_e =  pyH2A('data/PV_E/Base/PV_E_Base.md', 'data/PV_E/Base')

	pec_distances = pec.meta_modules['Monte_Carlo_Analysis']['Module'].distances
	pc_distances = pc.meta_modules['Monte_Carlo_Analysis']['Module'].distances
	pv_e_distances = pv_e.meta_modules['Monte_Carlo_Analysis']['Module'].distances

	print(ttest_ind(pv_e_distances, pc_distances))




def test():

	from pyH2A.Utilities.Energy_Conversion import Energy, eV, J, kJmol
	from scipy import constants as con

	reaction_energy_per_kg = Energy(2*1.229*con.Avogadro* (1000./2.), eV)
	print(reaction_energy_per_kg.J/1e6)
	print(Energy(141 * 1e6, J).kWh)
	print(Energy(285.83 * (1000./2.) * con.Avogadro, kJmol).J)

def lca():
	#result = pyH2A('data/Redox_Flow_batteries/261001_S1_PV_Wind_RFB_Consumer_Spain.md', '.') # 137 kg/kWh these 3 are from kra 506
	#result = pyH2A('data/Redox_Flow_batteries/261001_S1_PV_Wind_VRFB_Consumer_Spain.md', '.') # 137 kg/kWh
	#result = pyH2A('data/Redox_Flow_batteries/261001_S2_PV_RFB_Consumer_Spain.md', '.') # 137 kg/kWh	
	result = pyH2A('data/Redox_Flow_batteries/RFB_corresponding_KRA-507.md', '.') # 0.286 kg/kWh

	lca_plugin = result.base_case.plugs['LCA_Plugin']
	target = 'Climate change: total (excl. biogenic CO2) - Global warming potential (GWP100)'		
	print(lca_plugin.lca_results[target])

def main():
	#dcf_test()
	#optimization_test()
	#pv_e_base()
	#pv_e_limit()
	#pv_e_distance_time()
	#pec_base()
	#pec_limit()
	#pec_limit_no_concentration()
	#photocatalytic_base()
	#photocatalytic_limit()
	#technology_comparison()
	#test()
	lca()

	
if __name__ == '__main__':
	main()


