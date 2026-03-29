import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np

# --- PAGE SETUP ---
st.set_page_config(page_title="Kaluza DR Financial Model", layout="wide")
st.title("Kaluza & Wind Farm Shared Business Model")

# --- SIDEBAR: RISK SCENARIOS ---
st.sidebar.header("Risk Analysis Scenarios")
scenario = st.sidebar.radio(
    "Select Scenario",
    ["Base Scenario", "Worst Scenario", "Best Scenario"],
    help="Swapping scenarios updates the default values below."
)

# Set variables based on selected scenario
if scenario == "Base Scenario":
    kwh_p1, kwh_p2 = 2.5, 2.0
    growth_rate_default = 49.38 # ~2000 HHs by year 3 from 600
    install_cost_default = 115.0
    plat_cost_p1 = 30.0
    fixed_oh_p1 = 175000.0
    rel_default = 90.0
    
    # NEW OPTIMAL PARAMETERS
    monthly_sub_p1_default = 0.00
    monthly_sub_p2_default = 3.53
    reward_p1_default = 0.002
    reward_p2_default = 0.029
    capex_split_p1_default = 100.0
    capex_split_p2_default = 91.5
    pricing_change_year_default = 3
    passive_savings_default = 0.110

elif scenario == "Worst Scenario":
    kwh_p1, kwh_p2 = 2.0, 2.0
    growth_rate_default = 25.99 # ~1200 HHs by year 3 from 600
    install_cost_default = 150.0
    plat_cost_p1 = 40.0
    fixed_oh_p1 = 250000.0
    rel_default = 85.0
    
    # NEW OPTIMAL PARAMETERS
    monthly_sub_p1_default = 0.00
    monthly_sub_p2_default = 7.63
    reward_p1_default = 0.000
    reward_p2_default = 0.174
    capex_split_p1_default = 100.0
    capex_split_p2_default = 93.3
    pricing_change_year_default = 3
    passive_savings_default = 0.110

else: # Best Scenario
    kwh_p1, kwh_p2 = 3.0, 2.5
    growth_rate_default = 70.99 # ~3000 HHs by year 3 from 600
    install_cost_default = 80.0
    plat_cost_p1 = 20.0
    fixed_oh_p1 = 100000.0
    rel_default = 95.0
    
    # NEW OPTIMAL PARAMETERS
    monthly_sub_p1_default = 0.00
    monthly_sub_p2_default = 7.51
    reward_p1_default = 0.002
    reward_p2_default = 0.091
    capex_split_p1_default = 100.0
    capex_split_p2_default = 87.5
    pricing_change_year_default = 3
    passive_savings_default = 0.110

# --- SIDEBAR: TIMELINE ---
st.sidebar.header("0. Simulation Timeline")
# Added index=1 so "Yearly" (the second option) is selected by default
time_resolution = st.sidebar.radio("Time Resolution", ["Monthly", "Yearly"], index=1, horizontal=True)

if time_resolution == "Monthly":
    simulation_periods = st.sidebar.slider("Simulation Duration (Months)", min_value=12, max_value=120, value=36,
                                           step=12, help="How many months to run the forecast for.")
    period_label = "Month"
    short_label = "Mo"
    annual_divider = 12
else:
    # Changed value=10 to make 10 years the default duration. 
    # (I also increased max_value to 20 so the slider isn't stuck at the very end).
    simulation_periods = st.sidebar.slider("Simulation Duration (Years)", min_value=1, max_value=20, value=10, step=1,
                                           help="How many years to run the forecast for.")
    period_label = "Year"
    short_label = "Yr"
    annual_divider = 1

st.markdown(f"Interactive **{simulation_periods}-{period_label}** Projections for Kaluza and Generation Partners")

# --- SIDEBAR: CORE BUSINESS MODEL ---
st.sidebar.header("1. Core Business Model")

