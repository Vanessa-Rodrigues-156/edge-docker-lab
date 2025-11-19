# supervisor.py
# Sends multiple task types and decides which ones to offload based on CPU load/priority.
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import os
from datetime import datetime
import time
import psutil
import requests

LOG = "/app/logs/supervisor_log.csv"
REALTIME = "http://realtime:5000/process"
BESTEFFORT = "http://besteffort:5002/process"
CLOUD = "http://cloud:5001/process"


ITERATIONS = int(os.getenv('SUP_ITERATIONS', '120'))
CPU_SAMPLE_INTERVAL = float(os.getenv('SUP_CPU_INTERVAL', '0.2'))
SLEEP_BETWEEN = float(os.getenv('SUP_SLEEP', '0.1'))


@dataclass(frozen=True)
class TaskProfile:
    name: str
    priority: str
    task_type: str
    payload_size: int
    local_url: str
    cloud_url: str
    timeout: float
    offload_threshold: float | None  # None means never offload


TASKS = [
    TaskProfile(
        name='control-loop',
        priority='critical',
        task_type='realtime',
        payload_size=500,
        local_url=REALTIME,
        cloud_url=CLOUD,
        timeout=5,
        offload_threshold=None,
    ),
    TaskProfile(
        name='reporting',
        priority='low',
        task_type='reporting',
        payload_size=5_000,
        local_url=BESTEFFORT,
        cloud_url=CLOUD,
        timeout=25,
        offload_threshold=55.0,
    ),
    TaskProfile(
        name='ml-training',
        priority='background',
        task_type='ml-training',
        payload_size=10_000,
        local_url=BESTEFFORT,
        cloud_url=CLOUD,
        timeout=40,
        offload_threshold=65.0,
    ),
]


os.makedirs('/app/logs', exist_ok=True)
if not os.path.exists(LOG):
    with open(LOG, 'w') as f:
        f.write('ts,iteration,task,priority,cpu_percent,decision,latency_sec,dest,payload_size,task_type\n')


def _choose_destination(task: TaskProfile, cpu_percent: float) -> tuple[str, str]:
    if task.offload_threshold is None:
        return task.local_url, 'local'
    if cpu_percent >= task.offload_threshold:
        return task.cloud_url, 'offload'
    return task.local_url, 'local'


def _build_payload(iteration: int, task: TaskProfile) -> dict:
    return {
        'iteration': iteration,
        'task_name': task.name,
        'task_type': task.task_type,
        'priority': task.priority,
        'payload': 'x' * task.payload_size,
        'timestamp': time.time(),
    }


def _execute(iteration: int, task: TaskProfile, cpu_percent: float) -> dict:
    payload = _build_payload(iteration, task)
    url, decision = _choose_destination(task, cpu_percent)
    t0 = time.time()
    dest_label = 'cloud' if decision == 'offload' else 'local'
    try:
        resp = requests.post(url, json=payload, timeout=task.timeout)
        resp.raise_for_status()
        latency = time.time() - t0
        status = 'ok'
    except Exception:
        latency = -1
        status = 'error'
        dest_label = 'error'
    return {
        'task': task,
        'decision': decision if status == 'ok' else 'error',
        'latency': latency,
        'dest': dest_label,
        'payload_size': task.payload_size,
    }


def _log(sample: dict, iteration: int, cpu_percent: float) -> None:
    line = f"{datetime.utcnow().isoformat()},{iteration},{sample['task'].name},{sample['task'].priority},{cpu_percent},"
    line += f"{sample['decision']},{sample['latency']},{sample['dest']},{sample['payload_size']},{sample['task'].task_type}\n"
    with open(LOG, 'a') as f:
        f.write(line)


def main() -> None:
    print(f"Supervisor starting for {ITERATIONS} iterations with {len(TASKS)} task types")
    with ThreadPoolExecutor(max_workers=len(TASKS)) as executor:
        for iteration in range(1, ITERATIONS + 1):
            cpu_percent = psutil.cpu_percent(interval=CPU_SAMPLE_INTERVAL)
            futures = [executor.submit(_execute, iteration, task, cpu_percent) for task in TASKS]
            for future in as_completed(futures):
                result = future.result()
                _log(result, iteration, cpu_percent)
            time.sleep(SLEEP_BETWEEN)
    print('Supervisor finished')


if __name__ == '__main__':
    main()