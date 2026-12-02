
import json

from kafka import KafkaConsumer
from kafka.errors import KafkaError


KAFKA_BROKER = "localhost:9092"
KAFKA_TOPIC = "ecommerce-clickstream"
CONSUMER_GROUP = "shopstream-consumer-group"


def create_consumer():
    return KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BROKER,
        group_id=CONSUMER_GROUP,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )


def main():
    print("Starting ShopStream Kafka Consumer...")

    consumer = create_consumer()

    print(f"Connected to Kafka: {KAFKA_BROKER}")
    print(f"Listening to topic: {KAFKA_TOPIC}")
    print("Waiting for events...\n")

    total_events = 0

    try:
        for message in consumer:
            event = message.value
            total_events += 1

            print("-" * 60)
            print(f"Event Number : {total_events}")
            print(f"Event ID     : {event['event_id']}")
            print(f"Event Type   : {event['event_type']}")
            print(f"Customer ID  : {event['customer_id']}")
            print(f"Product ID   : {event['product_id']}")
            print(f"Device       : {event['device_type']}")
            print(f"Timestamp    : {event['event_timestamp']}")
            print(f"Partition    : {message.partition}")
            print("-" * 60)

    except KeyboardInterrupt:
        print("\nStopping consumer...")

    except KafkaError as error:
        print(f"Kafka error: {error}")

    finally:
        consumer.close()
        print(f"Consumer stopped. Events consumed: {total_events}")


if __name__ == "__main__":
    main()
