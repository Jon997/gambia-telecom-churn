"""Churn risk checker for a fictional Gambian mobile operator."""
import json
import math
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Will this customer leave?", page_icon="📱", layout="wide")


@st.cache_data
def load_model():
    return json.loads((Path(__file__).parent / "model.json").read_text())


MODEL = load_model()

# Related columns are shown together when we explain a result
GROUPS = {
    "Top-up activity": ["topups_prev_30d", "topups_last_30d", "topup_gmd_last_30d",
                        "days_since_topup", "topup_change"],
    "Data price": ["price_per_gb"],
    "Internet speed": ["internet_mbps"],
    "Dropped calls and complaints": ["dropped_call_pct", "complaints_60d"],
    "Number of SIMs": ["multi_sim"],
    "Time as a customer": ["tenure_months"],
    "Data and call use": ["data_mb_last_30d", "voice_min_last_30d", "smartphone"],
    "Mobile money": ["uses_mobile_money"],
    "Region": ["region"],
}


def push(column, customer):
    """How much one column moves the score, compared with an average customer."""
    if column == "region":
        usual = sum(MODEL["region"][r] * MODEL["region_share"][r] for r in MODEL["region"])
        return MODEL["region"][customer["region"]] - usual
    c = MODEL["numeric"][column]
    return c["weight"] * (customer[column] - c["mean"]) / c["std"]


def to_risk(score):
    return 1 / (1 + math.exp(-score))


def predict(customer):
    """Return the churn risk, and how many points each group adds or removes."""
    pushes = {g: sum(push(c, customer) for c in cols) for g, cols in GROUPS.items()}
    usual_region = sum(MODEL["region"][r] * MODEL["region_share"][r] for r in MODEL["region"])
    score = MODEL["intercept"] + usual_region + sum(pushes.values())
    risk = to_risk(score)
    # "What if this one thing were average?" The difference is its effect
    effects = {g: (risk - to_risk(score - p)) * 100 for g, p in pushes.items()}
    return risk, effects


# ---------------------------------------------------------------- example customers
EXAMPLES = {
    "Loyal customer": dict(region="Kanifing", tenure=48, sims="One", phone="Smartphone",
        momo=True, before=8, last=9, amount=50, gap_recent=2, gap_long=40, data=3000, voice=150,
        price=60, speed=14.0, dropped=1.0, complaints=0),
    "Big spender, fading": dict(region="West Coast", tenure=10, sims="Two or more",
        phone="Smartphone", momo=True, before=14, last=7, amount=70, gap_recent=9, gap_long=40,
        data=2500, voice=200, price=105, speed=5.0, dropped=4.0, complaints=1),
    "Risky, but spends little": dict(region="Upper River", tenure=4, sims="Two or more",
        phone="Smartphone", momo=False, before=4, last=1, amount=20, gap_recent=22, gap_long=40,
        data=200, voice=40, price=110, speed=3.0, dropped=6.0, complaints=1),
}


def use_example(name):
    st.session_state.update(EXAMPLES[name])


if "region" not in st.session_state:
    use_example("Big spender, fading")

# ---------------------------------------------------------------- page
st.title("Will this customer leave?")
st.write("Describe a prepaid customer to see how likely they are to stop using their SIM in the "
         "next 30 days, and whether it is worth making them an offer.")
st.info("This is a demo of a **fictional** Gambian operator. The model learned from synthetic "
        "customers, so don't use it to make decisions about real people.")

st.write("**Start from an example, then change anything you like:**")
for column, name in zip(st.columns(3), EXAMPLES):
    column.button(name, on_click=use_example, args=(name,), width="stretch")

# The result comes first, so that phone users see it without scrolling past every input
result_side, input_side = st.columns([1.1, 1], gap="large")

with input_side:
    st.subheader("The customer")
    st.selectbox("Region", list(MODEL["region"]), key="region")
    st.slider("Months as a customer", 1, 120, key="tenure")
    a, b = st.columns(2)
    a.radio("SIM cards", ["One", "Two or more"], key="sims")
    b.radio("Phone", ["Smartphone", "Basic phone"], key="phone")
    st.checkbox("Uses mobile money", key="momo")

    st.subheader("Top-ups")
    a, b = st.columns(2)
    a.number_input("Top-ups the month before", 0, 40, key="before")
    b.number_input("Top-ups last month", 0, 40, key="last")
    st.slider("Average top-up (dalasi)", 5, 200, key="amount")
    # No top-up last month means the last one was more than 30 days ago
    if st.session_state["last"] == 0:
        gap = st.slider("Days since last top-up", 31, 60, key="gap_long")
    else:
        gap = st.slider("Days since last top-up", 0, 30, key="gap_recent")

    st.subheader("Use and network")
    basic = st.session_state["phone"] == "Basic phone"
    st.slider("Data used last month (MB)", 0, 15000, step=100, key="data", disabled=basic)
    st.slider("Call minutes last month", 0, 1500, step=10, key="voice")
    st.slider("Data price (dalasi per GB)", 30, 200, key="price")
    st.slider("Internet speed (Mbps)", 0.5, 60.0, step=0.5, key="speed")
    st.slider("Dropped calls (%)", 0.0, 25.0, step=0.5, key="dropped")
    st.number_input("Complaints in the last 60 days", 0, 10, key="complaints")

