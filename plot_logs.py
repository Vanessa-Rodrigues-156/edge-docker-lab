from pathlib import Path
import csv
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / 'logs'
SUPERVISOR_LOG = LOG_DIR / 'supervisor_log.csv'

NEW_COLUMNS = ['ts', 'iteration', 'task', 'priority', 'cpu_percent', 'decision',
               'latency_sec', 'dest', 'payload_size', 'task_type']
LEGACY_COLUMNS = ['ts', 'cpu_percent', 'decision', 'latency_sec', 'dest', 'payload_size']


def _rename_payload_column(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize payload column name even if the CSV header lost a newline."""
    if 'payload_size' in df.columns:
        return df
    payload_like = [c for c in df.columns if c.startswith('payload_size')]
    if payload_like:
        df = df.rename(columns={payload_like[0]: 'payload_size'})
    return df


def _load_rows(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open() as fh:
        reader = csv.reader(fh)
        for raw in reader:
            if not raw:
                continue
            if raw[0].startswith('ts'):
                # Header row (possibly glued to the first sample). Skip, real rows follow.
                continue
            if len(raw) >= len(NEW_COLUMNS):
                row = dict(zip(NEW_COLUMNS, raw[:len(NEW_COLUMNS)]))
            elif len(raw) >= len(LEGACY_COLUMNS):
                legacy = dict(zip(LEGACY_COLUMNS, raw[:len(LEGACY_COLUMNS)]))
                row = {
                    'ts': legacy['ts'],
                    'iteration': None,
                    'task': 'legacy',
                    'priority': 'legacy',
                    'cpu_percent': legacy['cpu_percent'],
                    'decision': legacy['decision'],
                    'latency_sec': legacy['latency_sec'],
                    'dest': legacy['dest'],
                    'payload_size': legacy.get('payload_size'),
                    'task_type': 'legacy',
                }
            else:
                continue
            rows.append(row)
    return rows


def load_supervisor_log(path: Path) -> pd.DataFrame:
    rows = _load_rows(path)
    if not rows:
        return pd.DataFrame(columns=NEW_COLUMNS)
    data = pd.DataFrame(rows)
    data = _rename_payload_column(data)
    data['ts'] = pd.to_datetime(data['ts'], errors='coerce')
    data['iteration'] = pd.to_numeric(data.get('iteration'), errors='coerce')
    latency_sec = pd.to_numeric(data['latency_sec'], errors='coerce')
    data['latency_ms'] = latency_sec.replace(-1, pd.NA) * 1000
    data['cpu_percent'] = pd.to_numeric(data['cpu_percent'], errors='coerce')
    if 'decision' in data:
        data['decision'] = data['decision'].astype('category')
    if 'task' in data:
        data['task'] = data['task'].astype('category')
    if 'priority' in data:
        data['priority'] = data['priority'].astype('category')
    return data.dropna(subset=['ts'])


def print_summary(df: pd.DataFrame) -> None:
    if df.empty:
        print('No supervisor samples to summarize.')
        return
    summary = df.groupby('decision', observed=True)['latency_ms'].agg(
        samples='count',
        mean_ms='mean',
        median_ms='median',
        p95_ms=lambda x: x.quantile(0.95),
        p99_ms=lambda x: x.quantile(0.99)
    ).round(2)
    print('\nSummary by decision (ms):')
    print(summary)
    if 'task' in df.columns:
        task_summary = df.groupby(['task', 'decision'], observed=True)['latency_ms'].agg(
            samples='count',
            mean_ms='mean'
        ).round(2)
        offload_ratio = df.groupby('task', observed=True)['decision'].apply(lambda s: (s == 'offload').mean()).round(2)
        print('\nPer-task decision breakdown:')
        print(task_summary)
        print('\nOffload ratio by task:')
        print(offload_ratio)


def plot_box(df: pd.DataFrame, output: Path) -> None:
    if df.empty:
        return
    plt.figure(figsize=(6, 4))
    df.boxplot(column='latency_ms', by='decision')
    plt.title('Latency by Decision (ms)')
    plt.suptitle('')
    plt.ylabel('Latency (ms)')
    plt.tight_layout()
    plt.savefig(output)
    plt.close()
    print(f'Saved {output}')


def plot_multiview(df: pd.DataFrame, output: Path) -> None:
    if df.empty:
        return
    df = df.sort_values('ts')
    decisions = df['decision'].dropna().unique()
    colors = plt.cm.tab10.colors
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))

    # Latency over time with rolling median per decision for stability
    ax = axes[0, 0]
    for idx, decision in enumerate(decisions):
        grp = df[df['decision'] == decision]
        color = colors[idx % len(colors)]
        ax.plot(grp['ts'], grp['latency_ms'], '.', alpha=0.4, color=color, label=f'{decision} samples')
        rolling = grp['latency_ms'].rolling(window=10, min_periods=1).median()
        ax.plot(grp['ts'], rolling, color=color, linewidth=2, label=f'{decision} rolling p50')
    ax.set_title('Latency Over Time')
    ax.set_ylabel('Latency (ms)')
    ax.legend(fontsize=8)

    # CPU vs Latency scatter
    ax = axes[0, 1]
    scatter = ax.scatter(df['cpu_percent'], df['latency_ms'], c=pd.Categorical(df['decision']).codes,
                         cmap='tab10', alpha=0.6)
    ax.set_title('CPU load vs Latency')
    ax.set_xlabel('CPU (%)')
    ax.set_ylabel('Latency (ms)')

    # Decision distribution and mean latency
    ax = axes[1, 0]
    stats = df.groupby('decision', observed=True)['latency_ms'].agg(['count', 'mean']).sort_values('mean')
    bars = ax.bar(stats.index.astype(str), stats['count'], color='steelblue')
    ax.set_ylabel('Samples')
    ax.set_title('Decision volume and mean latency')
    ax.tick_params(axis='x', rotation=20)
    ax2 = ax.twinx()
    ax2.plot(stats.index.astype(str), stats['mean'], color='orange', marker='o')
    ax2.set_ylabel('Mean latency (ms)')

    # Latency distribution per decision
    ax = axes[1, 1]
    if 'task' in df.columns:
        for idx, task in enumerate(df['task'].dropna().unique()):
            grp = df[df['task'] == task]
            color = colors[idx % len(colors)]
            ax.hist(grp['latency_ms'].dropna(), bins=20, alpha=0.4, color=color, label=str(task))
        ax.set_title('Latency distribution by task')
    else:
        for idx, decision in enumerate(decisions):
            grp = df[df['decision'] == decision]
            color = colors[idx % len(colors)]
            ax.hist(grp['latency_ms'].dropna(), bins=20, alpha=0.4, color=color, label=str(decision))
        ax.set_title('Latency distribution')
    ax.set_xlabel('Latency (ms)')
    ax.set_ylabel('Samples')
    ax.legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)
    print(f'Saved {output}')


def main() -> None:
    if not SUPERVISOR_LOG.exists():
        raise SystemExit(f'Could not find {SUPERVISOR_LOG}')

    df = load_supervisor_log(SUPERVISOR_LOG)
    print_summary(df)
    plot_box(df, LOG_DIR / 'latency_box.png')
    plot_multiview(df, LOG_DIR / 'supervisor_summary.png')


if __name__ == '__main__':
    main()