import pandas as pd
import numpy as np

from config import WEEK_COLUMNS_ROLL, WEEK_COLUMNS_ORDERS, ANOMALY_THRESHOLD_PERCENT


def detect_metric_anomalies(metrics_dataframe: pd.DataFrame) -> pd.DataFrame:
    most_recent_week = WEEK_COLUMNS_ROLL[-1]
    previous_week = WEEK_COLUMNS_ROLL[-2]

    anomalies_dataframe = metrics_dataframe[["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC"]].copy()
    anomalies_dataframe["current_value"] = metrics_dataframe[most_recent_week]
    anomalies_dataframe["previous_value"] = metrics_dataframe[previous_week]

    safe_previous_values = anomalies_dataframe["previous_value"].replace(0, np.nan)
    anomalies_dataframe["wow_change_percent"] = (
        (anomalies_dataframe["current_value"] - anomalies_dataframe["previous_value"])
        / safe_previous_values.abs()
    ) * 100

    anomalies_dataframe = anomalies_dataframe.dropna(subset=["wow_change_percent"])

    significant_anomalies = anomalies_dataframe[
        anomalies_dataframe["wow_change_percent"].abs() > ANOMALY_THRESHOLD_PERCENT
    ].copy()

    significant_anomalies["direction"] = np.where(
        significant_anomalies["wow_change_percent"] > 0, "improvement", "deterioration"
    )

    significant_anomalies = significant_anomalies.sort_values(
        "wow_change_percent", key=abs, ascending=False
    )

    return significant_anomalies


def detect_order_anomalies(orders_dataframe: pd.DataFrame) -> pd.DataFrame:
    most_recent_week = WEEK_COLUMNS_ORDERS[-1]
    previous_week = WEEK_COLUMNS_ORDERS[-2]

    anomalies_dataframe = orders_dataframe[["COUNTRY", "CITY", "ZONE"]].copy()
    anomalies_dataframe["current_orders"] = orders_dataframe[most_recent_week]
    anomalies_dataframe["previous_orders"] = orders_dataframe[previous_week]

    safe_previous_values = anomalies_dataframe["previous_orders"].replace(0, np.nan)
    anomalies_dataframe["wow_change_percent"] = (
        (anomalies_dataframe["current_orders"] - anomalies_dataframe["previous_orders"])
        / safe_previous_values.abs()
    ) * 100

    anomalies_dataframe = anomalies_dataframe.dropna(subset=["wow_change_percent"])

    significant_anomalies = anomalies_dataframe[
        anomalies_dataframe["wow_change_percent"].abs() > ANOMALY_THRESHOLD_PERCENT
    ].copy()

    significant_anomalies["direction"] = np.where(
        significant_anomalies["wow_change_percent"] > 0, "growth", "decline"
    )

    significant_anomalies = significant_anomalies.sort_values(
        "wow_change_percent", key=abs, ascending=False
    )

    return significant_anomalies


def summarize_anomalies(
    metric_anomalies: pd.DataFrame,
    order_anomalies: pd.DataFrame,
) -> str:
    total_metric_anomalies = len(metric_anomalies)
    deteriorations_count = len(metric_anomalies[metric_anomalies["direction"] == "deterioration"])
    improvements_count = len(metric_anomalies[metric_anomalies["direction"] == "improvement"])

    summary_lines = [
        f"### Anomalías Detectadas (cambios >±{ANOMALY_THRESHOLD_PERCENT}% semana a semana)\n",
        f"**Métricas operativas:** {total_metric_anomalies} anomalías detectadas",
        f"- {deteriorations_count} deterioros",
        f"- {improvements_count} mejoras\n",
    ]

    if not metric_anomalies.empty:
        top_deteriorations = metric_anomalies[
            metric_anomalies["direction"] == "deterioration"
        ].head(10)
        if not top_deteriorations.empty:
            summary_lines.append("**Top 10 deterioros más severos:**\n")
            summary_lines.append("| País | Zona | Métrica | Cambio WoW |")
            summary_lines.append("|------|------|---------|------------|")
            for _, anomaly_row in top_deteriorations.iterrows():
                summary_lines.append(
                    f"| {anomaly_row['COUNTRY']} | {anomaly_row['ZONE']} | "
                    f"{anomaly_row['METRIC']} | {anomaly_row['wow_change_percent']:.1f}% |"
                )
            summary_lines.append("")

        top_improvements = metric_anomalies[
            metric_anomalies["direction"] == "improvement"
        ].head(10)
        if not top_improvements.empty:
            summary_lines.append("**Top 10 mejoras más significativas:**\n")
            summary_lines.append("| País | Zona | Métrica | Cambio WoW |")
            summary_lines.append("|------|------|---------|------------|")
            for _, anomaly_row in top_improvements.iterrows():
                summary_lines.append(
                    f"| {anomaly_row['COUNTRY']} | {anomaly_row['ZONE']} | "
                    f"{anomaly_row['METRIC']} | +{anomaly_row['wow_change_percent']:.1f}% |"
                )
            summary_lines.append("")

    if not order_anomalies.empty:
        summary_lines.append(f"\n**Órdenes:** {len(order_anomalies)} zonas con cambios significativos\n")
        top_order_changes = order_anomalies.head(10)
        summary_lines.append("| País | Zona | Órdenes Actual | Cambio WoW |")
        summary_lines.append("|------|------|----------------|------------|")
        for _, anomaly_row in top_order_changes.iterrows():
            direction_symbol = "+" if anomaly_row["wow_change_percent"] > 0 else ""
            summary_lines.append(
                f"| {anomaly_row['COUNTRY']} | {anomaly_row['ZONE']} | "
                f"{anomaly_row['current_orders']:,.0f} | "
                f"{direction_symbol}{anomaly_row['wow_change_percent']:.1f}% |"
            )

    return "\n".join(summary_lines)
