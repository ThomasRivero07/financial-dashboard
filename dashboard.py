import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from dash import Dash, dcc, html, Input, Output

# ── APP ──────────────────────────────────────────────────────────────
app = Dash(__name__)

STOCKS = {
    "Apple": "AAPL",
    "Tesla": "TSLA", 
    "Google": "GOOGL",
    "Microsoft": "MSFT",
    "Amazon": "AMZN",
    "NVIDIA": "NVDA"
}

PERIODS = {
    "1 mes": "1mo",
    "3 meses": "3mo",
    "6 meses": "6mo",
    "1 año": "1y",
    "2 años": "2y"
}

# ── LAYOUT ───────────────────────────────────────────────────────────
app.layout = html.Div(style={
    "backgroundColor": "#0a0d14",
    "minHeight": "100vh",
    "fontFamily": "monospace",
    "padding": "32px"
}, children=[

    html.H1("Financial Dashboard", style={
        "color": "#4f9cf9",
        "fontSize": "36px",
        "marginBottom": "4px",
        "letterSpacing": "-1px"
    }),
    html.P("Análisis de acciones en tiempo real — by Thomas", style={
        "color": "#6b7599",
        "marginBottom": "32px",
        "fontSize": "14px"
    }),

    # Controls
    html.Div(style={"display": "flex", "gap": "24px", "marginBottom": "28px", "flexWrap": "wrap"}, children=[
        html.Div([
            html.Label("Acción", style={"color": "#6b7599", "fontSize": "11px", "textTransform": "uppercase", "letterSpacing": "1px", "display": "block", "marginBottom": "6px"}),
            dcc.Dropdown(
                id="stock-selector",
                options=[{"label": k, "value": v} for k, v in STOCKS.items()],
                value="AAPL",
                style={"width": "200px", "backgroundColor": "#111520", "color": "#e8eaf2", "border": "1px solid #1e2740"},
                className="dropdown"
            )
        ]),
        html.Div([
            html.Label("Período", style={"color": "#6b7599", "fontSize": "11px", "textTransform": "uppercase", "letterSpacing": "1px", "display": "block", "marginBottom": "6px"}),
            dcc.Dropdown(
                id="period-selector",
                options=[{"label": k, "value": v} for k, v in PERIODS.items()],
                value="6mo",
                style={"width": "160px", "backgroundColor": "#111520", "color": "#e8eaf2", "border": "1px solid #1e2740"},
            )
        ]),
    ]),

    # KPI Cards
    html.Div(id="kpi-cards", style={"display": "flex", "gap": "12px", "marginBottom": "28px", "flexWrap": "wrap"}),

    # Charts
    dcc.Graph(id="price-chart", style={"marginBottom": "16px"}),
    dcc.Graph(id="volume-chart"),

])

# ── CALLBACKS ─────────────────────────────────────────────────────────
@app.callback(
    Output("kpi-cards", "children"),
    Output("price-chart", "figure"),
    Output("volume-chart", "figure"),
    Input("stock-selector", "value"),
    Input("period-selector", "value")
)
def update_dashboard(ticker, period):
    df = yf.download(ticker, period=period, auto_adjust=True)
    df.columns = df.columns.get_level_values(0)

    # ── KPIs ──
    price_now = df["Close"].iloc[-1].item()
    price_start = df["Close"].iloc[0].item()
    retorno = ((price_now - price_start) / price_start) * 100
    volatilidad = df["Close"].pct_change().std().item() * 100
    max_price = df["High"].max().item()
    min_price = df["Low"].min().item()

    def kpi_card(title, value, color):
        return html.Div(style={
            "background": "#111520",
            "border": f"1px solid {color}33",
            "padding": "16px 20px",
            "borderRadius": "4px",
            "minWidth": "160px",
            "flex": "1"
        }, children=[
            html.Div(title, style={"color": "#6b7599", "fontSize": "10px", "textTransform": "uppercase", "letterSpacing": "1px", "marginBottom": "6px"}),
            html.Div(value, style={"color": color, "fontSize": "28px", "fontWeight": "800", "letterSpacing": "-1px"})
        ])

    color_retorno = "#4ff9b0" if retorno >= 0 else "#f94f6a"
    cards = [
        kpi_card("Precio actual", f"${price_now:.2f}", "#4f9cf9"),
        kpi_card("Retorno", f"{retorno:+.1f}%", color_retorno),
        kpi_card("Volatilidad", f"{volatilidad:.2f}%", "#f9c74f"),
        kpi_card("Máximo", f"${max_price:.2f}", "#4ff9b0"),
        kpi_card("Mínimo", f"${min_price:.2f}", "#f94f6a"),
    ]

    # ── PRICE CHART ──
    ma20 = df["Close"].rolling(20).mean()
    ma50 = df["Close"].rolling(50).mean()

    fig_price = go.Figure()

    fig_price.add_trace(go.Candlestick(
        x=df.index,
        open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        name="Precio",
        increasing_line_color="#4ff9b0",
        decreasing_line_color="#f94f6a"
    ))

    fig_price.add_trace(go.Scatter(x=df.index, y=ma20, name="MA 20", line=dict(color="#4f9cf9", width=1.5, dash="dot")))
    fig_price.add_trace(go.Scatter(x=df.index, y=ma50, name="MA 50", line=dict(color="#f9c74f", width=1.5, dash="dot")))

    fig_price.update_layout(
        title=f"{ticker} — Precio histórico + Medias Móviles",
        paper_bgcolor="#0a0d14", plot_bgcolor="#0a0d14",
        font=dict(color="#e8eaf2", family="monospace"),
        xaxis=dict(gridcolor="#1e2740", showgrid=True),
        yaxis=dict(gridcolor="#1e2740", showgrid=True),
        legend=dict(bgcolor="#111520", bordercolor="#1e2740", borderwidth=1),
        height=420,
        xaxis_rangeslider_visible=False
    )

    # ── VOLUME CHART ──
    colors_vol = ["#4ff9b0" if df["Close"].iloc[i].item() >= df["Open"].iloc[i].item() else "#f94f6a" for i in range(len(df))]

    fig_vol = go.Figure()
    fig_vol.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volumen", marker_color=colors_vol, opacity=0.8))

    fig_vol.update_layout(
        title=f"{ticker} — Volumen de transacciones",
        paper_bgcolor="#0a0d14", plot_bgcolor="#0a0d14",
        font=dict(color="#e8eaf2", family="monospace"),
        xaxis=dict(gridcolor="#1e2740"),
        yaxis=dict(gridcolor="#1e2740"),
        height=280
    )

    return cards, fig_price, fig_vol

# ── RUN ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=False)