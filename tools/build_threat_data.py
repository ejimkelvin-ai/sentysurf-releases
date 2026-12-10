#!/usr/bin/env python3
"""Build the threat data used by SentySurf for Android.

Outputs (in the folder given as the first argument):
  domains.txt.gz  known phishing, malware and stalkerware-server domains, one per line (the phone's web shield)
  apps.json       known stalkerware: package names and signing-certificate SHA-1s (the phone's app scanner)
  meta.json       counts, sources and build time

Sources (all public, attribution in meta.json and the release notes):
  Phishing.Database active domains (MIT), Phishing Army extended list (CC BY-NC 4.0),
  Coalition Against Stalkerware / Echap stalkerware indicators (CC BY 4.0).
Domains that are in the Tranco top 10,000 are removed so a mistake in a feed can't block a major site.
"""
import gzip, io, json, re, sys, time, urllib.request, zipfile
from pathlib import Path

import yaml

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "SentySurf threat-data builder (+https://sentysurf.com)"}

FEEDS = {
    "Phishing.Database": "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database/master/phishing-domains-ACTIVE.txt",
    "Phishing Army": "https://phishing.army/download/phishing_army_blocklist_extended.txt",
}
TRACKERS = "https://easylist.to/easylist/easyprivacy.txt"
TRACKER_RX = re.compile(r"^\|\|([a-z0-9.-]+\.[a-z]{2,})\^(?:\$third-party)?$")
STALKERWARE = "https://raw.githubusercontent.com/AssoEchap/stalkerware-indicators/master/ioc.yaml"
TRANCO = "https://tranco-list.eu/top-1m.csv.zip"
HOST_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+[a-z][a-z0-9-]{1,62}$")
NEVER = {"google.com", "gstatic.com", "googleapis.com", "android.com", "apple.com", "icloud.com", "microsoft.com",
         "live.com", "office.com", "whatsapp.com", "whatsapp.net", "facebook.com", "instagram.com", "samsung.com",
         "github.com", "githubusercontent.com", "sentysurf.com", "youtube.com", "amazon.com", "amazon.ca",
         "cloudflare.com", "akamaihd.net", "windows.net", "azureedge.net"}


def fetch(url, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def hosts_from(text):
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip().lower()
        if not line:
            continue
        if "://" in line:                       # a full URL: keep its host
            line = line.split("://", 1)[1].split("/", 1)[0].split(":", 1)[0].split("@")[-1]
        parts = line.split()
        h = parts[-1] if len(parts) > 1 and parts[0] in ("0.0.0.0", "127.0.0.1", "::1") else parts[0]
        h = h.strip(".")
        if h.startswith("www."):
            h = h[4:]
        if HOST_RE.match(h):
            yield h


def main():
    meta = {"built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sources": {}, "errors": {}}
    domains = set()
    for name, url in FEEDS.items():
        try:
            got = set(hosts_from(fetch(url).decode("utf-8", "replace")))
            meta["sources"][name] = len(got)
            domains |= got
        except Exception as e:  # one feed down shouldn't stop the others
            meta["errors"][name] = str(e)[:200]

    # stalkerware
    packages, certs, c2 = {}, {}, set()
    try:
        data = yaml.safe_load(fetch(STALKERWARE))
        for app in data or []:
            name = str(app.get("name") or "Stalkerware")
            for p in app.get("packages") or []:
                packages[str(p).strip()] = name
            for c in app.get("certificates") or []:
                c = re.sub(r"[^0-9a-fA-F]", "", str(c)).lower()
                if len(c) == 40:
                    certs[c] = name
            for d in (app.get("c2") or {}).get("domains") or []:
                c2.update(hosts_from(str(d)))
            for d in app.get("websites") or []:
                c2.update(hosts_from(str(d)))
        meta["sources"]["Stalkerware indicators"] = {"apps": len(data or []), "packages": len(packages),
                                                     "certificates": len(certs), "domains": len(c2)}
        domains |= c2
    except Exception as e:
        meta["errors"]["Stalkerware indicators"] = str(e)[:200]

    # safety net: never block a top-10,000 site or a first-party root
    top = set()
    try:
        with zipfile.ZipFile(io.BytesIO(fetch(TRANCO, 180))) as z:
            with z.open(z.namelist()[0]) as f:
                for i, line in enumerate(io.TextIOWrapper(f, "utf-8")):
                    if i >= 10000:
                        break
                    top.add(line.strip().split(",")[-1].lower())
    except Exception as e:
        meta["errors"]["Tranco"] = str(e)[:200]
    before = len(domains)
    domains = {d for d in domains if d not in top and not any(d == n or d.endswith("." + n) for n in NEVER)}
    meta["removed_as_popular"] = before - len(domains)
    meta["domains"] = len(domains)
    meta["stalkerware_packages"] = len(packages)

    if len(domains) < 20000:
        sys.exit(f"Only {len(domains)} domains — feeds look broken, not publishing. {meta['errors']}")
    if len(packages) < 50:
        sys.exit(f"Only {len(packages)} stalkerware packages — not publishing. {meta['errors']}")

    with gzip.open(OUT / "domains.txt.gz", "wt", encoding="utf-8", compresslevel=9) as f:
        f.write("# SentySurf threat domains " + meta["built"] + "\n")
        f.write("\n".join(sorted(domains)) + "\n")
    (OUT / "apps.json").write_text(json.dumps({"built": meta["built"], "packages": packages, "certs": certs},
                                              separators=(",", ":"), sort_keys=True))
    # trackers for AntiTrack (domain-only EasyPrivacy rules; GPLv3 / CC BY-SA 3.0)
    trackers = set()
    try:
        for line in fetch(TRACKERS).decode("utf-8", "replace").splitlines():
            m = TRACKER_RX.match(line.strip().lower())
            if m and not any(m.group(1) == n or m.group(1).endswith("." + n) for n in NEVER):
                trackers.add(m.group(1))
        meta["sources"]["EasyPrivacy"] = len(trackers)
    except Exception as e:
        meta["errors"]["EasyPrivacy"] = str(e)[:200]
    if len(trackers) >= 1000:
        with gzip.open(OUT / "trackers.txt.gz", "wt", encoding="utf-8", compresslevel=9) as f:
            f.write("# SentySurf tracker domains (EasyPrivacy, https://easylist.to) " + meta["built"] + "\n")
            f.write("\n".join(sorted(trackers)) + "\n")
    meta["trackers"] = len(trackers)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