pricing_change_year = st.sidebar.number_input("Pricing Change Year (Year X)", min_value=0, max_value=20, value=pricing_change_year_default, step=1,
                                              help="The year at which Phase 2 pricing takes effect.")

st.sidebar.markdown(f"**Phase 1 (Years 0 to {pricing_change_year})**")
kaluza_rev_share_1 = st.sidebar.slider("Phase 1: Kaluza Revenue Share (%)", min_value=0, max_value=100, value=50, step=5) / 100

st.sidebar.markdown(f"**Phase 2 (Years {pricing_change_year}+)**")
kaluza_rev_share_2 = st.sidebar.slider("Phase 2: Kaluza Revenue Share (%)", min_value=0, max_value=100, value=40, step=5) / 100

discount_rate = st.sidebar.slider("Discount Rate / WACC (Annual %)", min_value=1, max_value=20, value=10, step=1,
                                  help="The annual rate used to discount future cash flows to their present value (NPV).") / 100

st.sidebar.header("2. Capex & Installation")
total_install_cost = st.sidebar.number_input("Total Install/Onboarding Cost (£)", value=float(install_cost_default),
                                             help="Total upfront cost per household (hardware + acquisition).")
kaluza_capex_split_1 = st.sidebar.number_input("Phase 1: Kaluza Share of Install Cost (%)", min_value=0.0, max_value=100.0, value=float(capex_split_p1_default), step=1.0) / 100
kaluza_capex_split_2 = st.sidebar.number_input("Phase 2: Kaluza Share of Install Cost (%)", min_value=0.0, max_value=100.0, value=float(capex_split_p2_default), step=1.0) / 100
st.sidebar.header("3. Household Growth (Equation)")
growth_type = st.sidebar.selectbox("Growth Curve",
                                   ["Linear (+X per year)", "Flat (No Growth)", "Exponential (+X% per year)"], index=2)
initial_hh = st.sidebar.number_input("Initial Households (Starting Base)", value=600)
growth_rate = st.sidebar.number_input("Annual Growth Rate (X)", value=float(growth_rate_default))
max_hh = st.sidebar.number_input("Maximum Households (Cap)", value=10000, step=500,
                                 help="The absolute maximum number of households the programme can support.")
initial_grant = st.sidebar.number_input("Initial Month/Year 0 Grant (£) [To Kaluza]", value=800000, step=100000)

# --- ADVANCED OPERATIONAL PARAMETERS (EXPANDABLE) ---
with st.sidebar.expander("4. Operational & Grid Parameters", expanded=False):
    events_per_year = st.number_input("Global: DR Events per Year", min_value=0, value=300, step=1, 
                                      help="Remains constant across Phase 1 and Phase 2")
    
    st.markdown("**Phase 1 (Years 0 to X)**")
    kwh_per_event_1 = st.number_input("Phase 1: Avg kWh Shifted per Event", value=float(kwh_p1), step=0.5)

    st.markdown("**Phase 2 (Years X+)**")
    kwh_per_event_2 = st.number_input("Phase 2: Avg kWh Shifted per Event", value=float(kwh_p2), step=0.5)

    st.markdown("**Global Parameters**")
    reliability = st.slider("Response Reliability (%)", min_value=50, max_value=100, value=int(rel_default),
                            help="The percentage of activated households that successfully shift their load.") / 100
    simultaneous_cap = st.slider("Simultaneous Activation Cap (%)", min_value=10, max_value=100, value=70) / 100
    baseline_curtailment_gwh = st.number_input("Baseline Curtailment (Annual GWh)", value=12.64, step=1.0)

