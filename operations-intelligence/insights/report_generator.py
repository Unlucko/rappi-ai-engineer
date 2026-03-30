import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

from config import WEEK_COLUMNS_ROLL, WEEK_COLUMNS_ORDERS, WEEK_LABELS, ANOMALY_THRESHOLD_PERCENT
from insights.anomaly_detector import (
    detect_metric_anomalies,
    detect_order_anomalies,
)
from insights.trend_analyzer import (
    detect_consecutive_declines_in_metrics,
    detect_consecutive_order_declines,
)
from insights.benchmark_engine import (
    compute_zone_benchmarks,
)
from insights.correlation_finder import (
    compute_metric_correlations,
    compute_metric_order_correlations,
)


def generate_all_analysis_data(
    metrics_dataframe: pd.DataFrame,
    orders_dataframe: pd.DataFrame,
) -> dict:
    metric_anomalies = detect_metric_anomalies(metrics_dataframe)
    order_anomalies = detect_order_anomalies(orders_dataframe)
    metric_declines = detect_consecutive_declines_in_metrics(metrics_dataframe)
    order_declines = detect_consecutive_order_declines(orders_dataframe)
    benchmarks = compute_zone_benchmarks(metrics_dataframe)
    metric_correlations = compute_metric_correlations(metrics_dataframe)
    order_correlations = compute_metric_order_correlations(metrics_dataframe, orders_dataframe)

    metric_anomalies_deduped = metric_anomalies.drop_duplicates(
        subset=["COUNTRY", "ZONE", "METRIC", "wow_change_percent"]
    )
    order_anomalies_deduped = order_anomalies.drop_duplicates(
        subset=["COUNTRY", "ZONE", "wow_change_percent"]
    )
    metric_declines_deduped = metric_declines.drop_duplicates(
        subset=["COUNTRY", "ZONE", "METRIC", "consecutive_decline_weeks"]
    )
    benchmarks_deduped = benchmarks.drop_duplicates(
        subset=["COUNTRY", "ZONE", "METRIC", "performance_label"]
    )

    critical_findings = build_critical_findings(
        metric_anomalies_deduped, order_anomalies_deduped,
        metric_declines_deduped, benchmarks_deduped,
        metric_correlations, order_correlations
    )

    return {
        "metric_anomalies": metric_anomalies_deduped,
        "order_anomalies": order_anomalies_deduped,
        "metric_declines": metric_declines_deduped,
        "order_declines": order_declines,
        "benchmarks": benchmarks_deduped,
        "metric_correlations": metric_correlations,
        "order_correlations": order_correlations,
        "critical_findings": critical_findings,
    }


