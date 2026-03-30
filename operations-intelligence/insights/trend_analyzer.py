import pandas as pd
import numpy as np

from config import WEEK_COLUMNS_ROLL, WEEK_COLUMNS_ORDERS, CONSECUTIVE_DECLINE_WEEKS


def detect_consecutive_declines_in_metrics(metrics_dataframe: pd.DataFrame) -> pd.DataFrame:
    decline_records = []

    for row_index, data_row in metrics_dataframe.iterrows():
        week_values = data_row[WEEK_COLUMNS_ROLL].values.astype(float)
        consecutive_decline_count = 0
        max_consecutive_decline = 0
        decline_start_week_index = None
        current_streak_start = None

        for week_index in range(1, len(week_values)):
            if np.isnan(week_values[week_index]) or np.isnan(week_values[week_index - 1]):
                consecutive_decline_count = 0
                current_streak_start = None
                continue

            if week_values[week_index] < week_values[week_index - 1]:
                if consecutive_decline_count == 0:
                    current_streak_start = week_index - 1
                consecutive_decline_count += 1
                if consecutive_decline_count > max_consecutive_decline:
                    max_consecutive_decline = consecutive_decline_count
                    decline_start_week_index = current_streak_start
            else:
                consecutive_decline_count = 0
                current_streak_start = None

        ends_in_decline = consecutive_decline_count >= CONSECUTIVE_DECLINE_WEEKS

        if ends_in_decline:
            start_value = week_values[len(week_values) - 1 - consecutive_decline_count]
            end_value = week_values[-1]
            total_change_percent = 0
            if start_value != 0:
                total_change_percent = ((end_value - start_value) / abs(start_value)) * 100

            decline_records.append({
                "COUNTRY": data_row["COUNTRY"],
                "CITY": data_row["CITY"],
                "ZONE": data_row["ZONE"],
                "ZONE_TYPE": data_row["ZONE_TYPE"],
                "ZONE_PRIORITIZATION": data_row["ZONE_PRIORITIZATION"],
                "METRIC": data_row["METRIC"],
                "consecutive_decline_weeks": consecutive_decline_count,
                "start_value": start_value,
                "end_value": end_value,
                "total_change_percent": total_change_percent,
            })

    if not decline_records:
        return pd.DataFrame()

    declines_dataframe = pd.DataFrame(decline_records)
    declines_dataframe = declines_dataframe.sort_values(
        ["consecutive_decline_weeks", "total_change_percent"],
        ascending=[False, True],
    )
    return declines_dataframe


def detect_consecutive_order_declines(orders_dataframe: pd.DataFrame) -> pd.DataFrame:
    decline_records = []

    for row_index, data_row in orders_dataframe.iterrows():
        week_values = data_row[WEEK_COLUMNS_ORDERS].values.astype(float)
        consecutive_decline_count = 0

        for week_index in range(1, len(week_values)):
            if np.isnan(week_values[week_index]) or np.isnan(week_values[week_index - 1]):
                consecutive_decline_count = 0
                continue

            if week_values[week_index] < week_values[week_index - 1]:
                consecutive_decline_count += 1
            else:
                consecutive_decline_count = 0

        ends_in_decline = consecutive_decline_count >= CONSECUTIVE_DECLINE_WEEKS

        if ends_in_decline:
            start_value = week_values[len(week_values) - 1 - consecutive_decline_count]
            end_value = week_values[-1]
            total_change_percent = 0
            if start_value != 0:
                total_change_percent = ((end_value - start_value) / abs(start_value)) * 100

            decline_records.append({
                "COUNTRY": data_row["COUNTRY"],
                "CITY": data_row["CITY"],
                "ZONE": data_row["ZONE"],
                "consecutive_decline_weeks": consecutive_decline_count,
                "start_orders": start_value,
                "end_orders": end_value,
                "total_change_percent": total_change_percent,
            })

    if not decline_records:
        return pd.DataFrame()

    declines_dataframe = pd.DataFrame(decline_records)
    declines_dataframe = declines_dataframe.sort_values(
        "total_change_percent", ascending=True
    )
    return declines_dataframe


def summarize_trends(
    metric_declines: pd.DataFrame,
    order_declines: pd.DataFrame,
) -> str:
    summary_lines = [
        f"### Tendencias Preocupantes (deterioro {CONSECUTIVE_DECLINE_WEEKS}+ semanas consecutivas)\n",
    ]

    if metric_declines.empty:
        summary_lines.append("No se detectaron métricas con deterioro consecutivo prolongado.\n")
    else:
        summary_lines.append(
            f"**{len(metric_declines)} combinaciones zona-métrica** con deterioro sostenido.\n"
        )

        priority_declines = metric_declines[
            metric_declines["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
        ]
        if not priority_declines.empty:
            summary_lines.append(
                f"**{len(priority_declines)} de estas son zonas priorizadas.**\n"
            )

        by_metric_counts = metric_declines.groupby("METRIC").size().sort_values(ascending=False)
        summary_lines.append("**Métricas más afectadas:**\n")
        summary_lines.append("| Métrica | Zonas afectadas |")
        summary_lines.append("|---------|-----------------|")
        for metric_name, zone_count in by_metric_counts.head(10).items():
            summary_lines.append(f"| {metric_name} | {zone_count} |")
        summary_lines.append("")

        by_country_counts = metric_declines.groupby("COUNTRY").size().sort_values(ascending=False)
        summary_lines.append("**Países más afectados:**\n")
        summary_lines.append("| País | Zonas-Métricas afectadas |")
        summary_lines.append("|------|--------------------------|")
        for country_name, count_value in by_country_counts.items():
            summary_lines.append(f"| {country_name} | {count_value} |")
        summary_lines.append("")

        worst_cases = metric_declines.head(10)
        summary_lines.append("**Top 10 casos más severos:**\n")
        summary_lines.append("| País | Zona | Métrica | Semanas | Cambio Total |")
        summary_lines.append("|------|------|---------|---------|--------------|")
        for _, decline_row in worst_cases.iterrows():
            summary_lines.append(
                f"| {decline_row['COUNTRY']} | {decline_row['ZONE']} | "
                f"{decline_row['METRIC']} | {decline_row['consecutive_decline_weeks']} | "
                f"{decline_row['total_change_percent']:.1f}% |"
            )
        summary_lines.append("")

    if not order_declines.empty:
        summary_lines.append(
            f"\n**Órdenes en declive:** {len(order_declines)} zonas con caída sostenida\n"
        )
        worst_order_declines = order_declines.head(10)
        summary_lines.append("| País | Zona | Semanas | Cambio Total |")
        summary_lines.append("|------|------|---------|--------------|")
        for _, decline_row in worst_order_declines.iterrows():
            summary_lines.append(
                f"| {decline_row['COUNTRY']} | {decline_row['ZONE']} | "
                f"{decline_row['consecutive_decline_weeks']} | "
                f"{decline_row['total_change_percent']:.1f}% |"
            )

    return "\n".join(summary_lines)