with st.sidebar.expander("5. Unit Costs & Revenues", expanded=False):
    st.markdown("**Phase 1: Kaluza Operating Costs & Subscriptions**")
    platform_cost_per_hh_1 = st.number_input("Phase 1: Platform Cost per HH (£/yr)", value=float(plat_cost_p1), step=5.0)
    fixed_overhead_1 = st.number_input("Phase 1: Fixed Programme Overhead (£/yr)", value=float(fixed_oh_p1), step=10000.0)
    monthly_subscription_1 = st.number_input("Phase 1: Monthly Subscription Fee (£/HH)", value=float(monthly_sub_p1_default), step=1.0)
    reward_per_kwh_1 = st.number_input("Phase 1: Household Reward (£/kWh Shifted)", value=float(reward_p1_default), step=0.001, format="%.3f")

    st.markdown("**Phase 2: Kaluza Operating Costs & Subscriptions**")
    platform_cost_per_hh_2 = st.number_input("Phase 2: Platform Cost per HH (£/yr)", value=20.0, step=5.0)
    fixed_overhead_2 = st.number_input("Phase 2: Fixed Programme Overhead (£/yr)", value=100000.0, step=10000.0)
    monthly_subscription_2 = st.number_input("Phase 2: Monthly Subscription Fee (£/HH)", value=float(monthly_sub_p2_default), step=1.0)
    reward_per_kwh_2 = st.number_input("Phase 2: Household Reward (£/kWh Shifted)", value=float(reward_p2_default), step=0.001, format="%.3f")

    st.markdown("**Market Revenues**")
    wholesale_rate = st.number_input("Wholesale Power Rate (£/MWh)", value=17.0, step=5.0)
    roc_rate = st.number_input("ROC Rate (£/MWh)", value=47.50, step=2.50)
    dno_rate = st.number_input("DNO Flex Rate (£/MWh)", value=239.0, step=10.0)

with st.sidebar.expander("6. Household Impact Metrics", expanded=False):
    st.markdown("**Consumer Savings Model**")
    avg_annual_bill = st.number_input("Avg Annual Elec Bill (£/HH)", value=700.0, step=100.0)
    money_saved_per_kwh = st.number_input("Passive Money Saved (£/kWh)", value=float(passive_savings_default), step=0.01)

# --- SIMULATION ENGINE (DYNAMIC DURATION & RESOLUTION) ---
periods = list(range(simulation_periods + 1))
results = []
kaluza_cumulative_npv = 0
windfarm_cumulative_npv = 0
hh_previous = 0

p2_start_period = pricing_change_year * annual_divider
if p2_start_period == 0:
    p2_start_period = 1 # Handle edge case if phase 2 starts immediately

