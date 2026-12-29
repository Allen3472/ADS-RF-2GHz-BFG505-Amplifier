import os
import sys
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_ds import dump_and_parse


def extract_curves(ds_path):
    _, sp, nf = dump_and_parse(ds_path)
    freqs = sorted(sp.keys())
    f_ghz, s21_db, s11_db, s22_db, vswr1, vswr2, k_vals, nf_vals = [], [], [], [], [], [], [], []
    for f in freqs:
        v = sp[f]
        s11, s21, s12, s22 = v["S[1,1]"], v["S[2,1]"], v["S[1,2]"], v["S[2,2]"]
        f_ghz.append(f / 1e9)
        s21_db.append(20 * math.log10(max(abs(s21), 1e-12)))
        s11_db.append(20 * math.log10(max(abs(s11), 1e-12)))
        s22_db.append(20 * math.log10(max(abs(s22), 1e-12)))
        vswr1.append((1 + abs(s11)) / max(1 - abs(s11), 1e-9))
        vswr2.append((1 + abs(s22)) / max(1 - abs(s22), 1e-9))
        det = s11 * s22 - s12 * s21
        k_vals.append((1 - abs(s11)**2 - abs(s22)**2 + abs(det)**2) / max(2 * abs(s12 * s21), 1e-12))
        nf_vals.append(nf.get(f, {}).get("nf[2]", float("nan")))
    return f_ghz, s21_db, s11_db, s22_db, vswr1, vswr2, k_vals, nf_vals


def main():
    ds_v2 = sys.argv[1] if len(sys.argv) > 1 else r"D:\ADS\Amp2G\sim\amp_v2_final.ds"
    ds_v3 = sys.argv[2] if len(sys.argv) > 2 else r"D:\ADS\Amp2G\sim\amp_v3_final.ds"
    out_png = sys.argv[3] if len(sys.argv) > 3 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "docs", "images", "rf_sparam_vswr_summary.png"
    )
    os.makedirs(os.path.dirname(out_png), exist_ok=True)

    f2, s21_2, s11_2, s22_2, v1_2, v2_2, k_2, nf_2 = extract_curves(ds_v2)
    f3, s21_3, s11_3, s22_3, v1_3, v2_3, k_3, nf_3 = extract_curves(ds_v3)

    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.35})
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), dpi=150)
    fig.suptitle("2 GHz 2-Stage BFG505 Microstrip Amplifier (1 mm FR4) — ADS Simulation Summary", fontsize=12.5, fontweight="bold", y=0.98)

    # 1. Gain S21
    ax = axes[0, 0]
    ax.plot(f2, s21_2, lw=2.2, color="#1f77b4", label="v2_final (Flatness/VSWR Balanced)")
    ax.plot(f3, s21_3, lw=1.9, ls="--", color="#ff7f0e", label="v3_final (Low-Noise Variant)")
    ax.axhline(12.0, color="#2ca02c", ls=":", lw=1.4, label="Target 12 dB")
    ax.fill_between([1.0, 3.0], 10.0, 14.0, color="#2ca02c", alpha=0.07)
    ax.set_title("Forward Gain S21 (1-3 GHz)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("S21 (dB)")
    ax.set_xlim(1.0, 3.0)
    ax.set_ylim(9.0, 20.0)
    ax.legend(fontsize=8, loc="upper right")

    # 2. Return Loss S11 / S22
    ax = axes[0, 1]
    ax.plot(f2, s11_2, lw=2.0, color="#1f77b4", label="v2 S11")
    ax.plot(f2, s22_2, lw=2.0, color="#d62728", label="v2 S22")
    ax.plot(f3, s11_3, lw=1.5, ls="--", color="#1f77b4", alpha=0.65, label="v3 S11")
    ax.plot(f3, s22_3, lw=1.5, ls="--", color="#d62728", alpha=0.65, label="v3 S22")
    ax.axhline(-9.54, color="#333333", ls=":", lw=1.4, label="-9.54 dB (VSWR = 2.0)")
    ax.set_title("Input / Output Return Loss (S11, S22)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Return Loss (dB)")
    ax.set_xlim(1.0, 3.0)
    ax.set_ylim(-30.0, -5.0)
    ax.legend(fontsize=8, loc="lower left", ncol=2)

    # 3. VSWR1 / VSWR2
    ax = axes[1, 0]
    ax.plot(f2, v1_2, lw=2.0, color="#1f77b4", label="v2 VSWR1 (max 1.78)")
    ax.plot(f2, v2_2, lw=2.0, color="#d62728", label="v2 VSWR2 (max 1.80)")
    ax.plot(f3, v1_3, lw=1.5, ls="--", color="#1f77b4", alpha=0.65, label="v3 VSWR1 (max 1.42)")
    ax.plot(f3, v2_3, lw=1.5, ls="--", color="#d62728", alpha=0.65, label="v3 VSWR2 (max 2.16)")
    ax.axhline(2.0, color="#333333", ls=":", lw=1.4, label="Spec VSWR <= 2.0")
    ax.set_title("Voltage Standing Wave Ratio (VSWR)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("VSWR")
    ax.set_xlim(1.0, 3.0)
    ax.set_ylim(1.0, 2.4)
    ax.legend(fontsize=8, loc="upper right", ncol=2)

    # 4. Noise Figure & Rollett Stability Factor K
    ax = axes[1, 1]
    l1 = ax.plot(f2, nf_2, lw=2.0, color="#9467bd", label="v2 NF (2 GHz: 5.36 dB)")
    l2 = ax.plot(f3, nf_3, lw=2.0, ls="--", color="#2ca02c", label="v3 NF (2 GHz: 4.01 dB)")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("Noise Figure NF (dB)", color="#333333")
    ax.set_xlim(1.0, 3.0)
    ax.set_ylim(2.0, 7.2)
    ax2 = ax.twinx()
    l3 = ax2.plot(f2, k_2, lw=1.5, ls="-.", color="#8c564b", alpha=0.8, label="v2 Stability K (min 18.1)")
    ax2.set_ylabel("Rollett Stability Factor K", color="#8c564b")
    ax2.tick_params(axis="y", labelcolor="#8c564b")
    ax2.grid(False)
    lines = l1 + l2 + l3
    ax.legend(lines, [l.get_label() for l in lines], fontsize=8, loc="upper left")
    ax.set_title("Noise Figure (NF) & Stability Factor K (K >> 1)")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_png, dpi=150)
    print(f"Saved chart: {out_png}")


if __name__ == "__main__":
    main()
