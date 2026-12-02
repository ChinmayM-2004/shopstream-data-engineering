# ShopStream – End-to-End E-Commerce Data Engineering Platform

An end-to-end data engineering project that builds a batch and real-time data pipeline for an e-commerce platform using Python, Apache Kafka, PySpark, S3-compatible object storage, MySQL, Apache Airflow, and Streamlit.

ShopStream demonstrates how raw e-commerce data and customer clickstream events can be ingested, transformed, stored, orchestrated, validated, and converted into actionable business insights.

---

## 1. Project Overview

Modern e-commerce platforms generate large volumes of structured transactional data and real-time customer activity. Processing this information efficiently is essential for understanding sales performance, customer behavior, product trends, and payment activity.

ShopStream implements an end-to-end data engineering solution that handles both batch and streaming workloads.

### Batch Data

The batch pipeline processes five datasets:

- Customers
- Products
- Orders
- Order Items
- Payments

### Streaming Data

The streaming pipeline processes customer clickstream events:

- Page Views
- Product Views
- Add to Cart
- Remove from Cart
- Purchases
- Search Events

The processed data is stored in a Bronze, Silver, and Gold data lake architecture, loaded into a MySQL dimensional warehouse, and presented through an interactive Streamlit dashboard.

## 2. Architecture

```mermaid
flowchart TD
    A[Batch CSV Data] --> B[Python Batch Ingestion]
    C[Customer Clickstream Events] --> D[Kafka Producer]
    D --> E[Apache Kafka]
    E --> F[PySpark Structured Streaming]

    B --> G[Bronze Layer]
    F --> G

    G --> H[PySpark Transformations]
    H --> I[Silver Layer]
    I --> J[Gold Layer]

    J --> K[MySQL Data Warehouse]
    G --> K

    K --> L[Data Quality Validation]
    K --> M[Streamlit Dashboard]

    N[Apache Airflow] --> O[Batch Pipeline Orchestration]
    O --> B
    O --> H
    O --> K
    O --> L
```

### Data Lake Architecture

| Layer | Description |
|---|---|
| Bronze | Raw ingested batch and streaming data stored in Parquet format |
| Silver | Cleaned and deduplicated datasets |
| Gold | Business-level analytical datasets and aggregations |

### Gold Layer Datasets

| Dataset | Description |
|---|---|
| `daily_sales` | Daily sales and order metrics |
| `monthly_sales` | Monthly sales performance |
| `product_performance` | Product-level sales and quantity metrics |
| `customer_analytics` | Customer order and spending metrics |
| `payment_analytics` | Payment method and transaction status analytics |

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Pipeline development and data generation |
| Pandas | Data manipulation and processing |
| Apache Spark | Large-scale data processing |
| PySpark | Spark transformations and streaming |
| Apache Kafka | Real-time event streaming |
| kafka-python | Kafka producer and consumer |
| PGSTY SILO | S3-compatible object storage |
| Boto3 | Object storage interaction |
| Parquet | Columnar data storage |
| MySQL 8 | Analytical data warehouse |
| Apache Airflow 3 | Workflow orchestration |
| Docker Compose | Infrastructure management |
| Streamlit | Interactive analytics dashboard |
| Plotly | Data visualization |
| Faker | Synthetic data generation |

## 4. Project Structure

```text
shopstream/
│
├── config/
│   └── config.yaml
│
├── ingestion/
│   ├── generate_data.py
│   └── batch_ingestion.py
│
├── processing/
│   ├── spark_session.py
│   ├── bronze_to_spark.py
│   ├── bronze_to_silver.py
│   ├── upload_silver.py
│   ├── silver_to_gold.py
│   └── upload_gold.py
│
├── streaming/
│   ├── producer.py
│   ├── consumer.py
│   ├── spark_kafka_stream.py
│   └── upload_clickstream.py
│
├── warehouse/
│   ├── schema.sql
│   └── load_warehouse.py
│
├── quality/
│   └── validate_warehouse.py
│
├── dashboard/
│   ├── queries.py
│   └── app.py
│
├── orchestration/
│   ├── dags/
│   │   └── shopstream_pipeline.py
│   ├── Dockerfile
│   └── requirements-airflow.txt
│
├── data/
├── logs/
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 5. Prerequisites

The following software is required:

- Python 3.12
- Java 17
- Docker Engine
- Docker Compose
- MySQL 8
- Git

## 6. Installation and Configuration

### Step 1: Clone the Repository

```bash
git clone <https://github.com/ChinmayM-2004/shopstream-data-engineering>
cd shopstream
```

### Step 2: Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Java

PySpark requires Java.

For the local development environment:

```bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH
```

### Step 5: Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

Update `.env` with your own credentials and configuration.

Example:

```env
# Object Storage
MINIO_ROOT_USER=your_username
MINIO_ROOT_PASSWORD=your_password
MINIO_ENDPOINT=http://localhost:9000
MINIO_BUCKET=shopstream

# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=shopstream_dw
MYSQL_USER=your_mysql_username
MYSQL_PASSWORD=your_mysql_password

# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=ecommerce-clickstream
```

**Important:** Never commit `.env` or expose passwords and access keys in a public repository.

## 7. Infrastructure Setup

ShopStream uses Docker Compose to manage its infrastructure services.

Start the services:

```bash
docker compose up -d --build
```

Check container status:

```bash
docker compose ps
```

### Object Storage

The S3-compatible storage service is exposed at:

- API: `http://localhost:9000`
- Console: `http://localhost:9001`

Create a bucket named:

```text
shopstream
```

### Apache Kafka

Kafka runs in KRaft mode without requiring a separate ZooKeeper service.

The clickstream topic is:

```text
ecommerce-clickstream
```

Topic configuration:

- Partitions: 3
- Replication Factor: 1

### MySQL Database

Create the warehouse database:

```sql
CREATE DATABASE shopstream_dw;
```

Configure your MySQL connection details in `.env`.

Initialize the warehouse schema:

```bash
mysql -u YOUR_MYSQL_USER -p shopstream_dw < warehouse/schema.sql
```

Replace `YOUR_MYSQL_USER` with your configured MySQL username.

## 8. Batch Data Pipeline

The batch pipeline generates synthetic e-commerce data, ingests it into object storage, and processes it through the data lake layers.

### Step 1: Generate Synthetic Data

```bash
python ingestion/generate_data.py
```

The generator creates the following datasets:

| Dataset | Records |
|---|---:|
| Customers | 1,000 |
| Products | 100 |
| Orders | 5,000 |
| Order Items | 12,614 |
| Payments | 5,606 |
| **Total** | **24,320** |

### Step 2: Ingest Data into Bronze

```bash
python ingestion/batch_ingestion.py
```

The ingestion process:

- Reads generated CSV files.
- Adds ingestion metadata.
- Converts datasets into Parquet format.
- Uploads the files to the Bronze object storage layer.

### Step 3: Download and Verify Bronze Data

```bash
python processing/bronze_to_spark.py
```

This downloads Bronze datasets from object storage and prepares them for Spark processing.

### Step 4: Transform Bronze into Silver

```bash
python processing/bronze_to_silver.py
```

The Silver transformation performs:

- Data cleaning
- Duplicate removal
- Data preparation for analytical processing

Upload the Silver datasets:

```bash
python processing/upload_silver.py
```

### Step 5: Generate Gold Analytics

```bash
python processing/silver_to_gold.py
```

This generates five analytical datasets containing daily sales, monthly sales, product performance, customer analytics, and payment analytics.

Upload Gold datasets:

```bash
python processing/upload_gold.py
```

## 9. Real-Time Streaming Pipeline

ShopStream uses Apache Kafka and Spark Structured Streaming to process customer clickstream events.

### Step 1: Start the Kafka Producer

```bash
python streaming/producer.py
```

The producer generates simulated customer activity and publishes JSON events to Kafka.

### Step 2: Consume Kafka Events

Open another terminal, activate the virtual environment, and run:

```bash
python streaming/consumer.py
```

The consumer reads events from the `ecommerce-clickstream` topic.

### Step 3: Process Events Using Spark Structured Streaming

```bash
python streaming/spark_kafka_stream.py
```

The Spark streaming application:

- Reads events from Kafka.
- Parses JSON event payloads.
- Extracts customer, product, device, and event information.
- Adds ingestion timestamps and dates.
- Writes Parquet files to the local Bronze clickstream directory.
- Maintains streaming checkpoints.

### Step 4: Upload Clickstream Data

```bash
python streaming/upload_clickstream.py
```

The generated clickstream Parquet files are uploaded to Bronze object storage.

## 10. MySQL Data Warehouse

ShopStream uses a dimensional data warehouse model consisting of six dimension tables and four fact tables.

### Dimension Tables

| Table | Description |
|---|---|
| `dim_customer` | Customer information |
| `dim_product` | Product information |
| `dim_date` | Calendar and date attributes |
| `dim_payment_method` | Payment method information |
| `dim_device` | Device types |
| `dim_event_type` | Clickstream event types |

