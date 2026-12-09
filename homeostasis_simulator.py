import random
import pandas as pd
import altair as alt
import streamlit as st

# -----------------------------------------------------------------------------
# Page Configuration (Must be the first Streamlit command)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="PhysioCircuit Lab | Interactive Homeostasis Simulator",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# Physiological Systems Database (Modell et al., 2015; Billman, 2020; Kuang, 2023)
# -----------------------------------------------------------------------------
SYSTEMS = {
    "Mean Arterial Pressure (MAP)": {
        "unit": "mmHg",
        "set_point": 93.0,
        "viable_range": (60.0, 140.0),
        "initial_perturbation": 25.0,
        "noise_amplitude": 1.5,
        "sensor": "Arterial Baroreceptors (Carotid Sinus & Aortic Arch)",
        "control_center": "Medullary Cardiovascular Center (NTS, RVLM, NA)",
        "effectors": "Heart (SA Node, Myocardium) & Systemic Arterioles",
        "effector_response": "Chronotropy/Inotropy adjustment & Vasoconstriction/Vasodilation",
        "controlled_variables": "Heart Rate (HR), Stroke Volume (SV), Total Peripheral Resistance (TPR)",
        "set_point_shift_label": "Chronic Stress / Sympathetic Resetting (115.0 mmHg)",
        "set_point_shift_value": 115.0,
        "perturbations": [
            {"name": "Acute Hemorrhage (Hypovolemia)", "effect": -25.0, "desc": "Sudden blood volume loss drops venous return and MAP."},
            {"name": "Acute Epinephrine Surge", "effect": 20.0, "desc": "Sympathetic surge increases cardiac output and vascular tone."},
            {"name": "Orthostatic Standing (Gravity)", "effect": -10.0, "desc": "Venous pooling in lower extremities reduces preload."},
            {"name": "Vasopressor Bolus", "effect": 15.0, "desc": "Exogenous arteriolar vasoconstriction elevates TPR."},
        ],
    },
    "Core Body Temperature": {
        "unit": "°C",
        "set_point": 37.0,
        "viable_range": (34.0, 41.5),
        "initial_perturbation": 2.0,
        "noise_amplitude": 0.15,
        "sensor": "Central & Peripheral Thermoreceptors (POAH & Skin)",
        "control_center": "Hypothalamic Thermoregulatory Center (Preoptic Area)",
        "effectors": "Cutaneous Blood Vessels, Eccrine Sweat Glands, Skeletal Muscle",
        "effector_response": "Cutaneous Vasodilation/Vasoconstriction, Sweating, Shivering",
        "controlled_variables": "Rate of Evaporative, Radiative & Metabolic Heat Exchange",
        "set_point_shift_label": "Pyrogenic Fever (PGE2 Set-Point Shift to 39.0 °C)",
        "set_point_shift_value": 39.0,
        "perturbations": [
            {"name": "Arctic Cold Exposure", "effect": -2.2, "desc": "Rapid conductive and convective heat loss."},
            {"name": "Humid Heatwave (Exertional Load)", "effect": 2.0, "desc": "Impaired evaporative cooling raises core heat."},
            {"name": "Vigorous Exercise", "effect": 1.2, "desc": "Increased skeletal muscle metabolic thermogenesis."},
            {"name": "Cold-Water Immersion", "effect": -1.8, "desc": "High thermal conductivity accelerates heat loss."},
        ],
    },
    "Blood Glucose Concentration": {
        "unit": "mg/dL",
        "set_point": 90.0,
        "viable_range": (45.0, 200.0),
        "initial_perturbation": 60.0,
        "noise_amplitude": 2.5,
        "sensor": "Pancreatic Islet Chemosensors (β & α cells) & Hypothalamus",
        "control_center": "Endocrine Pancreas (Islets of Langerhans)",
        "effectors": "Hepatocytes, Skeletal Muscle & Adipose Tissue",
        "effector_response": "Insulin-mediated GLUT4 uptake & Glycogenesis / Glucagon-driven Glycogenolysis",
        "controlled_variables": "Rates of Cellular Glucose Uptake & Hepatic Glucose Output",
        "set_point_shift_label": "Insulin-Resistant Allostatic Resetting (140.0 mg/dL)",
        "set_point_shift_value": 140.0,
        "perturbations": [
            {"name": "High-Carbohydrate Meal", "effect": 60.0, "desc": "Rapid intestinal glucose absorption into portal blood."},
            {"name": "Intense Fasting Exercise", "effect": -30.0, "desc": "Accelerated GLUT4-independent skeletal muscle uptake."},
            {"name": "Exogenous Insulin Bolus", "effect": -40.0, "desc": "Forced peripheral glucose sequestration."},
            {"name": "Prolonged 16-Hour Fast", "effect": -15.0, "desc": "Depletion of exogenous supply requiring hepatic output."},
        ],
    },
    "Blood Osmolality": {
        "unit": "mOsm/kg",
        "set_point": 288.0,
        "viable_range": (260.0, 320.0),
        "initial_perturbation": 16.0,
        "noise_amplitude": 0.8,
        "sensor": "Hypothalamic Osmoreceptors (OVLT & Subfornical Organ)",
        "control_center": "Hypothalamic Supraoptic & Paraventricular Nuclei",
        "effectors": "Renal Collecting Duct Principal Cells & Thirst Centers",
        "effector_response": "ADH/AVP-driven Aquaporin-2 insertion & Water-seeking behavior",
        "controlled_variables": "Free Water Reabsorption Rate & Oral Fluid Intake",
        "set_point_shift_label": "Chronic Hyponatremic Resetting (272.0 mOsm/kg)",
        "set_point_shift_value": 272.0,
        "perturbations": [
            {"name": "Endurance Sweat Loss (Hypotonic)", "effect": 15.0, "desc": "Loss of hypotonic sweat concentrates ECF osmolality."},
            {"name": "Rapid Hypotonic Water Load", "effect": -14.0, "desc": "Excess free water dilutes extracellular solutes."},
            {"name": "High-Sodium Meal", "effect": 10.0, "desc": "Acute solute load increases plasma osmolality."},
            {"name": "Osmotic Diuresis", "effect": 12.0, "desc": "Free water clearance exceeds solute clearance."},
        ],
    },
}


