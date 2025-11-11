# besteffort_app.py
from flask import Flask, jsonify
import time, math, os
from datetime import datetime

app = Flask(__name__)
LOG = '/app/logs/best_log.csv'
if not os.path.exists('/app/logs'):
    os.makedirs('/app/logs')
if not os.path.exists(LOG):
    with open(LOG,'w') as f:
        f.write('ts,proc_time,iterations\n')

@app.route('/start-batch', methods=['POST'])
def batch():
    # CPU heavy task simulating background processing
    n = 200000
    t0 = time.time()
    s = 0.0
    for i in range(1, n):
        s += math.sqrt(i)
    t1 = time.time()
    with open(LOG,'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{t1-t0},{n}\n")
    return jsonify({'status':'done','time': t1-t0})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)