### Fact Tables

| Table | Description |
|---|---|
| `fact_orders` | Order-level transactions |
| `fact_order_items` | Individual order item transactions |
| `fact_payments` | Payment transactions |
| `fact_clickstream` | Customer interaction events |

### Load Data into MySQL

```bash
python warehouse/load_warehouse.py
```

The warehouse loader:

- Reads Silver datasets.
- Reads Bronze clickstream data.
- Populates dimension tables.
- Loads transactional fact tables.
- Uses duplicate-key handling to support repeatable loads.

## 11. Apache Airflow Orchestration

Apache Airflow 3 is used to orchestrate the batch data engineering workflow.

DAG ID:

```text
shopstream_ecommerce_pipeline
```

The DAG executes eight sequential tasks:

1. Batch ingestion
2. Download and verify Bronze data
3. Bronze to Silver transformation
4. Upload Silver datasets
5. Silver to Gold transformation
6. Upload Gold datasets
7. Load MySQL warehouse
8. Validate data quality

The DAG uses:

- Airflow TaskFlow API
- Sequential task dependencies
- Automatic task retries
- Two-minute retry delay
- Manual triggering

Start the Airflow services:

```bash
docker compose up -d
```

Open the Airflow interface using the API server port configured in `docker-compose.yml`.

Trigger `shopstream_ecommerce_pipeline` from the Airflow UI.

**Note:** The Airflow DAG orchestrates the batch and warehouse pipeline. Kafka production and Spark Structured Streaming are separate workflows.

## 12. Data Quality Validation

ShopStream includes a warehouse validation module to check the integrity and consistency of loaded data.

Run:

```bash
python quality/validate_warehouse.py
```

The validation process checks:

- Duplicate fact records
- Missing dimension keys
- Invalid foreign key references
- Invalid monetary values
- Order total calculation mismatches
- Order item calculation mismatches

### Validation Results

| Metric | Result |
|---|---:|
| Total Checks | 17 |
| Passed | 17 |
| Failed | 0 |

**All 17 warehouse data quality checks passed during project validation.**

## 13. Streamlit Analytics Dashboard

ShopStream includes an interactive Streamlit dashboard connected to the MySQL data warehouse.

Launch the dashboard:

```bash
streamlit run dashboard/app.py
```

The dashboard provides six analytical sections.

### Executive Overview

- Key business metrics
- Sales overview
- Order performance

### Sales Analytics

- Daily sales trends
- Monthly sales performance
- Order status distribution

### Product Performance

- Product-level revenue
- Units sold
- Order counts

### Customer Analytics

- Customer performance
- Customer city distribution
- Lifetime spending analysis

### Payment Analytics

- Payment method performance
- Payment status distribution
- Transaction summaries

### Clickstream Analytics

- Event type distribution
- Device analytics
- Customer activity summaries

The dashboard also includes a date range filter and interactive Plotly visualizations.

## 14. Project Testing and Results

The following components were successfully tested during development:

| Component | Result |
|---|---|
| Synthetic data generation | 24,320 records generated |
| Batch ingestion | 5 datasets ingested |
| Bronze layer | 5 datasets verified |
| Silver layer | 5 datasets processed |
| Gold layer | 5 analytical datasets generated |
| Kafka streaming | 1,280 clickstream events verified |
| MySQL warehouse | 10 tables populated |
| Airflow orchestration | All 8 DAG tasks successful |
| Warehouse validation | 17/17 checks passed |
| Dashboard query testing | 12/12 queries executed successfully |

### Dashboard Query Verification

All twelve dashboard query functions executed successfully:

- Overview
- Sales trend
- Monthly sales
- Order status
- Product performance
- Customer performance
- Customer cities
- Payment analytics
- Payment summary
- Event analytics
- Device analytics
- Clickstream summary

## 15. Future Enhancements

Potential improvements include:

- Change Data Capture (CDC)
- Incremental data processing
- Automated schema evolution
- Advanced streaming aggregations
- Data quality monitoring and alerting
- Pipeline observability
- CI/CD automation
- Cloud deployment
- Dashboard authentication

## 16. Author

Developed as an end-to-end data engineering portfolio project to demonstrate practical experience with batch processing, real-time streaming, data lake architecture, dimensional modeling, workflow orchestration, data quality validation, and business analytics.

---

**ShopStream – Turning E-Commerce Data into Actionable Insights.**
