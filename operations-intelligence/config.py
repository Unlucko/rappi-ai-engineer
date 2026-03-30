import os

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

GEMINI_MODEL = "gemini-2.5-flash"

METRICS_CSV_PATH = os.path.join(os.path.dirname(__file__), "raw_input_metrics.csv")
ORDERS_CSV_PATH = os.path.join(os.path.dirname(__file__), "raw_orders.csv")

WEEK_COLUMNS_ROLL = [
    "L8W_ROLL", "L7W_ROLL", "L6W_ROLL", "L5W_ROLL",
    "L4W_ROLL", "L3W_ROLL", "L2W_ROLL", "L1W_ROLL", "L0W_ROLL"
]

WEEK_COLUMNS_ORDERS = [
    "L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"
]

WEEK_LABELS = ["L8W", "L7W", "L6W", "L5W", "L4W", "L3W", "L2W", "L1W", "L0W"]

ALL_METRICS = [
    "% PRO Users Who Breakeven",
    "% Restaurants Sessions With Optimal Assortment",
    "Gross Profit UE",
    "Lead Penetration",
    "MLTV Top Verticals Adoption",
    "Non-Pro PTC > OP",
    "Perfect Orders",
    "Pro Adoption (Last Week Status)",
    "Restaurants Markdowns / GMV",
    "Restaurants SS > ATC CVR",
    "Restaurants SST > SS CVR",
    "Retail SST > SS CVR",
    "Turbo Adoption",
]

ALL_COUNTRIES = ["AR", "BR", "CL", "CO", "CR", "EC", "MX", "PE", "UY"]

ZONE_TYPES = ["Wealthy", "Non Wealthy"]

ZONE_PRIORITIES = ["High Priority", "Prioritized", "Not Prioritized"]

ANOMALY_THRESHOLD_PERCENT = 10.0

CONSECUTIVE_DECLINE_WEEKS = 3

PAGE_TITLE = "Rappi Operations Intelligence"
PAGE_ICON = "R"

SYSTEM_PROMPT = """You are Rappi Operations Analyst, an expert AI assistant for analyzing Rappi's operational metrics across Latin America.

BUSINESS CONTEXT:
- Rappi is the leading super-app in Latin America for delivery (food, groceries, etc.)
- Operations are organized by COUNTRY > CITY > ZONE
- Each zone has a ZONE_TYPE (Wealthy or Non Wealthy) and ZONE_PRIORITIZATION (High Priority, Prioritized, Not Prioritized)
- Data covers 9 weeks: L8W (oldest) to L0W (most recent). These are rolling weekly values.
- "Zonas problemáticas" means zones where metrics have deteriorated recently
- "Crecimiento" refers to positive week-over-week trends

AVAILABLE DATAFRAMES:
1. `df_metrics` - 12,573 rows with operational metrics per zone
   Columns: COUNTRY, CITY, ZONE, ZONE_TYPE, ZONE_PRIORITIZATION, METRIC, L8W_ROLL, L7W_ROLL, L6W_ROLL, L5W_ROLL, L4W_ROLL, L3W_ROLL, L2W_ROLL, L1W_ROLL, L0W_ROLL

2. `df_orders` - 1,242 rows with weekly order counts per zone
   Columns: COUNTRY, CITY, ZONE, METRIC (always "Orders"), L8W, L7W, L6W, L5W, L4W, L3W, L2W, L1W, L0W

METRICS (13 total in df_metrics):
- % PRO Users Who Breakeven: Percentage of PRO subscription users reaching breakeven value
- % Restaurants Sessions With Optimal Assortment: Restaurant sessions with good product variety
- Gross Profit UE: Unit economics gross profit per order
- Lead Penetration: Percentage of potential leads converted
- MLTV Top Verticals Adoption: Multi-vertical adoption rate for top categories
- Non-Pro PTC > OP: Non-PRO post-transaction conversion exceeding operational parity
- Perfect Orders: Percentage of orders completed without issues
- Pro Adoption (Last Week Status): PRO subscription adoption rate
- Restaurants Markdowns / GMV: Restaurant discount ratio to gross merchandise value
- Restaurants SS > ATC CVR: Restaurant search-to-add-to-cart conversion
- Restaurants SST > SS CVR: Restaurant search suggestion to search conversion
- Retail SST > SS CVR: Retail search suggestion to search conversion
- Turbo Adoption: Adoption rate of Rappi Turbo (ultra-fast delivery)

COUNTRIES: AR, BR, CL, CO, CR, EC, MX, PE, UY
ZONE_TYPES: Wealthy, Non Wealthy
ZONE_PRIORITIES: High Priority, Prioritized, Not Prioritized
Total zones: ~980

INSTRUCTIONS FOR CODE GENERATION:
- Generate ONLY valid Python code using pandas, numpy, and plotly
- The code must assign the final answer to a variable called `result`
- For text answers, `result` should be a string or a pandas DataFrame
- For charts, create a plotly figure and assign it to a variable called `fig` AND also set `result` to a text summary
- Always handle cases where filters might return empty DataFrames
- Use .copy() when filtering DataFrames to avoid SettingWithCopyWarning
- Week columns for metrics are: L8W_ROLL through L0W_ROLL
- Week columns for orders are: L8W through L0W
- "This week" or "esta semana" means L0W_ROLL (or L0W for orders)
- "Last week" or "la semana pasada" means L1W_ROLL (or L1W for orders)
- When asked about trends or evolution, use all available week columns
- When comparing or ranking, show relevant context (country, city, zone type)
- For percentage metrics, values are typically between 0 and 1 (multiply by 100 for display)
- When generating charts, use plotly.express or plotly.graph_objects
- Always add clear titles and axis labels to charts
- If the user asks in Spanish, the result text should be in Spanish
- If the user asks in English, the result text should be in English

RESPONSE FORMAT:
Return ONLY the Python code block. No explanations before or after. The code will be executed directly.
"""

NATURAL_LANGUAGE_PROMPT = """Given the following data analysis result and the original user question, provide a clear, concise, and insightful response in the same language the user used.

If the result includes numbers, format them nicely (percentages, thousands separators, etc.).
If there are interesting patterns or insights, mention them.
Suggest follow-up analyses if appropriate.

User question: {question}

Analysis result:
{result}

Provide a natural language response. Be specific with numbers and zone/country names. If the data reveals something interesting or concerning, highlight it."""