# -----------------------------------------------------------------------------
# Session State Initialization & Helpers
# -----------------------------------------------------------------------------
def init_state(system_name: str) -> None:
    sys_cfg = SYSTEMS[system_name]
    sp = sys_cfg["set_point"]
    st.session_state.system_name = system_name
    st.session_state.current_val = sp
    st.session_state.history = [{"Step": 0, "Value": sp, "Set Point": sp, "Event": "Baseline"}]
    st.session_state.step = 0
    st.session_state.sensor_broken = False
    st.session_state.effector_efficiency = 1.0
    st.session_state.set_point_override = None
    st.session_state.last_event = "System initialized at physiological baseline."
    st.session_state.out_of_bounds_streak = 0


def ensure_state() -> None:
    if "system_name" not in st.session_state:
        init_state("Mean Arterial Pressure (MAP)")


def active_set_point() -> float:
    sys_cfg = SYSTEMS[st.session_state.system_name]
    if st.session_state.set_point_override is not None:
        return st.session_state.set_point_override
    return sys_cfg["set_point"]


def clamp_physical(val: float, viable: tuple[float, float]) -> float:
    span = viable[1] - viable[0]
    return max(viable[0] - 0.25 * span, min(viable[1] + 0.25 * span, val))


def record_step(event_label: str) -> None:
    st.session_state.step += 1
    sp = active_set_point()
    st.session_state.history.append({
        "Step": st.session_state.step,
        "Value": round(st.session_state.current_val, 2),
        "Set Point": round(sp, 2),
        "Event": event_label,
    })
    viable = SYSTEMS[st.session_state.system_name]["viable_range"]
    if st.session_state.current_val < viable[0] or st.session_state.current_val > viable[1]:
        st.session_state.out_of_bounds_streak += 1
    else:
        st.session_state.out_of_bounds_streak = 0


def run_auto_steps(kp: float, n_steps: int = 5) -> None:
    sys_cfg = SYSTEMS[st.session_state.system_name]
    sp = active_set_point()
    # Apply an initial scaled perturbation if currently near baseline
    if abs(st.session_state.current_val - sp) < sys_cfg["noise_amplitude"] * 2:
        st.session_state.current_val = sp + sys_cfg["initial_perturbation"]
        record_step(f"Initial Perturbation (+{sys_cfg['initial_perturbation']} {sys_cfg['unit']})")

    for _ in range(n_steps):
        sp = active_set_point()
        true_error = st.session_state.current_val - sp
        sensed_error = 0.0 if st.session_state.sensor_broken else true_error
        effector_response = -kp * sensed_error * st.session_state.effector_efficiency
        noise = random.uniform(-sys_cfg["noise_amplitude"], sys_cfg["noise_amplitude"])
        st.session_state.current_val = clamp_physical(
            st.session_state.current_val + effector_response + noise,
            sys_cfg["viable_range"],
        )
        record_step(f"Auto Step (Kp={kp:.2f})")

    st.session_state.last_event = (
        f"Executed {n_steps} closed-loop cycles with Gain Kp = {kp:.2f} "
        f"(Effector Efficiency: {int(st.session_state.effector_efficiency * 100)}%)."
    )


