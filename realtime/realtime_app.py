# realtime_app.py
from flask import Flask, request, jsonify
import time, os
from datetime import datetime

app = Flask(__name__)
LOG = '/app/logs/realtime_log.csv'
if not os.path.exists('/app/logs'):
    os.makedirs('/app/logs')
if not os.path.exists(LOG):
    with open(LOG,'w') as f:
        f.write('ts,proc_time,work_ms\n')

@app.route('/process', methods=['POST'])
def process():
    t0 = time.time()
    # simulate latency-sensitive processing (busy loop ~5 ms)
    work_ms = 5
    end = t0 + work_ms/1000.0
    while time.time() < end:
        pass
    t1 = time.time()
    with open(LOG,'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{t1-t0},{work_ms}\n")
    return jsonify({'status':'ok','latency': t1-t0})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)