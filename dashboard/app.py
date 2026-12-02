
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from dashboard import queries


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ShopStream | E-Commerce Analytics",

    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B1120;
        color: #E5E7EB;
    }

    [data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #263247;
    }

    h1, h2, h3 {
        color: #F8FAFC !important;
    }

    p, label, span {
        color: #CBD5E1;
    }

    [data-testid="stMetric"] {
        background-color: #172235;
        border: 1px solid #293B55;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #94A3B8 !important;
    }

    [data-testid="stMetricValue"] {
        color: #38BDF8 !important;
    }

    div[data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #111827;
        padding: 10px;
        border-radius: 10px;
    }

    button[data-baseweb="tab"] {
        background-color: #1E293B;
        border-radius: 8px;
        color: #CBD5E1;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #0E7490;
        color: white;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #293B55;
        border-radius: 10px;
    }

    .dashboard-subtitle {
        color: #94A3B8;
        font-size: 14px;
        margin-top: -12px;
        margin-bottom: 20px;
    }

    .section-heading {
        color: #38BDF8;
        font-size: 19px;
        font-weight: 600;
        margin-top: 15px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_date_bounds():
    return queries.get_date_bounds()


@st.cache_data(ttl=300)
def load_data(function_name, start_date, end_date):
    function = getattr(queries, function_name)
    return function(start_date, end_date)


def money(value):
    return f"₹{float(value or 0):,.2f}"


def show_empty_message(data):
    if data.empty:
        st.info("No records available for the selected date range.")
        return True
    return False


def chart_layout(fig, height=350):
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="#172235",
        plot_bgcolor="#172235",
        font=dict(color="#E2E8F0"),
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
    )
    return fig


def metric_row(metrics):
    columns = st.columns(len(metrics))

    for column, (label, value, help_text) in zip(columns, metrics):
        column.metric(
            label=label,
            value=value,
            help=help_text
        )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("ShopStream Analytics")