def run_manual_step(pert_effect: float, pert_name: str, manual_correction: float) -> None:
    sys_cfg = SYSTEMS[st.session_state.system_name]
    actual_correction = manual_correction * st.session_state.effector_efficiency
    st.session_state.current_val = clamp_physical(
        st.session_state.current_val + pert_effect + actual_correction,
        sys_cfg["viable_range"],
    )
    record_step(f"{pert_name} | Manual ({actual_correction:+.1f})")
    st.session_state.last_event = (
        f"Applied '{pert_name}' ({pert_effect:+.1f} {sys_cfg['unit']}) and your "
        f"effector response ({actual_correction:+.1f} {sys_cfg['unit']} effective)."
    )


# -----------------------------------------------------------------------------
# Main Application Layout (Both columns ALWAYS render on every rerun)
# -----------------------------------------------------------------------------
ensure_state()

st.title("🧬 PhysioCircuit Lab: Interactive Homeostasis Simulator")
st.caption(
    "Grounded in Modell et al. (2015), Billman (2020) & Kuang (2023) • "
    "Distinguish Regulated Variables, Sensors, Controllers, Effectors & Responses in real time."
)

col1, col2 = st.columns([1.05, 1.35], gap="large")

# ==========================
# LEFT PANEL: CONTROLS
# ==========================
with col1:
    st.subheader("1. Select Regulated Variable")
    selected_system = st.selectbox(
        "Regulated (Sensed) Variable:",
        options=list(SYSTEMS.keys()),
        index=list(SYSTEMS.keys()).index(st.session_state.system_name),
        label_visibility="collapsed",
    )
    if selected_system != st.session_state.system_name:
        init_state(selected_system)
        st.rerun()

    sys_cfg = SYSTEMS[st.session_state.system_name]
    unit = sys_cfg["unit"]

    st.divider()
    st.subheader("2. Control Mode")
    mode = st.radio(
        "Choose simulation mode:",
        ["Automatic Negative Feedback (Gain Kp)", "Manual Controller (You Are the Integrator)"],
        horizontal=False,
    )

    if mode == "Automatic Negative Feedback (Gain Kp)":
        kp = st.slider(
            "Controller Gain (Kp):",
            min_value=0.05,
            max_value=1.80,
            value=0.60,
            step=0.05,
            help="Effector Response = -Kp × Sensed Error × Effector Efficiency",
        )
        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            if st.button("▶ Run 5 Cycles", width="stretch", type="primary"):
                run_auto_steps(kp, n_steps=5)
        with c_btn2:
            if st.button("🔄 Reset Baseline", width="stretch"):
                init_state(st.session_state.system_name)
                st.rerun()
    else:
        pert_names = [p["name"] for p in sys_cfg["perturbations"]]
        chosen_pert_name = st.selectbox("Incoming Perturbation:", pert_names)
        chosen_pert = next(p for p in sys_cfg["perturbations"] if p["name"] == chosen_pert_name)
        st.caption(f"⚡ {chosen_pert['desc']} (Impact: **{chosen_pert['effect']:+.1f} {unit}**)")

        span = sys_cfg["viable_range"][1] - sys_cfg["viable_range"][0]
        max_corr = round(span * 0.6, 1)
        manual_corr = st.slider(
            f"Your Effector Response ({unit}):",
            min_value=-max_corr,
            max_value=max_corr,
            value=0.0,
            step=round(span / 80.0, 2),
        )
        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            if st.button("⚡ Apply Turn", width="stretch", type="primary"):
                run_manual_step(chosen_pert["effect"], chosen_pert["name"], manual_corr)
        with c_btn2:
            if st.button("🔄 Reset Baseline", width="stretch"):
                init_state(st.session_state.system_name)
                st.rerun()

    st.divider()
    st.subheader("3. Pathophysiology & Set-Point Relativity")
    sensor_broken = st.toggle(
        "Destroy Sensor (Blind Loop — Sensed Error = 0)",
        value=st.session_state.sensor_broken,
    )
    st.session_state.sensor_broken = sensor_broken

    eff_pct = st.slider(
        "Effector Efficiency (%)",
        min_value=0,
        max_value=100,
        value=int(st.session_state.effector_efficiency * 100),
        step=10,
        help="Simulate organ fatigue or effector failure (e.g., 30% in decompensated shock).",
    )
    st.session_state.effector_efficiency = eff_pct / 100.0

    shift_sp = st.toggle(
        sys_cfg["set_point_shift_label"],
        value=(st.session_state.set_point_override is not None),
    )
    st.session_state.set_point_override = sys_cfg["set_point_shift_value"] if shift_sp else None


