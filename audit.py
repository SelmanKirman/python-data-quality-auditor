"""Reproducible data-quality report for business transaction CSVs.

Usage:
    python audit.py --input data/sample_orders.csv --output output
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REQUIRED = ['order_id', 'order_date', 'customer', 'region', 'category', 'quantity', 'unit_price', 'total_amount', 'status']
VALID_STATUSES = {'completed', 'pending', 'cancelled', 'refunded'}


def analyze(source: Path, destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(source, dtype=str, keep_default_na=False)
    missing_columns = sorted(set(REQUIRED) - set(raw.columns))
    if missing_columns:
        raise ValueError(f'Missing required columns: {", ".join(missing_columns)}')
    frame = raw[REQUIRED].copy()
    reasons = {i: [] for i in frame.index}

    def flag(mask, message):
        for i in frame.index[mask]:
            reasons[i].append(message)

    for col in ['order_id', 'order_date', 'customer', 'region', 'category', 'quantity', 'unit_price', 'total_amount', 'status']:
        flag(frame[col].str.strip().eq(''), f'Missing {col}')

    ids = frame['order_id'].str.strip()
    flag(ids.ne('') & ids.duplicated(keep=False), 'Duplicate order ID')

    dates = pd.to_datetime(frame['order_date'], format='%Y-%m-%d', errors='coerce')
    flag(frame['order_date'].str.strip().ne('') & dates.isna(), 'Invalid date')

    status = frame['status'].str.strip().str.lower()
    flag(status.ne('') & ~status.isin(VALID_STATUSES), 'Invalid status')

    quantity = pd.to_numeric(frame['quantity'], errors='coerce')
    unit_price = pd.to_numeric(frame['unit_price'], errors='coerce')
    amount = pd.to_numeric(frame['total_amount'], errors='coerce')
    for col, values in [('quantity', quantity), ('unit_price', unit_price), ('total_amount', amount)]:
        flag(frame[col].str.strip().ne('') & values.isna(), f'Invalid number: {col}')
    flag(quantity.notna() & quantity.le(0), 'Quantity must be positive')
    flag(unit_price.notna() & unit_price.lt(0), 'Unit price cannot be negative')
    flag(amount.notna() & amount.lt(0), 'Total amount cannot be negative')

    valid_values = quantity.gt(0) & unit_price.ge(0) & amount.ge(0)
    mismatch = valid_values & (quantity * unit_price - amount).abs().gt(0.02)
    flag(mismatch, 'Total does not match quantity × unit price')

    # Anomalies are informational flags based on positive, completed order amounts.
    positive_completed = amount.loc[status.eq('completed') & amount.gt(0)]
    if len(positive_completed) >= 8:
        q1, q3 = np.percentile(positive_completed, [25, 75])
        upper = q3 + 3 * (q3 - q1)
        flag(status.eq('completed') & amount.gt(upper), 'Unusually high amount (3×IQR)')
    else:
        upper = None

    issues = frame.copy()
    issues.insert(0, 'source_row', issues.index + 2)
    issues['issues'] = ['; '.join(reasons[i]) for i in frame.index]
    exceptions = issues[issues['issues'].ne('')]
    exceptions.to_csv(destination / 'flagged_rows.csv', index=False)

    issue_counts = {}
    for msgs in reasons.values():
        for msg in msgs:
            issue_counts[msg] = issue_counts.get(msg, 0) + 1
    issue_counts = dict(sorted(issue_counts.items(), key=lambda p: (-p[1], p[0])))

    clean = pd.Series([not msgs for msgs in reasons.values()], index=frame.index)
    clean_completed = clean & status.eq('completed')
    clean_amounts = amount.loc[clean_completed]
    summary = {
        'source_file': source.name,
        'rows_checked': int(len(frame)),
        'rows_with_issues': int((~clean).sum()),
        'rows_passing_all_checks': int(clean.sum()),
        'pass_rate_percent': round(100 * clean.mean(), 1) if len(frame) else 0,
        'issue_counts': issue_counts,
        'completed_order_revenue_clean_eur': round(float(clean_amounts.sum()), 2),
        'completed_orders_clean': int(clean_completed.sum()),
        'high_amount_threshold_eur': round(float(upper), 2) if upper is not None else None,
        'status_counts_raw': {str(k): int(v) for k, v in status.value_counts().items()},
    }
    (destination / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')

    categories = list(issue_counts)[:8] or ['No issues found']
    values = [issue_counts[k] for k in categories] if issue_counts else [0]
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.barh(categories[::-1], values[::-1], color='#2972a3')
    ax.set_xlabel('Flag occurrences')
    ax.set_title('Data Quality Checks — Issues by Type', loc='left', fontweight='bold', fontsize=15)
    ax.grid(axis='x', alpha=.18)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(destination / 'quality_issues.png', dpi=180, bbox_inches='tight')
    plt.close(fig)

    make_report(summary, exceptions, destination)
    return summary


def make_report(summary: dict, exceptions: pd.DataFrame, destination: Path) -> None:
    metrics = [
        ('Rows analyzed', summary['rows_checked']),
        ('Rows requiring review', summary['rows_with_issues']),
        ('Pass rate', str(summary['pass_rate_percent']) + '%'),
        ('Validated completed revenue', '€' + format(summary['completed_order_revenue_clean_eur'], ',.2f')),
    ]
    cards = ''.join(f'<div class="metric"><small>{html.escape(label)}</small><strong>{html.escape(str(value))}</strong></div>' for label, value in metrics)
    rows = ''.join('<tr><td>' + html.escape(str(row.source_row)) + '</td><td>' + html.escape(str(row.order_id)) + '</td><td>' + html.escape(str(row.customer)) + '</td><td>' + html.escape(str(row.issues)) + '</td></tr>' for row in exceptions[['source_row', 'order_id', 'customer', 'issues']].head(100).itertuples(index=False))
    data = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Order Data Quality Report</title><style>
:root{{--ink:#152237;--muted:#607085;--brand:#2563a6;--canvas:#f3f6fa;--line:#e1e8f0}}*{{box-sizing:border-box}}body{{margin:0;background:var(--canvas);font:15px/1.6 system-ui,Arial,sans-serif;color:var(--ink)}}main{{max-width:1120px;margin:0 auto;padding:52px 25px}}header{{background:#172c48;color:white;padding:38px;border-radius:20px}}h1{{font-size:35px;margin:4px 0 8px;line-height:1.15}}header p{{color:#c8d7e8;margin:0}}.eyebrow{{letter-spacing:2px;text-transform:uppercase;font-size:12px;color:#90bff0;font-weight:800}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0}}.metric,.panel{{background:white;border:1px solid var(--line);border-radius:16px;padding:22px}}.metric small{{display:block;color:var(--muted)}}.metric strong{{display:block;font-size:29px;letter-spacing:-.7px;margin-top:8px}}.panel{{margin-top:19px}}h2{{margin:0 0 8px;font-size:21px}}.muted{{color:var(--muted)}}.chart{{width:100%;max-width:900px;display:block;margin:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:11px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}}th{{background:#f5f8fc}}.scroller{{overflow:auto;max-height:430px}}footer{{font-size:12px;color:var(--muted);padding:22px 0}}@media(max-width:780px){{.metrics{{grid-template-columns:repeat(2,1fr)}}h1{{font-size:27px}}main{{padding:15px}}header{{padding:24px}}}}@media(max-width:480px){{.metrics{{grid-template-columns:1fr}}}}
</style></head><body><main><header><div class="eyebrow">Python · Pandas · NumPy · Automated QA</div><h1>Data Quality Audit</h1><p>Transaction dataset review • reproducible checks and export-ready exceptions</p></header><section class="metrics">{cards}</section><section class="panel"><h2>Issue breakdown</h2><p class="muted">A single record can have multiple flags. Counts are not unique records.</p><img class="chart" src="quality_issues.png" alt="Bar chart showing the number of flags by issue type"></section><section class="panel"><h2>Records requiring review</h2><p class="muted">Showing up to 100 flagged rows. See flagged_rows.csv for the complete results.</p><div class="scroller"><table><thead><tr><th>CSV row</th><th>Order ID</th><th>Customer</th><th>Issue(s)</th></tr></thead><tbody>{rows}</tbody></table></div></section><footer>Portfolio demonstration using synthetic sample data. Rules are examples and should be adapted to a real client's schema and business process. Reports do not modify the source CSV.</footer></main></body></html>'''
    (destination / 'report.html').write_text(data, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Audit order CSV and generate a report')
    parser.add_argument('--input', type=Path, default=Path('data/sample_orders.csv'))
    parser.add_argument('--output', type=Path, default=Path('output'))
    args = parser.parse_args()
    try:
        result = analyze(args.input, args.output)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        parser.exit(2, f'Error: {exc}\n')
    print(json.dumps(result, indent=2))
    print(f'\nView: {args.output / "report.html"}')


if __name__ == '__main__':
    main()