st.markdown(
    '<div class="dashboard-subtitle">'
    'End-to-end e-commerce business intelligence dashboard'
    '</div>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# SIDEBAR AND DATE FILTER
# --------------------------------------------------

st.sidebar.title("ShopStream")
st.sidebar.caption("Analytics Control Center")
st.sidebar.divider()

try:
    min_date, max_date = load_date_bounds()
except Exception as error:
    st.error(f"Unable to connect to the MySQL warehouse: {error}")
    st.stop()

selected_dates = st.sidebar.date_input(
    "Select order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
    st.warning("Please select both a start date and an end date.")
    st.stop()

start_date, end_date = selected_dates

if start_date > end_date:
    st.error("Start date cannot be later than end date.")
    st.stop()

st.sidebar.caption(
    f"Selected period: {start_date} to {end_date}"
)

st.sidebar.divider()
st.sidebar.caption("Data source: ShopStream MySQL Warehouse")
st.sidebar.caption("Refresh interval: 5 minutes")


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:
    overview = load_data("get_overview", start_date, end_date)
    daily_sales = load_data("get_sales_trend", start_date, end_date)
    monthly_sales = load_data("get_monthly_sales", start_date, end_date)
    order_status = load_data("get_order_status", start_date, end_date)

    products = load_data(
        "get_product_performance", start_date, end_date
    )

    customers = load_data(
        "get_customer_performance", start_date, end_date
    )

    cities = load_data(
        "get_customer_cities", start_date, end_date
    )

    payments = load_data(
        "get_payment_analytics", start_date, end_date
    )

    payment_summary = load_data(
        "get_payment_summary", start_date, end_date
    )

    events = load_data(
        "get_event_analytics", start_date, end_date
    )

    devices = load_data(
        "get_device_analytics", start_date, end_date
    )

    clickstream_summary = load_data(
        "get_clickstream_summary", start_date, end_date
    )

except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()


# --------------------------------------------------
# TABS
# --------------------------------------------------

tabs = st.tabs(
    [
        "Executive Overview",
        "Sales Analytics",
        "Product Performance",
        "Customer Analytics",
        "Payment Analytics",
        "Clickstream Analytics",
    ]
)


# ==================================================
# TAB 1: EXECUTIVE OVERVIEW
# ==================================================

with tabs[0]:

    st.subheader("Business Overview")
    st.caption("Key business performance for the selected period")

    if not overview.empty:
        row = overview.iloc[0]

        metric_row(
            [
                (
                    "Total Sales",
                    money(row["total_sales"]),
                    "Excludes cancelled orders; includes returned orders."
                ),
                (
                    "Total Orders",
                    f'{int(row["total_orders"]):,}',
                    "Excludes cancelled orders."
                ),
                (
                    "Average Order Value",
                    money(row["average_order_value"]),
                    "Average total amount per non-cancelled order."
                ),
                (
                    "Active Customers",
                    f'{int(row["active_customers"]):,}',
                    "Distinct customers with non-cancelled orders."
                ),
            ]
        )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("#### Daily Sales Trend")

        if not show_empty_message(daily_sales):
            fig = px.line(
                daily_sales,
                x="order_date",
                y="total_sales",
                markers=True,
                labels={
                    "order_date": "Date",
                    "total_sales": "Sales (rupees)"
                },
                title="Sales over time"
            )
            st.plotly_chart(
                chart_layout(fig),
                use_container_width=True
            )

    with right:
        st.markdown("#### Order Status Distribution")

        if not show_empty_message(order_status):
            fig = px.pie(
                order_status,
                names="order_status",
                values="order_count",
                hole=0.55,
                title="Orders by status"
            )
            st.plotly_chart(
                chart_layout(fig),
                use_container_width=True
            )

    st.markdown("#### Monthly Sales")

    if not show_empty_message(monthly_sales):
        monthly_sales["month_label"] = (
            monthly_sales["month_name"].astype(str)
            + " "
            + monthly_sales["year"].astype(str)
        )

        fig = px.bar(
            monthly_sales,
            x="month_label",
            y="total_sales",
            text_auto=".2s",
            labels={
                "month_label": "Month",
                "total_sales": "Sales (rupees)"
            },
            title="Monthly sales performance"
        )

        st.plotly_chart(
            chart_layout(fig),
            use_container_width=True
        )


# ==================================================
# TAB 2: SALES ANALYTICS
# ==================================================

with tabs[1]:

    st.subheader("Sales Analytics")
    st.caption("Understand sales trends and order performance")

    if not overview.empty:
        row = overview.iloc[0]

        metric_row(
            [
                ("Sales", money(row["total_sales"]), "Excludes cancelled orders."),
                ("Orders", f'{int(row["total_orders"]):,}', "Non-cancelled orders."),
                ("Average Order Value", money(row["average_order_value"]), "Average order amount."),
            ]
        )

    st.divider()

    if not show_empty_message(daily_sales):
        fig = px.area(
            daily_sales,
            x="order_date",
            y="total_sales",
            labels={
                "order_date": "Order Date",
                "total_sales": "Sales (rupees)"
            },
            title="Daily sales trend"
        )
        st.plotly_chart(
            chart_layout(fig, 400),
            use_container_width=True
        )

    left, right = st.columns(2)

    with left:
        if not show_empty_message(monthly_sales):
            monthly_sales["month_label"] = (
                monthly_sales["month_name"].astype(str)
                + " "
                + monthly_sales["year"].astype(str)
            )

            fig = px.bar(
                monthly_sales,
                x="month_label",
                y="total_orders",
                title="Monthly order volume",
                labels={
                    "month_label": "Month",
                    "total_orders": "Orders"
                }
            )
            st.plotly_chart(
                chart_layout(fig),
                use_container_width=True
            )

    with right:
        if not show_empty_message(order_status):
            fig = px.bar(
                order_status,
                x="order_status",
                y="order_count",
                color="order_status",
                title="Orders by status",
                labels={
                    "order_status": "Status",
                    "order_count": "Orders"
                }
            )
            st.plotly_chart(
                chart_layout(fig),
                use_container_width=True
            )

    st.markdown("#### Daily Sales Records")

    if not daily_sales.empty:
        st.dataframe(
            daily_sales,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# TAB 3: PRODUCT PERFORMANCE
# ==================================================

with tabs[2]:

    st.subheader("Product Performance")
    st.caption("Explore product sales, categories and brands")

    if not show_empty_message(products):

        categories = sorted(
            products["category"].dropna().unique().tolist()
        )

        selected_category = st.selectbox(
            "Filter by product category",
            ["All Categories"] + categories
        )

        filtered_products = products.copy()

        if selected_category != "All Categories":
            filtered_products = filtered_products[
                filtered_products["category"] == selected_category
            ]

        if not filtered_products.empty:
            metric_row(
                [
                    (
                        "Products Sold",
                        f'{len(filtered_products):,}',
                        "Distinct products with sales."
                    ),
                    (
                        "Units Sold",
                        f'{int(filtered_products["units_sold"].sum()):,}',
                        "Total units sold."
                    ),
                    (
                        "Product Sales",
                        money(filtered_products["product_sales"].sum()),
                        "Sum of order item totals."
                    ),
                ]
            )

            st.divider()

            top_products = filtered_products.head(10)

            fig = px.bar(
                top_products.sort_values("product_sales"),
                x="product_sales",
                y="product_name",
                orientation="h",
                color="category",
                title="Top 10 products by sales",
                labels={
                    "product_sales": "Product Sales (rupees)",
                    "product_name": "Product"
                }
            )

            st.plotly_chart(
                chart_layout(fig, 450),
                use_container_width=True
            )

            left, right = st.columns(2)

            with left:
                category_sales = (
                    filtered_products.groupby("category", as_index=False)
                    .agg(product_sales=("product_sales", "sum"))
                    .sort_values("product_sales", ascending=False)
                )

                fig = px.pie(
                    category_sales,
                    names="category",
                    values="product_sales",
                    hole=0.5,
                    title="Sales by category"
                )

                st.plotly_chart(
                    chart_layout(fig),
                    use_container_width=True
                )

            with right:
                brand_sales = (
                    filtered_products.groupby("brand", as_index=False)
                    .agg(product_sales=("product_sales", "sum"))
                    .sort_values("product_sales", ascending=False)
                    .head(10)
                )

                fig = px.bar(
                    brand_sales,
                    x="brand",
                    y="product_sales",
                    title="Top brands by sales",
                    labels={
                        "brand": "Brand",
                        "product_sales": "Sales (rupees)"
                    }
                )

                st.plotly_chart(
                    chart_layout(fig),
                    use_container_width=True
                )

            st.markdown("#### Product Details")

            st.dataframe(
                filtered_products,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No products found for this category.")


# ==================================================
# TAB 4: CUSTOMER ANALYTICS
# ==================================================

with tabs[3]:

    st.subheader("Customer Analytics")
    st.caption("Understand customer purchasing behaviour")

    if not show_empty_message(customers):

        metric_row(
            [
                (
                    "Active Customers",
                    f'{len(customers):,}',
                    "Customers with non-cancelled orders in the selected period."
                ),
                (
                    "Customer Sales",
                    money(customers["lifetime_sales"].sum()),
                    "Sales from customers in the selected period."
                ),
                (
                    "Average Customer Order Value",
                    money(customers["average_order_value"].mean()),
                    "Mean of customer-level average order values."
                ),
            ]
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            top_customers = customers.head(10)

            fig = px.bar(
                top_customers.sort_values("lifetime_sales"),
                x="lifetime_sales",
                y="customer_name",
                orientation="h",
                title="Top 10 customers by sales",
                labels={
                    "lifetime_sales": "Sales (rupees)",
                    "customer_name": "Customer"
                }
            )

            st.plotly_chart(
                chart_layout(fig, 450),
                use_container_width=True
            )

        with right:
            if not cities.empty:
                fig = px.bar(
                    cities.head(10).sort_values("total_sales"),
                    x="total_sales",
                    y="city",
                    orientation="h",
                    title="Top cities by sales",
                    labels={
                        "total_sales": "Sales (rupees)",
                        "city": "City"
                    }
                )

                st.plotly_chart(
                    chart_layout(fig, 450),
                    use_container_width=True
                )

        st.markdown("#### Customer Records")

        st.dataframe(
            customers,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# TAB 5: PAYMENT ANALYTICS
# ==================================================

with tabs[4]:

    st.subheader("Payment Analytics")
    st.caption("Monitor payment transactions and payment methods")

    if not payment_summary.empty:
        row = payment_summary.iloc[0]

        total = int(row["total_transactions"] or 0)
        successful = int(row["successful_transactions"] or 0)
        failed = int(row["failed_transactions"] or 0)
        refunded = int(row["refunded_transactions"] or 0)

        success_rate = (
            successful / total * 100 if total else 0
        )

        metric_row(
            [
                ("Transactions", f"{total:,}", "All payment transactions."),
                ("Successful", f"{successful:,}", "Successful transactions."),
                ("Failed", f"{failed:,}", "Failed transactions."),
                ("Success Rate", f"{success_rate:.1f}%", "Successful transactions divided by all transactions."),
            ]
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            if not show_empty_message(payments):
                status_totals = (
                    payments.groupby("payment_status", as_index=False)
                    .agg(transaction_count=("transaction_count", "sum"))
                )

                fig = px.pie(
                    status_totals,
                    names="payment_status",
                    values="transaction_count",
                    hole=0.5,
                    title="Payment status distribution"
                )

                st.plotly_chart(
                    chart_layout(fig),
                    use_container_width=True
                )

        with right:
            if not show_empty_message(payments):
                method_totals = (
                    payments.groupby("payment_method", as_index=False)
                    .agg(transaction_count=("transaction_count", "sum"))
                )

                fig = px.bar(
                    method_totals,
                    x="payment_method",
                    y="transaction_count",
                    title="Transactions by payment method",
                    labels={
                        "payment_method": "Payment Method",
                        "transaction_count": "Transactions"
                    }
                )

                st.plotly_chart(
                    chart_layout(fig),
                    use_container_width=True
                )

        st.markdown("#### Payment Method Details")

        st.dataframe(
            payments,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# TAB 6: CLICKSTREAM ANALYTICS
# ==================================================

with tabs[5]:

    st.subheader("Clickstream Analytics")
    st.caption("Understand how customers interact with the e-commerce platform")

    if not clickstream_summary.empty:
        row = clickstream_summary.iloc[0]

        metric_row(
            [
                (
                    "Total Events",
                    f'{int(row["total_events"]):,}',
                    "Total clickstream events."
                ),
                (
                    "Sessions",
                    f'{int(row["total_sessions"]):,}',
                    "Distinct session identifiers."
                ),
                (
                    "Active Visitors",
                    f'{int(row["active_visitors"]):,}',
                    "Distinct customers with recorded events."
                ),
            ]
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            st.markdown("#### Events by Type")

            if not show_empty_message(events):
                fig = px.bar(
                    events.sort_values("event_count"),
                    x="event_count",
                    y="event_type",
                    orientation="h",
                    title="Customer event activity",
                    labels={
                        "event_count": "Events",
                        "event_type": "Event Type"
                    }
                )

                st.plotly_chart(
                    chart_layout(fig, 400),
                    use_container_width=True
                )

        with right:
            st.markdown("#### Device Usage")

            if not show_empty_message(devices):
                fig = px.pie(
                    devices,
                    names="device_type",
                    values="event_count",
                    hole=0.5,
                    title="Events by device"
                )

                st.plotly_chart(
                    chart_layout(fig, 400),
                    use_container_width=True
                )

        st.markdown("#### Device Session Details")

        if not devices.empty:
            st.dataframe(
                devices,
                use_container_width=True,
                hide_index=True
            )

        st.markdown("#### Event Details")

        if not events.empty:
            st.dataframe(
                events,
                use_container_width=True,
                hide_index=True
            )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "ShopStream | E-Commerce Data Engineering Platform | "
    "Powered by Streamlit, Plotly, PySpark, MinIO, Kafka and MySQL"
)
