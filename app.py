import streamlit as st
from thermo import solve_ad_htc_cycle, make_charts, build_report_md

st.set_page_config(page_title="AD-HTC Gas Cycle Lab", layout="wide")

st.markdown(
    """
    <style>
      .banner {
        background: #f5f3ee;
        border-left: 5px solid #115e59;
        padding: 1rem 1.25rem;
        border-radius: 8px;
        margin-bottom: 1rem;
      }
      .banner h1 { margin: 0; font-size: 1.5rem; color: #1c1917; }
      .banner p { margin: 0.25rem 0 0; color: #57534e; }
    </style>
    <div class="banner">
      <h1>AD-HTC Fuel-Enhanced Gas Cycle</h1>
      <p>Interactive schematic, Analyze report trigger, HTC steam h–s chart, and gas-cycle T–H chart</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Design Parameters")
    t_amb_c = st.slider("Ambient Temp (°C)", 10.0, 45.0, 28.0, 1.0)
    pressure_ratio = st.slider("Pressure Ratio", 4.0, 24.0, 12.0, 0.5)
    tit_k = st.slider("Turbine Inlet Temp (K)", 1050.0, 1550.0, 1300.0, 10.0)
    air_mass_kg_s = st.slider("Air Mass Flow (kg/s)", 4.0, 25.0, 10.0, 0.5)
    biogas_share = st.slider("AD Biogas Share", 0.0, 1.0, 0.45, 0.05)
    hydrochar_boost = st.slider("HTC Hydrochar Boost", 0.0, 0.5, 0.20, 0.02)
    steam_high_bar = st.slider("Steam Boiler P (bar)", 15.0, 75.0, 40.0, 1.0)
    steam_cond_bar = st.slider("Condenser P (bar)", 0.05, 0.50, 0.12, 0.01)
    analyze = st.button("Analyze", type="primary", use_container_width=True)

st.subheader("System Schematic")
st.components.v1.html(
    """
    <svg viewBox="0 0 960 195" width="100%" style="background:#fafaf9;border:1px solid #d6d3d1;border-radius:10px;font-family:sans-serif">
      <rect x="20" y="25" width="160" height="60" rx="8" fill="#115e59"/>
      <text x="100" y="60" text-anchor="middle" fill="#fff" font-size="13" font-weight="700">AD Digester</text>

      <rect x="20" y="110" width="160" height="60" rx="8" fill="#78350f"/>
      <text x="100" y="145" text-anchor="middle" fill="#fff" font-size="13" font-weight="700">HTC Reactor</text>

      <polygon points="240,40 320,18 320,92 240,70" fill="#44403c"/>
      <text x="285" y="60" text-anchor="middle" fill="#fff" font-size="12" font-weight="700">Comp</text>

      <rect x="380" y="25" width="175" height="60" rx="8" fill="#b45309"/>
      <text x="467" y="60" text-anchor="middle" fill="#fff" font-size="13" font-weight="700">Combustor</text>

      <polygon points="615,18 700,45 700,70 615,95" fill="#1c1917"/>
      <text x="652" y="60" text-anchor="middle" fill="#fff" font-size="12" font-weight="700">Turbine</text>

      <rect x="760" y="98" width="180" height="72" rx="8" fill="#0f766e"/>
      <text x="850" y="130" text-anchor="middle" fill="#fff" font-size="12" font-weight="700">HRSG &amp; Steam Loop</text>
      <text x="850" y="150" text-anchor="middle" fill="#ccfbf1" font-size="11">h–s &amp; T–H Report</text>

      <line x1="180" y1="55" x2="240" y2="55" stroke="#115e59" stroke-width="2.5"/>
      <line x1="320" y1="55" x2="380" y2="55" stroke="#44403c" stroke-width="2.5"/>
      <line x1="180" y1="140" x2="380" y2="70" stroke="#78350f" stroke-width="2" stroke-dasharray="5 4"/>
      <line x1="555" y1="55" x2="615" y2="55" stroke="#b45309" stroke-width="2.5"/>
      <line x1="700" y1="55" x2="760" y2="128" stroke="#0f766e" stroke-width="2.5"/>
    </svg>
    """,
    height=208,
)

params = {
    "t_amb_c": t_amb_c,
    "pressure_ratio": pressure_ratio,
    "tit_k": tit_k,
    "air_mass_kg_s": air_mass_kg_s,
    "biogas_share": biogas_share,
    "hydrochar_boost": hydrochar_boost,
    "steam_high_bar": steam_high_bar,
    "steam_cond_bar": steam_cond_bar,
}

if analyze or "sim" not in st.session_state:
    st.session_state["sim"] = solve_ad_htc_cycle(**params)
    st.session_state["params"] = params

sim = st.session_state["sim"]
m = sim["metrics"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Net Power", f"{m['P_net_mw']:.2f} MW")
c2.metric("Gas η", f"{m['eta_gas']:.1f}%")
c3.metric("HTC Steam η", f"{m['eta_steam']:.1f}%")
c4.metric("HTC Coverage", f"{m['htc_coverage']:.1f}%")

fig_hs, fig_th = make_charts(sim)
col_a, col_b = st.columns(2)
with col_a:
    st.pyplot(fig_hs, use_container_width=True)
with col_b:
    st.pyplot(fig_th, use_container_width=True)

st.dataframe(sim["states"], use_container_width=True, hide_index=True)

md_report = build_report_md(st.session_state["params"], sim)
st.download_button(
    "Download Report (Markdown)",
    data=md_report.encode("utf-8"),
    file_name="ad_htc_report.md",
    mime="text/markdown",
)
