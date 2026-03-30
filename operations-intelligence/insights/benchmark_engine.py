import pandas as pd
import numpy as np

from config import WEEK_COLUMNS_ROLL


def compute_zone_benchmarks(metrics_dataframe: pd.DataFrame) -> pd.DataFrame:
    most_recent_week = WEEK_COLUMNS_ROLL[-1]

    benchmark_records = []

    grouped_by_segment = metrics_dataframe.groupby(
        ["COUNTRY", "ZONE_TYPE", "METRIC"]
    )

    for segment_key, segment_group in grouped_by_segment:
        country_code, zone_type, metric_name = segment_key
        current_values = segment_group[most_recent_week].dropna()

        if len(current_values) < 3:
            continue

        segment_mean = current_values.mean()
        segment_std = current_values.std()

        if segment_std == 0:
            continue

        for row_index, data_row in segment_group.iterrows():
            zone_value = data_row[most_recent_week]
            if pd.isna(zone_value):
                continue

            z_score = (zone_value - segment_mean) / segment_std

            if abs(z_score) > 1.5:
                performance_label = "outperformer" if z_score > 0 else "underperformer"
                deviation_percent = ((zone_value - segment_mean) / abs(segment_mean)) * 100 if segment_mean != 0 else 0

                benchmark_records.append({
                    "COUNTRY": country_code,
                    "CITY": data_row["CITY"],
                    "ZONE": data_row["ZONE"],
                    "ZONE_TYPE": zone_type,
                    "ZONE_PRIORITIZATION": data_row["ZONE_PRIORITIZATION"],
                    "METRIC": metric_name,
                    "zone_value": zone_value,
                    "segment_mean": segment_mean,
                    "z_score": z_score,
                    "deviation_percent": deviation_percent,
                    "performance_label": performance_label,
                })

    if not benchmark_records:
        return pd.DataFrame()

    benchmarks_dataframe = pd.DataFrame(benchmark_records)
    benchmarks_dataframe = benchmarks_dataframe.sort_values(
        "z_score", key=abs, ascending=False
    )
    return benchmarks_dataframe


def summarize_benchmarks(benchmarks_dataframe: pd.DataFrame) -> str:
    summary_lines = [
        "### Benchmarking: Zonas con Desempeño Divergente\n",
        "Comparación de zonas similares (mismo país y tipo) para identificar outliers.\n",
    ]

    if benchmarks_dataframe.empty:
        summary_lines.append("No se detectaron divergencias significativas.\n")
        return "\n".join(summary_lines)

    total_outliers = len(benchmarks_dataframe)
    underperformers_count = len(
        benchmarks_dataframe[benchmarks_dataframe["performance_label"] == "underperformer"]
    )
    outperformers_count = len(
        benchmarks_dataframe[benchmarks_dataframe["performance_label"] == "outperformer"]
    )

    summary_lines.append(
        f"**{total_outliers} divergencias detectadas** (z-score > ±1.5):"
    )
    summary_lines.append(f"- {underperformers_count} zonas por debajo del benchmark")
    summary_lines.append(f"- {outperformers_count} zonas por encima del benchmark\n")

    priority_underperformers = benchmarks_dataframe[
        (benchmarks_dataframe["performance_label"] == "underperformer")
        & (benchmarks_dataframe["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"]))
    ]

    if not priority_underperformers.empty:
        summary_lines.append(
            f"**{len(priority_underperformers)} zonas priorizadas con bajo desempeño relativo:**\n"
        )
        summary_lines.append("| País | Zona | Prioridad | Métrica | Valor | Media Segmento | Desv. |")
        summary_lines.append("|------|------|-----------|---------|-------|----------------|-------|")
        for _, benchmark_row in priority_underperformers.head(15).iterrows():
            summary_lines.append(
                f"| {benchmark_row['COUNTRY']} | {benchmark_row['ZONE']} | "
                f"{benchmark_row['ZONE_PRIORITIZATION']} | {benchmark_row['METRIC']} | "
                f"{benchmark_row['zone_value']:.4f} | {benchmark_row['segment_mean']:.4f} | "
                f"{benchmark_row['deviation_percent']:.1f}% |"
            )
        summary_lines.append("")

    top_outperformers = benchmarks_dataframe[
        benchmarks_dataframe["performance_label"] == "outperformer"
    ].head(10)
    if not top_outperformers.empty:
        summary_lines.append("**Top zonas con desempeño sobresaliente (posibles best practices):**\n")
        summary_lines.append("| País | Zona | Tipo | Métrica | Valor | Media Segmento | Desv. |")
        summary_lines.append("|------|------|------|---------|-------|----------------|-------|")
        for _, benchmark_row in top_outperformers.iterrows():
            summary_lines.append(
                f"| {benchmark_row['COUNTRY']} | {benchmark_row['ZONE']} | "
                f"{benchmark_row['ZONE_TYPE']} | {benchmark_row['METRIC']} | "
                f"{benchmark_row['zone_value']:.4f} | {benchmark_row['segment_mean']:.4f} | "
                f"+{benchmark_row['deviation_percent']:.1f}% |"
            )

    return "\n".join(summary_lines)
