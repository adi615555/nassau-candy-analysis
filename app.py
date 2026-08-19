import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

st.set_page_config(
    page_title="Nassau Candy | Shipping Intelligence",
    page_icon="🍬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .metric-card {
        background: linear-gradient(135deg, #1e2130, #2d3250);
        border-radius: 12px;
        padding: 20px;
        border-left: 4px solid #636EFA;
        margin-bottom: 10px;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #636EFA;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #aaa;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .insight-box {
        background: linear-gradient(135deg, #1a1f2e, #252b40);
        border-radius: 10px;
        padding: 15px 20px;
        border-left: 3px solid #00CC96;
        margin: 10px 0;
        color: #ccc;
        font-size: 0.9rem;
    }
    .section-header {
        font-size: 1.4rem;
        font-weight: bold;
        color: #fff;
        padding: 10px 0;
        border-bottom: 2px solid #636EFA;
        margin-bottom: 20px;
    }
    div[data-testid="stTabs"] button {
        font-size: 1rem;
        font-weight: 600;
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    csv_path = Path(__file__).parent / 'data' / 'Nassau Candy Distributor.csv'
    df = pd.read_csv(csv_path)
    df['Order Date'] = pd.to_datetime(df['Order Date'], dayfirst=True)
    df['Ship Date']  = pd.to_datetime(df['Ship Date'],  dayfirst=True)
    df['Lead Time']  = (df['Ship Date'] - df['Order Date']).dt.days
    df['Order Month'] = df['Order Date'].dt.to_period('M').astype(str)
    df['Order Year']  = df['Order Date'].dt.year

    factory_map = {
        'Wonka Bar - Nutty Crunch Surprise'  : "Lot's O' Nuts",
        'Wonka Bar - Fudge Mallows'          : "Lot's O' Nuts",
        'Wonka Bar -Scrumdiddlyumptious'     : "Lot's O' Nuts",
        'Wonka Bar - Milk Chocolate'         : "Wicked Choccy's",
        'Wonka Bar - Triple Dazzle Caramel'  : "Wicked Choccy's",
        'Laffy Taffy'                        : 'Sugar Shack',
        'SweeTARTS'                          : 'Sugar Shack',
        'Nerds'                              : 'Sugar Shack',
        'Fun Dip'                            : 'Sugar Shack',
        'Fizzy Lifting Drinks'               : 'Sugar Shack',
        'Everlasting Gobstopper'             : 'Secret Factory',
        'Lickable Wallpaper'                 : 'Secret Factory',
        'Wonka Gum'                          : 'Secret Factory',
        'Kazookles'                          : 'The Other Factory',
        'Hair Toffee'                        : 'The Other Factory',
    }
    df['Factory'] = df['Product Name'].map(factory_map)
    df['Route']   = df['Factory'] + " → " + df['State/Province']

    median_lt        = df['Lead Time'].median()
    df['Is_Delayed'] = df['Lead Time'] > median_lt

    # US state abbreviations for choropleth map
    state_abbrev = {
        'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR',
        'California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE',
        'Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID',
        'Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS',
        'Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD',
        'Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS',
        'Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV',
        'New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY',
        'North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK',
        'Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC',
        'South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT',
        'Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV',
        'Wisconsin':'WI','Wyoming':'WY','District of Columbia':'DC',
        'Ontario':'ON','British Columbia':'BC','Alberta':'AB',
        'Quebec':'QC','Manitoba':'MB','Saskatchewan':'SK',
    }
    df['State_Abbrev'] = df['State/Province'].map(state_abbrev)
    return df

df = load_data()

# ─────────────────────────────────────────
# HELPER — Route Analysis
# ─────────────────────────────────────────
def get_route_analysis(data):
    ra = data.groupby('Route').agg(
        Total_Shipments = ('Lead Time', 'count'),
        Avg_Lead_Time   = ('Lead Time', 'mean'),
        Min_Lead_Time   = ('Lead Time', 'min'),
        Max_Lead_Time   = ('Lead Time', 'max'),
        Std_Lead_Time   = ('Lead Time', 'std'),
        Total_Sales     = ('Sales',     'sum'),
        Total_Profit    = ('Gross Profit','sum'),
    ).reset_index()
    ra['Avg_Lead_Time'] = ra['Avg_Lead_Time'].round(2)
    ra['Std_Lead_Time'] = ra['Std_Lead_Time'].fillna(0).round(2)
    mn, mx = ra['Avg_Lead_Time'].min(), ra['Avg_Lead_Time'].max()
    ra['Efficiency_Score'] = ((mx - ra['Avg_Lead_Time']) / (mx - mn)).round(4) if mx != mn else 1.0
    return ra.sort_values('Efficiency_Score', ascending=False).reset_index(drop=True)

# ─────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────
st.sidebar.markdown("## 🍬 Nassau Candy")
st.sidebar.markdown("**Shipping Intelligence Dashboard**")
st.sidebar.markdown("---")

selected_region  = st.sidebar.selectbox("📍 Region",
    ['All'] + sorted(df['Region'].unique().tolist()))

selected_mode    = st.sidebar.selectbox("🚚 Ship Mode",
    ['All'] + sorted(df['Ship Mode'].unique().tolist()))

selected_factory = st.sidebar.selectbox("🏭 Factory",
    ['All'] + sorted(df['Factory'].unique().tolist()))

selected_div     = st.sidebar.selectbox("📦 Division",
    ['All'] + sorted(df['Division'].unique().tolist()))

min_lt = int(df['Lead Time'].min())
max_lt = int(df['Lead Time'].max())
lt_range = st.sidebar.slider("⏱️ Lead Time Range (days)",
    min_lt, max_lt, (min_lt, max_lt))

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Dataset Info")
st.sidebar.info(f"""
- **Total Orders:** {len(df):,}
- **Date Range:** {df['Order Date'].min().date()} → {df['Order Date'].max().date()}
- **Factories:** {df['Factory'].nunique()}
- **States Served:** {df['State/Province'].nunique()}
- **Unique Routes:** {df['Route'].nunique()}
""")

# ─────────────────────────────────────────
# APPLY FILTERS
# ─────────────────────────────────────────
fdf = df.copy()
if selected_region  != 'All': fdf = fdf[fdf['Region']    == selected_region]
if selected_mode    != 'All': fdf = fdf[fdf['Ship Mode']  == selected_mode]
if selected_factory != 'All': fdf = fdf[fdf['Factory']    == selected_factory]
if selected_div     != 'All': fdf = fdf[fdf['Division']   == selected_div]
fdf = fdf[(fdf['Lead Time'] >= lt_range[0]) & (fdf['Lead Time'] <= lt_range[1])]

route_df = get_route_analysis(fdf)

if fdf.empty:
    st.title("No data after filters")
    st.warning("Your current filters return 0 rows. Please widen Region/Mode/Factory/Division or Lead Time range.")
    st.stop()

if route_df.empty:
    st.title("No route data available")
    st.warning("No routes are available for the current filter selection.")
    st.stop()

# ─────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────
st.markdown("# 🍬 Nassau Candy Distributor")
st.markdown("### Factory-to-Customer Shipping Route Efficiency Analysis")
st.markdown("---")

# ─────────────────────────────────────────
# KPI ROW
# ─────────────────────────────────────────
k1,k2,k3,k4,k5,k6 = st.columns(6)

avg_lt_all  = df['Lead Time'].mean()
avg_lt_filt = fdf['Lead Time'].mean()
delay_rate  = fdf['Is_Delayed'].mean() * 100
total_sales = fdf['Sales'].sum()
total_profit= fdf['Gross Profit'].sum()
profit_margin = (total_profit / total_sales * 100) if total_sales > 0 else 0

k1.metric("📦 Total Orders",    f"{len(fdf):,}",
          delta=f"{len(fdf)-len(df):,} vs full")
k2.metric("⏱️ Avg Lead Time",   f"{avg_lt_filt:.0f}d",
          delta=f"{avg_lt_filt - avg_lt_all:.0f}d vs avg",
          delta_color="inverse")
k3.metric("🛤️ Unique Routes",   f"{fdf['Route'].nunique()}")
k4.metric("⚠️ Delay Rate",      f"{delay_rate:.1f}%")
k5.metric("💰 Total Sales",     f"${total_sales:,.0f}")
k6.metric("📈 Profit Margin",   f"{profit_margin:.1f}%")

st.markdown("---")

# ─────────────────────────────────────────
# TABS — Main navigation
# ─────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Route Efficiency",
    "🗺️ Geographic Analysis",
    "🚚 Ship Mode Analysis",
    "🏭 Factory Performance",
    "📋 Raw Data Explorer"
])

# ══════════════════════════════════════════
# TAB 1 — ROUTE EFFICIENCY
# ══════════════════════════════════════════
with tab1:
    st.markdown("### 📊 Route Efficiency Leaderboard")

    c1, c2 = st.columns(2)
    with c1:
        top10 = route_df.head(10)
        fig = px.bar(top10, x='Efficiency_Score', y='Route',
            orientation='h', title='🏆 Top 10 Most Efficient Routes',
            color='Efficiency_Score', color_continuous_scale='Greens',
            text='Avg_Lead_Time',
            hover_data=['Total_Shipments','Std_Lead_Time'])
        fig.update_layout(yaxis={'categoryorder':'total ascending'},
            height=450, plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        fig.update_traces(texttemplate='%{text:.0f}d', textposition='outside')
        st.plotly_chart(fig, use_container_width=True)
        if not top10.empty:
            st.markdown(f"""<div class='insight-box'>
            💡 <b>Insight:</b> <b>{top10.iloc[0]['Route']}</b> is the most efficient route
            with an average lead time of <b>{top10.iloc[0]['Avg_Lead_Time']:.0f} days</b>
            and efficiency score of <b>{top10.iloc[0]['Efficiency_Score']:.2f}</b>.
            </div>""", unsafe_allow_html=True)

    with c2:
        bot10 = route_df.tail(10)
        fig2 = px.bar(bot10, x='Efficiency_Score', y='Route',
            orientation='h', title='🐢 Bottom 10 Least Efficient Routes',
            color='Efficiency_Score', color_continuous_scale='Reds_r',
            text='Avg_Lead_Time',
            hover_data=['Total_Shipments','Std_Lead_Time'])
        fig2.update_layout(yaxis={'categoryorder':'total descending'},
            height=450, plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        fig2.update_traces(texttemplate='%{text:.0f}d', textposition='outside')
        st.plotly_chart(fig2, use_container_width=True)
        if not bot10.empty:
            st.markdown(f"""<div class='insight-box'>
            ⚠️ <b>Bottleneck:</b> <b>{bot10.iloc[-1]['Route']}</b> is the slowest route
            with avg lead time of <b>{bot10.iloc[-1]['Avg_Lead_Time']:.0f} days</b>.
            This route needs immediate attention.
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### 🔵 Route Volume vs Efficiency")
    fig_scatter = px.scatter(route_df,
        x='Avg_Lead_Time', y='Total_Shipments',
        size='Total_Sales', color='Efficiency_Score',
        hover_name='Route',
        color_continuous_scale='RdYlGn',
        title='Route: Avg Lead Time vs Shipment Volume (bubble size = Sales)',
        labels={'Avg_Lead_Time':'Avg Lead Time (days)',
                'Total_Shipments':'Total Shipments'})
    fig_scatter.update_layout(height=450,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.markdown("""<div class='insight-box'>
    💡 <b>How to read this:</b> Ideal routes are in the <b>top-left</b>
    (high volume + low lead time). Large bubbles = high revenue routes.
    Green = efficient, Red = inefficient.
    </div>""", unsafe_allow_html=True)

with tab2:
    st.markdown("### 🗺️ Geographic Shipping Intelligence")

    state_data = fdf.groupby(['State/Province','State_Abbrev']).agg(
        Avg_Lead_Time   = ('Lead Time','mean'),
        Total_Orders    = ('Lead Time','count'),
        Total_Sales     = ('Sales','sum'),
        Delay_Rate      = ('Is_Delayed','mean')
    ).reset_index()
    state_data['Avg_Lead_Time'] = state_data['Avg_Lead_Time'].round(1)
    state_data['Delay_Rate']    = (state_data['Delay_Rate'] * 100).round(1)
    state_data = state_data.dropna(subset=['State_Abbrev'])

    c1, c2 = st.columns(2)
    with c1:
        fig_map = px.choropleth(
            state_data,
            locations='State_Abbrev',
            locationmode='USA-states',
            color='Avg_Lead_Time',
            hover_name='State/Province',
            hover_data={'Total_Orders':True,'Delay_Rate':True,
                        'Avg_Lead_Time':True,'State_Abbrev':False},
            color_continuous_scale='RdYlGn_r',
            scope='usa',
            title='🗺️ Average Lead Time by State (Red = Slow, Green = Fast)',
        )
        fig_map.update_layout(height=420,
            paper_bgcolor='rgba(0,0,0,0)', font_color='white',
            geo=dict(bgcolor='rgba(0,0,0,0)'))
        st.plotly_chart(fig_map, use_container_width=True)

    with c2:
 
        fig_map2 = px.choropleth(
            state_data,
            locations='State_Abbrev',
            locationmode='USA-states',
            color='Total_Orders',
            hover_name='State/Province',
            hover_data={'Total_Orders':True,'Avg_Lead_Time':True,
                        'State_Abbrev':False},
            color_continuous_scale='Blues',
            scope='usa',
            title='📦 Order Volume by State',
        )
        fig_map2.update_layout(height=420,
            paper_bgcolor='rgba(0,0,0,0)', font_color='white',
            geo=dict(bgcolor='rgba(0,0,0,0)'))
        st.plotly_chart(fig_map2, use_container_width=True)

    st.markdown("---")

    st.markdown("### 📊 Region Performance Breakdown")
    c1, c2 = st.columns(2)

    with c1:
        region_data = fdf.groupby('Region').agg(
            Avg_Lead_Time=('Lead Time','mean'),
            Total_Orders =('Lead Time','count'),
            Delay_Rate   =('Is_Delayed','mean')
        ).reset_index()
        region_data['Avg_Lead_Time'] = region_data['Avg_Lead_Time'].round(1)
        region_data['Delay_Rate']    = (region_data['Delay_Rate']*100).round(1)

        fig_reg = px.bar(region_data.sort_values('Avg_Lead_Time'),
            x='Region', y='Avg_Lead_Time',
            color='Avg_Lead_Time', color_continuous_scale='RdYlGn_r',
            text='Avg_Lead_Time',
            title='Avg Lead Time by Region')
        fig_reg.update_traces(texttemplate='%{text:.1f}d', textposition='outside')
        fig_reg.update_layout(height=380,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_reg, use_container_width=True)

    with c2:
        fig_del = px.bar(region_data.sort_values('Delay_Rate', ascending=False),
            x='Region', y='Delay_Rate',
            color='Delay_Rate', color_continuous_scale='Reds',
            text='Delay_Rate',
            title='⚠️ Delay Rate % by Region')
        fig_del.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_del.update_layout(height=380,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_del, use_container_width=True)

    st.markdown("### 🏙️ Top 10 Slowest States")
    top_states = state_data.nlargest(10, 'Avg_Lead_Time')
    fig_states = px.bar(top_states,
        x='Avg_Lead_Time', y='State/Province',
        orientation='h', color='Avg_Lead_Time',
        color_continuous_scale='Reds',
        text='Avg_Lead_Time',
        hover_data=['Total_Orders','Delay_Rate'],
        title='States with Highest Average Lead Time')
    fig_states.update_traces(texttemplate='%{text:.1f}d', textposition='outside')
    fig_states.update_layout(height=400,
        yaxis={'categoryorder':'total ascending'},
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_states, use_container_width=True)

with tab3:
    st.markdown("### 🚚 Shipping Mode Performance Analysis")

    shipmode = fdf.groupby('Ship Mode').agg(
        Total_Orders  =('Lead Time','count'),
        Avg_Lead_Time =('Lead Time','mean'),
        Min_Lead_Time =('Lead Time','min'),
        Max_Lead_Time =('Lead Time','max'),
        Delay_Rate    =('Is_Delayed','mean'),
        Total_Sales   =('Sales','sum'),
    ).reset_index()
    shipmode['Avg_Lead_Time'] = shipmode['Avg_Lead_Time'].round(2)
    shipmode['Delay_Rate']    = (shipmode['Delay_Rate']*100).round(1)
    shipmode = shipmode.sort_values('Avg_Lead_Time')

    c1, c2, c3 = st.columns(3)
    with c1:
        fig_sm1 = px.bar(shipmode,
            x='Ship Mode', y='Avg_Lead_Time',
            color='Ship Mode', text='Avg_Lead_Time',
            title='⏱️ Avg Lead Time by Ship Mode')
        fig_sm1.update_traces(texttemplate='%{text:.1f}d', textposition='outside')
        fig_sm1.update_layout(height=380, showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_sm1, use_container_width=True)

    with c2:
        fig_sm2 = px.bar(shipmode,
            x='Ship Mode', y='Total_Orders',
            color='Ship Mode', text='Total_Orders',
            title='📦 Order Volume by Ship Mode')
        fig_sm2.update_traces(texttemplate='%{text:,}', textposition='outside')
        fig_sm2.update_layout(height=380, showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_sm2, use_container_width=True)

    with c3:
        fig_sm3 = px.bar(shipmode,
            x='Ship Mode', y='Delay_Rate',
            color='Delay_Rate', text='Delay_Rate',
            color_continuous_scale='Reds',
            title='⚠️ Delay Rate by Ship Mode')
        fig_sm3.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_sm3.update_layout(height=380,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_sm3, use_container_width=True)

    st.markdown("---")

    st.markdown("### 📊 Lead Time Distribution by Ship Mode")
    fig_box = px.box(fdf, x='Ship Mode', y='Lead Time',
        color='Ship Mode',
        title='Lead Time Spread per Ship Mode (Box Plot)',
        points='outliers')
    fig_box.update_layout(height=430, showlegend=False,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_box, use_container_width=True)
    st.markdown("""<div class='insight-box'>
    💡 <b>How to read Box Plot:</b> The box shows where 50% of orders fall.
    The line in the middle is the median. Dots outside = outliers (unusually slow/fast shipments).
    Shorter box = more consistent delivery times.
    </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # Ship Mode x Region heatmap
    st.markdown("### 🔥 Heatmap — Ship Mode vs Region")
    heatmap_data = fdf.groupby(['Ship Mode','Region'])['Lead Time'].mean().round(1).reset_index()
    heatmap_pivot = heatmap_data.pivot(index='Ship Mode', columns='Region', values='Lead Time')
    fig_heat = px.imshow(heatmap_pivot,
        color_continuous_scale='RdYlGn_r',
        title='Avg Lead Time: Ship Mode × Region',
        text_auto=True, aspect='auto')
    fig_heat.update_layout(height=380,
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_heat, use_container_width=True)

# ══════════════════════════════════════════
# TAB 4 — FACTORY PERFORMANCE
# ══════════════════════════════════════════
with tab4:
    st.markdown("### 🏭 Factory Performance Scorecard")

    factory_data = fdf.groupby('Factory').agg(
        Total_Orders  =('Lead Time','count'),
        Avg_Lead_Time =('Lead Time','mean'),
        Min_Lead_Time =('Lead Time','min'),
        Max_Lead_Time =('Lead Time','max'),
        Delay_Rate    =('Is_Delayed','mean'),
        Total_Sales   =('Sales','sum'),
        Total_Profit  =('Gross Profit','sum'),
        States_Served =('State/Province','nunique'),
    ).reset_index()
    factory_data['Avg_Lead_Time']  = factory_data['Avg_Lead_Time'].round(1)
    factory_data['Delay_Rate']     = (factory_data['Delay_Rate']*100).round(1)
    factory_data['Profit_Margin']  = (factory_data['Total_Profit'] / factory_data['Total_Sales'] * 100).round(1)

    # Factory scorecards
    cols = st.columns(len(factory_data))
    colors = ['#636EFA','#EF553B','#00CC96','#AB63FA','#FFA15A']
    for i, (_, row) in enumerate(factory_data.iterrows()):
        with cols[i]:
            st.markdown(f"""
            <div style='background:linear-gradient(135deg,#1e2130,#2d3250);
                border-radius:12px;padding:15px;border-top:4px solid {colors[i]};
                text-align:center;margin-bottom:10px;'>
                <div style='font-size:1.1rem;font-weight:bold;color:white;
                    margin-bottom:8px;'>{row['Factory']}</div>
                <div style='color:{colors[i]};font-size:1.5rem;font-weight:bold;'>
                    {row['Avg_Lead_Time']:.0f}d</div>
                <div style='color:#aaa;font-size:0.75rem;'>Avg Lead Time</div>
                <hr style='border-color:#333;margin:8px 0;'>
                <div style='color:#fff;font-size:0.85rem;'>
                    📦 {row['Total_Orders']:,} orders<br>
                    ⚠️ {row['Delay_Rate']:.1f}% delayed<br>
                    🌎 {row['States_Served']} states<br>
                    💰 ${row['Total_Sales']:,.0f} sales
                </div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    c1, c2 = st.columns(2)
    with c1:
        fig_fac = px.bar(factory_data.sort_values('Avg_Lead_Time'),
            x='Factory', y='Avg_Lead_Time',
            color='Factory', text='Avg_Lead_Time',
            title='⏱️ Avg Lead Time by Factory')
        fig_fac.update_traces(texttemplate='%{text:.1f}d', textposition='outside')
        fig_fac.update_layout(height=400, showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_fac, use_container_width=True)

    with c2:
        fig_pie = px.pie(factory_data,
            names='Factory', values='Total_Orders',
            title='📊 Order Share by Factory', hole=0.45)
        fig_pie.update_layout(height=400,
            paper_bgcolor='rgba(0,0,0,0)', font_color='white')
        st.plotly_chart(fig_pie, use_container_width=True)

    st.markdown("---")

    # Factory x Region heatmap
    st.markdown("### 🔥 Factory × Region Lead Time Heatmap")
    fac_reg = fdf.groupby(['Factory','Region'])['Lead Time'].mean().round(1).reset_index()
    fac_pivot = fac_reg.pivot(index='Factory', columns='Region', values='Lead Time')
    fig_fheat = px.imshow(fac_pivot,
        color_continuous_scale='RdYlGn_r',
        title='Avg Lead Time: Factory × Region',
        text_auto=True, aspect='auto')
    fig_fheat.update_layout(height=350,
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_fheat, use_container_width=True)

    st.markdown("---")

    # Treemap — Shipment Volume
    st.markdown("### 🟦 Treemap — Shipment Volume by Factory & Division")
    tree_data = fdf.groupby(['Factory','Division'])['Lead Time'].count().reset_index()
    tree_data.columns = ['Factory','Division','Orders']
    fig_tree = px.treemap(tree_data,
        path=['Factory','Division'], values='Orders',
        title='Order Volume: Factory → Division',
        color='Orders', color_continuous_scale='Blues')
    fig_tree.update_layout(height=420,
        paper_bgcolor='rgba(0,0,0,0)', font_color='white')
    st.plotly_chart(fig_tree, use_container_width=True)

with tab5:
    st.markdown("### 📋 Route Performance Table")
    st.dataframe(
        route_df[['Route','Total_Shipments','Avg_Lead_Time',
                  'Min_Lead_Time','Max_Lead_Time',
                  'Std_Lead_Time','Efficiency_Score','Total_Sales']],
        use_container_width=True, height=400
    )

    st.markdown("---")
    st.markdown("### 🔍 Order-Level Data Explorer")
    search = st.text_input("Search by State, Factory, Product, or Route:")
    explore_df = fdf.copy()
    if search:
        mask = explore_df.apply(
            lambda row: search.lower() in str(row).lower(), axis=1)
        explore_df = explore_df[mask]

    st.dataframe(
        explore_df[['Order ID','Order Date','Ship Date','Lead Time',
                    'Factory','Route','Ship Mode','Region',
                    'Product Name','Sales','Gross Profit','Is_Delayed']],
        use_container_width=True, height=400
    )
    st.caption(f"Showing {len(explore_df):,} records")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align:center;color:#555;font-size:0.8rem;padding:10px;'>
    Nassau Candy Distributor | Shipping Route Efficiency Dashboard |
    Built with Streamlit & Plotly
</div>""", unsafe_allow_html=True)