def build_critical_findings(
    metric_anomalies, order_anomalies,
    metric_declines, benchmarks,
    metric_correlations, order_correlations,
) -> list:
    findings = []

    deteriorations = metric_anomalies[metric_anomalies["direction"] == "deterioration"]
    if not deteriorations.empty:
        most_affected_metric = deteriorations.groupby("METRIC").size().sort_values(ascending=False).iloc[0]
        most_affected_metric_name = deteriorations.groupby("METRIC").size().sort_values(ascending=False).index[0]
        worst_zone = deteriorations.iloc[0]
        findings.append({
            "title": f"{len(deteriorations)} deterioros significativos detectados esta semana",
            "detail": (
                f"La metrica mas afectada es {most_affected_metric_name} con {most_affected_metric} zonas en deterioro. "
                f"El caso mas severo es {worst_zone['ZONE']} ({worst_zone['COUNTRY']}) con un cambio de "
                f"{worst_zone['wow_change_percent']:.1f}% en {worst_zone['METRIC']}."
            ),
            "recommendation": (
                f"Investigar de inmediato las zonas con mayor deterioro en {most_affected_metric_name}. "
                f"Priorizar {worst_zone['ZONE']} para intervencion operativa urgente."
            ),
            "severity": "critical",
        })

    if not metric_declines.empty:
        priority_declines = metric_declines[
            metric_declines["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
        ]
        severe_declines = metric_declines[metric_declines["consecutive_decline_weeks"] >= 5]
        findings.append({
            "title": f"{len(metric_declines)} zonas-metricas en deterioro sostenido (3+ semanas)",
            "detail": (
                f"De estas, {len(priority_declines)} corresponden a zonas priorizadas y "
                f"{len(severe_declines)} llevan 5 o mas semanas consecutivas en declive. "
                f"Los paises mas afectados son: "
                + ", ".join(
                    f"{country} ({count})"
                    for country, count in metric_declines.groupby("COUNTRY").size().sort_values(ascending=False).head(3).items()
                ) + "."
            ),
            "recommendation": (
                "Activar alertas para las zonas priorizadas con deterioro sostenido. "
                "Asignar equipos de operations para las zonas con 5+ semanas de declive."
            ),
            "severity": "critical",
        })

    if not benchmarks.empty:
        underperformers = benchmarks[benchmarks["performance_label"] == "underperformer"]
        priority_underperformers = underperformers[
            underperformers["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
        ]
        if not priority_underperformers.empty:
            findings.append({
                "title": f"{priority_underperformers['ZONE'].nunique()} zonas priorizadas por debajo del benchmark",
                "detail": (
                    f"Estas zonas estan significativamente por debajo del promedio de su segmento "
                    f"(mismo pais y tipo de zona). Las metricas con mas underperformers son: "
                    + ", ".join(
                        f"{metric} ({count})"
                        for metric, count in priority_underperformers.groupby("METRIC").size().sort_values(ascending=False).head(3).items()
                    ) + "."
                ),
                "recommendation": (
                    "Alinear estas zonas con el benchmark de su segmento. Analizar las zonas outperformers "
                    "del mismo segmento para identificar best practices replicables."
                ),
                "severity": "warning",
            })

    if not order_correlations.empty:
        top_driver = order_correlations.iloc[0]
        findings.append({
            "title": f"{top_driver['metric']} es el mayor predictor de volumen de ordenes (r={top_driver['correlation_with_orders']:.2f})",
            "detail": (
                f"Las metricas mas correlacionadas con el volumen de ordenes son: "
                + ", ".join(
                    f"{row['metric']} (r={row['correlation_with_orders']:.2f})"
                    for _, row in order_correlations.head(3).iterrows()
                )
                + ". Mejorar estas metricas tiene el mayor potencial de impacto en GMV."
            ),
            "recommendation": (
                f"Enfocar esfuerzos de mejora operativa en {top_driver['metric']} como palanca principal "
                f"para impulsar el crecimiento de ordenes."
            ),
            "severity": "info",
        })

    improvements = metric_anomalies[metric_anomalies["direction"] == "improvement"]
    if not improvements.empty:
        top_improving_zones = improvements.groupby(["COUNTRY", "ZONE"]).size().sort_values(ascending=False).head(3)
        findings.append({
            "title": f"{len(improvements)} mejoras significativas detectadas esta semana",
            "detail": (
                "Las zonas con mas mejoras simultaneas son: "
                + ", ".join(
                    f"{zone} ({country}, {count} metricas)"
                    for (country, zone), count in top_improving_zones.items()
                )
                + ". Estas zonas pueden servir como modelo para replicar estrategias exitosas."
            ),
            "recommendation": (
                "Documentar las acciones tomadas en estas zonas para crear playbooks replicables "
                "en zonas con desempeno inferior."
            ),
            "severity": "positive",
        })

    return findings[:5]


def render_insights_page(
    metrics_dataframe: pd.DataFrame,
    orders_dataframe: pd.DataFrame,
):
    st.title("Sistema de Insights Automaticos")
    st.markdown(
        "Analisis ejecutivo automatizado de las metricas operacionales de Rappi. "
        "Este sistema identifica anomalias, tendencias preocupantes, oportunidades de mejora "
        "y correlaciones clave entre variables de negocio para facilitar la toma de decisiones data-driven."
    )

    st.divider()

    if "executive_report_data" not in st.session_state:
        st.session_state.executive_report_data = None

    generate_button_clicked = st.button(
        "Generar / Actualizar Reporte",
        use_container_width=True,
        type="primary",
    )

    if generate_button_clicked:
        with st.spinner("Analizando datos operacionales... Esto puede tomar unos segundos."):
            st.session_state.executive_report_data = generate_all_analysis_data(
                metrics_dataframe, orders_dataframe
            )

    report_data = st.session_state.executive_report_data

    if report_data is None:
        st.info("Presiona el boton para generar el analisis completo de las metricas operacionales.")
        return

    render_kpi_summary(report_data)
    st.divider()
    render_executive_summary(report_data)
    st.divider()
    render_anomalies_section(report_data, metrics_dataframe)
    st.divider()
    render_trends_section(report_data)
    st.divider()
    render_benchmarking_section(report_data)
    st.divider()
    render_correlations_section(report_data, metrics_dataframe)
    st.divider()
    render_opportunities_section(report_data)
    st.divider()
    render_download_section(report_data)


def render_kpi_summary(report_data: dict):
    st.subheader("Resumen de Indicadores Clave")

    metric_anomalies = report_data["metric_anomalies"]
    metric_declines = report_data["metric_declines"]
    benchmarks = report_data["benchmarks"]

    deteriorations_count = len(metric_anomalies[metric_anomalies["direction"] == "deterioration"])
    improvements_count = len(metric_anomalies[metric_anomalies["direction"] == "improvement"])
    sustained_declines = len(metric_declines)
    underperformers = len(benchmarks[benchmarks["performance_label"] == "underperformer"])
    outperformers = len(benchmarks[benchmarks["performance_label"] == "outperformer"])

    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)

    with kpi_col1:
        st.metric(
            label="Deterioros WoW",
            value=f"{deteriorations_count:,}",
            delta=f"-{deteriorations_count}",
            delta_color="inverse",
        )
    with kpi_col2:
        st.metric(
            label="Mejoras WoW",
            value=f"{improvements_count:,}",
            delta=f"+{improvements_count}",
        )
    with kpi_col3:
        st.metric(
            label="Declives Sostenidos",
            value=f"{sustained_declines:,}",
            delta=f"-{sustained_declines}",
            delta_color="inverse",
        )
    with kpi_col4:
        st.metric(
            label="Bajo Benchmark",
            value=f"{underperformers:,}",
        )
    with kpi_col5:
        st.metric(
            label="Sobre Benchmark",
            value=f"{outperformers:,}",
        )


def render_executive_summary(report_data: dict):
    st.subheader("Resumen Ejecutivo: Hallazgos Criticos")
    st.markdown(
        "Los siguientes son los hallazgos mas relevantes identificados en el analisis "
        "de esta semana. Cada hallazgo incluye contexto, detalle y una recomendacion accionable."
    )

    severity_colors = {
        "critical": "#FF4B4B",
        "warning": "#FFA500",
        "info": "#4B8BFF",
        "positive": "#2ECC71",
    }
    severity_labels = {
        "critical": "CRITICO",
        "warning": "ATENCION",
        "info": "INFORMATIVO",
        "positive": "POSITIVO",
    }

    for finding_index, finding in enumerate(report_data["critical_findings"]):
        severity = finding["severity"]
        color = severity_colors.get(severity, "#666")
        label = severity_labels.get(severity, "INFO")

        st.markdown(
            f"**{finding_index + 1}. "
            f"<span style='color: {color}; font-weight: bold;'>[{label}]</span> "
            f"{finding['title']}**",
            unsafe_allow_html=True,
        )
        st.markdown(f"_{finding['detail']}_")
        st.markdown(f"**Recomendacion:** {finding['recommendation']}")
        st.markdown("")


def render_anomalies_section(report_data: dict, metrics_dataframe: pd.DataFrame):
    st.subheader("Anomalias: Cambios Drasticos Semana a Semana")
    st.markdown(
        f"Se identificaron las zonas con cambios superiores al {ANOMALY_THRESHOLD_PERCENT}% "
        f"entre la semana mas reciente (L0W) y la anterior (L1W). Estos cambios abruptos "
        f"pueden indicar problemas operativos, cambios en demanda, o efectos de intervenciones."
    )

    metric_anomalies = report_data["metric_anomalies"]

    anomaly_chart_col, anomaly_detail_col = st.columns([1, 1])

    with anomaly_chart_col:
        if not metric_anomalies.empty:
            by_country_direction = (
                metric_anomalies.groupby(["COUNTRY", "direction"])
                .size()
                .reset_index(name="count")
            )
            anomaly_chart = px.bar(
                by_country_direction,
                x="COUNTRY",
                y="count",
                color="direction",
                barmode="group",
                title="Distribucion de Anomalias por Pais",
                color_discrete_map={"improvement": "#2ecc71", "deterioration": "#e74c3c"},
                labels={"count": "Cantidad", "COUNTRY": "Pais", "direction": "Direccion"},
            )
            anomaly_chart.update_layout(height=400)
            st.plotly_chart(anomaly_chart, use_container_width=True)

    with anomaly_detail_col:
        by_metric_direction = (
            metric_anomalies.groupby(["METRIC", "direction"])
            .size()
            .reset_index(name="count")
        )
        if not by_metric_direction.empty:
            metric_chart = px.bar(
                by_metric_direction,
                y="METRIC",
                x="count",
                color="direction",
                orientation="h",
                barmode="group",
                title="Anomalias por Metrica",
                color_discrete_map={"improvement": "#2ecc71", "deterioration": "#e74c3c"},
                labels={"count": "Cantidad", "METRIC": "Metrica", "direction": "Direccion"},
            )
            metric_chart.update_layout(height=400)
            st.plotly_chart(metric_chart, use_container_width=True)

    deteriorations = metric_anomalies[metric_anomalies["direction"] == "deterioration"]
    if not deteriorations.empty:
        st.markdown("**Top 15 deterioros mas severos:**")
        top_deteriorations = deteriorations.head(15)[
            ["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC", "previous_value", "current_value", "wow_change_percent"]
        ].copy()
        top_deteriorations.columns = [
            "Pais", "Ciudad", "Zona", "Tipo", "Prioridad", "Metrica",
            "Valor Anterior", "Valor Actual", "Cambio %"
        ]
        top_deteriorations["Cambio %"] = top_deteriorations["Cambio %"].apply(lambda x: f"{x:.1f}%")
        top_deteriorations["Valor Anterior"] = top_deteriorations["Valor Anterior"].apply(lambda x: f"{x:.4f}")
        top_deteriorations["Valor Actual"] = top_deteriorations["Valor Actual"].apply(lambda x: f"{x:.4f}")
        st.dataframe(top_deteriorations, use_container_width=True, hide_index=True)

    improvements = metric_anomalies[metric_anomalies["direction"] == "improvement"]
    if not improvements.empty:
        with st.expander("Ver top 15 mejoras mas significativas"):
            top_improvements = improvements.head(15)[
                ["COUNTRY", "CITY", "ZONE", "ZONE_TYPE", "ZONE_PRIORITIZATION", "METRIC", "previous_value", "current_value", "wow_change_percent"]
            ].copy()
            top_improvements.columns = [
                "Pais", "Ciudad", "Zona", "Tipo", "Prioridad", "Metrica",
                "Valor Anterior", "Valor Actual", "Cambio %"
            ]
            top_improvements["Cambio %"] = top_improvements["Cambio %"].apply(lambda x: f"+{x:.1f}%")
            top_improvements["Valor Anterior"] = top_improvements["Valor Anterior"].apply(lambda x: f"{x:.4f}")
            top_improvements["Valor Actual"] = top_improvements["Valor Actual"].apply(lambda x: f"{x:.4f}")
            st.dataframe(top_improvements, use_container_width=True, hide_index=True)


def render_trends_section(report_data: dict):
    st.subheader("Tendencias Preocupantes: Deterioro Sostenido")
    st.markdown(
        "Se identificaron combinaciones de zona-metrica con deterioro consecutivo durante "
        "3 o mas semanas. Estas tendencias sostenidas son mas preocupantes que las anomalias "
        "puntuales ya que indican problemas estructurales que requieren intervencion."
    )

    metric_declines = report_data["metric_declines"]

    if metric_declines.empty:
        st.success("No se detectaron tendencias de deterioro sostenido.")
        return

    priority_declines = metric_declines[
        metric_declines["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
    ]

    trend_kpi1, trend_kpi2, trend_kpi3 = st.columns(3)
    with trend_kpi1:
        st.metric("Total Zona-Metricas en Declive", f"{len(metric_declines):,}")
    with trend_kpi2:
        st.metric("En Zonas Priorizadas", f"{len(priority_declines):,}")
    with trend_kpi3:
        severe_count = len(metric_declines[metric_declines["consecutive_decline_weeks"] >= 5])
        st.metric("Declive 5+ Semanas", f"{severe_count:,}")

    trend_chart_col, trend_country_col = st.columns([1, 1])

    with trend_chart_col:
        by_metric_severity = (
            metric_declines.groupby("METRIC")
            .agg(
                zones_affected=("ZONE", "nunique"),
                avg_decline=("total_change_percent", "mean"),
            )
            .reset_index()
            .sort_values("zones_affected", ascending=True)
        )
        trend_chart = px.bar(
            by_metric_severity,
            y="METRIC",
            x="zones_affected",
            orientation="h",
            title="Metricas con Declive Sostenido: Zonas Afectadas",
            color="avg_decline",
            color_continuous_scale="Reds_r",
            labels={"zones_affected": "Zonas Afectadas", "METRIC": "Metrica", "avg_decline": "Declive Prom. %"},
        )
        trend_chart.update_layout(height=450)
        st.plotly_chart(trend_chart, use_container_width=True)

    with trend_country_col:
        by_country = (
            metric_declines.groupby("COUNTRY")
            .agg(
                total_declines=("ZONE", "count"),
                unique_zones=("ZONE", "nunique"),
            )
            .reset_index()
            .sort_values("total_declines", ascending=False)
        )
        country_chart = px.bar(
            by_country,
            x="COUNTRY",
            y="total_declines",
            title="Declives Sostenidos por Pais",
            color="unique_zones",
            labels={"total_declines": "Zona-Metricas en Declive", "COUNTRY": "Pais", "unique_zones": "Zonas Unicas"},
        )
        country_chart.update_layout(height=450)
        st.plotly_chart(country_chart, use_container_width=True)

    st.markdown("**Top 15 casos mas severos (mayor duracion y magnitud):**")
    top_declines = metric_declines.sort_values(
        ["consecutive_decline_weeks", "total_change_percent"],
        ascending=[False, True]
    ).head(15)[
        ["COUNTRY", "CITY", "ZONE", "ZONE_PRIORITIZATION", "METRIC",
         "consecutive_decline_weeks", "total_change_percent"]
    ].copy()
    top_declines.columns = [
        "Pais", "Ciudad", "Zona", "Prioridad", "Metrica",
        "Semanas Consecutivas", "Cambio Total %"
    ]
    top_declines["Cambio Total %"] = top_declines["Cambio Total %"].apply(lambda x: f"{x:.1f}%")
    st.dataframe(top_declines, use_container_width=True, hide_index=True)

    order_declines = report_data["order_declines"]
    if not order_declines.empty:
        with st.expander(f"Ver {len(order_declines)} zonas con ordenes en declive sostenido"):
            order_decline_display = order_declines.sort_values(
                "total_change_percent", ascending=True
            ).head(20).copy()
            display_cols = [c for c in ["COUNTRY", "CITY", "ZONE", "consecutive_decline_weeks", "total_change_percent"] if c in order_decline_display.columns]
            order_decline_display = order_decline_display[display_cols]
            order_decline_display.columns = ["Pais", "Ciudad", "Zona", "Semanas", "Cambio Total %"][:len(display_cols)]
            st.dataframe(order_decline_display, use_container_width=True, hide_index=True)


def render_benchmarking_section(report_data: dict):
    st.subheader("Benchmarking: Comparacion entre Zonas Similares")
    st.markdown(
        "Se comparan zonas del mismo pais y tipo (Wealthy/Non Wealthy) para identificar "
        "aquellas que estan significativamente por encima o por debajo del promedio de su grupo. "
        "Esto permite detectar zonas con potencial de mejora y zonas modelo a replicar."
    )

    benchmarks = report_data["benchmarks"]

    if benchmarks.empty:
        st.info("No se detectaron divergencias significativas en el benchmarking.")
        return

    underperformers = benchmarks[benchmarks["performance_label"] == "underperformer"]
    outperformers = benchmarks[benchmarks["performance_label"] == "outperformer"]

    bench_kpi1, bench_kpi2 = st.columns(2)
    with bench_kpi1:
        st.metric("Zonas Bajo Benchmark", f"{underperformers['ZONE'].nunique()}")
    with bench_kpi2:
        st.metric("Zonas Sobre Benchmark", f"{outperformers['ZONE'].nunique()}")

    priority_under = underperformers[
        underperformers["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
    ]

    if not priority_under.empty:
        st.markdown(
            f"**{priority_under['ZONE'].nunique()} zonas priorizadas estan por debajo del benchmark. "
            f"Estas zonas requieren atencion inmediata:**"
        )
        priority_display = priority_under.sort_values("deviation_percent").head(15)[
            ["COUNTRY", "ZONE", "ZONE_PRIORITIZATION", "METRIC",
             "zone_value", "segment_mean", "deviation_percent"]
        ].copy()
        priority_display.columns = [
            "Pais", "Zona", "Prioridad", "Metrica",
            "Valor Actual", "Media Segmento", "Desviacion %"
        ]
        priority_display["Valor Actual"] = priority_display["Valor Actual"].apply(lambda x: f"{x:.4f}")
        priority_display["Media Segmento"] = priority_display["Media Segmento"].apply(lambda x: f"{x:.4f}")
        priority_display["Desviacion %"] = priority_display["Desviacion %"].apply(lambda x: f"{x:.1f}%")
        st.dataframe(priority_display, use_container_width=True, hide_index=True)

    if not outperformers.empty:
        with st.expander("Ver zonas con desempeno sobresaliente (best practices)"):
            st.markdown(
                "Estas zonas superan consistentemente el benchmark de su segmento. "
                "Analizar sus estrategias puede generar playbooks replicables."
            )
            top_outperformers = outperformers.groupby(
                ["COUNTRY", "ZONE", "ZONE_TYPE"]
            ).size().reset_index(name="metricas_sobresalientes").sort_values(
                "metricas_sobresalientes", ascending=False
            ).head(15)
            top_outperformers.columns = ["Pais", "Zona", "Tipo", "Metricas Sobresalientes"]
            st.dataframe(top_outperformers, use_container_width=True, hide_index=True)


def render_correlations_section(report_data: dict, metrics_dataframe: pd.DataFrame):
    st.subheader("Correlaciones: Relaciones entre Metricas")
    st.markdown(
        "Se analizan las relaciones estadisticas entre metricas operacionales "
        "para identificar cuales se mueven juntas. Las correlaciones fuertes sugieren "
        "que mejorar una metrica podria impactar positivamente en otras, permitiendo "
        "priorizar intervenciones con mayor efecto cascada."
    )

    metric_correlations = report_data["metric_correlations"]
    order_correlations = report_data["order_correlations"]

    corr_heatmap_col, corr_detail_col = st.columns([3, 2])

    with corr_heatmap_col:
        most_recent_week = WEEK_COLUMNS_ROLL[-1]
        pivoted_metrics = metrics_dataframe.pivot_table(
            index=["COUNTRY", "CITY", "ZONE"],
            columns="METRIC",
            values=most_recent_week,
            aggfunc="first",
        )
        correlation_matrix = pivoted_metrics.corr()

        short_names = {name: name[:22] + ".." if len(name) > 24 else name for name in correlation_matrix.columns}
        display_names = [short_names[c] for c in correlation_matrix.columns]

        heatmap = go.Figure(
            data=go.Heatmap(
                z=correlation_matrix.values,
                x=display_names,
                y=display_names,
                colorscale="RdBu",
                zmid=0,
                text=correlation_matrix.values.round(2),
                texttemplate="%{text}",
                textfont={"size": 7},
            )
        )
        heatmap.update_layout(
            title="Matriz de Correlacion: Metricas Operacionales",
            height=550,
        )
        st.plotly_chart(heatmap, use_container_width=True)

    with corr_detail_col:
        st.markdown("**Correlaciones mas fuertes entre metricas (|r| > 0.5):**")
        if not metric_correlations.empty:
            strong_correlations = metric_correlations[
                metric_correlations["correlation"].abs() > 0.5
            ].head(10)
            for _, corr_row in strong_correlations.iterrows():
                corr_value = corr_row["correlation"]
                direction_label = "positiva" if corr_value > 0 else "negativa"
                st.markdown(
                    f"- **{corr_row['metric_a']}** y **{corr_row['metric_b']}**: "
                    f"r={corr_value:.3f} ({direction_label})"
                )

        st.markdown("")
        st.markdown("**Metricas que mas impactan el volumen de ordenes:**")
        if not order_correlations.empty:
            for _, order_row in order_correlations.head(5).iterrows():
                st.markdown(
                    f"- **{order_row['metric']}**: r={order_row['correlation_with_orders']:.3f}"
                )


def render_opportunities_section(report_data: dict):
    st.subheader("Oportunidades Identificadas")
    st.markdown(
        "Con base en el analisis cruzado de anomalias, tendencias, benchmarking y correlaciones, "
        "se identifican las siguientes oportunidades de alto impacto para la operacion."
    )

    benchmarks = report_data["benchmarks"]
    metric_anomalies = report_data["metric_anomalies"]
    metric_correlations = report_data["metric_correlations"]
    order_correlations = report_data["order_correlations"]

    opportunity_number = 1

    underperformers = benchmarks[benchmarks["performance_label"] == "underperformer"]
    priority_under = underperformers[
        underperformers["ZONE_PRIORITIZATION"].isin(["High Priority", "Prioritized"])
    ]
    if not priority_under.empty:
        st.markdown(
            f"**{opportunity_number}. Cerrar brecha en zonas priorizadas:** "
            f"{priority_under['ZONE'].nunique()} zonas priorizadas estan por debajo de su benchmark. "
            f"Alinearlas con la media del segmento representaria una mejora significativa en metricas clave."
        )
        opportunity_number += 1

    if not order_correlations.empty:
        top_drivers = order_correlations.head(2)
        driver_names = " y ".join(top_drivers["metric"].tolist())
        st.markdown(
            f"**{opportunity_number}. Focalizar en metricas de alto impacto en ordenes:** "
            f"{driver_names} son las metricas mas correlacionadas con el volumen de ordenes. "
            f"Mejorar estas metricas en zonas con bajo desempeno puede impulsar directamente el crecimiento de GMV."
        )
        opportunity_number += 1

    improvements = metric_anomalies[metric_anomalies["direction"] == "improvement"]
    if not improvements.empty:
        top_zones = improvements.groupby(["COUNTRY", "ZONE"]).size().sort_values(ascending=False).head(3)
        zone_text = ", ".join(f"{zone} ({country})" for (country, zone), _ in top_zones.items())
        st.markdown(
            f"**{opportunity_number}. Replicar exito de zonas en mejora:** "
            f"Las zonas {zone_text} muestran mejoras en multiples metricas simultaneamente. "
            f"Documentar y replicar las acciones tomadas puede acelerar la mejora en otras zonas."
        )
        opportunity_number += 1

    if not metric_correlations.empty:
        strongest = metric_correlations.iloc[0]
        st.markdown(
            f"**{opportunity_number}. Aprovechar sinergias entre metricas:** "
            f"{strongest['metric_a']} y {strongest['metric_b']} tienen correlacion de {strongest['correlation']:.2f}. "
            f"Invertir en mejorar una puede generar mejoras organicas en la otra, duplicando el retorno de la intervencion."
        )
        opportunity_number += 1

    outperformers = benchmarks[benchmarks["performance_label"] == "outperformer"]
    if not outperformers.empty:
        top_outperformer_zones = outperformers.groupby(["COUNTRY", "ZONE"]).size().sort_values(ascending=False).head(3)
        zone_text = ", ".join(f"{zone} ({country})" for (country, zone), _ in top_outperformer_zones.items())
        st.markdown(
            f"**{opportunity_number}. Crear playbooks desde zonas modelo:** "
            f"Las zonas {zone_text} sobresalen consistentemente sobre su segmento. "
            f"Un estudio de caso de estas zonas puede generar mejores practicas escalables."
        )


def render_download_section(report_data: dict):
    st.subheader("Descargar Reporte")
    st.markdown("Exporta el reporte completo en formato HTML o Markdown para compartir con tu equipo.")

    full_markdown = build_downloadable_markdown(report_data)
    full_html = build_downloadable_html(full_markdown)

    download_col1, download_col2 = st.columns(2)
    with download_col1:
        st.download_button(
            label="Descargar como HTML",
            data=full_html,
            file_name=f"rappi_insights_{datetime.now().strftime('%Y%m%d')}.html",
            mime="text/html",
            use_container_width=True,
        )
    with download_col2:
        st.download_button(
            label="Descargar como Markdown",
            data=full_markdown,
            file_name=f"rappi_insights_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown",
            use_container_width=True,
        )


def build_downloadable_markdown(report_data: dict) -> str:
    report_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    findings = report_data["critical_findings"]

    sections = [
        f"# Reporte Ejecutivo de Inteligencia Operativa - Rappi\n",
        f"**Fecha de generacion:** {report_date}\n",
        "---\n",
        "## Resumen Ejecutivo: Top Hallazgos Criticos\n",
    ]

    for i, finding in enumerate(findings):
        sections.append(f"### {i+1}. [{finding['severity'].upper()}] {finding['title']}\n")
        sections.append(f"{finding['detail']}\n")
        sections.append(f"**Recomendacion:** {finding['recommendation']}\n")

    sections.append("---\n")
    sections.append(f"## Anomalias\n")
    sections.append(f"- Deterioros: {len(report_data['metric_anomalies'][report_data['metric_anomalies']['direction'] == 'deterioration'])}\n")
    sections.append(f"- Mejoras: {len(report_data['metric_anomalies'][report_data['metric_anomalies']['direction'] == 'improvement'])}\n")

    sections.append("---\n")
    sections.append(f"## Tendencias Preocupantes\n")
    sections.append(f"- Zona-metricas en declive sostenido: {len(report_data['metric_declines'])}\n")

    sections.append("---\n")
    sections.append(f"## Benchmarking\n")
    under = report_data['benchmarks'][report_data['benchmarks']['performance_label'] == 'underperformer']
    over = report_data['benchmarks'][report_data['benchmarks']['performance_label'] == 'outperformer']
    sections.append(f"- Bajo benchmark: {under['ZONE'].nunique()} zonas\n")
    sections.append(f"- Sobre benchmark: {over['ZONE'].nunique()} zonas\n")

    sections.append("---\n")
    sections.append(f"## Correlaciones\n")
    sections.append(f"- Correlaciones significativas: {len(report_data['metric_correlations'])}\n")

    sections.append("\n---\n")
    sections.append("*Reporte generado automaticamente por el Sistema de Inteligencia Operativa de Rappi.*\n")

    return "\n".join(sections)


def build_downloadable_html(markdown_content: str) -> str:
    import re
    html_body = markdown_content

    html_body = re.sub(r"^# (.+)$", r"<h1>\1</h1>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^## (.+)$", r"<h2>\1</h2>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^### (.+)$", r"<h3>\1</h3>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html_body)
    html_body = re.sub(r"^- (.+)$", r"<li>\1</li>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^---$", r"<hr>", html_body, flags=re.MULTILINE)
    html_body = html_body.replace("\n\n", "</p><p>").replace("\n", "<br>")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rappi - Reporte Ejecutivo de Inteligencia Operativa</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            color: #333;
            line-height: 1.6;
        }}
        h1 {{ color: #ff441f; border-bottom: 3px solid #ff441f; padding-bottom: 10px; }}
        h2 {{ color: #2c3e50; margin-top: 30px; }}
        h3 {{ color: #34495e; }}
        li {{ margin: 5px 0; }}
        hr {{ border: none; border-top: 1px solid #eee; margin: 30px 0; }}
        strong {{ color: #2c3e50; }}
    </style>
</head>
<body>
<p>{html_body}</p>
</body>
</html>"""
