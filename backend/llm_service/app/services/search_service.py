from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus
from urllib.parse import urlparse
from urllib.parse import parse_qs
from urllib.parse import unquote
import re

import anyio
import httpx
from bs4 import BeautifulSoup

from app.core.config import Settings


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str
    fetched_text: str


async def search_asset(*, name: str, settings: Settings) -> list[SearchResult]:
    if not settings.search_enabled:
        return []

    now = datetime.now(timezone.utc)
    queries = _build_queries(name=name, now=now)
    engines = [_google_news_rss_search, _baidu_search, _bing_search, _duckduckgo_search]

    seen: set[str] = set()
    collected: list[_DdgItem] = []
    collect_cap = max(8, settings.search_max_results * 2)

    for q in queries:
        engine_results: dict[str, list[_DdgItem]] = {}

        async def run_engine(engine_fn):
            try:
                items = await engine_fn(query=q, settings=settings)
                engine_results[engine_fn.__name__] = items
            except Exception:
                return

        async with anyio.create_task_group() as tg:
            for engine in engines:
                tg.start_soon(run_engine, engine)

        for engine in engines:
            items = engine_results.get(engine.__name__, [])
            for it in items:
                normalized_url = _normalize_result_url(it.url)
                it = _DdgItem(title=it.title, url=normalized_url, snippet=it.snippet)
                key = _canonical_key(it.url)
                if key in seen:
                    continue
                seen.add(key)
                collected.append(it)
                if len(collected) >= collect_cap:
                    break
            if len(collected) >= collect_cap:
                break

        if len(collected) >= collect_cap:
            break

    if not collected:
        return []

    scored: list[tuple[_DdgItem, int]] = []
    for it in collected:
        scored.append((it, _score_item(item=it, asset=name)))
    scored.sort(key=lambda x: x[1], reverse=True)
    ranked = [it for (it, score) in scored if score >= 0]

    max_results = max(0, settings.search_max_results)
    results: list[_DdgItem] = []
    host_counts: dict[str, int] = {}
    for r in ranked:
        host = ""
        try:
            host = (urlparse(r.url).hostname or "").lower()
        except Exception:
            host = ""
        if host:
            if host_counts.get(host, 0) >= 2:
                continue
            host_counts[host] = host_counts.get(host, 0) + 1
        results.append(r)
        if len(results) >= max_results:
            break
    if not results:
        return []

    top_n = max(0, min(settings.search_fetch_top_pages, len(results)))
    fetched: dict[str, tuple[str, str]] = {}
    if top_n > 0:
        fetched = await _fetch_pages([r.url for r in results[:top_n]], settings=settings)

    merged: list[SearchResult] = []
    for r in results:
        final_url = r.url
        fetched_text = ""
        entry = fetched.get(r.url)
        if entry:
            final_url, fetched_text = entry
        merged.append(
            SearchResult(
                title=r.title,
                url=final_url,
                snippet=r.snippet,
                fetched_text=fetched_text,
            )
        )
    return merged


def _build_queries(*, name: str, now: datetime) -> list[str]:
    date_hint = now.astimezone().strftime("%Y-%m-%d")
    base = name.strip()
    if not base:
        return []

    is_cn = any("\u4e00" <= ch <= "\u9fff" for ch in base)
    is_bank = "银行" in base
    code_match = re.search(r"\b\d{6}\b", base)
    code = code_match.group(0) if code_match else ""
    company = base.replace(code, "").strip() if code else base

    queries: list[str] = []
    if is_cn:
        news_terms = "新闻 公告 业绩 财报 研报 评级 监管 处罚 回购 增持 重大事项"
        if is_bank:
            news_terms += " 不良 资本充足率 息差"
        exclude_terms = ""
        if is_bank:
            exclude_terms = " -保险 -人寿 -车险 -寿险 -保险商城 -集团简介 -中国平安"
        if code:
            queries.append(f"{company} {code} 公告 业绩 财报 研报 评级 监管 处罚 回购 增持{exclude_terms}")
            queries.append(f"site:cninfo.com.cn {company} {code} 公告")
            queries.append(f"site:data.eastmoney.com {company} {code} 公告")
            queries.append(f"site:10jqka.com.cn {company} {code} 公告")
            queries.append(f"site:q.stock.sohu.com {company} {code} 公告")
            queries.append(f"{company} {code} 近7天 新闻 公告 业绩 监管")
        else:
            queries.append(f"{base} {news_terms}{exclude_terms} when:7d")
            queries.append(f"{base} 过去24小时 最新 新闻 公告 业绩 监管 {date_hint}{exclude_terms}")
            queries.append(f"{base} 近7天 业绩快报 年报 季报 机构调研 研报 评级")
            queries.append(f"{base} 股价 异动 资金流 北向 主力 净流入")
            queries.append(f"site:cninfo.com.cn {base} 公告")
            queries.append(f"site:stock.eastmoney.com {base} 公告")
            if is_bank:
                queries.append(f"{base} 监管 罚单 银保监 会 央行")
    else:
        queries.append(f"{base} latest news when:7d")
        queries.append(f"{base} price move catalysts when:7d")
        queries.append(f"{base} earnings guidance when:30d")

    dedup: list[str] = []
    seen: set[str] = set()
    for q in queries:
        qq = " ".join(q.split()).strip()
        if not qq or qq in seen:
            continue
        seen.add(qq)
        dedup.append(qq)
    return dedup


