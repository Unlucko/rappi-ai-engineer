# Operations Intelligence: Sistema de Analisis Inteligente para Operaciones Rappi

## Descripcion General

Este sistema es una aplicacion de inteligencia operacional que permite analizar metricas de rendimiento de Rappi en Latinoamerica mediante lenguaje natural. Combina un chatbot conversacional basado en generacion de codigo con un modulo automatico de insights para monitorear el estado operativo de ~980 zonas distribuidas en 9 paises.

Los datos cubren 9 semanas consecutivas (L8W a L0W) y contienen dos fuentes principales: metricas operativas por zona y conteos de ordenes semanales. El sistema responde preguntas en espanol e ingles.

---

## Arquitectura

```
operations-intelligence/
├── app.py                      # Punto de entrada, configuracion Streamlit, navegacion
├── config.py                   # Parametros globales, prompts del sistema, listas de metricas
├── raw_input_metrics.csv       # Dataset de metricas (12,573 filas)
├── raw_orders.csv              # Dataset de ordenes (1,242 filas)
│
├── data/
│   └── data_loader.py          # Carga y validacion de los CSV
│
├── chatbot/
│   └── chat_interface.py       # Interfaz conversacional, invocacion de Gemini, ejecucion de codigo
│
└── insights/
    └── report_generator.py     # Generacion automatica del informe de insights
```

### Modulo `data/`

Responsable de cargar los dos archivos CSV de entrada, validar columnas y tipos, y exponerlos como DataFrames de pandas listos para consulta.

### Modulo `chatbot/`

Contiene la logica del agente conversacional. Recibe la pregunta del usuario, construye el prompt con el contexto de negocio, solicita codigo Python a Gemini, ejecuta ese codigo en un entorno controlado y presenta el resultado formateado.

### Modulo `insights/`

Genera un informe estructurado de forma automatica sin requerir preguntas del usuario. Analiza los DataFrames completos para producir hallazgos sobre anomalias, tendencias, benchmarking y correlaciones.

---

## Como Funciona el Chatbot

1. **El usuario escribe una pregunta** en lenguaje natural (espanol o ingles) en la interfaz de Streamlit.
2. **Gemini Flash genera codigo pandas/plotly**: el sistema construye un prompt que incluye el esquema completo de los DataFrames, el contexto de negocio y las instrucciones de formato, y solicita al modelo que devuelva unicamente un bloque de codigo Python valido.
3. **El codigo se ejecuta de forma controlada**: el bloque generado se ejecuta con `exec()` en un entorno que expone `df_metrics` y `df_orders`. El resultado queda en la variable `result`; si se genera un grafico, queda en `fig`.
4. **Gemini formatea la respuesta**: el resultado crudo (DataFrame, numero o texto) se pasa a un segundo llamado al modelo que produce una respuesta en lenguaje natural, con numeros formateados, patrones destacados y sugerencias de analisis adicionales.

---

## Como Funciona el Sistema de Insights

El modulo de insights ejecuta cuatro tipos de analisis sobre los datos completos:

- **Anomalias**: Detecta zonas donde una metrica cambia mas de un 10% entre la semana anterior (L1W) y la semana actual (L0W). Umbral configurable en `config.py` (`ANOMALY_THRESHOLD_PERCENT`).
- **Tendencias**: Identifica zonas con caida consecutiva durante 3 o mas semanas en cualquier metrica (`CONSECUTIVE_DECLINE_WEEKS`).
- **Benchmarking**: Compara el rendimiento de cada zona contra el promedio de su pais y tipo de zona (Wealthy / Non Wealthy) para identificar outliers positivos y negativos.
- **Correlaciones**: Analiza la relacion entre el volumen de ordenes y las metricas operativas para encontrar patrones de covariacion.

Los resultados se presentan en la pestana "Insights Report" del dashboard.

---

## Instrucciones de Ejecucion

### Requisitos

```bash
pip install streamlit pandas numpy plotly google-generativeai
```

### Variables de entorno

```bash
export GOOGLE_API_KEY="tu_api_key_de_google_ai_studio"
```

La clave se obtiene de forma gratuita en [aistudio.google.com](https://aistudio.google.com).

### Ejecutar la aplicacion

```bash
streamlit run app.py
```

La aplicacion se abre en `http://localhost:8501`. En la barra lateral se puede alternar entre el Chatbot y el Informe de Insights.

---

## Tipos de Preguntas Soportadas

El sistema esta disenado para responder las seis categorias del brief operacional:

| Categoria | Ejemplo de pregunta |
|---|---|
| Metricas por zona | "Cuales son las 5 zonas con mayor Perfect Orders en MX esta semana?" |
| Comparacion entre paises | "Compara el Turbo Adoption entre AR y CO en las ultimas 4 semanas" |
| Evolucion temporal | "Muestra la tendencia de Gross Profit UE en Brasil semana a semana" |
| Zonas problematicas | "Que zonas tuvieron caida consecutiva de 3 semanas en Pro Adoption?" |
| Segmentacion por tipo de zona | "Como difiere el Lead Penetration entre zonas Wealthy y Non Wealthy?" |
| Ordenes y volumen | "Cuales son las 10 ciudades con mayor crecimiento de ordenes de L4W a L0W?" |

---

## Decisiones Tecnicas

### Por que Gemini Flash y no otro modelo

Gemini 2.0 Flash es el modelo seleccionado (`GEMINI_MODEL = "gemini-2.0-flash"`) por tres razones: es gratuito con la API de Google AI Studio, tiene contexto suficiente para incluir el esquema completo y el prompt del sistema (~1,500 tokens fijos), y su latencia es baja para consultas interactivas.

### Por que generacion de codigo y no RAG

La alternativa RAG (recuperar fragmentos relevantes del CSV y resumirlos) no es adecuada para datos tabulares estructurados. Las preguntas requieren agregaciones, filtros, rankings y graficos, operaciones que pandas ejecuta con precision exacta. La generacion de codigo garantiza que cada pregunta obtenga el calculo correcto sobre todos los datos disponibles, sin depender de la representatividad del fragmento recuperado.

### Por que Streamlit

Streamlit permite construir un dashboard interactivo con muy poco codigo adicional al logico. Para un prototipo de analisis interno orientado a equipos de operaciones, la velocidad de desarrollo supera a alternativas como Flask + React. La interfaz resultante es suficientemente util para validar el concepto con stakeholders.

---

## Limitaciones y Mejoras Futuras

**Limitaciones actuales:**

- El codigo generado por el modelo puede fallar en preguntas muy ambiguas o con errores ortograficos severos. El sistema muestra el error pero no reintenta automaticamente con una correccion.
- La ejecucion con `exec()` no es apta para produccion sin un sandbox de mayor aislamiento (por ejemplo, un proceso hijo con recursos limitados).
- No hay persistencia de historial de conversacion entre sesiones; al recargar la pagina el chat se reinicia.
- Los datos son estaticos (CSV); no hay conector a bases de datos en tiempo real.

**Mejoras futuras:**

- Agregar reintentos automaticos con feedback del error al modelo para autocorregir el codigo.
- Implementar cache de resultados para preguntas frecuentes.
- Conectar a una fuente de datos en tiempo real (BigQuery, Snowflake).
- Agregar autenticacion para restringir el acceso a usuarios de Rappi.
- Exportar el historial de conversacion como PDF o CSV.

---

## Costo Estimado

**$0 USD**

El sistema utiliza exclusivamente Gemini 2.0 Flash a traves de la API de Google AI Studio, que tiene un nivel gratuito suficiente para el uso interno de este prototipo. No se utilizan servicios de pago de ninguna plataforma cloud.
