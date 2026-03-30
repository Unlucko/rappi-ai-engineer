import re
import traceback
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from config import SYSTEM_PROMPT, NATURAL_LANGUAGE_PROMPT
from chatbot.gemini_client import send_message_to_gemini


def extract_python_code_from_response(gemini_response: str) -> str:
    code_block_pattern = r"```(?:python)?\s*\n(.*?)```"
    code_blocks_found = re.findall(code_block_pattern, gemini_response, re.DOTALL)
    if code_blocks_found:
        return code_blocks_found[0].strip()
    cleaned_response = gemini_response.strip()
    if cleaned_response.startswith("```"):
        cleaned_response = cleaned_response[3:]
    if cleaned_response.endswith("```"):
        cleaned_response = cleaned_response[:-3]
    return cleaned_response.strip()


def execute_generated_code(
    code_string: str,
    metrics_dataframe: pd.DataFrame,
    orders_dataframe: pd.DataFrame,
) -> dict:
    execution_namespace = {
        "pd": pd,
        "np": np,
        "px": px,
        "go": go,
        "df_metrics": metrics_dataframe.copy(),
        "df_orders": orders_dataframe.copy(),
        "result": None,
        "fig": None,
    }

    try:
        exec(code_string, execution_namespace)
        return {
            "success": True,
            "result": execution_namespace.get("result"),
            "figure": execution_namespace.get("fig"),
            "error": None,
        }
    except Exception as execution_error:
        return {
            "success": False,
            "result": None,
            "figure": None,
            "error": f"{type(execution_error).__name__}: {str(execution_error)}\n{traceback.format_exc()}",
        }


def build_code_generation_prompt(
    user_question: str,
    data_summary: str,
    conversation_history: list,
) -> str:
    history_section = ""
    if conversation_history:
        recent_exchanges = conversation_history[-6:]
        history_lines = []
        for exchange in recent_exchanges:
            role_label = exchange.get("role", "unknown")
            content_text = exchange.get("content", "")
            if len(content_text) > 500:
                content_text = content_text[:500] + "..."
            history_lines.append(f"{role_label}: {content_text}")
        history_section = "\nRECENT CONVERSATION:\n" + "\n".join(history_lines) + "\n"

    full_prompt = f"""{SYSTEM_PROMPT}

{data_summary}
{history_section}
USER QUESTION: {user_question}

Generate Python code to answer this question. Remember:
- Assign the answer to `result` (string or DataFrame)
- If a chart is appropriate, create a plotly figure and assign to `fig`
- Handle edge cases (empty filters, missing data)
- Use .copy() on filtered DataFrames
"""
    return full_prompt


def build_natural_language_prompt(user_question: str, analysis_result: str) -> str:
    return NATURAL_LANGUAGE_PROMPT.format(
        question=user_question,
        result=analysis_result,
    )


def process_user_question(
    client_instance,
    user_question: str,
    metrics_dataframe: pd.DataFrame,
    orders_dataframe: pd.DataFrame,
    data_summary: str,
    conversation_history: list,
) -> dict:
    code_generation_prompt = build_code_generation_prompt(
        user_question, data_summary, conversation_history
    )

    gemini_code_response = send_message_to_gemini(client_instance, code_generation_prompt)
    extracted_code = extract_python_code_from_response(gemini_code_response)

    execution_result = execute_generated_code(
        extracted_code, metrics_dataframe, orders_dataframe
    )

    if not execution_result["success"]:
        retry_prompt = f"""{SYSTEM_PROMPT}

{data_summary}

USER QUESTION: {user_question}

The previous code failed with this error:
{execution_result['error']}

Previous code that failed:
```python
{extracted_code}
```

Fix the code and try again. Make sure to handle edge cases. Return ONLY the corrected Python code."""

        gemini_retry_response = send_message_to_gemini(client_instance, retry_prompt)
        corrected_code = extract_python_code_from_response(gemini_retry_response)

        execution_result = execute_generated_code(
            corrected_code, metrics_dataframe, orders_dataframe
        )
        extracted_code = corrected_code

    result_text_for_formatting = ""
    if execution_result["success"] and execution_result["result"] is not None:
        result_value = execution_result["result"]
        if isinstance(result_value, pd.DataFrame):
            result_text_for_formatting = result_value.to_string(max_rows=50)
        else:
            result_text_for_formatting = str(result_value)
    elif not execution_result["success"]:
        result_text_for_formatting = f"Error executing analysis: {execution_result['error']}"

    natural_language_prompt = build_natural_language_prompt(
        user_question, result_text_for_formatting
    )
    formatted_answer = send_message_to_gemini(client_instance, natural_language_prompt)

    return {
        "answer": formatted_answer,
        "code": extracted_code,
        "raw_result": execution_result["result"],
        "figure": execution_result["figure"],
        "success": execution_result["success"],
        "error": execution_result.get("error"),
    }
