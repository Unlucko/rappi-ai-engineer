import pandas as pd
import numpy as np
from scipy import stats

from config import WEEK_COLUMNS_ROLL, ALL_METRICS


def compute_metric_correlations(metrics_dataframe: pd.DataFrame) -> pd.DataFrame:
    most_recent_week = WEEK_COLUMNS_ROLL[-1]

    pivoted_metrics = metrics_dataframe.pivot_table(
        index=["COUNTRY", "CITY", "ZONE"],
        columns="METRIC",
        values=most_recent_week,
        aggfunc="first",
    )

    pivoted_metrics = pivoted_metrics.dropna(thresh=int(len(pivoted_metrics.columns) * 0.5))

    available_metric_columns = pivoted_metrics.columns.tolist()

    correlation_records = []

    for first_index in range(len(available_metric_columns)):
        for second_index in range(first_index + 1, len(available_metric_columns)):
            metric_a_name = available_metric_columns[first_index]
            metric_b_name = available_metric_columns[second_index]

            paired_values = pivoted_metrics[[metric_a_name, metric_b_name]].dropna()

            if len(paired_values) < 10:
                continue

            correlation_coefficient, p_value = stats.pearsonr(
                paired_values[metric_a_name],
                paired_values[metric_b_name],
            )

            if p_value < 0.05 and abs(correlation_coefficient) > 0.3:
                if correlation_coefficient > 0:
                    relationship_type = "positive"
                else:
                    relationship_type = "negative"

                correlation_records.append({
                    "metric_a": metric_a_name,
                    "metric_b": metric_b_name,
                    "correlation": correlation_coefficient,
                    "p_value": p_value,
                    "sample_size": len(paired_values),
                    "relationship_type": relationship_type,
                })

    if not correlation_records:
        return pd.DataFrame()

    correlations_dataframe = pd.DataFrame(correlation_records)
    correlations_dataframe = correlations_dataframe.sort_values(
        "correlation", key=abs, ascending=False
    )
    return correlations_dataframe


def compute_metric_order_correlations(
    metrics_dataframe: pd.DataFrame,
    orders_dataframe: pd.DataFrame,
) -> pd.DataFrame:
    most_recent_metric_week = WEEK_COLUMNS_ROLL[-1]
    most_recent_order_week = "L0W"

    pivoted_metrics = metrics_dataframe.pivot_table(
        index=["COUNTRY", "CITY", "ZONE"],
        columns="METRIC",
        values=most_recent_metric_week,
        aggfunc="first",
    )

    order_values = orders_dataframe.set_index(["COUNTRY", "CITY", "ZONE"])[most_recent_order_week]

    combined_data = pivoted_metrics.join(order_values.rename("Orders"), how="inner")

    correlation_records = []

    for metric_name in pivoted_metrics.columns:
        paired_values = combined_data[[metric_name, "Orders"]].dropna()

        if len(paired_values) < 10:
            continue

        correlation_coefficient, p_value = stats.pearsonr(
            paired_values[metric_name],
            paired_values["Orders"],
        )

        if p_value < 0.05 and abs(correlation_coefficient) > 0.2:
            correlation_records.append({
                "metric": metric_name,
                "correlation_with_orders": correlation_coefficient,
                "p_value": p_value,
                "sample_size": len(paired_values),
            })

    if not correlation_records:
        return pd.DataFrame()

    correlations_dataframe = pd.DataFrame(correlation_records)
    correlations_dataframe = correlations_dataframe.sort_values(
        "correlation_with_orders", key=abs, ascending=False
    )
    return correlations_dataframe


def summarize_correlations(
    metric_correlations: pd.DataFrame,
    order_correlations: pd.DataFrame,
) -> str:
    summary_lines = [
        "### Correlaciones entre Métricas\n",
    ]

    if metric_correlations.empty:
        summary_lines.append("No se encontraron correlaciones significativas entre métricas.\n")
    else:
        strong_correlations = metric_correlations[
            metric_correlations["correlation"].abs() > 0.5
        ]
        summary_lines.append(
            f"**{len(metric_correlations)} correlaciones significativas** detectadas "
            f"({len(strong_correlations)} fuertes con |r| > 0.5).\n"
        )

        summary_lines.append("**Correlaciones más fuertes entre métricas:**\n")
        summary_lines.append("| Métrica A | Métrica B | Correlación | Tipo | Muestra |")
        summary_lines.append("|-----------|-----------|-------------|------|---------|")
        for _, correlation_row in metric_correlations.head(15).iterrows():
            summary_lines.append(
                f"| {correlation_row['metric_a']} | {correlation_row['metric_b']} | "
                f"{correlation_row['correlation']:.3f} | {correlation_row['relationship_type']} | "
                f"{correlation_row['sample_size']} |"
            )
        summary_lines.append("")

    if not order_correlations.empty:
        summary_lines.append("**Correlación de métricas con volumen de Órdenes:**\n")
        summary_lines.append("| Métrica | Correlación con Órdenes | p-value | Muestra |")
        summary_lines.append("|---------|-------------------------|---------|---------|")
        for _, correlation_row in order_correlations.iterrows():
            summary_lines.append(
                f"| {correlation_row['metric']} | "
                f"{correlation_row['correlation_with_orders']:.3f} | "
                f"{correlation_row['p_value']:.4f} | {correlation_row['sample_size']} |"
            )
        summary_lines.append("")

        positive_order_drivers = order_correlations[
            order_correlations["correlation_with_orders"] > 0.3
        ]
        if not positive_order_drivers.empty:
            driver_names = positive_order_drivers["metric"].tolist()
            summary_lines.append(
                f"**Métricas que más se asocian con mayor volumen de órdenes:** "
                f"{', '.join(driver_names)}"
            )

    return "\n".join(summary_lines)
