import sys, re, math, subprocess, os

def dump_and_parse(ds_path):
    hpeesof = r"D:\Program Files\Keysight\ADS2020"
    env = os.environ.copy()
    env["HPEESOF_DIR"] = hpeesof
    env["PATH"] = f"{hpeesof}\\bin;{hpeesof}\\lib\\win32_64;" + env["PATH"]
    out = subprocess.check_output([f"{hpeesof}\\bin\\dsdump.exe", ds_path], env=env, text=True)
    blocks = out.split("##############################################################################")
    dc = {}
    sp = {}
    nf = {}
    for b in blocks:
        m_name = re.search(r'Vectorset name:\s*"([^"]+)"', b)
        if not m_name:
            continue
        vs_name = m_name.group(1)
        m_ind = re.search(r'Independent number of variables:\s*(\d+)', b)
        m_dep = re.search(r'Dependent number of variables:\s*(\d+)', b)
        if not m_ind or not m_dep:
            continue
        ind_n, dep_n = int(m_ind.group(1)), int(m_dep.group(1))
        vars_m = re.findall(r'^\s+\d+:\s+"([^"]+)"\s+\d+\s+([rc])', b, re.M)
        vnames = [v[0] for v in vars_m[ind_n:ind_n+dep_n]]
        vtypes = [v[1] for v in vars_m[ind_n:ind_n+dep_n]]
        if "Number of points:" not in b:
            continue
        data_part = b.split("Number of points:")[1]
        lines = [l.strip() for l in data_part.splitlines() if l.strip()][1:]
        idx = 0
        while idx < len(lines):
            m = re.match(r'\d+:\s*([0-9eE.+\-]+)', lines[idx])
            if not m:
                break
            xval = float(m.group(1))
            idx += 1
            vals = {}
            for vn, vt in zip(vnames, vtypes):
                if vt == 'r':
                    vals[vn] = float(lines[idx])
                else:
                    parts = lines[idx].strip("()").split(',')
                    vals[vn] = complex(float(parts[0]), float(parts[1]))
                idx += 1
            if "DC" in vs_name:
                dc.update(vals)
            if "S[2,1]" in vals:
                sp[xval] = vals
            if "nf[2]" in vals:
                nf[xval] = vals
    return dc, sp, nf

def summarize(ds_path):
    dc, sp, nf = dump_and_parse(ds_path)
    if dc:
        vc = dc.get("vc", float('nan'))
        vb = dc.get("vb", float('nan'))
        ve = dc.get("ve", 0.0)
        icc = -dc.get("VCC.i", float('nan')) * 1000.0
        print(f"DC: Vcc={dc.get('vcc',0):.2f}V, Vc={vc:.3f}V, Vb={vb:.3f}V, Ve={ve:.3f}V, Vce={vc-ve:.3f}V, Icc={icc:.2f}mA, Pdiss={(vc-ve)*icc:.1f}mW")
    freqs = sorted(sp.keys())
    s21_list, s11_list, s22_list, vswr1_list, vswr2_list, k_list, nf_list = [], [], [], [], [], [], []
    print(f"{'Freq(GHz)':>9} | {'S21(dB)':>7} | {'MAG(dB)':>7} | {'S11(dB)':>7} | {'S22(dB)':>7} | {'VSWR1':>5} | {'VSWR2':>5} | {'K':>5} | {'NF(dB)':>6} | {'NFmin':>5}")
    print("-" * 90)
    for f in freqs:
        v = sp[f]
        s11, s21, s12, s22 = v['S[1,1]'], v['S[2,1]'], v['S[1,2]'], v['S[2,2]']
        s21db = 20 * math.log10(max(abs(s21), 1e-12))
        s11db = 20 * math.log10(max(abs(s11), 1e-12))
        s22db = 20 * math.log10(max(abs(s22), 1e-12))
        vswr1 = (1 + abs(s11)) / max(1 - abs(s11), 1e-9)
        vswr2 = (1 + abs(s22)) / max(1 - abs(s22), 1e-9)
        det = s11 * s22 - s12 * s21
        k = (1 - abs(s11)**2 - abs(s22)**2 + abs(det)**2) / max(2 * abs(s12 * s21), 1e-12)
        if k >= 1.0:
            mag = 10 * math.log10(abs(s21)/max(abs(s12),1e-12) * (k - math.sqrt(k*k - 1)))
        else:
            mag = 10 * math.log10(abs(s21)/max(abs(s12),1e-12))
        nf_v = nf.get(f, {})
        nf2 = nf_v.get('nf[2]', float('nan'))
        nfmin = nf_v.get('NFmin', float('nan'))
        s21_list.append(s21db); s11_list.append(s11db); s22_list.append(s22db)
        vswr1_list.append(vswr1); vswr2_list.append(vswr2); k_list.append(k); nf_list.append(nf2)
        if len(freqs) <= 25 or abs((f/1e9)*10 - round((f/1e9)*10)) < 1e-6 and int(round((f/1e9)*10)) % 2 == 0:
            print(f"{f/1e9:9.2f} | {s21db:7.2f} | {mag:7.2f} | {s11db:7.2f} | {s22db:7.2f} | {vswr1:5.2f} | {vswr2:5.2f} | {k:5.2f} | {nf2:6.2f} | {nfmin:5.2f}")
    if s21_list:
        flat = max(s21_list) - min(s21_list)
        # Find 2.0 GHz
        f2 = min(freqs, key=lambda x: abs(x - 2e9))
        i2 = freqs.index(f2)
        print("-" * 80)
        print(f"Summary (1-3 GHz): S21@2GHz={s21_list[i2]:.2f} dB, S21=[{min(s21_list):.2f}, {max(s21_list):.2f}] dB, Flatness=+/-{flat/2:.2f} dB ({flat:.2f} dB p-p)")
        print(f"  Max VSWR1={max(vswr1_list):.2f} (S11<={max(s11_list):.2f}dB), Max VSWR2={max(vswr2_list):.2f} (S22<={max(s22_list):.2f}dB)")
        print(f"  Min K={min(k_list):.2f}, NF@2GHz={nf_list[i2]:.2f} dB, Max NF={max(nf_list):.2f} dB")

if __name__ == "__main__":
    summarize(sys.argv[1])
