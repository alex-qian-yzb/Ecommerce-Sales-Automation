"""Offline retail replay. All inputs are fictional. Python 3.10+, standard library."""
from collections import defaultdict, Counter
from datetime import date
from pathlib import Path
from random import Random
from time import perf_counter
import csv
import json
import hashlib

HERE = Path(__file__).resolve().parent
CHANNELS = ("Tmall", "Douyin", "JD")
ALIAS = {"tmall": "Tmall", "tm": "Tmall", "dy": "Douyin", "douyin": "Douyin",
         "jd": "JD", "jd.com": "JD"}
CATEGORIES = ("Tees", "Trousers", "Sun jackets", "Shorts", "Leggings", "Caps")
PRICES = (119, 239, 329, 149, 199, 89)
MONTH = "2026-05"
STYLES = {f"ST-{100+3*i+j}": (name, PRICES[i]+20*j)
          for i, name in enumerate(CATEGORIES) for j in range(3)}


def generate():
    """Create one daily aggregate per channel and style, then inject input faults."""
    rng = Random(711)
    records = []
    for day in range(1, 32):
        for c, platform in enumerate(CHANNELS):
            for index, (style, (category, price)) in enumerate(STYLES.items()):
                code = ([" TM ", "Tmall"], ["dy", "DOUYIN "], ["JD.com", "jd"])[c][day % 2]
                ticket = f"D{day:02}-{platform}-{style}"
                weekday = date(2026, 5, day).weekday()
                base = (40, 31, 23)[c] * (1.3, .9, .55)[index % 3]
                trend = (1 + day/120) * (1.15 if weekday >= 5 else 1)
                focus = (1.65 if index//3 == (c*2) else 1)
                event = 2.6 if (c, day, category) == (1, 31, "Shorts") else 1
                units = round(base*trend*focus*event*rng.uniform(.73, 1.27))
                row = dict(ticket=ticket, day=f"{MONTH}-{day:02}", store=code, style=style,
                           units=units, price=price, revision=1)
                records.append(row)
                if day == 25 and c == 1:
                    records.append(dict(row, units=units-2, revision=2))
    records.extend([dict(r) for r in records[:12]])
    records.extend([dict(records[0], ticket="BAD-1", store="Unmapped"),
                    dict(records[1], ticket="BAD-2", units="n/a"),
                    dict(records[2], ticket="BAD-3", style="Unknown")])
    rng.shuffle(records)
    return records


def clean(records):
    latest, errors, seen = {}, Counter(), {}
    for raw in records:
        channel = ALIAS.get(raw["store"].strip().lower())
        if not channel:
            errors["unknown_channel"] += 1
            continue
        if raw["style"] not in STYLES:
            errors["unknown_style"] += 1
            continue
        try:
            day = date.fromisoformat(raw["day"]).isoformat()
            if day[:7] != MONTH:
                raise ValueError
            qty, price, rev = (int(raw[k]) for k in ("units", "price", "revision"))
            if qty < 0 or price < 1 or rev < 1:
                raise ValueError
        except (ValueError, TypeError):
            errors["invalid_values"] += 1
            continue
        key = raw["ticket"]
        row = (day, channel, raw["style"], qty, price*qty)
        if (key, rev) in seen:
            if seen[key, rev] != row:
                raise ValueError("Conflicting equal revisions")
            errors["duplicates"] += 1
            continue
        seen[key, rev] = row
        if key in latest:
            errors["superseded"] += 1
            if latest[key][0] > rev:
                continue
        latest[key] = rev, row
    return sorted(rec[1] for rec in latest.values()), dict(sorted(errors.items()))


def stock_sources():
    """Independent extracts for stores, warehouse and inbound deliveries."""
    rng = Random(984)
    stores = {s: rng.randint(210, 890) for s in STYLES}
    warehouse = {s: rng.randint(120, 720) for s in STYLES}
    inbound = {s: rng.randint(0, 310) for s in STYLES}
    return stores, warehouse, inbound


def reconcile(rows, inputs):
    stores, wh, inbound = inputs
    if any(set(d) != set(STYLES) for d in inputs):
        raise ValueError("Inventory extract has missing or unknown styles")
    if any(q < 0 for d in inputs for q in d.values()):
        raise ValueError("Negative stock")
    latest = Counter()
    for day, channel, style, units, amount in rows:
        if day >= MONTH+"-25":
            latest[style] += units
    stock = []
    for s in STYLES:
        available = stores[s] + wh[s]
        cover = round(7*available/latest[s], 2) if latest[s] else None
        stock.append([s, stores[s], wh[s], available, inbound[s], latest[s], cover])
    if sum(r[3] for r in stock) != sum(stores.values()) + sum(wh.values()):
        raise ValueError("Stock discrepancy")
    return stock


def rollup(rows):
    days = defaultdict(Counter)
    weeks = {w: Counter() for w in range(19, 23)}
    seen = set()
    for day, channel, style, units, amount in rows:
        if (day, channel, style) in seen:
            raise ValueError("Ambiguous daily grain")
        seen.add((day, channel, style))
        days[day][channel] += amount
        week = date.fromisoformat(day).isocalendar().week
        if week in weeks:
            weeks[week][channel] += amount
    daily = [[d, *[days[d][c] for c in CHANNELS]] for d in sorted(days)]
    weekly = [[f"2026-W{w}", *[v[c] for c in CHANNELS]] for w, v in weeks.items()]
    return daily, weekly


def save_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def run(folder):
    folder.mkdir(exist_ok=True, parents=True)
    raw = generate()
    rows, issues = clean(raw)
    daily, weekly = rollup(rows)
    stock = reconcile(rows, stock_sources())
    if len(rows) != len(STYLES)*31*len(CHANNELS):
        raise ValueError("Missing daily observations")
    amount = sum(r[-1] for r in rows)
    delta = amount - sum(sum(row[1:]) for row in daily)
    window_delta = sum(r[-1] for r in rows if r[0] >= MONTH+"-04") - sum(sum(r[1:]) for r in weekly)
    if delta or window_delta or len(rows)+sum(issues.values()) != len(raw):
        raise ValueError("Unbalanced batch")
    save_csv(folder/"sales.csv", ["date","channel","style","units","sales_cny"], rows)
    save_csv(folder/"daily.csv", ["date", *CHANNELS], daily)
    save_csv(folder/"weeks.csv", ["iso_week", *CHANNELS], weekly)
    save_csv(folder/"inventory.csv", ["style","store","warehouse","available","inbound",
                                     "units_last_7_days","days_cover"], stock)
    audit = dict(synthetic=True, received=len(raw), accepted=len(rows), exceptions=issues,
                 sales_cny=amount, daily_difference=delta, weekly_difference=window_delta,
                 units_on_hand=sum(r[3] for r in stock), inbound=sum(r[4] for r in stock),
                 below_7_days=sum(1 for r in stock if r[-1] is not None and r[-1] < 7))
    (folder/"audit.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
    # Array positions follow sales.csv and inventory.csv. Only generated records enter this file.
    payload = dict(channels=CHANNELS, styles=STYLES, rows=rows, stock=stock, audit=audit)
    snapshot = "const RETAIL=" + json.dumps(payload,separators=(",",":")) + ";\n"
    (folder/"snapshot.js").write_text(snapshot,encoding="utf-8")
    return audit


if __name__ == "__main__":
    start = perf_counter()
    audit = run(HERE/"sample")
    print(json.dumps(audit, indent=2))
    print("Elapsed seconds", round(perf_counter()-start, 3))
    print("Snapshot SHA-256", hashlib.sha256((HERE/"sample/snapshot.js").read_bytes()).hexdigest())