for period in periods:
    # --- PHASE SWITCHING LOGIC ---
    current_year = period / annual_divider
    
    if current_year >= pricing_change_year:
        # Phase 2 Parameters
        kaluza_rev_share = kaluza_rev_share_2
        kaluza_capex_split = kaluza_capex_split_2
        platform_cost_per_hh = platform_cost_per_hh_2
        fixed_overhead = fixed_overhead_2
        monthly_subscription = monthly_subscription_2
        reward_per_kwh = reward_per_kwh_2
        kwh_per_event = kwh_per_event_2
    else:
        # Phase 1 Parameters
        kaluza_rev_share = kaluza_rev_share_1
        kaluza_capex_split = kaluza_capex_split_1
        platform_cost_per_hh = platform_cost_per_hh_1
        fixed_overhead = fixed_overhead_1
        monthly_subscription = monthly_subscription_1
        reward_per_kwh = reward_per_kwh_1
        kwh_per_event = kwh_per_event_1

    # 2. Period 0 (Setup Phase - Initial Hardware & Grants)
    if period == 0:
        hh_active = min(initial_hh, max_hh)
        capex = hh_active * total_install_cost * kaluza_capex_split
        kaluza_net_cf = initial_grant - capex
        kaluza_cumulative_npv += kaluza_net_cf
        results.append(
            [period, int(hh_active), 0.0, 0.0, capex, 0.0, 0.0, kaluza_net_cf, kaluza_cumulative_npv, 0.0, 0.0, 0.0,
             0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        hh_previous = hh_active
        continue

    # 1. Calculate Active Households for Period 1 onwards
    if growth_type == "Flat (No Growth)":
        hh_active = initial_hh
    elif growth_type == "Linear (+X per year)":
        hh_active = initial_hh + (growth_rate * (period / annual_divider))
    elif growth_type == "Exponential (+X% per year)":
        hh_active = initial_hh * ((1 + (growth_rate / 100)) ** (period / annual_divider))

    hh_active = min(hh_active, max_hh)
    hh_added = max(0, hh_active - hh_previous)

    # 3. Operational Phase scaled strictly by Active Households & Time Resolution
    kwh_per_single_event = hh_active * simultaneous_cap * kwh_per_event * reliability
    mwh_captured = (kwh_per_single_event * (events_per_year / annual_divider)) / 1000
    total_kwh_shifted = mwh_captured * 1000

    # Kaluza Capex
    capex = hh_added * total_install_cost * kaluza_capex_split

    # Consumer Capex (The portion of the install cost passed to the user)
    consumer_install_cost = total_install_cost * (1.0 - kaluza_capex_split)
    total_hh_install_cost = hh_added * consumer_install_cost

    windfarm_gross_revenue = mwh_captured * (wholesale_rate + roc_rate + dno_rate)
    kaluza_market_share = windfarm_gross_revenue * kaluza_rev_share
    windfarm_net_cf = windfarm_gross_revenue - kaluza_market_share

    subscription_revenue = hh_active * (monthly_subscription * (12 / annual_divider))
    kaluza_revenue = kaluza_market_share + subscription_revenue

    base_opex = (hh_active * (platform_cost_per_hh / annual_divider)) + (fixed_overhead / annual_divider)
    reward_payout = total_kwh_shifted * reward_per_kwh
    opex = base_opex + reward_payout

    kaluza_net_cf = kaluza_revenue - opex - capex

    kaluza_discounted_cf = kaluza_net_cf / ((1 + discount_rate) ** (period / annual_divider))
    kaluza_cumulative_npv += kaluza_discounted_cf
    windfarm_discounted_cf = windfarm_net_cf / ((1 + discount_rate) ** (period / annual_divider))
    windfarm_cumulative_npv += windfarm_discounted_cf

    # Household Level Metrics
    total_hh_elec_cost = hh_active * (avg_annual_bill / annual_divider)
    total_hh_subscription_cost = hh_active * (monthly_subscription * (12 / annual_divider))
    total_hh_savings = (total_kwh_shifted * money_saved_per_kwh) + reward_payout

    # Aggregate Net Cost includes the install cost for the new cohort
    net_hh_cost = total_hh_elec_cost + total_hh_subscription_cost + total_hh_install_cost - total_hh_savings

    if hh_active > 0:
        single_hh_elec_cost = (avg_annual_bill / annual_divider)
        single_hh_subscription = (monthly_subscription * (12 / annual_divider))
        single_hh_savings = total_hh_savings / hh_active
    else:
        single_hh_elec_cost = 0
        single_hh_subscription = 0
        single_hh_savings = 0

    # --- INDIVIDUAL HOUSEHOLD TRACKING ---
    # HH1: Joins in Period 1 (Phase 1 Pricing initially)
    if period >= 1:
        hh1_install = total_install_cost * (1.0 - kaluza_capex_split_1) if period == 1 else 0.0
        hh1_elec_cost = single_hh_elec_cost
        hh1_sub = single_hh_subscription
        hh1_sav = single_hh_savings
        hh1_net = hh1_elec_cost + hh1_sub + hh1_install - hh1_sav
    else:
        hh1_elec_cost = hh1_sav = hh1_net = 0.0
        
    # HH2: Joins at start of Phase 2 (Phase 2 Pricing straight away)
    if period >= p2_start_period:
        hh2_install = total_install_cost * (1.0 - kaluza_capex_split_2) if period == p2_start_period else 0.0
        hh2_elec_cost = single_hh_elec_cost
        hh2_sub = single_hh_subscription
        hh2_sav = single_hh_savings
        hh2_net = hh2_elec_cost + hh2_sub + hh2_install - hh2_sav
    else:
        hh2_elec_cost = hh2_sav = hh2_net = 0.0

    results.append([
        period, int(hh_active), kwh_per_single_event, mwh_captured, capex, opex, kaluza_revenue, kaluza_net_cf,
        kaluza_cumulative_npv, windfarm_gross_revenue, windfarm_net_cf, windfarm_cumulative_npv,
        total_hh_elec_cost, total_hh_savings, net_hh_cost,
        single_hh_elec_cost, single_hh_savings, 0, # Note: single_net_hh_cost removed from core logic
        hh1_elec_cost, hh1_sav, hh1_net,
        hh2_elec_cost, hh2_sav, hh2_net
    ])
    hh_previous = hh_active

# --- DATA FORMATTING ---
df = pd.DataFrame(results, columns=[
    period_label, "Households", "kWh per Single Event", "MWh Captured", "Kaluza Capex (£)", "Kaluza Opex (£)",
    "Kaluza Rev (£)", "Kaluza Net CF (£)", "Kaluza NPV (£)",
    "Wind Farm Gross Rev (£)", "Wind Farm Net CF (£)", "Wind Farm NPV (£)",
    "Total HH Elec Cost (£)", "Total HH Savings (£)", "Net HH Elec Cost (£)",
    "Single HH Elec Cost (£)", "Single HH Savings (£)", "Old Net Placeholder",
    "HH1 Elec Cost (£)", "HH1 Savings (£)", "HH1 Net Cost (£)",
    "HH2 Elec Cost (£)", "HH2 Savings (£)", "HH2 Net Cost (£)"
])

df["kWh Saved Total"] = df["MWh Captured"] * 1000
df["Kaluza Total Cost (£)"] = df["Kaluza Capex (£)"] + df["Kaluza Opex (£)"]

# --- DASHBOARD UI ---
st.subheader(f"Period {simulation_periods} Outcomes ({period_label}ly Forecast)")

col1, col2, col3 = st.columns(3)
col1.metric(f"Kaluza {simulation_periods}-{short_label} NPV", f"£{int(df['Kaluza NPV (£)'].iloc[-1]):,}")
col2.metric(f"Wind Farm {simulation_periods}-{short_label} NPV", f"£{int(df['Wind Farm NPV (£)'].iloc[-1]):,}")
col3.metric("Total Wind Farm Gross Rev", f"£{int(df['Wind Farm Gross Rev (£)'].sum()):,}")

st.write("")

col4, col5, col6 = st.columns(3)
col4.metric("Households Active", f"{int(df['Households'].iloc[-1]):,}")

annualized_final_mwh = df['MWh Captured'].iloc[-1] * annual_divider
col5.metric("Annual Curtailment Reduced (Run-Rate)",
            f"{round((annualized_final_mwh / (baseline_curtailment_gwh * 1000)) * 100, 2)}%")
col6.metric("Total kWh Saved", f"{int(df['kWh Saved Total'].sum()):,}")

# --- CHART 1: HOUSEHOLD GROWTH ---
st.subheader("Active Households Over Time")
fig_growth = go.Figure()
fig_growth.add_trace(
    go.Scatter(x=df[period_label], y=df["Households"], name="Active Households", mode="lines", fill='tozeroy',
               line=dict(color="royalblue", width=3)))
fig_growth.add_trace(
    go.Scatter(x=[0, simulation_periods], y=[max_hh, max_hh], name="System Capacity (Cap)", mode="lines",
               line=dict(color="red", width=2, dash="dash")))
fig_growth.update_layout(xaxis_title=period_label, yaxis_title="Number of Households", hovermode="x unified",
                         template="plotly_white",
                         legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig_growth, use_container_width=True)

# --- CHART 2: SINGLE DR EVENT IMPACT ---
st.subheader("Grid Impact: Energy Shifted per Single DR Event")
df_operational = df[df[period_label] > 0]
fig_event = go.Figure()
fig_event.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["kWh per Single Event"], name="kWh Shifted (Per Event)",
           marker_color='mediumpurple'))
