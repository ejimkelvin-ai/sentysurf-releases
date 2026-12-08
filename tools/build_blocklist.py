"""Build the phishing list used by the SentySurf Link Guard browser extension.

Downloads Phishing.Database's list of active phishing domains (MIT licence), removes popular websites so a
mistake upstream can never block them, and writes phishing.bin: the sorted first 8 bytes of the SHA-256 of
each domain. The extension checks visited sites against it inside the browser, so nothing is looked up online.
Usage: python tools/build_blocklist.py OUTDIR"""
import datetime as dt, hashlib, io, json, re, sys, urllib.request, zipfile
from pathlib import Path

SOURCES = ["https://phish.co.za/latest/phishing-domains-ACTIVE.txt",
           "https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/phishing-domains-ACTIVE.txt"]
TOP_SITES = "https://tranco-list.eu/top-1m.csv.zip"
TOP_KEEP = 20000
# Shared platforms: a phishing page on one of these is blocked by its full address, never the whole platform.
NEVER = {"github.io", "github.com", "githubusercontent.com", "google.com", "googleusercontent.com", "sites.google.com",
         "docs.google.com", "forms.gle", "firebaseapp.com", "web.app", "appspot.com", "blogspot.com", "wixsite.com",
         "weebly.com", "webflow.io", "netlify.app", "vercel.app", "pages.dev", "workers.dev", "glitch.me",
         "herokuapp.com", "azurewebsites.net", "windows.net", "sharepoint.com", "onedrive.live.com", "1drv.ms",
         "live.com", "microsoft.com", "office.com", "dropbox.com", "box.com", "wordpress.com", "medium.com",
         "notion.site", "canva.site", "my.canva.site", "square.site", "godaddysites.com", "ipfs.io", "dweb.link",
         "amazonaws.com", "cloudfront.net", "r2.dev", "translate.goog", "t.me", "bit.ly", "tinyurl.com",
         "linktr.ee", "000webhostapp.com", "replit.app", "repl.co", "typedream.app", "framer.app", "carrd.co",
         "webcindario.com", "weeblysite.com", "duckdns.org", "surge.sh", "fleek.co", "jimdosite.com", "mailchimpsites.com", "strikingly.com"}
DOMAIN_RX = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$")
UA = {"User-Agent": "SentySurf-blocklist-builder (+https://sentysurf.com)"}
TRACKERS = "https://easylist.to/easylist/easyprivacy.txt"
TRACKER_MAX = 150000
TRACKER_RX = re.compile(r"^\|\|([a-z0-9.-]+\.[a-z]{2,})\^(?:\$third-party)?$")


def tracker_domains():
    """Domain-only entries from EasyPrivacy (licence: GPLv3 or CC BY-SA 3.0, with attribution). Rules with
    paths or other options are skipped: the extension only blocks whole tracker domains, and only when they're
    loaded by another site (third-party), so it can't break the site you're visiting."""
    try:
        text = fetch(TRACKERS).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print("tracker list unavailable:", e)
        return []
    out = set()
    for line in text.splitlines():
        m = TRACKER_RX.match(line.strip().lower())
        if m and m.group(1) not in NEVER and DOMAIN_RX.match(m.group(1)):
            out.add(m.group(1))
    return sorted(out)[:TRACKER_MAX]


def fetch(url, limit=200_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read(limit)


def top_sites():
    try:
        z = zipfile.ZipFile(io.BytesIO(fetch(TOP_SITES)))
        rows = z.read(z.namelist()[0]).decode().splitlines()[:TOP_KEEP]
        return {r.split(",", 1)[1].strip().lower() for r in rows if "," in r}
    except Exception as e:  # noqa: BLE001
        print("top-site list unavailable:", e)
        return set()


def main(out):
    raw = None
    for url in SOURCES:
        try:
            raw = fetch(url).decode("utf-8", "replace")
            print("source:", url)
            break
        except Exception as e:  # noqa: BLE001
            print("failed:", url, e)
    if raw is None:
        sys.exit("no source reachable")
    keep = NEVER | top_sites()
    domains = set()
    for line in raw.splitlines():
        d = line.strip().lower().rstrip(".")
        if d.startswith("www."):
            d = d[4:]
        if not d or d.startswith("#") or not DOMAIN_RX.match(d) or d in keep:
            continue
        domains.add(d)
    if len(domains) < 1000:
        sys.exit(f"only {len(domains)} domains: refusing to publish a broken list")
    recs = sorted({hashlib.sha256(d.encode()).digest()[:8] for d in domains})
    data = b"".join(recs)
    out.mkdir(parents=True, exist_ok=True)
    (out / "phishing.bin").write_bytes(data)
    meta = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "count": len(recs),
            "sha256": hashlib.sha256(data).hexdigest(), "record_bytes": 8,
            "source": "Phishing.Database (https://github.com/Phishing-Database/Phishing.Database), MIT licence",
            "excluded": f"top {TOP_KEEP} Tranco sites and shared hosting platforms"}
    trackers = tracker_domains()
    if len(trackers) >= 500:
        tdata = json.dumps({"updated": meta["updated"], "count": len(trackers), "domains": trackers,
                            "source": "EasyPrivacy (https://easylist.to), GPLv3 / CC BY-SA 3.0"},
                           separators=(",", ":")).encode()
        (out / "trackers.json").write_bytes(tdata)
        meta.update(trackers_sha256=hashlib.sha256(tdata).hexdigest(), trackers_count=len(trackers))
    (out / "phishing.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "blocklist"))
