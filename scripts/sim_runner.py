import subprocess, os, sys
sys.path.insert(0, r'D:\ADS\Amp2G\sim')
import parse_ds

HPEESOF = r'D:\Program Files\Keysight\ADS2020'

def run_sim(net_text, name="sim_run"):
    env = os.environ.copy()
    env['HPEESOF_DIR'] = HPEESOF
    env['COMPL_DIR'] = HPEESOF
    env['SIMARCH'] = 'win32_64'
    env['PYTHONHOME'] = HPEESOF + r'\tools\python'
    env['AGILEESOFD_LICENSE_FILE'] = '27009@localhost'
    env['PATH'] = ';'.join([
        HPEESOF + r'\bin',
        HPEESOF + r'\lib\win32_64',
        HPEESOF + r'\adsptolemy\lib.win32_64',
        HPEESOF + r'\circuit\lib.win32_64',
        HPEESOF + r'\tools\win32_64\bin',
        env['PATH']
    ])
    net_path = rf'D:\ADS\Amp2G\sim\{name}.net'
    ds_path = rf'D:\ADS\Amp2G\sim\{name}.ds'
    with open(net_path, 'w') as f:
        f.write(net_text)
    res = subprocess.run(
        [HPEESOF + r'\bin\hpeesofsim.exe', f'{name}.net'],
        cwd=r'D:\ADS\Amp2G\sim', env=env,
        capture_output=True, text=True
    )
    if res.returncode != 0:
        print("SIM ERROR:", res.stdout[-500:], res.stderr[-500:])
        return None
    return ds_path

if __name__ == "__main__":
    for rb, rc in [(240, 560), (160, 430), (110, 300), (75, 200)]:
        net = f'''Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no TopDesignName="sweep_ic" Temp=16.85
#uselib "RfTransistorLibrary" , "pb_phl_BFG505_19921213"
pb_phl_BFG505_19921213:Q1 vc vb 0 0
V_Source:VCC vcc 0 Type="V_DC" Vdc=8 V SaveCurrent=yes
R:Rc vcc vc_r R={rc} Ohm
L:RFC vc_r vc L=100 nH
R:Rb1 vc_r vb R={rb} kOhm
C:Cin pin1 vb C=100 pF
C:Cout vc pin2 C=100 pF
Port:Term1 pin1 0 Num=1 Z=50 Ohm Noise=yes
Port:Term2 pin2 0 Num=2 Z=50 Ohm Noise=yes
DC:DC1
SweepPlan:SP1_stim Start=1 GHz Stop=3 GHz Step=0.5 GHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP1_stim" CalcS=yes CalcNoise=yes
'''
        ds = run_sim(net, "sweep_ic")
        if ds:
            print(f"\n=== Rb={rb}k, Rc={rc} ===")
            parse_ds.summarize(ds)
