import numpy as np
import matplotlib.pyplot as plt


def solve_ad_htc_cycle(
    t_amb_c: float = 28.0,
    p_amb_bar: float = 1.013,
    pressure_ratio: float = 12.0,
    tit_k: float = 1300.0,
    air_mass_kg_s: float = 10.0,
    eta_comp: float = 0.86,
    eta_turb: float = 0.89,
    biogas_share: float = 0.45,
    hydrochar_boost: float = 0.20,
    steam_high_bar: float = 40.0,
    steam_cond_bar: float = 0.12,
    eta_steam_turb: float = 0.83,
) -> dict:
    gamma = 1.4
    cp_gas = 1.04

    T1 = t_amb_c + 273.15
    P1 = p_amb_bar * 100.0
    P2 = P1 * pressure_ratio

    # Gas cycle compression & fuel-enhanced expansion
    T2s = T1 * (pressure_ratio ** ((gamma - 1.0) / gamma))
    T2 = T1 + (T2s - T1) / max(eta_comp, 0.5)

    enhancement = 1.0 + 0.45 * biogas_share + hydrochar_boost
    T3 = tit_k
    T4s = T3 / (pressure_ratio ** ((gamma - 1.0) / gamma))
    T4 = T3 - eta_turb * (T3 - T4s)

    m_fuel = air_mass_kg_s * (0.015 + 0.012 * biogas_share + 0.006 * hydrochar_boost)
    m_gas = air_mass_kg_s + m_fuel

    h1, h2, h3, h4 = cp_gas * T1, cp_gas * T2, cp_gas * T3, cp_gas * T4
    W_comp_mw = air_mass_kg_s * (h2 - h1) / 1000.0
    Q_comb_mw = m_gas * (h3 - h2) / 1000.0 * enhancement
    W_turb_mw = m_gas * (h3 - h4) / 1000.0
    W_gas_net_mw = W_turb_mw - W_comp_mw
    eta_gas = (W_gas_net_mw / max(Q_comb_mw, 1e-6)) * 100.0

    # HTC steam recovery loop (approximate Rankine states)
    sf_c, sg_c = 0.755, 8.008
    hf_c, hg_c = 225.9, 2599.2
    v_f = 0.001014

    w_pump_kj = v_f * max((steam_high_bar - steam_cond_bar) * 100.0, 100.0)
    h2s = hf_c + w_pump_kj
    s2s = sf_c + 0.004

    q_avail_mw = max(m_gas * cp_gas * max(T4 - 430.0, 60.0) / 1000.0, 0.5)
    m_steam = min(air_mass_kg_s * 0.40, q_avail_mw * 1000.0 / 2650.0)

    h3s = 3175.0 + 90.0 * (steam_high_bar / 40.0 - 1.0) + 50.0 * hydrochar_boost
    s3s = 6.74 + 0.10 * hydrochar_boost
    x4_id = np.clip((s3s - sf_c) / max(sg_c - sf_c, 1e-6), 0.70, 0.99)
    h4s_id = hf_c + x4_id * (hg_c - hf_c)
    h4s = h3s - eta_steam_turb * (h3s - h4s_id)
    s4s = sf_c + ((h4s - hf_c) / max(hg_c - hf_c, 1e-6)) * (sg_c - sf_c)

    W_steam_mw = m_steam * max((h3s - h4s) - w_pump_kj, 0.0) / 1000.0
    Q_steam_mw = m_steam * max(h3s - h2s, 1.0) / 1000.0
    eta_steam = (W_steam_mw / max(Q_steam_mw, 1e-6)) * 100.0

    P_net_mw = W_gas_net_mw + W_steam_mw
    Q_base_mw = Q_comb_mw / max(enhancement, 1e-6) * (1.0 + 0.2 * hydrochar_boost)
    eta_combined = (P_net_mw / max(Q_base_mw, 1e-6)) * 100.0
    htc_coverage = min(100.0, (Q_steam_mw / max(q_avail_mw * 1.15, 1e-6)) * 100.0)

    # T-H curves
    H_c, T_c = np.linspace(0, W_comp_mw, 20), np.linspace(T1, T2, 20)
    H_b, T_b = np.linspace(W_comp_mw, W_comp_mw + Q_comb_mw, 20), np.linspace(T2, T3, 20)
    H_e, T_e = np.linspace(0, W_turb_mw, 20), np.linspace(T3, T4, 20)
    H_h, T_h = np.linspace(0, Q_steam_mw, 20), np.linspace(T4, max(T4 - 300.0, 420.0), 20)

    # h-s dome & loop
    T_dome = np.linspace(273.16, 647.0, 70)
    s_liq = 0.001 + 0.0112 * (T_dome - 273.15)
    s_vap = np.maximum(9.15 - 0.0145 * (T_dome - 273.15), s_liq + 0.05)
    h_liq = 4.18 * (T_dome - 273.15)
    h_vap = np.maximum(2501.0 + 1.8 * (T_dome - 273.15) - 0.004 * (T_dome - 273.15) ** 2, h_liq + 50.0)

    states = [
        {"Node": "1 (Comp In)", "Fluid": "Air", "P (bar)": round(p_amb_bar, 2), "T (K)": round(T1, 1), "h (kJ/kg)": round(h1, 1)},
        {"Node": "2 (Comp Out)", "Fluid": "Compressed Air", "P (bar)": round(P2 / 100.0, 2), "T (K)": round(T2, 1), "h (kJ/kg)": round(h2, 1)},
        {"Node": "3 (Turb In)", "Fluid": "AD+HTC Gas", "P (bar)": round(P2 / 100.0, 2), "T (K)": round(T3, 1), "h (kJ/kg)": round(h3, 1)},
        {"Node": "4 (Exhaust)", "Fluid": "Flue Gas", "P (bar)": round(p_amb_bar, 2), "T (K)": round(T4, 1), "h (kJ/kg)": round(h4, 1)},
        {"Node": "S3 (Boiler Out)", "Fluid": "HTC Steam", "P (bar)": round(steam_high_bar, 2), "T (K)": 773.0, "h (kJ/kg)": round(h3s, 1)},
        {"Node": "S4 (Cond In)", "Fluid": "Wet Steam", "P (bar)": round(steam_cond_bar, 2), "T (K)": 325.0, "h (kJ/kg)": round(h4s, 1)},
    ]

    return {
        "metrics": {
            "P_net_mw": P_net_mw,
            "W_gas_net_mw": W_gas_net_mw,
            "W_steam_mw": W_steam_mw,
            "eta_gas": eta_gas,
            "eta_steam": eta_steam,
            "eta_combined": eta_combined,
            "htc_coverage": htc_coverage,
            "enhancement": enhancement,
        },
        "t_h": (H_c, T_c, H_b, T_b, H_e, T_e, H_h, T_h),
        "h_s": (s_liq, h_liq, s_vap, h_vap, [sf_c, s2s, s3s, s4s, sf_c], [hf_c, h2s, h3s, h4s, hf_c]),
        "states": states,
    }


