#!/usr/bin/env python3
"""site/terms.html from TERMS.md (the app repo's copy is the source). Usage: build_terms.py path/to/TERMS.md"""
import re, sys
from pathlib import Path
import markdown

src = Path(sys.argv[1]).read_text(encoding="utf-8")
title, rest = src.split("\n", 1)
eff = re.search(r"Effective date: (\d{4}-\d{2}-\d{2})", rest).group(1)
rest = re.sub(r"\nEffective date: .*\n", "\n", rest, count=1)
body = markdown.markdown(rest, extensions=["toc"], extension_configs={"toc": {"slugify": lambda v, s: re.sub(r"[^a-z0-9]+", "-", v.lower()).strip("-")}})
body = body.replace("<h2 ", '<h2 ')
page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Terms of Service | SentySurf</title>
<meta name="description" content="The terms for using SentySurf on Windows, Mac, Linux and Android, the Link Guard extension and sentysurf.com.">
<link rel="icon" href="/favicon.ico">
<link rel="stylesheet" href="/style.css?v=18">
<link rel="canonical" href="https://sentysurf.com/terms">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"></header>

<main class="prose privacy" id="main">
  <h1>Terms of Service</h1>
  <p class="meta">Effective <time datetime="{eff}">{eff}</time>. <a href="/privacy">Privacy statement</a></p>
{body}
</main>

<footer></footer>
</body>
</html>
"""
Path(__file__).resolve().parent.parent.joinpath("site/terms.html").write_text(page, encoding="utf-8")
print("site/terms.html written")
