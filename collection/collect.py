"""Price collection for the watchlist: one run = one price snapshot.
What one run does:
  * reads data/raw/watchlist.csv (pharmacy, brand_key, url);
  * queries the three pharmacies IN PARALLEL (one thread per site),
    but requests to one site go strictly one after another with a DELAY pause;
  * writes every row at once to SQLite data/raw/prices.sqlite (table prices);
  * at the end exports the whole table to data/raw/prices_raw.csv.

"""
import os
import re
import sys
import sqlite3
import argparse
import queue
import threading
from collections import defaultdict
from datetime import datetime

import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scraper  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
URLS = os.path.join(RAW, "urls")
WATCHLIST = os.path.join(RAW, "watchlist.csv")
DB = os.path.join(RAW, "prices.sqlite")
CSV = os.path.join(RAW, "prices_raw.csv")

# 1.Watchlist

# First URL words that are not a drug name (too generic)
STOP = set("""akva alfa bebi doktor sirop sprey spirt zolotaya cink cinkovaya kyzyl
vazelin perekis ammiak gorchichniki podorozhnika salicilovy streptocidovaya
ihtiolovaya oxolinovaya teymurova glic nukleo perca alka angal trombo axon lidin
dutas kestin shalfey zvezdochka spasatel""".split())


def _slug(url):
    s = url.rstrip("/").split("/")[-1]
    return re.sub(r"^\d+-", "", s)         


def brand_key(url):
    
    s = _slug(url).split("-")[0].lower()
    for a, b in [("ts", "c"), ("ks", "x"), ("kh", "h"), ("yy", "y"), ("iy", "y")]:
        s = s.replace(a, b)
    return s


def build_watchlist():
    """Take drugs from the europharma medicine categories and find the same
    names (by the first URL word) in aurma and aptekaplus. Only names that exist
    in all three pharmacies are kept"""
    lists = {}
    for ph in ["europharma", "aurma", "aptekaplus"]:
        with open(os.path.join(URLS, f"{ph}_urls.txt"), encoding="utf-8") as f:
            lists[ph] = [l.strip() for l in f if l.strip()]
    df = pd.concat([pd.DataFrame({"pharmacy": ph, "url": u}) for ph, u in lists.items()])
    df["brand_key"] = df["url"].map(brand_key)
    df = df[(df["brand_key"].str.len() >= 4) & ~df["brand_key"].isin(STOP)]
    n_ph = df.groupby("brand_key")["pharmacy"].nunique()
    eu_keys = set(df.loc[df["pharmacy"] == "europharma", "brand_key"])
    keep = [k for k in n_ph[n_ph == 3].index if k in eu_keys]
    wl = (df[df["brand_key"].isin(keep)]
          .drop_duplicates("url")
          .sort_values(["brand_key", "pharmacy", "url"])
          [["pharmacy", "brand_key", "url"]])
    wl.to_csv(WATCHLIST, index=False, encoding="utf-8")
    print(f"watchlist: {wl['brand_key'].nunique()} названий, {len(wl)} URL")
    print(wl["pharmacy"].value_counts().to_string())
    return wl


# 2.One collection run

def current_run_id(now=None):
    now = now or datetime.now()
    return now.strftime("%Y-%m-%d") + ("_AM" if now.hour < 15 else "_PM")


def _connect():
    con = sqlite3.connect(DB, timeout=60)
    cols = ", ".join(f"{c} TEXT" for c in scraper.COLUMNS)
    con.execute(f"CREATE TABLE IF NOT EXISTS prices ({cols})")
    return con


def _done_urls(run_id):
    con = _connect()
    rows = con.execute("SELECT url FROM prices WHERE run_id=? AND error IS NULL",
                       (run_id,)).fetchall()
    con.close()
    return {r[0] for r in rows}


def _worker(pharmacy, items, run_id, out):
    """Thread for one pharmacy: only downloads pages and puts rows into the queue out.
    Threads do NOT write to the database: one main thread writes (otherwise 'database is locked')"""
    session = requests.Session()
    for key, url in items:
        row = scraper.scrape(session, pharmacy, url)
        row["run_id"] = run_id
        row["brand_key"] = key
        out.put(row)


def run_once(run_id=None, limit=None):
    """Collect prices for the whole watchlist. limit = N URLs per pharmacy for a test."""
    run_id = run_id or current_run_id()
    wl = pd.read_csv(WATCHLIST)
    done = _done_urls(run_id)
    jobs = defaultdict(list)
    for r in wl.itertuples():
        if r.url not in done:
            jobs[r.pharmacy].append((r.brand_key, r.url))
    if limit:
        jobs = {k: v[:limit] for k, v in jobs.items()}
    print(f"run_id={run_id}: уже собрано {len(done)}, осталось "
          + ", ".join(f"{k} {len(v)}" for k, v in jobs.items()), flush=True)

    start = datetime.now()
    out = queue.Queue()
    threads = [threading.Thread(target=_worker, args=(ph, items, run_id, out), daemon=True)
               for ph, items in jobs.items()]
    for t in threads:
        t.start()

    # The only SQLite writer: every row is saved and committed at once
    con = _connect()
    ph = ",".join("?" * len(scraper.COLUMNS))
    counter = defaultdict(int)
    while any(t.is_alive() for t in threads) or not out.empty():
        try:
            row = out.get(timeout=1)
        except queue.Empty:
            continue
        con.execute(f"INSERT INTO prices VALUES ({ph})",
                    [None if row[c] is None else str(row[c]) for c in scraper.COLUMNS])
        con.commit()
        p = row["pharmacy"]
        counter[p] += 1
        if row["error"]:
            counter[p + "_err"] += 1
        if counter[p] % 100 == 0:
            print(f"  {p}: {counter[p]}/{len(jobs[p])} (ошибок {counter[p + '_err']})", flush=True)
    con.close()

    export_csv()
    mins = (datetime.now() - start).seconds / 60
    print(f"готово за {mins:.1f} мин; " + ", ".join(
        f"{ph}: {counter[ph]} (ошибок {counter[ph + '_err']})" for ph in jobs))
    return run_id


def export_csv():
    con = _connect()
    df = pd.read_sql("SELECT * FROM prices", con)
    con.close()
    df.to_csv(CSV, index=False, encoding="utf-8-sig")
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="пересобрать watchlist.csv")
    ap.add_argument("--limit", type=int, default=None, help="тест: N URL на аптеку")
    ap.add_argument("--run-id", default=None)
    a = ap.parse_args()
    if a.build:
        build_watchlist()
    else:
        run_once(a.run_id, a.limit)
