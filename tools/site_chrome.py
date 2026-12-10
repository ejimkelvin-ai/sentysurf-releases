#!/usr/bin/env python3
"""Put the same header (with the Security / Privacy / Performance menus) and footer on every page in site/.
Run after editing the menus below:  python tools/site_chrome.py"""
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"

MENUS = {
    "Security": [
        ("/features#remote", "Remote-access alerts", "Know the moment someone connects to your computer"),
        ("/features#ransomware", "Ransomware shield", "Catches file-encrypting programs and pauses them"),
        ("/features#changes", "Change alerts", "New startup programs, admin accounts and switched-off protection"),
        ("/features#app-scanner", "App scanner for Android", "Stalkerware, fake apps and hidden apps"),
        ("/features#web-shield", "Web shield and Link Guard", "Blocks known phishing and malware sites"),
        ("/features#security", "All security features", ""),
    ],
    "Privacy": [
        ("/features#camera", "Camera and microphone", "See which apps are using them right now"),
        ("/features#scam-messages", "Scam texts and calls", "Warnings before you tap or pick up, on Android"),
        ("/features#passwords", "Leaked password check", "Find out if a password is in a data breach"),
        ("/features#antitrack", "AntiTrack", "Stop advertisers following you between sites and apps"),
        ("/password", "Password generator", "Strong random passwords, made in your browser"),
        ("/check", "Browser check", "What your browser gives away, in seconds"),
        ("/features#privacy", "All privacy features", ""),
    ],
    "Performance": [
        ("/features#cleanup", "Cleanup", "Free up space: junk, duplicates and apps you don't use"),
        ("/features#app-updates", "App updates", "See out-of-date apps and update them all at once"),
        ("/features#startup", "Startup programs", "What starts with your computer, and what's new"),
        ("/features#cpu", "Slowdowns and cryptominers", "Programs quietly using your processor"),
        ("/features#performance", "All performance features", ""),
    ],
}


def header():
    out = ['<header class="nav"><div class="wrap">',
           '  <a class="brand" href="/"><img src="/logo.png" alt="" width="26" height="26">SentySurf</a>',
           '  <nav class="nav-links" aria-label="Main">']
    for name, items in MENUS.items():
        links = []
        for href, title, sub in items:
            if sub:
                links.append(f'<a href="{href}"><b>{title}</b><span>{sub}</span></a>')
            else:
                links.append(f'<a class="menu-all" href="{href}">{title}</a>')
        out.append(f'    <details class="menu hide-sm"><summary>{name}</summary><div class="menu-panel">{"".join(links)}</div></details>')
    out += ['    <a href="/testing" class="hide-sm">Testing</a>',
            '    <a href="/help" class="hide-sm">Help</a>',
            '    <a href="/features" class="show-sm">Features</a>',
            '    <a class="btn btn-primary btn-sm" href="/#download">Download</a>',
            '  </nav>',
            '</div></header>']
    return "\n".join(out)


FOOTER = """<footer><div class="wrap">
  <div><a class="brand" href="/"><img src="/logo.png" alt="" width="26" height="26">SentySurf</a>
    <p class="fine">Free security for Windows, Mac and Android. Built to sit next to your antivirus, not replace it.</p>
    <p class="fine">© <span data-year>2026</span> SentySurf</p></div>
  <div><h4>Product</h4><ul><li><a href="/features#security">Security</a></li><li><a href="/features#privacy">Privacy</a></li><li><a href="/features#performance">Performance</a></li><li><a href="/features#family">Family</a></li><li><a href="/linkguard">Link Guard</a></li><li><a href="/#download">Download</a></li></ul></div>
  <div><h4>Free tools</h4><ul><li><a href="/check">Browser check</a></li><li><a href="/password">Password generator</a></li></ul><h4>Support</h4><ul><li><a href="/help">Help</a></li><li><a href="mailto:support@sentysurf.com">support@sentysurf.com</a></li></ul></div>
  <div><h4>Trust</h4><ul><li><a href="/testing">Detection testing</a></li><li><a href="/privacy">Privacy</a></li><li><a href="/terms">Terms</a></li><li><a href="/help#checksum">Verify a download</a></li><li><a href="https://github.com/ejimkelvin-ai/sentysurf-releases/releases">All releases</a></li></ul></div>
</div></footer>"""

SCRIPT = '<script src="/site.js?v=1" defer></script>'

for page in sorted(SITE.glob("*.html")):
    s = page.read_text(encoding="utf-8")
    s = re.sub(r'<header class="nav">.*?</header>', header(), s, count=1, flags=re.S)
    s = re.sub(r'<footer>.*?</footer>', FOOTER, s, count=1, flags=re.S)
    s = re.sub(r'<script src="/site\.js[^"]*" defer></script>\n?', "", s)
    s = s.replace("</head>", SCRIPT + "\n</head>", 1)
    s = re.sub(r'/style\.css\?v=\d+', "/style.css?v=18", s)
    page.write_text(s, encoding="utf-8")
    print("updated", page.name)
