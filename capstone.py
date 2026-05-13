# This dashboard visualizes the global spread of COVID-19 across countries 
# from January 2020 to March 2023. It pulls live time-series
# data directly from the CSSE GitHub repository and generates interactive
# charts and a world choropleth map.

# load libraries 
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(
    page_title="Capstone Project: Global COVID-19 Dashboard",
    layout="wide"
)

# App header
st.title("COVID-19 Global Dashboard")
st.caption("Confirmed Cases, Deaths, and Recovered Cases across Countries/Regions from Jan 2020 to Mar 2023")
st.caption("Author: Yue Yu")
st.caption("Capstone Project for Data Science for Public Health")

# load in the datasets from github (confirmed, deaths, recovered)
METRICS = {
    "Confirmed Cases": {
        "url": (
            "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
            "csse_covid_19_data/csse_covid_19_time_series/"
            "time_series_covid19_confirmed_global.csv"
        ),
        "color_sequence": [
            "#378ADD", "#1D9E75", "#BA7517", "#7F77DD",
            "#D85A30", "#D4537E", "#639922", "#E24B4A",
        ],
        "y_label": "Avg daily new confirmed cases",
        "hover_label": "avg daily cases",
    },
    "Deaths": {
        "url": (
            "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
            "csse_covid_19_data/csse_covid_19_time_series/"
            "time_series_covid19_deaths_global.csv"
        ),
        "color_sequence": [
            "#C0392B", "#E24B4A", "#D85A30", "#BA7517",
            "#7F77DD", "#378ADD", "#1D9E75", "#D4537E",
        ],
        "y_label": "Avg daily new deaths",
        "hover_label": "avg daily deaths",
    },
    "Recovered": {
        "url": (
            "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
            "csse_covid_19_data/csse_covid_19_time_series/"
            "time_series_covid19_recovered_global.csv"
        ),
        "color_sequence": [
            "#1D9E75", "#378ADD", "#639922", "#7F77DD",
            "#BA7517", "#D4537E", "#D85A30", "#E24B4A",
        ],
        "y_label": "Avg daily new recoveries",
        "hover_label": "avg daily recoveries",
    },
}

META_COLS = ["Province/State", "Country/Region", "Lat", "Long"]

# function to load and preprocess the data for the selected metric
def get_daily_data(url: str) -> pd.DataFrame:
    raw = pd.read_csv(url)
    date_cols = [c for c in raw.columns if c not in META_COLS]
    avg = raw.groupby("Country/Region")[date_cols].mean() # average over provinces/states to get country-level data
    daily = avg.diff(axis=1).clip(lower=0).fillna(0) # daily new cases 
    return daily

# country name map for the choropleth graph
COUNTRY_NAME_MAP = {
    "US": "United States",
    "Korea, South": "South Korea"
}

# sidebar (all user controls)
with st.sidebar:
    st.header("Controls")

    # # Radio button to choose which COVID metric to display
    metric_name = st.radio(
        "Data Type",
        options=list(METRICS.keys()),
        index=0,
    )
    cfg = METRICS[metric_name]
    daily = get_daily_data(cfg["url"])
    dates = pd.to_datetime(daily.columns)
    countries = sorted(daily.index.tolist())
    st.divider()

    # country multiselect on the side bar (multi-select)
    selected_countries = st.multiselect(
        "Countries",
        options=countries,
        default=["US", "China", "India"],
    )

    st.divider()

    # Time range slider
    min_date = dates[1].date()  
    max_date = dates[-1].date()

    date_range = st.slider(
        "Date range",
        min_value=min_date,
        max_value=max_date,
        value=(pd.Timestamp("2020-03-01").date(), max_date),
        format="MMM YYYY", # change to this format
    )

    st.divider()

    chart_type = st.radio(
        "Chart style",
        options=["Grouped bars", "Stacked bars", "Lines"],
        index=0,
    )

    # rolling-averages (daily all the way to cumulative)
    # 1 = raw daily values; 7 = weekly average; 30 = monthly average
    smoothing = st.slider(
        "Rolling average (days)",
        min_value=1,
        max_value=30,
        value=7,
        help="Use a 1-30 days centred rolling mean to smooth the plots. Set to 1 for raw daily values.",
    )

if not selected_countries:
    st.info("Select at least one country from the sidebar to get started.")
    st.stop()

mask = (dates.date >= date_range[0]) & (dates.date <= date_range[1])
filtered_dates = dates[mask]

# build plot data for the selected countries and date range, applying smoothing if needed
plot_data: dict[str, pd.Series] = {}
for country in selected_countries:
    if country not in daily.index:
        st.warning(f"'{country}' not found in the dataset — skipped.")
        continue
    series = daily.loc[country, mask]
    if smoothing > 1:
        series = series.rolling(window=smoothing, center=True, min_periods=1).mean()
    plot_data[country] = series

