
"""
ShopStream - E-Commerce Synthetic Data Generator

Generates five relational datasets:
1. Customers
2. Products
3. Orders
4. Order Items
5. Payments

Features:
- Reproducible data generation
- Realistic Indian e-commerce data
- Referential integrity
- Multiple products per order
- Multiple payment attempts
- CSV exports
"""

import random
from pathlib import Path
from datetime import datetime, timedelta

import pandas as pd
from faker import Faker


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SEED = 42

NUM_CUSTOMERS = 1000
NUM_PRODUCTS = 100
NUM_ORDERS = 5000

START_DATE = datetime(2026, 5, 1)
END_DATE = datetime(2026, 10, 31)

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"

fake = Faker("en_IN")

random.seed(SEED)
Faker.seed(SEED)
fake.seed_instance(SEED)


# --------------------------------------------------
# REFERENCE DATA
# --------------------------------------------------

CITIES = [
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Pune",
    "Kolkata",
    "Ahmedabad",
    "Jaipur",
    "Kochi",
    "Lucknow",
    "Coimbatore",
]

CATEGORIES = {
    "Electronics": [
        "Laptop",
        "Smartphone",
        "Headphones",
        "Keyboard",
        "Mouse",
        "Smartwatch",
        "Tablet",
        "Speaker",
        "Monitor",
    ],
    "Fashion": [
        "T-Shirt",
        "Jeans",
        "Shirt",
        "Jacket",
        "Shoes",
        "Sneakers",
        "Dress",
        "Handbag",
    ],
    "Home & Kitchen": [
        "Mixer",
        "Cooker",
        "Vacuum Cleaner",
        "Air Fryer",
        "Coffee Maker",
        "Bedsheet",
        "Lamp",
    ],
    "Beauty": [
        "Face Wash",
        "Moisturizer",
        "Perfume",
        "Sunscreen",
        "Shampoo",
        "Face Serum",
    ],
    "Books": [
        "Fiction Book",
        "Science Book",
        "Business Book",
        "Programming Book",
        "History Book",
    ],
}

PAYMENT_METHODS = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Net Banking",
    "Cash on Delivery",
]

ORDER_STATUSES = [
    "Delivered",
    "Shipped",
    "Processing",
    "Cancelled",
    "Returned",
]

ORDER_STATUS_WEIGHTS = [
    0.65,
    0.15,
    0.10,
    0.07,
    0.03,
]


# --------------------------------------------------
# UTILITY FUNCTIONS
# --------------------------------------------------

def random_datetime(start_date, end_date):
    """Generate a random datetime within the given range."""

    difference = end_date - start_date

    random_seconds = random.randint(
        0,
        int(difference.total_seconds())
    )

    return start_date + timedelta(seconds=random_seconds)


def generate_id(prefix, number):
    """Generate consistent business IDs."""

    return f"{prefix}{number:05d}"


# --------------------------------------------------
# 1. GENERATE CUSTOMERS
# --------------------------------------------------

def generate_customers():

    print("\nGenerating customers...")

    customers = []

    for i in range(1, NUM_CUSTOMERS + 1):

        signup_date = random_datetime(
            datetime(2025, 1, 1),
            START_DATE
        )

        customer = {
            "customer_id": generate_id("C", i),
            "customer_name": fake.name(),
            "email": fake.unique.email(),
            "phone": fake.unique.numerify("9#########"),
            "gender": random.choice(
                ["Male", "Female", "Other"]
            ),
            "city": random.choice(CITIES),
            "state": fake.state(),
            "pincode": fake.postcode(),
            "signup_date": signup_date.date(),
        }

        customers.append(customer)

    return pd.DataFrame(customers)


# --------------------------------------------------
# 2. GENERATE PRODUCTS
# --------------------------------------------------

def generate_products():

    print("Generating products...")

    products = []

    for i in range(1, NUM_PRODUCTS + 1):

        category = random.choice(list(CATEGORIES.keys()))

        product_name = random.choice(
            CATEGORIES[category]
        )

        brand = fake.company()

        price = round(
            random.uniform(199, 75000),
            2
        )

        product = {
            "product_id": generate_id("P", i),
            "product_name": product_name,
            "brand": brand,
            "category": category,
            "price": price,
            "stock_quantity": random.randint(0, 500),
            "created_at": random_datetime(
                datetime(2025, 1, 1),
                START_DATE
            ),
        }

        products.append(product)

    return pd.DataFrame(products)