def _canonical_key(url: str) -> str:
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
        path = (u.path or "").rstrip("/")
        if host in {"www.baidu.com", "baidu.com", "duckduckgo.com", "www.duckduckgo.com"}:
            return url
        return f"{host}{path}"
    except Exception:
        return url


def _normalize_result_url(url: str) -> str:
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
        path = u.path or ""
        if host in {"duckduckgo.com", "www.duckduckgo.com"} and path.rstrip("/") == "/l":
            qs = parse_qs(u.query)
            uddg = (qs.get("uddg") or [""])[0]
            if uddg:
                return unquote(uddg)
        if host in {"duckduckgo.com", "www.duckduckgo.com"} and path.rstrip("/") == "/l/":
            qs = parse_qs(u.query)
            uddg = (qs.get("uddg") or [""])[0]
            if uddg:
                return unquote(uddg)
        return url
    except Exception:
        return url


def _score_item(*, item: _DdgItem, asset: str) -> int:
    title = (item.title or "").lower()
    snippet = (item.snippet or "").lower()
    url = item.url or ""

    host = ""
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        host = ""

    prefer_domains = {
        "cninfo.com.cn": 40,
        "stock.eastmoney.com": 30,
        "eastmoney.com": 25,
        "stcn.com": 20,
        "jrj.com.cn": 18,
        "10jqka.com.cn": 18,
        "yicai.com": 18,
        "cls.cn": 18,
        "thepaper.cn": 12,
        "caixin.com": 12,
        "investing.com": 8,
        "cn.investing.com": 8,
        "coinglass.com": 25,
        "coinmarketcap.com": 18,
    }

    downrank_domains = {
        "www.pingan.com": 25,
        "bank.pingan.com": 25,
        "ir.pingan.com": 25,
        "bitcoin.org": 20,
        "www.baidu.com": 10,
        "news.google.com": 5,
    }

    score = 0
    for d, w in prefer_domains.items():
        if host == d or host.endswith(f".{d}"):
            score += w
            break
    for d, w in downrank_domains.items():
        if host == d or host.endswith(f".{d}"):
            score -= w
            break

    keywords = [
        "公告",
        "业绩",
        "财报",
        "年报",
        "季报",
        "快报",
        "研报",
        "评级",
        "增持",
        "回购",
        "监管",
        "处罚",
        "罚单",
        "重大",
        "异动",
        "资金",
        "净流入",
        "earnings",
        "guidance",
        "rating",
        "buyback",
    ]
    for kw in keywords:
        if kw in title:
            score += 6
        if kw in snippet:
            score += 2

    if "银行" in asset and ("保险" in title or "人寿" in title) and "银行" not in title:
        score -= 60

    if "银行" in asset and (host.endswith("pingan.com") or host.endswith("pingan.com.cn")):
        if ("公告" not in title) and ("公告" not in snippet) and ("gonggao" not in url) and ("notice" not in url):
            score -= 80

    if "官网" in title or "首页" in title:
        score -= 10
    if "集团简介" in title:
        score -= 30
    if not item.snippet:
        score -= 2
    if asset:
        a = asset.split()[0].lower()
        if a in title:
            score += 2
        elif a in snippet:
            score += 1
        else:
            score -= 20
    return score


@dataclass(frozen=True)
class _DdgItem:
    title: str
    url: str
    snippet: str


