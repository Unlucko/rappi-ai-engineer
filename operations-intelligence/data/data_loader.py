import pandas as pd
import streamlit as st

from config import METRICS_CSV_PATH, ORDERS_CSV_PATH, WEEK_COLUMNS_ROLL, WEEK_COLUMNS_ORDERS


@st.cache_data
def load_metrics_dataframe() -> pd.DataFrame:
    raw_metrics = pd.read_csv(METRICS_CSV_PATH)
    raw_metrics[WEEK_COLUMNS_ROLL] = raw_metrics[WEEK_COLUMNS_ROLL].apply(
        pd.to_numeric, errors="coerce"
    )
    raw_metrics["COUNTRY"] = raw_metrics["COUNTRY"].str.strip()
    raw_metrics["CITY"] = raw_metrics["CITY"].str.strip()
    raw_metrics["ZONE"] = raw_metrics["ZONE"].str.strip()
    raw_metrics["ZONE_TYPE"] = raw_metrics["ZONE_TYPE"].str.strip()
    raw_metrics["ZONE_PRIORITIZATION"] = raw_metrics["ZONE_PRIORITIZATION"].str.strip()
    raw_metrics["METRIC"] = raw_metrics["METRIC"].str.strip()
    return raw_metrics


@st.cache_data
def load_orders_dataframe() -> pd.DataFrame:
    raw_orders = pd.read_csv(ORDERS_CSV_PATH)
    raw_orders[WEEK_COLUMNS_ORDERS] = raw_orders[WEEK_COLUMNS_ORDERS].apply(
        pd.to_numeric, errors="coerce"
    )
    raw_orders["COUNTRY"] = raw_orders["COUNTRY"].str.strip()
    raw_orders["CITY"] = raw_orders["CITY"].str.strip()
    raw_orders["ZONE"] = raw_orders["ZONE"].str.strip()
    raw_orders["METRIC"] = raw_orders["METRIC"].str.strip()
    return raw_orders


def build_data_summary(metrics_df: pd.DataFrame, orders_df: pd.DataFrame) -> str:
    countries_list = sorted(metrics_df["COUNTRY"].unique().tolist())
    cities_list = sorted(metrics_df["CITY"].unique().tolist())
    zones_count = metrics_df["ZONE"].nunique()
    metrics_list = sorted(metrics_df["METRIC"].unique().tolist())
    zone_types_list = sorted(metrics_df["ZONE_TYPE"].unique().tolist())
    priorities_list = sorted(metrics_df["ZONE_PRIORITIZATION"].unique().tolist())

    summary_text = f"""DATA SUMMARY:
- Metrics DataFrame: {len(metrics_df)} rows, {len(metrics_df.columns)} columns
- Orders DataFrame: {len(orders_df)} rows, {len(orders_df.columns)} columns
- Countries ({len(countries_list)}): {', '.join(countries_list)}
- Cities ({len(cities_list)}): {', '.join(cities_list[:20])}{'...' if len(cities_list) > 20 else ''}
- Total unique zones: {zones_count}
- Zone types: {', '.join(zone_types_list)}
- Zone priorities: {', '.join(priorities_list)}
- Metrics ({len(metrics_list)}): {', '.join(metrics_list)}
- Metric week columns (df_metrics): L8W_ROLL, L7W_ROLL, L6W_ROLL, L5W_ROLL, L4W_ROLL, L3W_ROLL, L2W_ROLL, L1W_ROLL, L0W_ROLL
- Order week columns (df_orders): L8W, L7W, L6W, L5W, L4W, L3W, L2W, L1W, L0W

Sample zones per country:"""

    for country_code in countries_list:
        country_zones = metrics_df[metrics_df["COUNTRY"] == country_code]["ZONE"].unique()
        sample_zones = sorted(country_zones)[:5]
        summary_text += f"\n  {country_code}: {', '.join(sample_zones)}{'...' if len(country_zones) > 5 else ''} ({len(country_zones)} zones)"

    return summary_text


def get_week_over_week_change(dataframe: pd.DataFrame, week_columns: list) -> pd.DataFrame:
    changes_dataframe = dataframe.copy()
    for index in range(1, len(week_columns)):
        current_week = week_columns[index]
        previous_week = week_columns[index - 1]
        change_column_name = f"change_{current_week}"
        changes_dataframe[change_column_name] = (
            (changes_dataframe[current_week] - changes_dataframe[previous_week])
            / changes_dataframe[previous_week].replace(0, float("nan"))
        ) * 100
    return changes_dataframe
