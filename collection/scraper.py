"""Парсеры страниц товаров трёх онлайн-аптек: aptekaplus.kz, aurma.kz, europharma.kz.

Каждый парсер берёт URL товара и возвращает словарь (одна строка будущей таблицы).
Все словари имеют одинаковые ключи (COLUMNS), поэтому их легко сложить в DataFrame.
Если страница не разобралась, строка всё равно возвращается, но с заполненным error.
"""
import re
import json
import time
from datetime import datetime

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "INF304-student-project (SDU)"}
DELAY = 1          # секунд между запросами к ОДНОМУ сайту (правило курса: не меньше 1 с)
TIMEOUT = 20
RETRIES = 2        # сколько раз повторить запрос при сетевой ошибке или 5xx

COLUMNS = ["run_id", "scraped_at", "pharmacy", "brand_key", "url", "http_status",
           "name", "price", "currency", "availability", "active_substance",
           "form_dosage", "brand", "manufacturer", "country", "category",
           "sku", "gtin", "city", "error"]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _row(pharmacy, url, **kw):
    """Пустая строка со всеми колонками + то, что передали."""
    r = {c: None for c in COLUMNS}
    r.update(pharmacy=pharmacy, url=url, scraped_at=_now())
    r.update(kw)
    return r


def get(session, url):
    """GET с паузой и повтором. Пауза идёт после КАЖДОГО запроса."""
    last_exc = None
    for attempt in range(RETRIES + 1):
        try:
            r = session.get(url, headers=HEADERS, timeout=TIMEOUT)
            time.sleep(DELAY)
            if r.status_code >= 500 and attempt < RETRIES:
                time.sleep(5)
                continue
            return r
        except requests.RequestException as e:
            last_exc = e
            time.sleep(DELAY + 5)
    raise last_exc


def _product_ld(soup):
    """Ищет блок <script type="application/ld+json"> с @type = Product."""
    for t in soup.find_all("script", type="application/ld+json"):
        try:
            # strict=False: в описаниях бывают "сырые" переносы строк и табы
            d = json.loads(t.string or t.get_text() or "", strict=False)
        except Exception:
            continue
        cands = d if isinstance(d, list) else [d]
        if isinstance(d, dict) and isinstance(d.get("@graph"), list):
            cands = d["@graph"]
        for x in cands:
            if isinstance(x, dict) and x.get("@type") in ("Product", ["Product"]):
                return x
    return None


def _diag(r, soup):
    """Короткая подсказка для ошибки: куда реально привёл запрос и что за страница."""
    title = soup.title.get_text(strip=True)[:60] if soup.title else None
    n_ld = len(soup.find_all("script", type="application/ld+json"))
    return f"final_url={r.url} | title={title} | ld_json_blocks={n_ld}"


def _offer(d):
    o = d.get("offers") or {}
    return o[0] if isinstance(o, list) and o else o


def _name_of(x):
    """brand / manufacturer бывают строкой или словарём {"name": ...}."""
    if isinstance(x, dict):
        x = x.get("name")
    return x.strip() if isinstance(x, str) else x


def parse_aptekaplus(session, url):
    r = get(session, url)
    if r.status_code != 200:
        return _row("aptekaplus", url, http_status=r.status_code, error=f"http {r.status_code}")
    soup = BeautifulSoup(r.text, "html.parser")
    d = _product_ld(soup)
    if d is None:
        return _row("aptekaplus", url, http_status=r.status_code, error="no ld+json")
    o = _offer(d)
    text = soup.get_text(" ", strip=True)
    m = re.search(r"Действующее вещество:\s*(.+?)\s+Артикул:\s*(\d+)", text)
    return _row("aptekaplus", url, http_status=r.status_code,
                name=_name_of(d.get("name")),
                price=o.get("price"), currency=o.get("priceCurrency"),
                availability=o.get("availability"),
                active_substance=m.group(1) if m else None,
                brand=_name_of(d.get("brand")),
                sku=(m.group(2) if m else d.get("sku")),
                city="Алматы")


def parse_aurma(session, url):
    # URL без префикса города = Алматы (с /astana, /taraz цены другие)
    r = get(session, url)
    if r.status_code != 200:
        return _row("aurma", url, http_status=r.status_code, error=f"http {r.status_code}")
    soup = BeautifulSoup(r.text, "html.parser")
    d = _product_ld(soup)
    if d is None:
        # Страница есть, но без блока Product (обычно товара нет в наличии):
        # сохраняем название из h1, цену оставляем пустой.
        h1 = soup.h1.get_text(strip=True) if soup.h1 else None
        return _row("aurma", url, http_status=r.status_code, name=h1,
                    availability="no product block", city="Алматы",
                    error=None if h1 else "no ld+json | " + _diag(r, soup))
    o = _offer(d)
    return _row("aurma", url, http_status=r.status_code,
                name=_name_of(d.get("name")),
                price=o.get("price"), currency=o.get("priceCurrency"),
                availability=o.get("availability"),
                brand=_name_of(d.get("brand")),
                manufacturer=_name_of(d.get("manufacturer")),
                country=_name_of(d.get("countryOfOrigin")),
                category=d.get("category"), gtin=d.get("gtin"),
                sku=d.get("sku"), city="Алматы")


def parse_europharma(session, url):
    r = get(session, url)
    if r.status_code != 200:
        return _row("europharma", url, http_status=r.status_code, error=f"http {r.status_code}")
    soup = BeautifulSoup(r.text, "html.parser")
    t = soup.select_one("h1.product__title")
    p = soup.select_one(".product__price-value")
    if t is None:
        return _row("europharma", url, http_status=r.status_code, error="no title")
    text = soup.get_text(" ", strip=True)
    a = re.search(r"Международное непатентованное название\s+(.+?)\s+Лекарственная форма", text)
    b = re.search(r"Лекарственная форма, дозировка\s+(.+?)\s+Фармакотерапевтическая", text)
    c = soup.select_one(".current-city__name")
    digits = re.sub(r"\D", "", p.get_text()) if p else ""
    return _row("europharma", url, http_status=r.status_code,
                name=t.get_text(strip=True),
                price=int(digits) if digits else None, currency="KZT",
                # нет блока цены = обычно товара нет в наличии
                availability=None if p else "no price block",
                active_substance=a.group(1) if a else None,
                form_dosage=b.group(1) if b else None,
                city=c.get_text(strip=True).replace("Ваш город:", "").strip() if c else None)


PARSERS = {"aptekaplus": parse_aptekaplus,
           "aurma": parse_aurma,
           "europharma": parse_europharma}


def scrape(session, pharmacy, url):
    """Никогда не падает: при любой ошибке возвращает строку с error."""
    try:
        return PARSERS[pharmacy](session, url)
    except Exception as e:
        return _row(pharmacy, url, error=f"{type(e).__name__}: {e}"[:300])
