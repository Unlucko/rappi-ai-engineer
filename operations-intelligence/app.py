import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st

from config import PAGE_TITLE, PAGE_ICON
from data.data_loader import load_metrics_dataframe, load_orders_dataframe
from chatbot.chat_interface import render_chat_interface
from insights.report_generator import render_insights_page


st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_all_data():
    metrics_dataframe = load_metrics_dataframe()
    orders_dataframe = load_orders_dataframe()
    return metrics_dataframe, orders_dataframe


def render_sidebar_navigation():
    st.sidebar.title("Rappi Operations Intelligence")
    st.sidebar.markdown("---")

    selected_page = st.sidebar.radio(
        "Navigation",
        options=["Chatbot", "Insights Report"],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Data Overview")

    return selected_page


def render_data_overview_sidebar(metrics_dataframe, orders_dataframe):
    st.sidebar.metric("Metric Records", f"{len(metrics_dataframe):,}")
    st.sidebar.metric("Order Records", f"{len(orders_dataframe):,}")
    st.sidebar.metric("Countries", metrics_dataframe["COUNTRY"].nunique())
    st.sidebar.metric("Zones", metrics_dataframe["ZONE"].nunique())
    st.sidebar.metric("Metrics Tracked", metrics_dataframe["METRIC"].nunique())


def main():
    selected_page = render_sidebar_navigation()

    metrics_dataframe, orders_dataframe = load_all_data()

    render_data_overview_sidebar(metrics_dataframe, orders_dataframe)

    if selected_page == "Chatbot":
        render_chat_interface(metrics_dataframe, orders_dataframe)
    elif selected_page == "Insights Report":
        render_insights_page(metrics_dataframe, orders_dataframe)


if __name__ == "__main__":
    main()
