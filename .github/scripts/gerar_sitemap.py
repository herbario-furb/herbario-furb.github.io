"""Gera sitemap.xml do site herbario-furb.github.io.

Inclui todas as paginas .html do repositorio, exceto 404.html, o arquivo de
verificacao do Google (google*.html), paginas de
teste/rascunho e paginas com <meta name="robots" content="noindex">.
<lastmod> = data do ultimo commit de cada pagina. Os links alternativos de
idioma (hreflang) sao lidos do <head> de cada pagina.
"""
import re, subprocess
from pathlib import Path
from xml.sax.saxutils import escape

BASE = "https://herbario-furb.github.io"
ROOT = Path(__file__).resolve().parents[2]
EXCLUIR = re.compile(r"(^|/)(404|google[0-9a-f]+|.*(teste|test|rascunho|draft).*)\.html$", re.I)
NOINDEX = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', re.I)
ALT = re.compile(r'<link[^>]+rel=["\']alternate["\'][^>]*>', re.I)

def attr(tag, nome):
    m = re.search(nome + r'=["\']([^"\']+)', tag)
    return m.group(1) if m else None

def url(rel):
    rel = rel.as_posix()
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return f"{BASE}/{rel[:-10]}"
    return f"{BASE}/{rel}"

def lastmod(rel):
    d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(rel)],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return d or None

linhas = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
          '        xmlns:xhtml="http://www.w3.org/1999/xhtml">']
paginas = sorted(p.relative_to(ROOT) for p in ROOT.rglob("*.html")
                 if not any(part.startswith(".") for part in p.relative_to(ROOT).parts))
paginas.sort(key=lambda p: (p.as_posix() != "index.html", p.as_posix()))
for rel in paginas:
    if EXCLUIR.search(rel.as_posix()):
        continue
    html = (ROOT / rel).read_text(encoding="utf-8", errors="ignore")
    if NOINDEX.search(html):
        continue
    linhas += ["  <url>", f"    <loc>{escape(url(rel))}</loc>"]
    d = lastmod(rel)
    if d:
        linhas.append(f"    <lastmod>{d}</lastmod>")
    for tag in ALT.findall(html):
        lang, href = attr(tag, "hreflang"), attr(tag, "href")
        if lang and href:
            linhas.append(f'    <xhtml:link rel="alternate" hreflang="{escape(lang)}" href="{escape(href)}"/>')
    linhas.append("  </url>")
linhas.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print(f"sitemap.xml: {sum(1 for l in linhas if l == '  <url>')} paginas")
