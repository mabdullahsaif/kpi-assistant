import streamlit as st
import pandas as pd
from google import genai

MODEL = "gemini-3.6-flash"

st.set_page_config(page_title="KPI Dashboard with AI Assistant", layout="wide")
st.title("Store KPI Dashboard with AI Assistant")

df = pd.read_csv("sales_data.csv", parse_dates=["date"])
yesterday = df["date"].max()

region = st.sidebar.selectbox("Region", ["All"] + sorted(df["region"].unique()))
if region != "All":
    df = df[df["region"] == region]

day = df[df["date"] == yesterday]
revenue = day["revenue"].sum()
orders = day["order_id"].nunique()
avg_order = revenue / orders if orders > 0 else 0

c1, c2, c3 = st.columns(3)
c1.metric("Revenue yesterday", f"{revenue:,.2f} EUR")
c2.metric("Orders yesterday", orders)
c3.metric("Average order value", f"{avg_order:,.2f} EUR")

last30 = df[df["date"] > yesterday - pd.Timedelta(days=30)]

st.subheader("Daily revenue, last 30 days")
st.line_chart(last30.groupby("date")["revenue"].sum())

st.subheader("Revenue by category")
st.bar_chart(last30.groupby("category")["revenue"].sum())

# ---------- AI assistant ----------
client = genai.Client(api_key=st.secrets["AQ.Ab8RN6INiEAUyb5hmQYetumIOp7ZNzqHTJT4Z4KrUDIyj3SNYg"])


def build_context(data, end):
    last30 = data[data["date"] > end - pd.Timedelta(days=30)]
    week = data[data["date"] > end - pd.Timedelta(days=7)]
    prev = data[(data["date"] <= end - pd.Timedelta(days=7)) &
                (data["date"] > end - pd.Timedelta(days=14))]
    return (
        f"Selected region: {region}\n"
        f"Latest date: {end.date()}\n"
        f"Revenue last 30 days: {last30['revenue'].sum():.2f} EUR\n"
        f"Revenue last 7 days: {week['revenue'].sum():.2f} EUR\n"
        f"Revenue previous week (days 8 to 14): {prev['revenue'].sum():.2f} EUR\n"
        f"Revenue by category, last 30 days:\n"
        f"{last30.groupby('category')['revenue'].sum().to_string()}\n"
        f"Revenue by region, last 30 days:\n"
        f"{df_all[df_all['date'] > end - pd.Timedelta(days=30)].groupby('region')['revenue'].sum().to_string()}"
    )


df_all = pd.read_csv("sales_data.csv", parse_dates=["date"])

st.subheader("AI Assistant")
if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

question = st.chat_input("Ask about revenue, for example: revenue of the last 30 days")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    history = "\n".join(f"{m['role']}: {m['content']}" for m in st.session_state.messages)
    prompt = (
        "You are a sales assistant for a store manager. "
        "Answer only with the data below. Be short and clear.\n\n"
        + build_context(df, yesterday)
        + "\n\nChat so far:\n" + history
    )
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        answer = response.text
    except Exception as e:
        answer = f"Error: {e}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.markdown(answer)
