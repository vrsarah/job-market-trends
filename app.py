"""
Job Market Trends: The AI Effect

Shiny for Python app demonstrating Posit Connect OAuth integration
with Snowflake. Visualizes US job market employment data (2000-2025)
showing how AI and technology have shifted demand across occupations.
"""

import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import snowflake.connector
from posit import connect
from shiny import App, Inputs, Outputs, Session, reactive, render, ui
from shinywidgets import output_widget, render_widget

CLAWD_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="56" height="56">
  <!-- Clawd - Claude Code mascot (light blue) -->
  <!-- Tail curling from behind -->
  <path d="M88,90 Q105,85 108,70 Q110,58 100,55 Q95,54 93,58"
        fill="none" stroke="#6CB4EE" stroke-width="5" stroke-linecap="round"/>
  <!-- Body (sitting pose) -->
  <ellipse cx="60" cy="88" rx="25" ry="22" fill="#6CB4EE"/>
  <!-- Front paws -->
  <ellipse cx="45" cy="105" rx="8" ry="5" fill="#5AA0DD"/>
  <ellipse cx="75" cy="105" rx="8" ry="5" fill="#5AA0DD"/>
  <!-- Head -->
  <circle cx="60" cy="50" r="28" fill="#6CB4EE"/>
  <!-- Ears (outer) -->
  <polygon points="38,30 28,4 48,22" fill="#6CB4EE"/>
  <polygon points="82,30 92,4 72,22" fill="#6CB4EE"/>
  <!-- Ears (inner) -->
  <polygon points="39,27 32,10 47,23" fill="#A8D4F5"/>
  <polygon points="81,27 88,10 73,23" fill="#A8D4F5"/>
  <!-- Eyes (large, friendly) -->
  <ellipse cx="48" cy="47" rx="7" ry="8" fill="white"/>
  <ellipse cx="72" cy="47" rx="7" ry="8" fill="white"/>
  <ellipse cx="49" cy="48" rx="4.5" ry="5.5" fill="#1a1a2e"/>
  <ellipse cx="73" cy="48" rx="4.5" ry="5.5" fill="#1a1a2e"/>
  <!-- Eye shine -->
  <circle cx="51" cy="45" r="2" fill="white"/>
  <circle cx="75" cy="45" r="2" fill="white"/>
  <!-- Nose -->
  <ellipse cx="60" cy="57" rx="3.5" ry="2.5" fill="#4A90C4"/>
  <!-- Mouth -->
  <path d="M56,60 Q60,65 64,60" fill="none" stroke="#4A90C4" stroke-width="1.2"
        stroke-linecap="round"/>
  <!-- Whiskers -->
  <g stroke="#4A90C4" stroke-width="0.8" stroke-linecap="round">
    <line x1="18" y1="50" x2="42" y2="55"/>
    <line x1="20" y1="58" x2="42" y2="58"/>
    <line x1="18" y1="66" x2="42" y2="61"/>
    <line x1="102" y1="50" x2="78" y2="55"/>
    <line x1="100" y1="58" x2="78" y2="58"/>
    <line x1="102" y1="66" x2="78" y2="61"/>
  </g>
  <!-- Terminal prompt on chest -->
  <text x="48" y="93" font-family="monospace" font-size="13"
        font-weight="bold" fill="white">&gt;_</text>
</svg>
"""

CATEGORY_LABELS = {
    "Declining": "DECLINING",
    "Growing": "GROWING",
    "Stable": "STABLE",
}

CATEGORY_COLORS = {
    "DECLINING": px.colors.qualitative.Set2,
    "GROWING": px.colors.qualitative.Dark2,
    "STABLE": px.colors.qualitative.Pastel2,
}

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_select(
            "category",
            "Category",
            choices=list(CATEGORY_LABELS.keys()),
            selected="Declining",
        ),
        ui.input_action_button("load_data", "Load Data", class_="btn-primary w-100"),
        width=260,
    ),
    ui.tags.style(
        """
        .header-bar {
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 12px 20px;
            background: #1a1a2e;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .header-bar h2 {
            color: #e0e0e0;
            margin: 0;
            font-size: 1.4rem;
            font-weight: 600;
        }
        .header-bar .subtitle {
            color: #8899aa;
            margin: 0;
            font-size: 0.85rem;
        }
        """
    ),
    ui.div(
        ui.HTML(CLAWD_SVG),
        ui.div(
            ui.h2("Job Market Trends: The AI Effect"),
            ui.p(
                "US employment data (2000-2025) via Snowflake OAuth integration",
                class_="subtitle",
            ),
        ),
        class_="header-bar",
    ),
    output_widget("trend_chart"),
    title="Job Market Trends",
)


def server(i: Inputs, o: Outputs, session: Session):
    data = reactive.Value(None)

    @reactive.effect
    @reactive.event(i.load_data)
    def fetch_data():
        try:
            session_token = session.http_conn.headers.get(
                "Posit-Connect-User-Session-Token"
            )
            if not session_token:
                ui.notification_show(
                    "No session token found. Deploy this app on Posit Connect.",
                    type="error",
                )
                return

            client = connect.Client()
            credentials = client.oauth.get_credentials(session_token)
            access_token = credentials["access_token"]

            conn = snowflake.connector.connect(
                account=os.environ["SNOWFLAKE_ACCOUNT"],
                token=access_token,
                authenticator="oauth",
                warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "DEFAULT_WH"),
                database="DEMOS",
                schema="PUBLIC",
            )
            try:
                df = pd.read_sql(
                    "SELECT occupation_name, category, year, employment_k "
                    "FROM SARAH_DATA "
                    "ORDER BY category, occupation_name, year",
                    conn,
                )
                df.columns = df.columns.str.lower()
                data.set(df)
                ui.notification_show(
                    f"Loaded {len(df)} rows from Snowflake", type="message"
                )
            finally:
                conn.close()
        except Exception as e:
            ui.notification_show(
                f"Error loading data: {type(e).__name__}: {e}",
                type="error",
                duration=10,
            )

    @render_widget
    def trend_chart():
        df = data()
        if df is None:
            fig = go.Figure()
            fig.update_layout(
                title="Click 'Load Data' to fetch from Snowflake",
                xaxis_title="Year",
                yaxis_title="Employment (thousands)",
                template="plotly_white",
                height=500,
            )
            return fig

        category_key = CATEGORY_LABELS[i.category()]
        filtered = df[df["category"] == category_key]

        fig = px.line(
            filtered,
            x="year",
            y="employment_k",
            color="occupation_name",
            markers=True,
            title=f"{i.category()} Jobs (2000\u20132025)",
            labels={
                "year": "Year",
                "employment_k": "Employment (thousands)",
                "occupation_name": "Occupation",
            },
            color_discrete_sequence=CATEGORY_COLORS.get(
                category_key, px.colors.qualitative.Set2
            ),
        )
        fig.update_layout(
            template="plotly_white",
            height=500,
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.35,
                xanchor="center",
                x=0.5,
            ),
        )
        fig.update_xaxes(dtick=5)
        return fig


app = App(app_ui, server)
