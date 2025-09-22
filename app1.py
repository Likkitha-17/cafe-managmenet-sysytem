import streamlit as st
import pandas as pd
from datetime import datetime
import altair as alt

# -----------------------------
# 1. Menu Data
# -----------------------------
menu = {
    "Coffee": {"Espresso": 60, "Cappuccino": 100, "Latte": 120},
    "Tea": {"Masala Tea": 40, "Green Tea": 50},
    "Snacks": {"Sandwich": 80, "Croissant": 90, "Muffin": 70}
}

# -----------------------------
# 2. Streamlit UI
# -----------------------------
st.set_page_config(page_title="☕ Café Billing System", layout="wide")
st.title("☕  Café Billing System")

st.sidebar.header("Select Items")
order = {}

# Category-wise item selection
for category, items in menu.items():
    st.sidebar.subheader(category)
    for item, price in items.items():
        qty = st.sidebar.number_input(f"{item} (₹{price})", min_value=0, step=1, key=item)
        if qty > 0:
            order[item] = {"qty": qty, "price": price, "total": qty * price}

# -----------------------------
# 3. Bill Summary
# -----------------------------
if order:
    st.subheader("🧾 Bill Summary")
    df = pd.DataFrame(order).T
    df["total"] = df["qty"] * df["price"]
    st.table(df[["qty", "price", "total"]])

    # Subtotals by category
    snack_total = sum(details["total"] for item, details in order.items() if item in menu["Snacks"])
    drink_total = sum(details["total"] for item, details in order.items() if item in menu["Coffee"] or item in menu["Tea"])

    subtotal = snack_total + drink_total

    # Apply tax only to snacks
    tax = round(snack_total * 0.035, 2)
    grand_total = subtotal + tax

    st.write(f"**Subtotal (Drinks + Snacks):** ₹{subtotal}")
    st.write(f"**Tax (3.5% on Snacks only):** ₹{tax}")
    st.write(f"**Grand Total:** ₹{grand_total}")

    # -----------------------------
    # 4. Payment
    # -----------------------------
    st.subheader("💳 Payment")
    payment_method = st.radio("Select Payment Method", ["Cash", "Card", "UPI"])
    if st.button("Generate Bill"):
        bill_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        st.success("✅ Bill Generated!")
        st.write("### 🧾  Café Receipt")
        st.write(f"Date/Time: {bill_time}")
        st.table(df[["qty", "price", "total"]])
        st.write(f"**Grand Total: ₹{grand_total} ({payment_method})**")

        # Save order
        new_order = {
            "timestamp": bill_time,
            "items": str(order),
            "total": grand_total,
            "payment": payment_method
        }
        try:
            old_orders = pd.read_csv("orders.csv")
            orders = pd.concat([old_orders, pd.DataFrame([new_order])], ignore_index=True)
        except:
            orders = pd.DataFrame([new_order])
        orders.to_csv("orders.csv", index=False)
        st.info("💾 Order saved to `orders.csv`")

# -----------------------------
# 5. Sales Statistics
# -----------------------------
st.subheader("📊 Sales Statistics")

try:
    orders = pd.read_csv("orders.csv")
    # Extract items and count quantities
    all_items = {}
    for row in orders["items"]:
        row_dict = eval(row)  # Convert string back to dict
        for item, details in row_dict.items():
            all_items[item] = all_items.get(item, 0) + details["qty"]

    sales_df = pd.DataFrame(list(all_items.items()), columns=["Item", "Total Sold"])
    
    # Show best seller
    best_item = sales_df.loc[sales_df["Total Sold"].idxmax()]
    st.write(f"🔥 **Best Seller:** {best_item['Item']} ({best_item['Total Sold']} sold)")

    # Bar chart for top-selling items
    chart = (
        alt.Chart(sales_df)
        .mark_bar()
        .encode(
            x=alt.X("Item", sort="-y"),
            y="Total Sold",
            tooltip=["Item", "Total Sold"]
        )
        .properties(title="Top Selling Items", width=600)
    )
    st.altair_chart(chart, use_container_width=True)

    # -----------------------------
    # 6. Daily Sales Report
    # -----------------------------
    st.subheader("📅 Daily Sales Report")

    orders["date"] = pd.to_datetime(orders["timestamp"]).dt.date
    daily_sales = orders.groupby("date")["total"].sum().reset_index()

    line_chart = (
        alt.Chart(daily_sales)
        .mark_line(point=True)
        .encode(
            x="date:T",
            y="total:Q",
            tooltip=["date", "total"]
        )
        .properties(title="Daily Revenue", width=600)
    )
    st.altair_chart(line_chart, use_container_width=True)

    st.write("💰 **Total Revenue Till Now:** ₹", round(daily_sales["total"].sum(), 2))

    # -----------------------------
    # 7. Monthly Sales Report with Highlights
    # -----------------------------
    st.subheader("📆 Monthly Sales Report")

    orders["month"] = pd.to_datetime(orders["timestamp"]).dt.to_period("M").astype(str)
    monthly_sales = orders.groupby("month")["total"].sum().reset_index()

    # Find highest & lowest
    max_month = monthly_sales.loc[monthly_sales["total"].idxmax()]
    min_month = monthly_sales.loc[monthly_sales["total"].idxmin()]

    st.write(f"📈 **Highest Sales Month:** {max_month['month']} (₹{max_month['total']})")
    st.write(f"📉 **Lowest Sales Month:** {min_month['month']} (₹{min_month['total']})")

    # Base line chart
    line = alt.Chart(monthly_sales).mark_line(point=True).encode(
        x="month:T",
        y="total:Q",
        tooltip=["month", "total"]
    )

    # Highlight points safely
    if max_month["total"] == min_month["total"]:
        highlight = alt.Chart(monthly_sales).mark_circle(size=200, filled=True).encode(
            x="month:T",
            y="total:Q",
            color=alt.value("green"),
            tooltip=["month", "total"]
        )
        text_labels = alt.Chart(monthly_sales).mark_text(
            align='center', baseline='bottom', dy=-10, fontWeight='bold'
        ).encode(
            x='month:T',
            y='total:Q',
            text='total:Q',
            color=alt.value("green")
        )
    else:
        highlight = alt.Chart(monthly_sales).mark_circle(size=200, filled=True).encode(
            x="month:T",
            y="total:Q",
            color=alt.condition(
                alt.datum.total == max_month["total"],
                alt.value("green"),
                alt.condition(
                    alt.datum.total == min_month["total"],
                    alt.value("red"),
                    alt.value("steelblue")
                )
            ),
            tooltip=["month", "total"]
        )
        text_labels = alt.Chart(monthly_sales).mark_text(
            align='center', baseline='bottom', dy=-10, fontWeight='bold'
        ).encode(
            x='month:T',
            y='total:Q',
            text=alt.condition(
                (alt.datum.total == max_month["total"]) | (alt.datum.total == min_month["total"]),
                'total:Q',
                alt.value('')
            ),
            color=alt.condition(
                alt.datum.total == max_month["total"],
                alt.value("green"),
                alt.condition(
                    alt.datum.total == min_month["total"],
                    alt.value("red"),
                    alt.value("steelblue")
                )
            )
        )

    final_chart = (line + highlight + text_labels).properties(
        title="Monthly Revenue Trend with Highest/Lowest Highlights", width=600
    )

    st.altair_chart(final_chart, use_container_width=True)

except FileNotFoundError:
    st.info("📂 No sales data yet. Generate some bills first!")