s = st.session_state
spend = s["last"] * s["amount"]
customer = {
    "region": s["region"], "tenure_months": s["tenure"],
    "multi_sim": int(s["sims"] == "Two or more"), "smartphone": int(not basic),
    "topups_prev_30d": s["before"], "topups_last_30d": s["last"],
    "topup_gmd_last_30d": spend, "days_since_topup": gap,
    "data_mb_last_30d": 0 if basic else s["data"], "voice_min_last_30d": s["voice"],
    "price_per_gb": s["price"], "internet_mbps": s["speed"],
    "dropped_call_pct": s["dropped"], "complaints_60d": s["complaints"],
    "uses_mobile_money": int(s["momo"]),
    "topup_change": math.log((s["last"] + 1) / (s["before"] + 1)),
}
risk, effects = predict(customer)
average = MODEL["average_risk"]

with result_side:
    st.subheader("Risk of leaving")
    a, b = st.columns(2)
    a.metric("This customer", f"{risk:.0%}")
    b.metric("Average customer", f"{average:.0%}")
    times = risk / average
    if times >= 1.5:
        st.write(f"About **{times:.1f} times** the average risk.")
    elif times <= 0.67:
        st.write("**Well below** the average risk.")
    else:
        st.write("**Close to** the average risk.")

    st.subheader("Is an offer worth it?")
    with st.expander("Change the assumptions"):
        cost = st.number_input("Cost of the offer (dalasi)", 0, 1000, 75, step=5)
        success = st.slider("Leavers who accept and stay (%)", 1, 100, 20) / 100
        months = st.slider("Months they stay", 1, 24, 6)
    protected = risk * spend * months * success
    a, b, c = st.columns(3)
    a.metric("Spends per month", f"D{spend:,.0f}")
    b.metric("Expected to protect", f"D{protected:,.0f}")
    c.metric("Offer costs", f"D{cost:,.0f}")
    if protected > cost:
        st.success(f"**Yes, make the offer.** It should bring in about D{protected - cost:,.0f} "
                   "more than it costs, on average.")
    elif spend == 0:
        st.warning("**No.** This customer spent nothing last month, so this simple calculation "
                   "sees nothing to protect. Look at what they spent before they went quiet.")
    else:
        st.warning("**No, not this customer.** The offer would cost more than it is expected to "
                   "protect.")

    st.subheader("What is behind the risk?")
    chart = pd.DataFrame({"reason": list(effects), "points": list(effects.values())})
    chart = chart[chart["points"].abs() >= 0.5]
    if chart.empty:
        st.write("Nothing stands out. This customer is close to average.")
    else:
        chart["Effect"] = ["Raises risk" if p > 0 else "Lowers risk"
                           for p in chart["points"]]
        order = chart.sort_values("points", ascending=False)["reason"].tolist()
        st.altair_chart(
            alt.Chart(chart).mark_bar(size=18).encode(
                x=alt.X("points:Q", title="Percentage points vs average"),
                y=alt.Y("reason:N", sort=order, title=None, axis=alt.Axis(labelLimit=220)),
                color=alt.Color("Effect:N", title=None, legend=alt.Legend(orient="top"),
                                scale=alt.Scale(domain=["Raises risk", "Lowers risk"],
                                                range=["#c0504d", "#2a78d6"])),
                tooltip=[alt.Tooltip("reason:N", title="Reason"),
                         alt.Tooltip("points:Q", title="Points", format="+.1f")],
            ).properties(height=36 * len(chart) + 60),
            width="stretch")
        st.caption("Each bar asks: how would the risk change if only this were average? "
                   "The bars don't add up exactly, and they show patterns, not proof of cause.")

with st.expander("About this app"):
    st.markdown(
        "- **Model:** logistic regression trained on 10,000 synthetic customers. On customers it "
        "had not seen, it ranked a leaver above a stayer about 70% of the time (ROC AUC 0.696).\n"
        "- **Data:** shaped by a small survey of 60 people about switching SIMs in The Gambia. "
        "No real customer records were used.\n"
        "- **Limits:** some people leave suddenly, for example after losing a phone, and no "
        "model can see that coming.\n"
        "- **Code:** [github.com/Jon997/gambia-telecom-churn]"
        "(https://github.com/Jon997/gambia-telecom-churn), by Jonas Mendy")