# ==========================
# RIGHT PANEL: LIVE TELEMETRY (ALWAYS RENDERED)
# ==========================
with col2:
    sp = active_set_point()
    val = st.session_state.current_val
    true_error = val - sp
    sensed_error = 0.0 if st.session_state.sensor_broken else true_error
    viable = sys_cfg["viable_range"]

    st.subheader("Live Telemetry & Control-Loop State")

    # KPI Row
    m1, m2, m3 = st.columns(3)
    m1.metric(
        label=f"Actual {st.session_state.system_name.split('(')[0].strip()}",
        value=f"{val:.1f} {unit}",
        delta=f"{true_error:+.1f} vs Set Point",
        delta_color="inverse" if abs(true_error) > (viable[1] - viable[0]) * 0.1 else "normal",
    )
    m2.metric(
        label="Active Set Point",
        value=f"{sp:.1f} {unit}",
        delta="Shifted" if st.session_state.set_point_override is not None else "Baseline",
        delta_color="off",
    )
    m3.metric(
        label="Controller Sensed Error",
        value=f"{sensed_error:+.1f} {unit}",
        delta="SENSOR BLIND" if st.session_state.sensor_broken else "Sensor Intact",
        delta_color="inverse" if st.session_state.sensor_broken else "normal",
    )

    # Viability Alert Banner
    if st.session_state.out_of_bounds_streak >= 3:
        st.error(
            "💀 **Homeostatic Collapse:** Variable remained outside the viable range "
            f"({viable[0]}–{viable[1]} {unit}) for 3+ consecutive steps."
        )
    elif val < viable[0] or val > viable[1]:
        st.warning(
            f"⚠️ **Critical Deviation:** Current value ({val:.1f} {unit}) is outside "
            f"the viable range ({viable[0]}–{viable[1]} {unit})."
        )
    else:
        st.info(f"ℹ️ {st.session_state.last_event}")

    # Trajectory Chart (Altair — built-in with Streamlit)
    df = pd.DataFrame(st.session_state.history)
    y_min = min(viable[0] - (viable[1] - viable[0]) * 0.1, df["Value"].min() - 2)
    y_max = max(viable[1] + (viable[1] - viable[0]) * 0.1, df["Value"].max() + 2)

    base = alt.Chart(df).encode(x=alt.X("Step:Q", title="Simulation Step", axis=alt.Axis(tickMinStep=1)))

    line_val = base.mark_line(point=True, strokeWidth=3, color="#212121").encode(
        y=alt.Y("Value:Q", title=f"{st.session_state.system_name} ({unit})", scale=alt.Scale(domain=[y_min, y_max])),
        tooltip=["Step", "Value", "Set Point", "Event"],
    )
    line_sp = base.mark_line(strokeDash=[6, 4], strokeWidth=2, color="#8C7A5B").encode(
        y="Set Point:Q"
    )
    band = alt.Chart(pd.DataFrame({"y1": [viable[0]], "y2": [viable[1]]})).mark_rect(
        opacity=0.10, color="#2E7D32"
    ).encode(y="y1:Q", y2="y2:Q")

    st.altair_chart((band + line_sp + line_val).properties(height=300), width="stretch")

    # Control Engineering Feedback (when in Automatic Mode)
    if mode == "Automatic Negative Feedback (Gain Kp)":
        if st.session_state.sensor_broken:
            st.error("🔴 **Open-Loop Failure:** With the sensor destroyed, the controller receives 0.0 error and cannot mount a corrective response.")
        elif kp <= 0.2:
            st.warning("🟡 **Under-damped / Sluggish Gain (Kp ≤ 0.2):** The controller responds too weakly, leaving prolonged deviation.")
        elif kp >= 1.2:
            st.error("🔴 **Over-damped / Oscillatory Instability (Kp ≥ 1.2):** Excessive gain causes overshoot and unstable oscillations.")
        else:
            st.success("🟢 **Optimal Proportional Tuning:** Smooth negative-feedback damping restores stability without oscillation.")

    # 5-Component Anatomical Mapping Card
    with st.expander("🧩 5-Component Anatomical & Sticky-Point Mapping", expanded=True):
        st.markdown(
            f"""
            - **1. Regulated (Sensed) Variable:** {st.session_state.system_name} *(Viable: {viable[0]}–{viable[1]} {unit})*
            - **2. Sensor (Detector):** {sys_cfg['sensor']}
            - **3. Control Center (Error Detector + Controller):** {sys_cfg['control_center']}
            - **4. Effectors (Physical Organs):** {sys_cfg['effectors']}
            - **5. Effector Response & Controlled Variables:** {sys_cfg['effector_response']} → modulates *{sys_cfg['controlled_variables']}*
            """
        )
