import sys, math
sys.path.insert(0, r'D:\ADS\Amp2G\sim')
import sim_runner, parse_ds

def eval_net(x, step_ghz=0.2, name="amp_v2"):
    lin1, lsin1, lmid1, lmid2, lout1, lsout1, chp, rhp, req, leq, rf2, lf2 = x
    net = f'''Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no TopDesignName="{name}" Temp=16.85
#uselib "RfTransistorLibrary" , "pb_phl_BFG505_19921213"

model MSub1 MSUB H=1 mm Er=4.4 Mur=1 Cond=5.8e7 Hu=1.0e+33 mm T=0.035 mm TanD=0.02 Rough=0 mm

V_Source:VCC vcc 0 Type="V_DC" Vdc=8 V SaveCurrent=yes
C:Cbp1 vcc 0 C=100 pF

; Input matching (1mm FR4 microstrip)
Port:Term1 p1 0 Num=1 Z=50 Ohm Noise=yes
MLIN:TL_in p1 n_in1 Subst="MSub1" W=1.9 mm L={lin1:.3f} mm
MLOC:ST_in n_in1 Subst="MSub1" W=1.0 mm L={lsin1:.3f} mm
C:Cin n_in1 vb1 C=100 pF

; Stage 1: Q1 biased at ~7.2mA, Vce~5.8V (VSWR1 < 1.85 natively, low NF)
pb_phl_BFG505_19921213:Q1 vc1 vb1 0 0
R:Rc1 vcc vcr1 R=300 Ohm
C:Cbp_c1 vcr1 0 C=100 pF
L:RFC1 vcr1 vc1 L=100 nH
R:Rb1 vcr1 vb1 R=110 kOhm

; Interstage: 2nd-order High-Pass Gain Equalizer (Chp || Rhp in series + Ceq-Req-Leq in shunt)
C:Cinter vc1 n_mid0 C=100 pF
MLIN:TL_m1 n_mid0 n_eqin Subst="MSub1" W=1.9 mm L={lmid1:.3f} mm
C:Chp n_eqin n_mid1 C={chp:.3f} pF
R:Rhp n_eqin n_mid1 R={rhp:.1f} Ohm
C:Ceq n_mid1 n_eq0 C=100 pF
R:Req n_eq0 n_eq1 R={req:.2f} Ohm
L:Leq n_eq1 0 L={leq:.3f} nH
MLIN:TL_m2 n_mid1 vb2 Subst="MSub1" W=1.9 mm L={lmid2:.3f} mm

; Stage 2: Q2 biased at ~10.4mA, Vce~5.9V + shunt RL feedback
pb_phl_BFG505_19921213:Q2 vc2 vb2 0 0
R:Rc2 vcc vcr2 R=200 Ohm
C:Cbp_c2 vcr2 0 C=100 pF
L:RFC2 vcr2 vc2 L=100 nH
R:Rb2 vcr2 vb2 R=75 kOhm
C:Cf2 vb2 n_fb2a C=100 pF
R:Rf2 n_fb2a n_fb2b R={rf2:.1f} Ohm
L:Lf2 n_fb2b vc2 L={lf2:.3f} nH

; Output matching (1mm FR4 microstrip)
C:Cout vc2 n_out1 C=100 pF
MLOC:ST_out n_out1 Subst="MSub1" W=1.0 mm L={lsout1:.3f} mm
MLIN:TL_out n_out1 p2 Subst="MSub1" W=1.9 mm L={lout1:.3f} mm
Port:Term2 p2 0 Num=2 Z=50 Ohm Noise=yes

DC:DC1
SweepPlan:SP1_stim Start=1 GHz Stop=3 GHz Step={step_ghz} GHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP1_stim" CalcS=yes CalcNoise=yes
'''
    ds = sim_runner.run_sim(net, name)
    if not ds:
        return 1e9, None
    _, sp, nf = parse_ds.dump_and_parse(ds)
    freqs = sorted(sp.keys())
    s21s, s11s, s22s, ks, nfs = [], [], [], [], []
    for f in freqs:
        v = sp[f]
        s11, s21, s12, s22 = v['S[1,1]'], v['S[2,1]'], v['S[1,2]'], v['S[2,2]']
        s21s.append(20*math.log10(max(abs(s21), 1e-12)))
        s11s.append(20*math.log10(max(abs(s11), 1e-12)))
        s22s.append(20*math.log10(max(abs(s22), 1e-12)))
        det = s11*s22 - s12*s21
        k = (1 - abs(s11)**2 - abs(s22)**2 + abs(det)**2) / max(2*abs(s12*s21), 1e-12)
        ks.append(k)
        nfs.append(nf.get(f, {}).get('nf[2]', 5.0))
    cost = 0.0
    for s21, s11, s22, k in zip(s21s, s11s, s22s, ks):
        cost += 4.0 * (s21 - 12.8)**2
        if s21 < 11.8: cost += 30.0 * (11.8 - s21)**2
        if s11 > -11.5: cost += 20.0 * (s11 + 11.5)**2
        if s22 > -11.5: cost += 20.0 * (s22 + 11.5)**2
        if k < 1.2: cost += 50.0 * (1.2 - k)**2
    flat = max(s21s) - min(s21s)
    if flat > 2.0: cost += 15.0 * (flat - 2.0)**2
    nf_mid = nfs[len(nfs)//2]
    return cost, (min(s21s), max(s21s), max(s11s), max(s22s), min(ks), nf_mid)

bounds = [
    (2.0, 20.0),   # lin1
    (0.5, 14.0),   # lsin1
    (2.0, 20.0),   # lmid1
    (2.0, 20.0),   # lmid2
    (2.0, 20.0),   # lout1
    (0.5, 14.0),   # lsout1
    (0.5, 8.0),    # chp (pF)
    (80.0, 1000.0),# rhp (Ohm)
    (5.0, 100.0),  # req (Ohm)
    (0.5, 15.0),   # leq (nH)
    (150.0, 2000.0),# rf2 (Ohm)
    (1.0, 30.0),   # lf2 (nH)
]
names = ["lin1","lsin1","lmid1","lmid2","lout1","lsout1","chp","rhp","req","leq","rf2","lf2"]

x = [6.0, 2.0, 6.0, 6.0, 6.0, 2.0, 1.8, 300.0, 22.0, 3.0, 560.0, 10.0]
steps = [3.0, 2.0, 3.0, 3.0, 3.0, 2.0, 0.8, 120.0, 10.0, 1.5, 200.0, 5.0]

best_c, best_info = eval_net(x)
print(f"Init: cost={best_c:.2f}, S21=[{best_info[0]:.2f},{best_info[1]:.2f}], S11<={best_info[2]:.1f}, S22<={best_info[3]:.1f}, K>={best_info[4]:.2f}, NF@2G={best_info[5]:.2f}")

for rnd in range(4):
    for i in range(len(x)):
        for sign in (+1, -1):
            cand = list(x)
            cand[i] = max(bounds[i][0], min(bounds[i][1], cand[i] + sign * steps[i]))
            if abs(cand[i] - x[i]) < 1e-6:
                continue
            c, info = eval_net(cand)
            if c < best_c:
                best_c, best_info, x = c, info, cand
                print(f"  R{rnd} {names[i]}={x[i]:.2f} -> cost={best_c:.2f}, S21=[{info[0]:.2f},{info[1]:.2f}], S11<={info[2]:.1f}, S22<={info[3]:.1f}, K>={info[4]:.2f}, NF@2G={info[5]:.2f}")
                break
    steps = [s * 0.55 for s in steps]

print("\nBEST PARAMS:")
for n, v in zip(names, x):
    print(f"  {n:8s} = {v:.2f}")

eval_net(x, step_ghz=0.05, name="amp_v2_final")
parse_ds.summarize(r'D:\ADS\Amp2G\sim\amp_v2_final.ds')