# subtitle for the customized plot
st.subheader(f"{metric_name} — {date_range[0].strftime('%b %Y')} to {date_range[1].strftime('%b %Y')}")
st.divider()

## actual plot
colors = cfg["color_sequence"]
tab1, tab2 = st.tabs(["Bar/Line Chart", "Global Choropleth Map"])


with tab1: # bar/line chart
    if not plot_data:
        st.info("No data to display — check your country selection.")
    else:
        if chart_type == "Lines":
            fig = go.Figure()
            for i, (country, series) in enumerate(plot_data.items()):
                fig.add_trace(go.Scatter(
                    x=filtered_dates,
                    y=series.values,
                    name=country,
                    mode="lines",
                    line=dict(color=colors[i % len(colors)], width=2),
                    hovertemplate=f"<b>{country}</b><br>%{{x|%b %d, %Y}}<br>%{{y:,.0f}} {cfg['hover_label']}<extra></extra>",
                ))
        else:
            barmode = "group" if chart_type == "Grouped bars" else "stack"
            fig = go.Figure()
            for i, (country, series) in enumerate(plot_data.items()):
                fig.add_trace(go.Bar(
                    x=filtered_dates,
                    y=series.values,
                    name=country,
                    marker_color=colors[i % len(colors)],
                    marker_line_width=0,
                    hovertemplate=f"<b>{country}</b><br>%{{x|%b %d, %Y}}<br>%{{y:,.0f}} {cfg['hover_label']}<extra></extra>",
                ))
        
        smooth_note = f" ({smoothing}-day rolling avg)" if smoothing > 1 else ""
        # layout settings for bar and line charts
        fig.update_layout(
            barmode=barmode if chart_type != "Lines" else None,
            xaxis=dict(
                title="Date",
                showgrid=True, gridcolor="#f0f0f0",
                tickformat="%b %Y",
                ticks="outside", ticklen=4,
            ),
            yaxis=dict(
                title=cfg["y_label"] + smooth_note,
                showgrid=True, gridcolor="#f0f0f0",
                tickformat=",",
                rangemode="tozero",
            ),
            plot_bgcolor="white",
            paper_bgcolor="white",
            bargap=0.1,
            bargroupgap=0.05,
            legend=dict(orientation="h", y=-0.18, x=0, font=dict(size=13)),
            margin=dict(t=40, b=80, l=70, r=20),
            font=dict(family="Arial, sans-serif", size=13, color="#333"),
            hoverlabel=dict(bgcolor="white", bordercolor="#ddd", font_size=13),
            hovermode="x unified" if len(plot_data) > 1 else "closest",
        )
        st.plotly_chart(fig, use_container_width=True)

with tab2: # choropleth graph 
    st.subheader(f"World Map — Total {metric_name} · {date_range[0].strftime('%b %Y')} to {date_range[1].strftime('%b %Y')}")

    # sum over the selected date range for all countries 
    all_totals = daily.loc[:, mask].sum(axis=1).reset_index()
    all_totals.columns = ["Country/Region", "Total"]
    all_totals["Country/Region"] = all_totals["Country/Region"].replace(COUNTRY_NAME_MAP) # remap the few country name mismatces

    # color scales for all three data types 
    color_scales = {
        "Confirmed Cases": "Blues",
        "Deaths":          "Reds",
        "Recovered":       "Greens",
    }

    # choropleth (world heatmap)
    fig_map = px.choropleth(
        all_totals,
        locations="Country/Region",
        locationmode="country names",
        color="Total",
        color_continuous_scale=color_scales[metric_name],
        labels={"Total": f"Total {metric_name}"},
        hover_name="Country/Region",
        hover_data={"Total": ":,", "Country/Region": False},
    )

    fig_map.update_layout(
        geo=dict(
            showframe=False,
            showcoastlines=True,
            coastlinecolor="#cccccc",
            showland=True,
            landcolor="#f8f8f8",
            showocean=True,
            oceancolor="#eaf4fb",
            showlakes=False,
            projection_type="natural earth",
        ),
        coloraxis_colorbar=dict(
            title=f"Total<br>{metric_name}",
            tickformat=",",
            len=0.6,
        ),
        margin=dict(t=10, b=0, l=0, r=0),
        paper_bgcolor="white",
    )

    st.plotly_chart(fig_map, use_container_width=True)

    # Top 10 table below the map
    st.markdown(f"**Top 10 countries by total {metric_name.lower()}**")
    top10 = (
        all_totals
        .sort_values("Total", ascending=False)
        .head(10)
        .reset_index(drop=True)
    )
    top10.index += 1                      
    top10["Total"] = top10["Total"].map("{:,.0f}".format)
    st.dataframe(top10, use_container_width=True)