# cloud_app.py
from flask import Flask, request, jsonify
import time, os
from datetime import datetime

app = Flask(__name__)
LOG = '/app/logs/cloud_log.csv'
if not os.path.exists('/app/logs'):
    os.makedirs('/app/logs')
if not os.path.exists(LOG):
    with open(LOG,'w') as f:
        f.write('ts,proc_time\n')

@app.route('/process', methods=['POST'])
def process():
    # simulate remote processing + network cost (sleep 30 ms)
    t0 = time.time()
    time.sleep(0.03)
    t1 = time.time()
    with open(LOG,'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{t1-t0}\n")
    return jsonify({'status':'cloud_ok','latency': t1-t0})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)