fig_event.update_layout(xaxis_title=period_label, yaxis_title="Energy (kWh)", hovermode="x unified",
                        template="plotly_white",
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig_event, use_container_width=True)

# --- CHART 3: KALUZA FUNDAMENTALS ---
st.subheader(f"Kaluza {period_label}ly Financial Fundamentals (Revenue vs. Cost)")
fig_fundamentals = go.Figure()
fig_fundamentals.add_trace(
    go.Scatter(x=df_operational[period_label], y=df_operational["Kaluza Total Cost (£)"], name="Kaluza Total Cost",
               mode="lines+markers", line=dict(color="red", width=2)))
fig_fundamentals.add_trace(
    go.Scatter(x=df_operational[period_label], y=df_operational["Kaluza Rev (£)"], name="Kaluza Revenue",
               mode="lines+markers", line=dict(color="green", width=2)))
fig_fundamentals.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["Kaluza Net CF (£)"], name="Kaluza Profit (Net CF)",
           marker_color=np.where(df_operational["Kaluza Net CF (£)"] < 0, 'rgba(255, 165, 0, 0.6)',
                                 'rgba(50, 205, 50, 0.6)')))
fig_fundamentals.update_layout(xaxis_title=period_label, yaxis_title="GBP (£)", hovermode="x unified",
                               template="plotly_white",
                               legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig_fundamentals, use_container_width=True)

