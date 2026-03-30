# Casos Tecnicos Rappi - AI Engineer

Repositorio con las soluciones a los dos casos tecnicos para el rol de AI Engineer en Rappi.

## Estructura del Proyecto

```
rappi-ai-engineer/
├── operations-intelligence/     # Caso 1: Bot Conversacional + Insights Automaticos
├── competitive-intelligence/    # Caso 2: Scraping Competitivo + Informe Estrategico
├── requirements.txt
└── README.md
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Caso 1: Operations Intelligence

Bot conversacional impulsado por Gemini 2.5 Flash que responde preguntas en lenguaje natural
sobre metricas operacionales de Rappi (13 metricas, 980 zonas, 9 paises). Incluye un sistema
de insights automaticos que detecta anomalias, tendencias, benchmarking y correlaciones.

**Ejecutar:**
```bash
export GOOGLE_API_KEY='tu-api-key-de-gemini'
cd operations-intelligence
streamlit run app.py
```

Ver [operations-intelligence/README.md](operations-intelligence/README.md) para documentacion detallada.

## Caso 2: Competitive Intelligence

Sistema de scraping con Playwright que recolecta datos reales de Rappi y Uber Eats
(precios, tiempos de entrega) en 20 direcciones de Mexico. Genera un informe comparativo
con insights accionables y visualizaciones interactivas.

**Ejecutar scraper (datos de muestra):**
```bash
cd competitive-intelligence
python run_scraper.py --sample-only
```

**Ejecutar scraper (en vivo):**
```bash
cd competitive-intelligence
python run_scraper.py --max-addresses=5
```

**Ejecutar dashboard:**
```bash
cd competitive-intelligence
streamlit run app.py
```

Ver [competitive-intelligence/README.md](competitive-intelligence/README.md) para documentacion detallada.

## Costo Estimado

- Operations Intelligence (Chatbot): ~$0.00 por sesion (Gemini 2.5 Flash es gratuito)
- Competitive Intelligence (Scraping): $0.00 (sin proxies pagos, Playwright local)
