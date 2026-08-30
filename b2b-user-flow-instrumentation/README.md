# B2B User Flow Instrumentation & Mixpanel-Style Analytics

This project demonstrates how to instrument a purchase journey, reconstruct user sessions, and identify the fastest and slowest steps in the flow.

## What is included

- `app.py` - command-line entry point for the analytics summary
- `analytics.py` - core session and step analytics
- `generate_data.py` - deterministic dataset generator
- `data/events.csv` - generated Mixpanel-style event data
- `requirements.txt` - intentionally empty of third-party packages

## What the dataset shows

The generated dataset contains two process versions:

- `baseline` - average process time: `53.3` minutes
- `optimized` - average process time: `5.9` minutes

Those values are computed directly from the timestamps in `data/events.csv`.

## Run it

```bash
python3 generate_data.py
python3 app.py
```

To print JSON instead of a text summary:

```bash
python3 app.py --json
```

## How the timing is calculated

Each session starts with a `session_start` event and then records the six purchase steps in order:

1. Product Search
2. Product Details
3. Add to Cart
4. Shipping Details
5. Payment
6. Order Confirmation

The process time is the elapsed time between the start of the session and the final confirmation event. Step-level durations and click counts are calculated from the same event stream.

