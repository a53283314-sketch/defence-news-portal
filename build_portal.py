#!/usr/bin/env python3
"""Military & Terrorism news portal generator.
Usage:  pip install feedparser
        python build_portal.py          -> writes index.html
Schedule it (cron / Task Scheduler) every 30 min to keep the portal fresh.
"""
import html, re, time, datetime
import feedparser

# (name, url, category, needs_keyword_filter)
FEEDS = [
    ("Defense News",      "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml", "Military", False),
    ("Military Times",    "https://www.militarytimes.com/arc/outboundfeeds/rss/?outputType=xml", "Military", False),
    ("Breaking Defense",  "https://breakingdefense.com/feed/", "Military", False),
    ("Defense One",       "https://www.defenseone.com/rss/all/", "Military", False),
    ("The War Zone",      "https://www.twz.com/feed", "Military", False),
    ("Long War Journal",  "https://www.longwarjournal.org/feed", "Terrorism", False),
    ("CTC Sentinel",      "https://ctc.westpoint.edu/feed/", "Terrorism", False),
    ("Homeland Security Today", "https://www.hstoday.us/feed/", "Terrorism", False),
    # General feeds: only items matching KEYWORDS are kept
    ("Al Jazeera",        "https://www.aljazeera.com/xml/rss/all.xml", "General", True),
    ("The Hindu - National", "https://www.thehindu.com/news/national/feeder/default.rss", "India", True),
    ("Indian Express - India", "https://indianexpress.com/section/india/feed/", "India", True),
]

KEYWORDS = re.compile(
    r"\b(army|navy|air force|military|defen[cs]e|troops?|missile|drone|border|ceasefire|"
    r"terror\w*|militant\w*|insurg\w*|extremis\w*|jihad\w*|attack|encounter|infiltrat\w*|"
    r"bomb\w*|blast|IED|hostage|airstrike|weapon\w*|warfare|soldier\w*|security forces)\b", re.I)

MAX_PER_FEED = 15
OUT = "index.html"


def clean(t):
    return html.unescape(re.sub(r"<[^>]+>", "", t or "")).strip()


def fetch():
    items = []
    for name, url, cat, filt in FEEDS:
        try:
            d = feedparser.parse(url, agent="Mozilla/5.0 NewsPortal/1.0")
            for e in d.entries[:MAX_PER_FEED * (3 if filt else 1)]:
                title, summ = clean(e.get("title")), clean(e.get("summary"))[:220]
                if filt and not KEYWORDS.search(title + " " + summ):
                    continue
                ts = e.get("published_parsed") or e.get("updated_parsed")
                items.append(dict(source=name, cat=cat, title=title, summary=summ,
                                  link=e.get("link", "#"),
                                  ts=time.mktime(ts) if ts else 0))
            print(f"ok   {name}: {len(d.entries)} entries")
        except Exception as ex:
            print(f"FAIL {name}: {ex}")
    items.sort(key=lambda x: x["ts"], reverse=True)
    return items


def render(items):
    cats = sorted({i["cat"] for i in items})
    cards = []
    for i in items:
        when = datetime.datetime.fromtimestamp(i["ts"]).strftime("%d %b %Y, %H:%M") if i["ts"] else ""
        cards.append(
            f'<article class="card" data-cat="{i["cat"]}">'
            f'<div class="meta"><span class="tag">{html.escape(i["cat"])}</span>'
            f'<span>{html.escape(i["source"])}</span><span>{when}</span></div>'
            f'<h3><a href="{html.escape(i["link"])}" target="_blank" rel="noopener">{html.escape(i["title"])}</a></h3>'
            f'<p>{html.escape(i["summary"])}</p></article>')
    btns = '<button class="on" data-f="all">All</button>' + "".join(
        f'<button data-f="{c}">{c}</button>' for c in cats)
    stamp = datetime.datetime.now().strftime("%d %b %Y, %H:%M")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Defence &amp; Security Newsroom</title>
<style>
:root{{--bg:#f5f6f8;--card:#fff;--tx:#14181f;--mut:#667085;--ac:#b42318;--bd:#e4e7ec}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0e1116;--card:#171b22;--tx:#e8eaed;--mut:#98a2b3;--ac:#f97066;--bd:#2a303a}}}}
*{{box-sizing:border-box}}body{{margin:0;font:15px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--tx)}}
header{{padding:20px 24px;border-bottom:1px solid var(--bd);background:var(--card);position:sticky;top:0;z-index:5}}
h1{{margin:0;font-size:20px}}h1 span{{color:var(--ac)}}.sub{{color:var(--mut);font-size:13px}}
.bar{{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}}
input{{flex:1;min-width:200px;padding:8px 12px;border:1px solid var(--bd);border-radius:8px;background:var(--bg);color:var(--tx)}}
button{{padding:7px 14px;border:1px solid var(--bd);border-radius:20px;background:var(--bg);color:var(--tx);cursor:pointer}}
button.on{{background:var(--ac);color:#fff;border-color:var(--ac)}}
main{{max-width:1100px;margin:0 auto;padding:20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:14px}}
.card h3{{margin:6px 0;font-size:16px}}.card a{{color:inherit;text-decoration:none}}.card a:hover{{color:var(--ac)}}
.card p{{margin:0;color:var(--mut);font-size:13px}}
.meta{{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;color:var(--mut)}}
.tag{{color:var(--ac);font-weight:600;text-transform:uppercase;letter-spacing:.04em}}
</style></head><body>
<header><h1><span>&#9679;</span> Defence &amp; Security Newsroom</h1>
<div class="sub">{len(items)} stories from {len(FEEDS)} feeds &middot; updated {stamp}</div>
<div class="bar"><input id="q" placeholder="Search headlines..."><div id="btns" class="bar" style="margin:0">{btns}</div></div></header>
<main id="grid">{''.join(cards)}</main>
<script>
let f='all';const cs=[...document.querySelectorAll('.card')],q=document.getElementById('q');
function apply(){{const s=q.value.toLowerCase();cs.forEach(c=>c.style.display=
((f==='all'||c.dataset.cat===f)&&c.textContent.toLowerCase().includes(s))?'':'none')}}
q.oninput=apply;
document.querySelectorAll('#btns button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('#btns button').forEach(x=>x.classList.remove('on'));
b.classList.add('on');f=b.dataset.f;apply()}});
</script></body></html>"""


if __name__ == "__main__":
    items = fetch()
    open(OUT, "w", encoding="utf-8").write(render(items))
    print(f"Wrote {OUT} with {len(items)} items")
