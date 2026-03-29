import boto3
import json
import random
import time

# ⚠️ Change these to match your setup
STREAM_NAME = 'stock-market-stream'
REGION = 'eu-west-1'  # e.g. 'us-east-1'

client = boto3.client('firehose', region_name=REGION)

TICKERS = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'AMZN', 'META', 'NVDA']


def generate_event():
    ticker = random.choice(TICKERS)
    price = round(random.uniform(100, 3000), 2)
    change_pct = round(random.uniform(-5, 5), 2)
    return {
        'ticker': ticker,
        'price': price,
        'change_pct': change_pct,
        'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    }


if __name__ == '__main__':
    print(f"Sending stock events to Firehose stream: {STREAM_NAME}")
    print("Press Ctrl+C to stop.\n")

    count = 0
    while True:
        event = generate_event()
        client.put_record(
            DeliveryStreamName=STREAM_NAME,
            Record={'Data': json.dumps(event) + '\n'}
        )
        count += 1
        print(f"[{count}] {event['ticker']} @ ${event['price']} | change: {event['change_pct']}%")
        time.sleep(0.5)  # 2 events per second
