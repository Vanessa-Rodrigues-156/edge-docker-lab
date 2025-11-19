# besteffort_app.py
from flask import Flask, jsonify, request
import time
import math
import os
from datetime import datetime

app = Flask(__name__)
LOG = '/app/logs/best_log.csv'
os.makedirs('/app/logs', exist_ok=True)
if not os.path.exists(LOG):
    with open(LOG, 'w') as f:
        f.write('ts,task_type,proc_time,iterations\n')


TASK_PROFILES = {
    'reporting': 200_000,
    'feature-engineering': 350_000,
    'ml-training': 500_000,
}


def _run_iterations(iterations: int) -> float:
    start = time.perf_counter()
    acc = 0.0
    for i in range(1, iterations):
        acc += math.sqrt(i)
    _ = acc  # keep optimizer honest
    return time.perf_counter() - start


def _resolve_iterations(task_type: str, override: int | None) -> int:
    if override:
        return max(1, int(override))
    return TASK_PROFILES.get(task_type, TASK_PROFILES['reporting'])


def _record(task_type: str, duration: float, iterations: int) -> None:
    with open(LOG, 'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{task_type},{duration},{iterations}\n")


@app.route('/process', methods=['POST'])
def process():
    payload = request.get_json(silent=True) or {}
    task_type = payload.get('task_type', 'reporting')
    iterations = _resolve_iterations(task_type, payload.get('iterations'))
    duration = _run_iterations(iterations)
    _record(task_type, duration, iterations)
    return jsonify({'status': 'local_ok', 'task_type': task_type, 'iterations': iterations, 'latency': duration})


@app.route('/start-batch', methods=['POST'])
def start_batch():
    # Keep backward compatibility with earlier supervisor versions.
    duration = _run_iterations(TASK_PROFILES['reporting'])
    _record('reporting', duration, TASK_PROFILES['reporting'])
    return jsonify({'status': 'done', 'time': duration})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)