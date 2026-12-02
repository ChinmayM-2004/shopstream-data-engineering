
import csv
import json
import random
import time
import uuid

from datetime import datetime, timezone
from pathlib import Path

from kafka import KafkaProducer
from kafka.errors import KafkaError


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "generated"

CUSTOMERS_FILE = DATA_DIR / "customers.csv"
PRODUCTS_FILE = DATA_DIR / "products.csv"

# Kafka configuration
KAFKA_BROKER = "localhost:9092"
KAFKA_TOPIC = "ecommerce-clickstream"

# Event configuration
EVENT_TYPES = [
    "page_view",
    "product_view",
    "add_to_cart",
    "remove_from_cart",
    "purchase",
    "search",
]

DEVICE_TYPES = ["mobile", "desktop", "tablet"]

# Event generation settings
EVENTS_PER_BATCH = 10
DELAY_SECONDS = 1


def load_csv(file_path):
    """Load CSV records into memory."""

    with open(file_path, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def create_producer():
    """Create a Kafka producer."""

    return KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        key_serializer=lambda key: key.encode("utf-8"),
        acks="all",
        retries=5,
    )


def generate_event(customers, products):
    """Generate one realistic e-commerce clickstream event."""

    customer = random.choice(customers)
    product = random.choice(products)

    event_type = random.choices(
        EVENT_TYPES,
        weights=[25, 30, 15, 5, 10, 15],
        k=1,
    )[0]

    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "customer_id": customer["customer_id"],
        "product_id": product["product_id"],
        "session_id": str(uuid.uuid4()),
        "event_timestamp": datetime.now(timezone.utc).isoformat(),
        "device_type": random.choice(DEVICE_TYPES),
        "page_url": f"/products/{product['product_id']}",
    }

    if event_type == "search":
        event["search_query"] = random.choice(
            ["laptop", "shoes", "headphones", "clothing", "electronics"]
        )

    if event_type in ["add_to_cart", "purchase"]:
        event["quantity"] = random.randint(1, 3)

    return event


def main():
    print("Starting ShopStream Clickstream Producer...")

    # Load existing project datasets
    customers = load_csv(CUSTOMERS_FILE)
    products = load_csv(PRODUCTS_FILE)

    if not customers or not products:
        raise ValueError("Customer or product dataset is empty.")

    print(f"Loaded customers: {len(customers)}")
    print(f"Loaded products: {len(products)}")

    producer = create_producer()

    print(f"Connected to Kafka: {KAFKA_BROKER}")
    print(f"Publishing to topic: {KAFKA_TOPIC}")
    print("Press Ctrl+C to stop.\n")

    total_events = 0

    try:
        while True:
            for _ in range(EVENTS_PER_BATCH):
                event = generate_event(customers, products)

                try:
                    future = producer.send(
                        KAFKA_TOPIC,
                        key=event["customer_id"],
                        value=event,
                    )

                    metadata = future.get(timeout=10)
                    total_events += 1

                    print(
                        f"Event #{total_events} | "
                        f"Type: {event['event_type']} | "
                        f"Customer: {event['customer_id']} | "
                        f"Partition: {metadata.partition}"
                    )

                except KafkaError as error:
                    print(f"Kafka publishing error: {error}")

            producer.flush()
            print(f"\nTotal events published: {total_events}\n")

            time.sleep(DELAY_SECONDS)

    except KeyboardInterrupt:
        print("\nStopping clickstream producer...")

    finally:
        producer.flush()
        producer.close()
        print(f"Producer stopped. Total events: {total_events}")


if __name__ == "__main__":
    main()
