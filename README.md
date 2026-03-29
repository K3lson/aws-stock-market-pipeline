# 📈 AWS Stock Market Data Pipeline

A fully serverless, end-to-end data platform built on AWS — from real-time ingestion all the way to a live BI dashboard. No servers provisioned. No databases managed.

This repository covers two connected pipelines:

- **Pipeline 1** — Real-time stock tick data ingestion using Kinesis Firehose, S3 and Lambda
- **Pipeline 2** — Serverless SQL analytics and dashboarding using Glue, Athena and QuickSight

---

## Architecture Overview

```
Stock Simulator (Python)
        │
        ▼
Amazon Kinesis Firehose        ← buffers events, flushes every 1 MB or 60s
        │
        ▼
S3 Bucket (raw/)               ← stores raw JSON batches
        │
        │  S3 Event Notification (ObjectCreated)
        ▼
AWS Lambda                     ← filters records with price change ≥ 1%
        │
        ▼
S3 Bucket (processed/)         ← stores clean, filtered JSON
        │
        │  AWS Glue Crawler (schema discovery)
        ▼
Glue Data Catalog              ← registers table schema
        │
        ▼
Amazon Athena                  ← serverless SQL queries on S3
        │
        ▼
Amazon QuickSight              ← live BI dashboard & charts
```

---

## AWS Services Used

| Service | Purpose |
|---|---|
| Amazon Kinesis Data Firehose | Ingest and buffer streaming stock tick data |
| Amazon S3 | Store raw and processed data |
| AWS Lambda | Filter and process data on each S3 delivery |
| AWS Glue | Auto-discover schema via Crawler |
| Amazon Athena | Run SQL queries directly on S3 |
| Amazon QuickSight | Build and publish BI dashboards |
| AWS IAM | Roles and policies for each service |
| Amazon CloudWatch | Lambda execution logs and monitoring |

---

## Repository Structure

```
aws-stock-market-pipeline/
│
├── producer/
│   └── simulate_stocks.py       # Python script to simulate live stock tick data
│
├── lambda/
│   └── lambda_function.py       # Lambda handler — filters and processes S3 batches
│
├── athena_queries.sql            # SQL queries to run in the Athena console
│
├── iam/
│   ├── firehose-s3-policy.json  # IAM policy for Firehose → S3 access
│   └── lambda-s3-policy.json    # IAM policy for Lambda → S3 read/write
│
└── README.md
```

---

## Prerequisites

- An AWS account (free tier is sufficient for this project)
- AWS CLI installed and configured (`aws configure`)
- Python 3.8+ installed locally
- `boto3` installed (`pip install boto3`)

---

## Step-by-Step Setup

### Part 1 — Real-Time Data Ingestion Pipeline

#### Step 1 — Create your S3 buckets

You need two buckets — one for raw incoming data, one for processed output.

1. Go to **S3 → Create bucket**
2. Create `stock-market-raw-yourname`
   - Block all public access ✅
   - Enable versioning ✅
   - Leave encryption as default
3. Create a second bucket: `stock-market-processed-yourname`
   - Same settings as above

#### Step 2 — Create an IAM role for Kinesis Firehose

1. Go to **IAM → Roles → Create role**
2. Trusted entity → **AWS service**
3. Use case → **Kinesis → Kinesis Firehose**
4. Attach policy: `AmazonS3FullAccess` (or use `iam/firehose-s3-policy.json` for a scoped version)
5. Role name → `firehose-to-s3-role`
6. Copy the role ARN — you'll need it in the next step

#### Step 3 — Create a Kinesis Firehose delivery stream

1. Go to **Kinesis → Delivery streams → Create delivery stream**
2. Source → **Direct PUT**
3. Destination → **Amazon S3**
4. Stream name → `stock-market-stream`
5. S3 bucket → `stock-market-raw-yourname`
6. S3 prefix → `raw/`
7. S3 error prefix → `errors/`
8. Buffer size → **1 MB**
9. Buffer interval → **60 seconds**
10. IAM role → paste the ARN from Step 2
11. Click **Create delivery stream** and wait for status: **Active**

#### Step 4 — Create an IAM role for Lambda

1. Go to **IAM → Roles → Create role**
2. Trusted entity → **AWS service → Lambda**
3. Attach: `AmazonS3FullAccess` and `CloudWatchLogsFullAccess`
   (or use `iam/lambda-s3-policy.json` for a scoped version)
4. Role name → `lambda-stock-processor-role`

#### Step 5 — Deploy the Lambda function

1. Go to **Lambda → Create function → Author from scratch**
2. Function name → `stock-processor`
3. Runtime → **Python 3.12**
4. Execution role → `lambda-stock-processor-role`
5. Paste the contents of `lambda/lambda_function.py` into the editor
6. Update `PROCESSED_BUCKET` on line 7 to your actual bucket name
7. Click **Deploy**
8. Go to **Configuration → General configuration → Edit**
   - Timeout → **1 min**
   - Memory → **128 MB**

#### Step 6 — Connect S3 to Lambda via event notification

