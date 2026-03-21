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
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 16" width="56" height="50"
     shape-rendering="crispEdges">
  <!-- Clawd - Claude Code pixel mascot (light blue) -->
  <g fill="#6CB4EE">
    <!-- Ears -->
    <rect x="2" y="0" width="2" height="3"/>
    <rect x="14" y="0" width="2" height="3"/>
    <!-- Head/body block -->
    <rect x="1" y="3" width="16" height="9"/>
  </g>
  <!-- Eyes -->
  <rect x="5" y="5" width="2" height="2" fill="#1a1a2e"/>
  <rect x="11" y="5" width="2" height="2" fill="#1a1a2e"/>
  <!-- Mouth -->
  <rect x="6" y="9" width="6" height="2" fill="#1a1a2e"/>
  <!-- Legs -->
  <g fill="#6CB4EE">
    <rect x="3" y="12" width="2" height="3"/>
    <rect x="7" y="12" width="2" height="3"/>
    <rect x="9" y="12" width="2" height="3"/>
    <rect x="13" y="12" width="2" height="3"/>
  </g>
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
            credentials = client.oauth.get_credentials(
                session_token,
                audience="019d0da6-0566-a2d8-ce68-a8bb3d3d66fc",
            )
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
