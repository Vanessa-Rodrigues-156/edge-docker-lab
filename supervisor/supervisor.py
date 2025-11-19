# supervisor.py
# Sends payloads to realtime or cloud depending on CPU load on its host container
import requests
import time
import psutil
import os
from datetime import datetime

LOG = "/app/logs/supervisor_log.csv"
REALTIME = "http://realtime:5000/process"
CLOUD = "http://cloud:5001/process"


ITERATIONS = 200 #limit cause infinite loop me nahi jana chahiye.
OFFLOAD_THRESHOLD = 70.0  # percent CPU  for offload threshold
SLEEP_BETWEEN = 0.2  # seconds

os.makedirs('/app/logs', exist_ok=True)
if not os.path.exists(LOG):
    with open(LOG,'w') as f:
        f.write('ts,cpu_percent,decision,latency_sec,dest,payload_size\n')

for i in range(1, ITERATIONS+1):
    cpu = psutil.cpu_percent(interval=0.5)
    payload = {
        'id': i,
        'timestamp': time.time(),
        'data': 'x'*1000
    }

    try:
        if cpu > OFFLOAD_THRESHOLD:
            t0 = time.time()
            r = requests.post(CLOUD, json=payload, timeout=10)
            lat = time.time() - t0
            decision = 'offload'
            dest = 'cloud'
        else:
            t0 = time.time()
            r = requests.post(REALTIME, json=payload, timeout=5)
            lat = time.time() - t0
            decision = 'local'
            dest = 'realtime'
    except Exception as e:
        # record failure with large latency marker
        lat = -1
        decision = 'error'
        dest = 'none'

    with open(LOG,'a') as f:
        f.write(f"{datetime.utcnow().isoformat()},{cpu},{decision},{lat},{dest},{len(payload['data'])}\n")

    time.sleep(SLEEP_BETWEEN)

print('Supervisor finished')