def make_charts(sim: dict):
    plt.rcParams.update({
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.3,
    })

    s_liq, h_liq, s_vap, h_vap, s_cyc, h_cyc = sim["h_s"]
    fig_hs, ax_hs = plt.subplots(figsize=(6.5, 4.2), dpi=150)
    ax_hs.plot(s_liq, h_liq, color="#78716c", ls="--", lw=1.2, label="Dome")
    ax_hs.plot(s_vap, h_vap, color="#78716c", ls="--", lw=1.2)
    ax_hs.plot(s_cyc, h_cyc, color="#115e59", lw=2.3, marker="o", label="HTC Steam Cycle")
    ax_hs.set_title("HTC Steam Cycle — h–s Chart")
    ax_hs.set_xlabel("Entropy, s (kJ/kg·K)")
    ax_hs.set_ylabel("Enthalpy, h (kJ/kg)")
    ax_hs.legend(frameon=False)
    fig_hs.tight_layout()

    H_c, T_c, H_b, T_b, H_e, T_e, H_h, T_h = sim["t_h"]
    fig_th, ax_th = plt.subplots(figsize=(6.5, 4.2), dpi=150)
    ax_th.plot(H_c, T_c, color="#1d4ed8", lw=2.2, label="Compression")
    ax_th.plot(H_b, T_b, color="#b45309", lw=2.2, label="Fuel-Enhanced Heating")
    ax_th.plot(H_e, T_e, color="#0f766e", lw=2.2, label="Expansion")
    ax_th.plot(H_h, T_h, color="#6d28d9", ls="-.", lw=2.0, label="HRSG Recovery")
    ax_th.set_title("Gas Cycle Processes — T–H Chart")
    ax_th.set_xlabel("Enthalpy / Heat Rate, H (MW)")
    ax_th.set_ylabel("Temperature, T (K)")
    ax_th.legend(frameon=False)
    fig_th.tight_layout()

    return fig_hs, fig_th


def build_report_md(params: dict, sim: dict) -> str:
    m = sim["metrics"]
    lines = [
        "# AD-HTC Fuel-Enhanced Gas Cycle Report",
        "",
        "## Inputs",
        f"- Pressure ratio: {params['pressure_ratio']:.1f}",
        f"- Turbine inlet temperature: {params['tit_k']:.0f} K",
        f"- AD biogas share: {params['biogas_share']*100:.0f}%",
        f"- HTC hydrochar boost: {params['hydrochar_boost']*100:.0f}%",
        f"- Steam pressures: {params['steam_high_bar']:.1f} bar / {params['steam_cond_bar']:.2f} bar",
        "",
        "## Outputs",
        f"- Net combined power: {m['P_net_mw']:.2f} MW",
        f"- Gas cycle efficiency: {m['eta_gas']:.1f}%",
        f"- HTC steam efficiency: {m['eta_steam']:.1f}%",
        f"- Combined efficiency: {m['eta_combined']:.1f}%",
        f"- HTC heat coverage: {m['htc_coverage']:.1f}%",
    ]
    return "\n".join(lines)