async def _baidu_search(*, query: str, settings: Settings) -> list[_DdgItem]:
    q = quote_plus(query)
    use_news = "site:" not in query
    if use_news:
        url = f"https://www.baidu.com/s?tn=news&wd={q}"
    else:
        url = f"https://www.baidu.com/s?wd={q}"

    headers = {
        "User-Agent": settings.search_user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.baidu.com/",
    }

    timeout = min(float(settings.search_timeout_s), 6.0)
    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True, trust_env=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        raw_items: list[_DdgItem] = []

        for result in soup.select("div.result"):
            h3 = result.select_one("h3")
            a = h3.select_one("a") if h3 else None
            if not a or not a.get("href"):
                continue
            title = a.get_text(" ", strip=True)
            href = str(a.get("href"))

            snippet_el = result.select_one("div.c-abstract") or result.select_one("span.content-right_8Zs40")
            snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
            raw_items.append(_DdgItem(title=title, url=href, snippet=snippet))

        resolved: list[_DdgItem] = []
        to_resolve = raw_items[:10]
        resolved_map: dict[str, str] = {}

        async def resolve_one(u: str) -> None:
            try:
                r = await client.get(u)
                if r.status_code < 400:
                    resolved_map[u] = str(r.url)
            except Exception:
                return

        async with anyio.create_task_group() as tg:
            for it in to_resolve:
                tg.start_soon(resolve_one, it.url)

        for it in raw_items:
            final_url = resolved_map.get(it.url, it.url)
            resolved.append(_DdgItem(title=it.title, url=final_url, snippet=it.snippet))

        items = resolved

    dedup: dict[str, _DdgItem] = {}
    for it in items:
        dedup.setdefault(it.url, it)
    return list(dedup.values())


async def _google_news_rss_search(*, query: str, settings: Settings) -> list[_DdgItem]:
    q = quote_plus(query)
    url = f"https://news.google.com/rss/search?q={q}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"

    headers = {
        "User-Agent": settings.search_user_agent,
        "Accept": "application/rss+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    timeout = min(float(settings.search_timeout_s), 6.0)
    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True, trust_env=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    items: list[_DdgItem] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        snippet = _extract_text(desc)[:240] if desc else ""
        if not title or not link:
            continue
        items.append(_DdgItem(title=title, url=link, snippet=snippet))

    dedup: dict[str, _DdgItem] = {}
    for it in items:
        dedup.setdefault(it.url, it)
    return list(dedup.values())


async def _bing_search(*, query: str, settings: Settings) -> list[_DdgItem]:
    """
    Scrape Bing search results (fallback for DDG).
    Bing structure often changes, this is a best-effort implementation.
    """
    q = quote_plus(query)
    url = f"https://cn.bing.com/search?q={q}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
    }

    timeout = min(float(settings.search_timeout_s), 6.0)
    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True, trust_env=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    items: list[_DdgItem] = []
    
    # Bing search result selector (b_algo)
    for result in soup.select("li.b_algo"):
        h2 = result.select_one("h2")
        if not h2:
            continue
        a = h2.select_one("a")
        if not a or not a.get("href"):
            continue
            
        title = a.get_text(" ", strip=True)
        href = str(a.get("href"))
        
        # Snippet usually in .b_caption p or .b_snippet
        snippet_el = result.select_one(".b_caption p") or result.select_one(".b_snippet")
        snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
        
        items.append(_DdgItem(title=title, url=href, snippet=snippet))

    return items


async def _duckduckgo_search(*, query: str, settings: Settings) -> list[_DdgItem]:
    q = quote_plus(query)
    url = f"https://duckduckgo.com/html/?q={q}&kl=cn-zh"

    timeout = min(float(settings.search_timeout_s), 6.0)
    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": settings.search_user_agent}, trust_env=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    items: list[_DdgItem] = []
    for result in soup.select("div.result"):
        a = result.select_one("a.result__a")
        if not a or not a.get("href"):
            continue
        title = a.get_text(" ", strip=True)
        href = str(a.get("href"))
        snippet_el = result.select_one("a.result__snippet") or result.select_one("div.result__snippet")
        snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
        items.append(_DdgItem(title=title, url=href, snippet=snippet))
    dedup: dict[str, _DdgItem] = {}
    for item in items:
        dedup.setdefault(item.url, item)
    return list(dedup.values())


async def _fetch_pages(urls: list[str], settings: Settings) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    if not urls:
        return out

    headers = {
        "User-Agent": settings.search_user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    timeout = min(float(settings.search_timeout_s), 6.0)

    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True, trust_env=False) as client:
        async def fetch_one(u: str) -> None:
            try:
                resp = await client.get(u)
                if resp.status_code >= 400:
                    return
                text = _extract_text(resp.text)
                if text:
                    out[u] = (str(resp.url), text[:4000])
            except Exception:
                return

        async with anyio.create_task_group() as tg:
            for u in urls:
                tg.start_soon(fetch_one, u)
    return out


def _extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)