# --------------------------------------------------
# 3. GENERATE ORDERS AND ORDER ITEMS
# --------------------------------------------------

def generate_orders(customers, products):

    print("Generating orders and order items...")

    orders = []
    order_items = []

    customer_ids = customers["customer_id"].tolist()

    product_records = products.to_dict("records")

    for i in range(1, NUM_ORDERS + 1):

        order_id = generate_id("O", i)

        customer_id = random.choice(customer_ids)

        order_date = random_datetime(
            START_DATE,
            END_DATE
        )

        status = random.choices(
            ORDER_STATUSES,
            weights=ORDER_STATUS_WEIGHTS,
            k=1
        )[0]

        # Each order contains 1 to 4 products.
        number_of_items = random.randint(1, 4)

        selected_products = random.sample(
            product_records,
            number_of_items
        )

        subtotal = 0

        for item_number, product in enumerate(
            selected_products,
            start=1
        ):

            quantity = random.randint(1, 3)

            unit_price = product["price"]

            item_total = round(
                quantity * unit_price,
                2
            )

            subtotal += item_total

            order_items.append({
                "order_item_id": (
                    f"OI{(i - 1) * 4 + item_number:06d}"
                ),
                "order_id": order_id,
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": unit_price,
                "item_total": item_total,
            })

        subtotal = round(subtotal, 2)

        # Apply a discount to some orders.
        discount_amount = round(
            subtotal * random.uniform(0, 0.15),
            2
        )

        # Free shipping for larger orders.
        shipping_fee = (
            0 if subtotal >= 2000
            else round(random.uniform(40, 100), 2)
        )

        total_amount = round(
            subtotal - discount_amount + shipping_fee,
            2
        )

        # Generate an update timestamp after order creation.
        updated_at = order_date + timedelta(
            minutes=random.randint(5, 2880)
        )

        orders.append({
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_date,
            "status": status,
            "subtotal": subtotal,
            "discount_amount": discount_amount,
            "shipping_fee": shipping_fee,
            "total_amount": total_amount,
            "updated_at": updated_at,
        })

    orders_df = pd.DataFrame(orders)

    order_items_df = pd.DataFrame(order_items)

    return orders_df, order_items_df


# --------------------------------------------------
# 4. GENERATE PAYMENTS
# --------------------------------------------------

def generate_payments(orders):

    print("Generating payments...")

    payments = []

    payment_counter = 1

    for order in orders.to_dict("records"):

        order_id = order["order_id"]

        order_status = order["status"]

        order_amount = order["total_amount"]

        payment_method = random.choice(
            PAYMENT_METHODS
        )

        payment_date = order["order_date"] + timedelta(
            minutes=random.randint(1, 60)
        )

        # Returned orders have an original successful
        # payment followed by a refund.
        if order_status == "Returned":

            payments.append({
                "payment_id": generate_id(
                    "PAY", payment_counter
                ),
                "order_id": order_id,
                "payment_method": payment_method,
                "amount": order_amount,
                "payment_status": "Success",
                "payment_date": payment_date,
            })

            payment_counter += 1

            payments.append({
                "payment_id": generate_id(
                    "PAY", payment_counter
                ),
                "order_id": order_id,
                "payment_method": payment_method,
                "amount": order_amount,
                "payment_status": "Refunded",
                "payment_date": payment_date + timedelta(
                    days=random.randint(2, 7)
                ),
            })

            payment_counter += 1

        # Cancelled orders may have failed or refunded payments.
        elif order_status == "Cancelled":

            payment_status = random.choice(
                ["Failed", "Refunded"]
            )

            payments.append({
                "payment_id": generate_id(
                    "PAY", payment_counter
                ),
                "order_id": order_id,
                "payment_method": payment_method,
                "amount": order_amount,
                "payment_status": payment_status,
                "payment_date": payment_date,
            })

            payment_counter += 1

        else:

            # Some orders experience a failed attempt
            # before a successful payment.
            if random.random() < 0.10:

                payments.append({
                    "payment_id": generate_id(
                        "PAY", payment_counter
                    ),
                    "order_id": order_id,
                    "payment_method": payment_method,
                    "amount": order_amount,
                    "payment_status": "Failed",
                    "payment_date": payment_date,
                })

                payment_counter += 1

                payment_date += timedelta(minutes=5)

            payments.append({
                "payment_id": generate_id(
                    "PAY", payment_counter
                ),
                "order_id": order_id,
                "payment_method": payment_method,
                "amount": order_amount,
                "payment_status": "Success",
                "payment_date": payment_date,
            })

            payment_counter += 1

    return pd.DataFrame(payments)


