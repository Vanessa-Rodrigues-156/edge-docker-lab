# cloud_app.py
from flask import Flask, request, jsonify
import time
import os
from datetime import datetime

app = Flask(__name__)
LOG = '/app/logs/cloud_log.csv'
os.makedirs('/app/logs', exist_ok=True)
if not os.path.exists(LOG):
    with open(LOG, 'w') as f:
        f.write('ts,task_type,proc_time\n')


TASK_LATENCIES_MS = {
    'realtime': {'network': 25, 'compute': 15},
    'reporting': {'network': 35, 'compute': 25},
    'feature-engineering': {'network': 40, 'compute': 35},
    'ml-training': {'network': 55, 'compute': 60},
}


def _simulate(task_type: str) -> float:
    budget = TASK_LATENCIES_MS.get(task_type, TASK_LATENCIES_MS['reporting'])
    total = (budget['network'] + budget['compute']) / 1000.0
    time.sleep(total)
    return total


def _record(task_type: str, duration: float) -> None:
    with open(LOG, 'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{task_type},{duration}\n")


@app.route('/process', methods=['POST'])
def process():
    payload = request.get_json(silent=True) or {}
    task_type = payload.get('task_type', 'reporting')
    duration = _simulate(task_type)
    _record(task_type, duration)
    return jsonify({'status': 'cloud_ok', 'task_type': task_type, 'latency': duration})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)