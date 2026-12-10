<?xml version="1.0" encoding="UTF-8"?>
<!-- Shows an apurion RSS feed as a readable page when it is opened in a browser (feed readers ignore this). -->
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
<xsl:output method="html" encoding="UTF-8" indent="no"/>
<xsl:template match="/rss/channel">
<html lang="de"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title><xsl:value-of select="title"/></title>
<style>
:root{color-scheme:light dark;--bg:#F5F5F7;--card:#fff;--ink:#1D1D1F;--muted:#6E6E73;--line:#E3E3E8;--accent:#0066CC;--soft:#E8F1FC}
@media (prefers-color-scheme:dark){:root{--bg:#000;--card:#1C1C1E;--ink:#F5F5F7;--muted:#A1A1A6;--line:#2C2C2E;--accent:#2997FF;--soft:#10263D}}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
main{max-width:640px;margin:0 auto;padding:20px 16px 48px}
.brand{font-weight:700;font-size:1.25rem;letter-spacing:-.02em;color:var(--ink);text-decoration:none}
h1{font-size:1.7rem;letter-spacing:-.02em;line-height:1.15;margin:18px 0 14px}
.how{background:var(--soft);border-radius:18px;padding:16px 18px;margin:0 0 20px}
.how b{display:block;margin-bottom:8px}
.how ol{margin:0;padding-left:1.3em}.how li{margin:4px 0}
.url{display:block;margin-top:10px;padding:10px 12px;border-radius:12px;background:var(--card);font:14px ui-monospace,Menlo,monospace;word-break:break-all;color:var(--ink)}
.card{background:var(--card);border-radius:18px;padding:4px 18px}
.it{padding:14px 0;border-top:.5px solid var(--line)}.it:first-child{border-top:0}
.d{color:var(--muted);font-size:.85rem}
.t{display:block;font-weight:600;margin:2px 0 4px;color:var(--ink);text-decoration:none}
.x{color:var(--muted);font-size:.92rem}
a.pdf{color:var(--accent);font-weight:600;font-size:.92rem;text-decoration:none}
.back{display:inline-block;margin-top:22px;color:var(--accent);font-weight:600;text-decoration:none}
.src{color:var(--muted);font-size:.8rem;margin-top:18px}
</style></head>
<body><main>
<a class="brand" href="https://apurion.com/">apurion</a>
<h1><xsl:value-of select="title"/></h1>
<div class="how"><b>Das ist ein RSS-Feed – neue Baugesuche kommen automatisch zu dir.</b>
<ol><li>Adresse unten kopieren.</li><li>In einer RSS-App einfügen (z.&#160;B. NetNewsWire, Feedly, Reeder).</li><li>Neue wichtige Baugesuche erscheinen dort von selbst.</li></ol>
<span class="url">https://apurion.com/data/rss/<xsl:value-of select="substring-after(link,'#gemeinde/')"/>.xml</span></div>
<div class="card">
<xsl:for-each select="item">
<div class="it"><span class="d"><xsl:value-of select="substring(pubDate,6,11)"/></span>
<span class="t"><xsl:value-of select="title"/></span>
<div class="x"><xsl:value-of select="description"/></div>
<a class="pdf" href="{link}">Publikation im Amtsblatt (PDF) ↗</a></div>
</xsl:for-each>
</div>
<a class="back" href="{link}">‹ Zur Gemeinde auf apurion.com</a>
<p class="src"><xsl:value-of select="description"/></p>
</main></body></html>
</xsl:template>
</xsl:stylesheet>
