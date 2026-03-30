import streamlit as st
import pandas as pd

from chatbot.gemini_client import initialize_gemini_client
from chatbot.query_engine import process_user_question
from data.data_loader import build_data_summary
from config import GOOGLE_API_KEY


SUGGESTED_QUESTIONS = [
    "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?",
    "Compara el Perfect Order entre zonas Wealthy y Non Wealthy en México",
    "Muestra la evolución de Gross Profit UE en Chapinero últimas 8 semanas",
    "¿Cuál es el promedio de Lead Penetration por país?",
    "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Order?",
    "¿Cuáles son las zonas que más crecen en órdenes en las últimas 5 semanas?",
    "¿Cuáles son las zonas problemáticas en Colombia?",
    "Show the top 10 zones by Turbo Adoption this week",
]


def initialize_chat_session_state():
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "gemini_client" not in st.session_state:
        st.session_state.gemini_client = None
    if "data_summary_cache" not in st.session_state:
        st.session_state.data_summary_cache = None


def render_chat_interface(metrics_dataframe: pd.DataFrame, orders_dataframe: pd.DataFrame):
    initialize_chat_session_state()

    st.header("Rappi Operations Chatbot")
    st.caption("Ask questions about Rappi's operational metrics in Spanish or English")

    if not GOOGLE_API_KEY:
        st.error(
            "GOOGLE_API_KEY environment variable is not set. "
            "Please set it before running the app: `export GOOGLE_API_KEY='your-key'`"
        )
        return

    if st.session_state.gemini_client is None:
        try:
            st.session_state.gemini_client = initialize_gemini_client()
        except Exception as client_initialization_error:
            st.error(f"Failed to initialize Gemini: {str(client_initialization_error)}")
            return

    if st.session_state.data_summary_cache is None:
        st.session_state.data_summary_cache = build_data_summary(
            metrics_dataframe, orders_dataframe
        )

    with st.expander("Suggested questions", expanded=False):
        suggestion_columns = st.columns(2)
        for question_index, suggested_question in enumerate(SUGGESTED_QUESTIONS):
            column_index = question_index % 2
            with suggestion_columns[column_index]:
                if st.button(
                    suggested_question,
                    key=f"suggestion_{question_index}",
                    use_container_width=True,
                ):
                    st.session_state.pending_question = suggested_question

    for stored_message in st.session_state.chat_messages:
        with st.chat_message(stored_message["role"]):
            st.markdown(stored_message["content"])
            if stored_message.get("figure") is not None:
                st.plotly_chart(stored_message["figure"], use_container_width=True)
            if stored_message.get("code"):
                with st.expander("Generated code", expanded=False):
                    st.code(stored_message["code"], language="python")

    pending_question = st.session_state.pop("pending_question", None)
    user_input_text = st.chat_input("Ask about Rappi operations...")

    active_question = pending_question or user_input_text

    if active_question:
        st.session_state.chat_messages.append(
            {"role": "user", "content": active_question}
        )
        with st.chat_message("user"):
            st.markdown(active_question)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing data..."):
                try:
                    query_result = process_user_question(
                        client_instance=st.session_state.gemini_client,
                        user_question=active_question,
                        metrics_dataframe=metrics_dataframe,
                        orders_dataframe=orders_dataframe,
                        data_summary=st.session_state.data_summary_cache,
                        conversation_history=st.session_state.chat_messages[:-1],
                    )

                    st.markdown(query_result["answer"])

                    if query_result.get("figure") is not None:
                        st.plotly_chart(query_result["figure"], use_container_width=True)

                    if query_result.get("code"):
                        with st.expander("Generated code", expanded=False):
                            st.code(query_result["code"], language="python")

                    assistant_message_record = {
                        "role": "assistant",
                        "content": query_result["answer"],
                        "figure": query_result.get("figure"),
                        "code": query_result.get("code"),
                    }
                    st.session_state.chat_messages.append(assistant_message_record)

                except Exception as processing_error:
                    error_text = f"Error processing question: {str(processing_error)}"
                    st.error(error_text)
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": error_text}
                    )

    sidebar_controls = st.sidebar
    with sidebar_controls:
        st.subheader("Chat Controls")
        if st.button("Clear conversation", use_container_width=True):
            st.session_state.chat_messages = []
            st.rerun()

        st.metric("Messages", len(st.session_state.chat_messages))