1. Open `stock-market-raw-yourname` → **Properties tab**
2. Scroll to **Event notifications → Create event notification**
3. Event name → `trigger-lambda-on-new-file`
4. Prefix → `raw/`
5. Event type → tick **s3:ObjectCreated:All** ✅
6. Destination → **Lambda function** → select `stock-processor`
7. Click **Save changes**

#### Step 7 — Run the stock simulator

Update `STREAM_NAME` and `REGION` in `producer/simulate_stocks.py`, then run:

```bash
pip install boto3
aws configure
python producer/simulate_stocks.py
```

Let it run for 2–3 minutes to build up enough data to trigger Firehose delivery.

#### Verify Pipeline 1 is working

| What to check | Where to look |
|---|---|
| Raw JSON files arriving | S3 → `stock-market-raw-yourname` → `raw/` folder |
| Lambda executed | CloudWatch Logs → `/aws/lambda/stock-processor` |
| Filtered output saved | S3 → `stock-market-processed-yourname` → `processed/` folder |

---

### Part 2 — Serverless Analytics & Dashboarding

#### Step 8 — Create an Athena results bucket

1. Create a third S3 bucket: `athena-query-results-yourname`
   - Versioning → **Disabled** (query results are throwaway)
   - Block all public access ✅

#### Step 9 — Create an IAM role for Glue

1. **IAM → Roles → Create role**
2. Trusted entity → **AWS service → Glue**
3. Attach: `AWSGlueServiceRole` and `AmazonS3FullAccess`
4. Role name → `glue-crawler-role`

#### Step 10 — Create and run a Glue Crawler

1. Go to **Glue → Crawlers → Create crawler**
2. Crawler name → `stock-data-crawler`
3. Data source → **S3** → select `stock-market-processed-yourname/processed/`
4. Crawl all sub-folders ✅
5. IAM role → `glue-crawler-role`
6. Target database → create new → `stock_market_db`
7. Table name prefix → `processed_`
8. Click **Create crawler**, then **Run**
9. Wait for status: **Completed**
10. Go to **Glue → Tables** — confirm your table and schema are visible

#### Step 11 — Configure Athena

1. Go to **Athena → Settings → Manage**
2. Query result location → `s3://athena-query-results-yourname/`
3. Click **Save**

#### Step 12 — Run SQL queries

Open the Athena query editor, select database `stock_market_db`, and run the queries from `athena_queries.sql`. All queries are ready to paste and run.

#### Step 13 — Set up Amazon QuickSight

1. Go to **QuickSight → Sign up → Standard edition** (30-day free trial)
2. During sign-up, enable access to:
   - Amazon Athena ✅
   - Amazon S3 → select `stock-market-processed-yourname` and `athena-query-results-yourname` ✅
3. Once inside QuickSight → **Datasets → New dataset → Athena**
4. Data source name → `stock-market-athena`
5. Select database `stock_market_db` and your processed table
6. Choose **Directly query your data** (not SPICE) ✅
7. Click **Visualize**

#### Step 14 — Build the dashboard

In the QuickSight analysis editor:

1. **Chart 1** — Vertical bar chart: `ticker` on X axis, `ticker` (Count) on Value → rename to `Events per ticker`
2. **Chart 2** — Horizontal bar chart: `ticker` on Y axis, `price` (Average) on Value → rename to `Average price per ticker`
3. **Chart 3** — Line chart: `timestamp` on X axis, `change_pct` (Average) on Value, `ticker` on Color → rename to `Price change over time`
4. Click **Share → Publish dashboard** → name it `Stock Market Dashboard`

> ⚠️ **Remember to cancel QuickSight** before the 30-day trial ends to avoid charges. Go to QuickSight → your username → Manage QuickSight → Account settings → Delete account.

#### Verify Pipeline 2 is working

| What to check | Where to look |
|---|---|
| Table registered | Glue → Data Catalog → Tables |
| Queries return data | Athena → query editor → results panel |
| Dashboard is live | QuickSight → Published dashboards |

---

## Key Concepts Covered

- **Serverless architecture** — no EC2 instances, no servers to manage
- **Event-driven design** — S3 events automatically trigger Lambda
- **Streaming ingestion** — Kinesis Firehose buffers and delivers at scale
- **Schema-on-read** — Glue discovers schema; data stays in S3 as-is
- **Pay-per-query analytics** — Athena charges only for data scanned
- **IAM least-privilege** — separate scoped roles for each service

---

## Cost Estimate

This project runs almost entirely within the AWS free tier. Approximate costs if you exceed free tier:

| Service | Approximate cost |
|---|---|
| Kinesis Firehose | ~$0.03 per GB ingested |
| S3 | ~$0.023 per GB stored |
| Lambda | First 1M requests free |
| Glue Crawler | ~$0.44 per DPU-hour |
| Athena | ~$5 per TB scanned |
| QuickSight | Free for 30 days, then ~$9/month |

For a practice project running a few hours, total cost is typically **under $1**.

---

## Author

Built as a hands-on AWS learning project covering serverless data engineering patterns.
