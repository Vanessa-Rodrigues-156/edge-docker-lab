import pandas as pd
import matplotlib.pyplot as plt

s = pd.read_csv('logs/supervisor_log.csv')
# compute ms
s['latency_ms'] = s['latency_sec'].replace(-1, float('nan')) * 1000

print('Summary by decision:')
print(s.groupby('decision')['latency_ms'].describe())

# compute p50/p95/p99
for d in s['decision'].unique():
    arr = s[s['decision']==d]['latency_ms'].dropna()
    if len(arr):
        print(d, 'p50', arr.quantile(0.5), 'p95', arr.quantile(0.95), 'p99', arr.quantile(0.99))

plt.figure()
s.boxplot(column='latency_ms', by='decision')
plt.title('Latency by Decision (ms)')
plt.suptitle('')
plt.ylabel('Latency (ms)')
plt.savefig('logs/latency_box.png')
print('Saved logs/latency_box.png')