# --- CHART 4: WIND FARM REVENUE & PROFIT ---
st.subheader(f"Wind Farm {period_label}ly Revenue vs. Profit")
fig_wf = go.Figure()
fig_wf.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["Wind Farm Gross Rev (£)"], name="Gross Revenue",
           marker_color='rgba(169, 169, 169, 0.5)'))
fig_wf.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["Wind Farm Net CF (£)"], name="Profit (After Kaluza Share)",
           marker_color='rgba(75, 192, 192, 0.8)'))
fig_wf.update_layout(barmode='group', xaxis_title=period_label, yaxis_title="GBP (£)", hovermode="x unified",
                     template="plotly_white",
                     legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig_wf, use_container_width=True)

# --- CHART 5: CUMULATIVE NPV & SHARED CASHFLOWS ---
st.subheader(f"{period_label}ly Cumulative NPV & Partnership Cashflows")
fig_npv = go.Figure()
fig_npv.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["Kaluza Net CF (£)"], name="Kaluza Net Cashflow",
           marker_color='rgba(255, 99, 132, 0.7)'))
fig_npv.add_trace(
    go.Bar(x=df_operational[period_label], y=df_operational["Wind Farm Net CF (£)"], name="Wind Farm Net Profit",
           marker_color='rgba(75, 192, 192, 0.7)'))
fig_npv.add_trace(go.Scatter(x=df[period_label], y=df["Kaluza NPV (£)"], name="Kaluza Cumulative NPV", mode="lines",
                             line=dict(color="red", width=3)))
fig_npv.add_trace(
    go.Scatter(x=df[period_label], y=df["Wind Farm NPV (£)"], name="Wind Farm Cumulative NPV", mode="lines",
               line=dict(color="teal", width=3)))

# Add NPV Bottom Line
fig_npv.add_hline(y=-100000, line_dash="dash", line_color="black", 
                  annotation_text="Debt Bottom Line (-£100k)", annotation_position="bottom right")

fig_npv.update_layout(barmode='group', xaxis_title=period_label, yaxis_title="GBP (£)", hovermode="x unified",
                      template="plotly_white",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig_npv, use_container_width=True)

