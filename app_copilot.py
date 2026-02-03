#!/usr/bin/env python3
"""
BI Copilot RH - Streamlit Web Interface
Complete HR Decision Support System with NLP, RAG, SQL Analytics, and Visualization
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time
import json

from bi_copilot_rh import BICopilotRH, QuestionType
from chart_recommender import ChartRecommender
from analysis_generator import AnalysisGenerator
from conversation_history import ConversationHistoryManager
from error_handler import error_handler, ErrorCategory
from cache_manager import sql_cache, llm_cache
from export_manager import export_manager


# Page configuration
st.set_page_config(
    page_title="BI Copilot RH",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS with dark mode support
st.markdown("""
<style>
    .main { max-width: 1400px; }
    .sql-box { 
        background-color: #f0f0f0; 
        padding: 15px; 
        border-radius: 8px; 
        font-family: monospace; 
        border: 1px solid #ddd;
    }
    .insight-box { 
        background-color: #e8f4f8; 
        padding: 15px; 
        border-radius: 8px; 
        border-left: 4px solid #0088cc; 
        margin: 10px 0;
    }
    .success-box { 
        background-color: #e8f5e9; 
        padding: 15px; 
        border-radius: 8px; 
        border-left: 4px solid #4caf50; 
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .export-button {
        background-color: #4CAF50;
        color: white;
        padding: 8px 16px;
        border-radius: 5px;
        text-decoration: none;
        display: inline-block;
        margin: 5px;
    }
    @media (prefers-color-scheme: dark) {
        .sql-box { background-color: #2d2d2d; border-color: #444; }
        .insight-box { background-color: #1e3a5f; }
        .success-box { background-color: #1e3a1e; }
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'copilot' not in st.session_state:
    st.session_state.copilot = BICopilotRH()

if 'chart_recommender' not in st.session_state:
    st.session_state.chart_recommender = ChartRecommender()

if 'analysis_generator' not in st.session_state:
    st.session_state.analysis_generator = AnalysisGenerator()

if 'history_manager' not in st.session_state:
    st.session_state.history_manager = ConversationHistoryManager()

if 'current_session' not in st.session_state:
    st.session_state.current_session = st.session_state.history_manager.create_session()

if 'responses' not in st.session_state:
    st.session_state.responses = []


# Header
col1, col2, col3 = st.columns([0.1, 0.8, 0.1])
with col1:
    st.markdown(".")
with col2:
    st.title("BI COPILOT RH - Assistant Décisionnel Intelligent")
    st.markdown("*Combine NLP, RAG, SQL Analytics & Visualization*")

# Sidebar
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    
    # Mode selection
    mode = st.radio(
        "Mode de fonctionnement:",
        ["Assistant Conversationnel", "Requête Unique", "Historique"]
    )
    
    # Settings
    max_rows = st.slider("Résultats max par requête:", 10, 1000, 100)
    show_sql = st.checkbox("Afficher SQL généré", value=True)
    show_debug = st.checkbox("Mode debug", value=False)
    
    # Status LLM & Database
    st.markdown("---")
    st.markdown("## 🔌 Statut Services")
    
    # LLM Status
    llm_status = st.session_state.copilot.get_llm_status()
    if llm_status.get('available'):
        st.success(f" LLM: {llm_status.get('model', 'N/A')}")
    else:
        st.warning(" LLM: Mode règles (fallback)")
    
    # DB Status
    db_status = st.session_state.copilot.get_db_status()
    if db_status.get('connected'):
        st.success(f"🗄️ DB: {db_status.get('database', 'N/A')}")
    else:
        st.warning("🗄️ DB: Mode mock (fallback)")
    
    # Session info
    st.markdown("---")
    st.markdown("## 📊 Session")
    
    stats = st.session_state.history_manager.get_statistics()
    st.metric("Sessions totales", stats['total_sessions'])
    st.metric("Messages", stats['total_messages'])
    st.metric("Temps d'exécution moyen", f"{stats['avg_execution_time_ms']:.1f}ms")
    
    # Cache statistics
    st.markdown("---")
    st.markdown("## 💾 Cache")
    sql_stats = sql_cache.get_stats()
    llm_stats = llm_cache.get_stats()
    st.metric("SQL Cache", f"{sql_stats['hit_rate_percent']}% hits")
    st.metric("LLM Cache", f"{llm_stats['hit_rate_percent']}% hits")
    
    if st.button("🗑️ Vider les caches"):
        sql_cache.clear()
        llm_cache.clear()
        st.success("Caches vidés !")
        st.rerun()


# Function definitions (must come before usage)
def display_conversation_mode():
    """Conversation mode - multi-turn dialogue"""
    st.markdown("## 💬 Assistant Conversationnel")
    
    # Display conversation history
    conv = st.session_state.history_manager.get_conversation(st.session_state.current_session)
    
    if conv and conv.messages:
        st.markdown("### Historique")
        for msg in conv.messages:
            if msg.role == 'user':
                with st.chat_message("user"):
                    st.write(msg.content)
            else:
                with st.chat_message("assistant"):
                    st.write(msg.content[:200] + "..." if len(msg.content) > 200 else msg.content)
    
    # Question input
    st.markdown("---")
    question = st.text_area(
        "Posez votre question RH:",
        placeholder="Exemple: donner les offres d'emploi",
        height=100
    )
    
    if st.button("Analyser", key="analyze_chat", use_container_width=True):
        if question:
            with st.spinner("Analyse en cours..."):
                process_question(question)


def display_query_mode():
    """Single query mode"""
    st.markdown("## 🔍 Requête Unique")
    
    col1, col2 = st.columns(2)
    
    with col1:
        question = st.text_input(
            "Question RH:",
            placeholder="Exemple: Taux d'acceptation par domaine?"
        )
    
    with col2:
        if st.button("Analyser", use_container_width=True):
            if question:
                with st.spinner("Analyse en cours..."):
                    process_question(question)
    
    # Display responses
    if st.session_state.responses:
        st.markdown("---")
        for response in st.session_state.responses:
            display_copilot_response(response)


def display_history_mode():
    """History view"""
    st.markdown("## 📚 Historique des Conversations")
    
    sessions = st.session_state.history_manager.list_sessions(limit=20)
    
    if not sessions:
        st.info("Aucune conversation pour le moment.")
    else:
        for session in sessions:
            col1, col2, col3, col4 = st.columns([0.4, 0.3, 0.2, 0.1])
            
            with col1:
                st.write(f"**{session['title']}**")
            with col2:
                st.caption(session['created_at'])
            with col3:
                st.metric("Messages", session['message_count'])
            with col4:
                if st.button("Voir", key=f"view_{session['session_id']}"):
                    st.session_state.current_session = session['session_id']
                    st.rerun()


def process_question(question: str):
    """Process HR question through copilot pipeline"""
    start_time = time.time()
    
    try:
        # Step 1: Process question through copilot
        response = st.session_state.copilot.process_question(question)
        
        # Step 2: Recommend chart
        chart_rec = st.session_state.chart_recommender.recommend(
            response.question_type.value,
            response.results,
            question
        )
        response.chart_recommendation = st.session_state.chart_recommender.to_dict(chart_rec)
        
        # Step 3: Generate analysis
        analysis = st.session_state.analysis_generator.generate(
            question,
            response.results,
            response.question_type.value
        )
        response.analysis = analysis
        
        # Step 4: Save to history
        st.session_state.history_manager.add_copilot_response(
            st.session_state.current_session,
            question,
            response.sql_generated,
            response.results,
            response.chart_recommendation,
            response.analysis,
            response.execution_time_ms
        )
        
        # Step 5: Display response
        display_copilot_response(response)
        
        # Add to responses list
        st.session_state.responses.append(response)
        
    except Exception as e:
        st.error(f"Erreur lors du traitement: {str(e)}")
        if show_debug:
            st.exception(e)


def display_copilot_response(response):
    """Display complete copilot response in required format"""
    
    st.markdown("---")
    st.markdown("### 📋 RÉSULTAT DE L'ANALYSE")
    
    # 1. Question RH
    with st.expander("❓ Question RH", expanded=True):
        st.markdown(f"**{response.question}**")
    
    # 2. Métier context
    with st.expander("📚 Contexte Métier (RAG)", expanded=True):
        if response.glossary_context:
            for term in response.glossary_context:
                st.markdown(f"""
**{term['term']}** _{term['category']}_
- Définition: {term['definition']}
- Formule: `{term.get('formula', 'N/A')}`
                """)
        else:
            st.info("Aucun terme glossaire applicable")
    
    # 3. SQL généré
    if show_sql:
        with st.expander("🔍 SQL Généré", expanded=False):
            st.markdown(f"""
```sql
{response.sql_generated}
```
**Validation sécurité:** {'✅ Requête sûre' if response.sql_valid else '❌ Requête non sûre'}
            """)
    
    # 4. Résultats
    if response.results:
        with st.expander("📊 Résultats Bruts", expanded=True):
            df = pd.DataFrame(response.results)
            st.dataframe(df, use_container_width=True)
            
            # Multiple export options
            st.markdown("### 📥 Exporter les données")
            col1, col2, col3, col4 = st.columns(4)
            
            # Générer un timestamp unique pour les clés
            timestamp_key = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            
            with col1:
                # CSV export
                success, msg, csv_bytes = export_manager.export_to_csv(response.results)
                if success:
                    st.download_button(
                        label="📄 CSV",
                        data=csv_bytes,
                        file_name=f"bi_copilot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        key=f"csv_export_{timestamp_key}",
                        use_container_width=True
                    )
            
            with col2:
                # Excel export
                success, msg, excel_bytes = export_manager.export_to_excel(response.results)
                if success:
                    st.download_button(
                        label="📊 Excel",
                        data=excel_bytes,
                        file_name=f"bi_copilot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key=f"excel_export_{timestamp_key}",
                        use_container_width=True
                    )
            
            with col3:
                # JSON export
                success, msg, json_bytes = export_manager.export_to_json(response.results)
                if success:
                    st.download_button(
                        label="🔤 JSON",
                        data=json_bytes,
                        file_name=f"bi_copilot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        key=f"json_export_{timestamp_key}",
                        use_container_width=True
                    )
            
            with col4:
                # Markdown export
                success, msg, md_bytes = export_manager.export_to_markdown(
                    response.results,
                    title=response.question
                )
                if success:
                    st.download_button(
                        label="📝 Markdown",
                        data=md_bytes,
                        file_name=f"bi_copilot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        mime="text/markdown",
                        key=f"md_export_{timestamp_key}",
                        use_container_width=True
                    )
    
    # 5. Chart recommendation and visualization
    if response.chart_recommendation:
        chart_rec = response.chart_recommendation
        
        with st.expander(f"📈 Graphique Recommandé: {chart_rec.get('chart_type', 'N/A').upper()}", expanded=True):
            try:
                fig = create_visualization(
                    response.results,
                    chart_rec,
                    response.question
                )
                # Clé unique pour le graphique basée sur timestamp et type
                chart_key = f"chart_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{chart_rec.get('chart_type', 'default')}"
                st.plotly_chart(fig, use_container_width=True, key=chart_key)
            except Exception as e:
                st.warning(f"Impossible de créer le graphique: {str(e)}")
                st.write(f"Type: {chart_rec.get('chart_type')}")
                st.write(f"X: {chart_rec.get('x_axis')}")
                st.write(f"Y: {chart_rec.get('y_axis')}")
    
    # 6. Automatic analysis
    with st.expander("💡 Analyse RH Automatique", expanded=True):
        st.markdown(response.analysis)
    
    # 7. Metadata
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Type de question", response.question_type.value)
    with col2:
        st.metric("Temps d'exécution", f"{response.execution_time_ms:.1f}ms")
    with col3:
        st.metric("Résultats", len(response.results))
    with col4:
        st.metric("LLM", "✅" if response.llm_used else "❌ Rules")
    with col5:
        st.metric("PostgreSQL", "✅" if response.db_used else "❌ Mock")


def create_visualization(data: list, chart_config: dict, title: str):
    """Create Plotly visualization based on recommendation"""
    
    df = pd.DataFrame(data)
    
    if df.empty:
        raise ValueError("Pas de données à afficher")
    
    chart_type = chart_config.get('chart_type', 'table')
    x_axis = chart_config.get('x_axis')
    y_axis = chart_config.get('y_axis')
    
    # Validate that columns exist in dataframe
    available_cols = list(df.columns)
    
    # Auto-detect axes if not valid
    if x_axis not in available_cols:
        x_axis = available_cols[0] if available_cols else None
    
    if y_axis not in available_cols:
        # Find first numeric column for Y
        for col in available_cols:
            if col != x_axis and df[col].dtype in ['int64', 'float64', 'int32', 'float32']:
                y_axis = col
                break
        # If still not found, use first column different from x or same as x
        if y_axis not in available_cols:
            y_axis = available_cols[1] if len(available_cols) > 1 else available_cols[0]
    
    if not x_axis or not y_axis:
        raise ValueError("Unable to determine axes")
    
    # Special case: single row with single value (aggregate result)
    if len(df) == 1 and len(available_cols) == 1:
        value = df.iloc[0, 0]
        fig = go.Figure(go.Indicator(
            mode="number",
            value=float(value) if isinstance(value, (int, float)) else 0,
            title={"text": title or available_cols[0]}
        ))
        return fig
    
    # Create chart based on type
    if chart_type == 'bar':
        fig = px.bar(df, x=x_axis, y=y_axis, title=title)
    elif chart_type == 'line':
        fig = px.line(df, x=x_axis, y=y_axis, title=title, markers=True)
    elif chart_type == 'pie':
        fig = px.pie(df, names=x_axis, values=y_axis, title=title)
    elif chart_type == 'scatter':
        fig = px.scatter(df, x=x_axis, y=y_axis, title=title)
    elif chart_type == 'area':
        fig = px.area(df, x=x_axis, y=y_axis, title=title)
    else:
        # Default to bar
        fig = px.bar(df, x=x_axis, y=y_axis, title=title)
    
    fig.update_layout(
        hovermode='x unified',
        template='plotly_white',
        height=400
    )
    
    return fig


# Main interface routing
if mode == "Assistant Conversationnel":
    display_conversation_mode()
elif mode == "Requête Unique":
    display_query_mode()
else:
    display_history_mode()


# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #888; font-size: 0.9em;'>
    <p>BI Copilot RH v2.0 | Ollama LLM + PostgreSQL</p>
    <p>Système d'aide décisionnelle pour les RH | Alliant IA, BI et NLP</p>
</div>
""", unsafe_allow_html=True)

