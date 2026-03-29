import json
import boto3
import urllib.parse

s3 = boto3.client('s3')

# ⚠️ Replace with your actual processed bucket name
PROCESSED_BUCKET = 'stock-market-processed-yourname'


def lambda_handler(event, context):
    # Get the bucket and file key from the S3 event
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = urllib.parse.unquote_plus(
        event['Records'][0]['s3']['object']['key']
    )

    print(f"Processing file: s3://{bucket}/{key}")

    # Download the file from S3
    response = s3.get_object(Bucket=bucket, Key=key)
    raw_data = response['Body'].read().decode('utf-8')

    # Firehose concatenates JSON objects — split into individual records
    records = []
    for line in raw_data.strip().split('\n'):
        if line.strip():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"Skipping bad line: {line}")

    print(f"Total records received: {len(records)}")

    # Filter: only keep records where price change is >= 1%
    filtered = [
        r for r in records
        if abs(r.get('change_pct', 0)) >= 1.0
    ]

    print(f"Records after filtering: {len(filtered)}")

    if not filtered:
        print("No significant price movements. Nothing to write.")
        return {'statusCode': 200, 'body': 'No significant movements'}

    # Write filtered results to the processed bucket
    output_key = key.replace('raw/', 'processed/')
    output_body = '\n'.join(json.dumps(r) for r in filtered)

    s3.put_object(
        Bucket=PROCESSED_BUCKET,
        Key=output_key,
        Body=output_body.encode('utf-8'),
        ContentType='application/json'
    )

    print(f"Wrote {len(filtered)} records to s3://{PROCESSED_BUCKET}/{output_key}")
    return {'statusCode': 200, 'body': f'Processed {len(filtered)} records'}