# --- CHART 6: HOUSEHOLD COST & TRUE NET SAVINGS (SEPARATED) ---
st.subheader(f"{period_label}ly Single Household Electricity Costs vs. True Net Savings")
view_mode = st.radio(
    "Select Household Cohort:",
    ["Household 1 (Joined in Phase 1)", f"Household 2 (Joined in Phase 2 / {period_label} {p2_start_period})"],
    horizontal=True
)

fig_hh = go.Figure()
if view_mode == "Household 1 (Joined in Phase 1)":
    y_net_cost = df_operational["HH1 Net Cost (£)"]
    y_original = df_operational["HH1 Elec Cost (£)"]
else:
    df_p2 = df_operational[df_operational[period_label] >= p2_start_period]
    y_net_cost = df_p2["HH2 Net Cost (£)"]
    y_original = df_p2["HH2 Elec Cost (£)"]
    df_operational = df_p2 # Filter operational df for correct x-axis rendering

true_net_savings = y_original - y_net_cost
net_cost_colors = np.where(y_net_cost > y_original, 'rgba(255, 99, 132, 0.8)', 'rgba(54, 162, 235, 0.8)')
net_savings_colors = np.where(true_net_savings >= 0, 'rgba(50, 205, 50, 0.8)', 'rgba(255, 99, 132, 0.8)')

fig_hh.add_trace(go.Bar(
    x=df_operational[period_label],
    y=y_net_cost,
    name=f"Net {period_label}ly Cost Paid",
    marker_color=net_cost_colors
))

fig_hh.add_trace(go.Bar(
    x=df_operational[period_label],
    y=true_net_savings,
    name=f"True Net Savings",
    marker_color=net_savings_colors
))

fig_hh.add_trace(go.Scatter(
    x=df_operational[period_label],
    y=y_original,
    name=f"Original {period_label}ly Cost (Unoptimized)",
    mode="lines",
    line=dict(color="orange", width=2, dash="dash")
))

fig_hh.update_layout(
    barmode='group',
    xaxis_title=period_label,
    yaxis_title="GBP (£)",
    hovermode="x unified",
    template="plotly_white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)
st.plotly_chart(fig_hh, use_container_width=True)

# --- DATA TABLE ---
st.subheader(f"Raw {period_label}ly Data Table")
st.dataframe(df.drop(columns=["Old Net Placeholder"]).style.format({
    "kWh per Single Event": "{:,.0f}",
    "kWh Saved Total": "{:,.0f}",
    "MWh Captured": "{:.1f}",
    "Kaluza Capex (£)": "£{:,.0f}",
    "Kaluza Opex (£)": "£{:,.0f}",
    "Kaluza Total Cost (£)": "£{:,.0f}",
    "Kaluza Rev (£)": "£{:,.0f}",
    "Kaluza Net CF (£)": "£{:,.0f}",
    "Kaluza NPV (£)": "£{:,.0f}",
    "Wind Farm Gross Rev (£)": "£{:,.0f}",
    "Wind Farm Net CF (£)": "£{:,.0f}",
    "Wind Farm NPV (£)": "£{:,.0f}",
    "Total HH Elec Cost (£)": "£{:,.0f}",
    "Total HH Savings (£)": "£{:,.0f}",
    "Net HH Elec Cost (£)": "£{:,.0f}",
    "Single HH Elec Cost (£)": "£{:,.1f}",
    "Single HH Savings (£)": "£{:,.3f}",
    "HH1 Elec Cost (£)": "£{:,.1f}",
    "HH1 Savings (£)": "£{:,.3f}",
    "HH1 Net Cost (£)": "£{:,.1f}",
    "HH2 Elec Cost (£)": "£{:,.1f}",
    "HH2 Savings (£)": "£{:,.3f}",
    "HH2 Net Cost (£)": "£{:,.1f}"
}))