# --------------------------------------------------
# 5. VALIDATE GENERATED DATA
# --------------------------------------------------

def validate_data(
    customers,
    products,
    orders,
    order_items,
    payments
):

    print("\nValidating generated datasets...")

    assert customers["customer_id"].is_unique
    assert products["product_id"].is_unique
    assert orders["order_id"].is_unique
    assert order_items["order_item_id"].is_unique
    assert payments["payment_id"].is_unique

    # Validate customer references.
    assert orders["customer_id"].isin(
        customers["customer_id"]
    ).all()

    # Validate order references.
    assert order_items["order_id"].isin(
        orders["order_id"]
    ).all()

    assert payments["order_id"].isin(
        orders["order_id"]
    ).all()

    # Validate product references.
    assert order_items["product_id"].isin(
        products["product_id"]
    ).all()

    # Validate positive quantities and amounts.
    assert (order_items["quantity"] > 0).all()
    assert (order_items["unit_price"] > 0).all()
    assert (orders["total_amount"] > 0).all()

    # Validate item calculations.
    assert (
        order_items["item_total"].round(2)
        ==
        (
            order_items["quantity"]
            * order_items["unit_price"]
        ).round(2)
    ).all()

    # Validate order totals against order items.
    calculated_subtotals = (
        order_items.groupby("order_id")["item_total"]
        .sum()
        .round(2)
    )

    expected_subtotals = (
        orders.set_index("order_id")["subtotal"]
        .round(2)
    )

    assert calculated_subtotals.equals(expected_subtotals)

    print("All validation checks passed!")


# --------------------------------------------------
# 6. EXPORT DATASETS TO CSV
# --------------------------------------------------

def export_datasets(datasets):

    print("\nExporting CSV files...")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for dataset_name, dataframe in datasets.items():

        file_path = OUTPUT_DIR / f"{dataset_name}.csv"

        dataframe.to_csv(
            file_path,
            index=False
        )

        print(
            f"{dataset_name}.csv exported "
            f"({len(dataframe)} records)"
        )


# --------------------------------------------------
# 7. DISPLAY GENERATION SUMMARY
# --------------------------------------------------

def display_summary(datasets):

    print("\n" + "=" * 50)
    print("SHOPSTREAM DATA GENERATION SUMMARY")
    print("=" * 50)

    total_records = 0

    for name, dataframe in datasets.items():

        count = len(dataframe)

        total_records += count

        print(f"{name:<15}: {count:>8,} records")

    print("-" * 50)

    print(f"{'Total':<15}: {total_records:>8,} records")

    print("=" * 50)

    print("\nOrder Status Distribution:")

    print(
        datasets["orders"]["status"]
        .value_counts()
        .to_string()
    )

    print("\nPayment Status Distribution:")

    print(
        datasets["payments"]["payment_status"]
        .value_counts()
        .to_string()
    )

    print("\nCSV output directory:")

    print(OUTPUT_DIR)


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nStarting ShopStream data generation...")

    customers = generate_customers()

    products = generate_products()

    orders, order_items = generate_orders(
        customers,
        products
    )

    payments = generate_payments(orders)

    datasets = {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
    }

    validate_data(
        customers,
        products,
        orders,
        order_items,
        payments
    )

    export_datasets(datasets)

    display_summary(datasets)

    print("\nShopStream data generation completed successfully!")


if __name__ == "__main__":
    main()
