#!/usr/bin/env python
"""Rebuild 'K8s Study Notes.pdf' from the markdown files in notes/.

Pipeline: markdown -> styled HTML (coloured boxes) -> Chrome headless --print-to-pdf.
Run:  python build_notes_pdf.py
"""
import os, re, subprocess, sys, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
NOTES = os.path.join(ROOT, "notes")
HTML_OUT = os.path.join(ROOT, "_notes_combined.html")
PDF_OUT = os.path.join(ROOT, "K8s Study Notes.pdf")

import markdown

# Lesson files in order, then golden rules, then cheat sheet, then cloud checklist.
ORDER = [
    "lesson-00-foundations.md",
    "lesson-01-stateless-vs-stateful.md",
    "lesson-02-services.md",
    "lesson-03-dns.md",
    "lesson-04-inside-vs-outside.md",
    "lesson-05-migrations.md",
    "lesson-06-seeders.md",
    "lesson-07-cronjobs.md",
    "lesson-08-ingress.md",
    "lesson-09-gateway-api.md",
    "microservices-app.md",
    "concept-crd-controller-operator.md",
    "setup-01-get-a-cluster.md",
    "setup-02-platform-baseline.md",
    "golden-rules.md",
    "cheatsheet.md",
    "review-quiz-01.md",
    "cloud-checklist.md",
]

# emoji -> box css class, for colouring blockquotes
BOX = {
    "📌": "remember",
    "⚠️": "gotcha",
    "💬": "question",
    "✅": "check",
    "🧩": "analogy",
    "🔧": "debug",
    "🧠": "idea",
    "💡": "info",
    "📝": "note",
    "🚫": "never",
}

md = markdown.Markdown(extensions=["fenced_code", "tables", "sane_lists", "attr_list"])


_BOX_START = re.compile(r"<p>\s*(" + "|".join(re.escape(e) for e in BOX) + ")")


def classify_blockquotes(html: str) -> str:
    """Colour each box. Markdown fuses adjacent '>' blocks into one <blockquote>, so
    split a fused blockquote back into one coloured box per leading emoji."""
    def repl(m):
        inner = m.group(1)
        starts = [mm.start() for mm in _BOX_START.finditer(inner)]
        if not starts:
            return f'<blockquote class="box plain">{inner}</blockquote>'
        out = []
        if starts[0] > 0 and inner[:starts[0]].strip():
            out.append(('plain', inner[:starts[0]]))
        for i, s in enumerate(starts):
            e = starts[i + 1] if i + 1 < len(starts) else len(inner)
            seg = inner[s:e]
            emoji = _BOX_START.match(seg).group(1)
            out.append((BOX[emoji], seg))
        return "".join(f'<blockquote class="box {c}">{t}</blockquote>' for c, t in out)
    return re.sub(r"<blockquote>(.*?)</blockquote>", repl, html, flags=re.DOTALL)


CSS = """
@page { size: A4; margin: 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt;
       line-height: 1.5; color: #1a1a2e; }
h1 { color: #16213e; border-bottom: 3px solid #0f3460; padding-bottom: 6px; font-size: 20pt;
     page-break-before: always; margin-top: 0; }
h1.first { page-break-before: avoid; }
h2 { color: #0f3460; font-size: 15pt; margin-top: 22px; border-bottom: 1px solid #cdd6e0;
     padding-bottom: 3px; }
h3 { color: #533483; font-size: 12.5pt; margin-top: 16px; }
table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 9.5pt; }
th, td { border: 1px solid #c3ccd8; padding: 5px 8px; text-align: left; vertical-align: top; }
th { background: #0f3460; color: #fff; }
tr:nth-child(even) td { background: #f3f5f9; }
code { background: #eef1f6; padding: 1px 5px; border-radius: 3px; font-family: 'Consolas','Courier New',monospace;
       font-size: 9pt; color: #9c1a4e; }
pre { background: #1e1e2e; color: #e8e8f0; padding: 12px 14px; border-radius: 6px; overflow-x: auto;
      font-size: 8.6pt; line-height: 1.45; page-break-inside: avoid; }
pre code { background: none; color: inherit; padding: 0; font-size: inherit; }
blockquote.box { border-left: 5px solid #999; border-radius: 4px; padding: 8px 14px; margin: 12px 0;
                 page-break-inside: avoid; }
blockquote.box p { margin: 5px 0; }
.remember { background: #e7f5ea; border-left-color: #2e9e4f; }
.gotcha   { background: #fdecec; border-left-color: #d9534f; }
.question { background: #e8f0fb; border-left-color: #2f6fd0; }
.check    { background: #fff6e0; border-left-color: #e0a500; }
.analogy  { background: #f3ecfb; border-left-color: #8e44ad; }
.debug    { background: #eafbfb; border-left-color: #16a2a2; }
.idea     { background: #eef7ff; border-left-color: #1f6feb; }
.info     { background: #eef7ff; border-left-color: #1f6feb; }
.note     { background: #f3f5f9; border-left-color: #777; }
.never    { background: #fdecec; border-left-color: #c0392b; }
.plain    { background: #f6f7f9; border-left-color: #aaa; }
/* title page */
.title-page { text-align: center; padding-top: 60px; page-break-after: always; }
.title-page h1 { border: none; page-break-before: avoid; font-size: 30pt; color: #0f3460; }
.title-page .sub { font-size: 13pt; color: #533483; margin-top: 8px; }
.title-page .meta { font-size: 11pt; color: #555; margin-top: 24px; }
.tracker { page-break-after: always; }
a { color: #0f3460; text-decoration: none; }
"""

TITLE = """
<div class="title-page">
  <h1>Kubernetes &amp; Istio Study Notes</h1>
  <div class="sub">The journey: from basics to expert, one concept at a time</div>
  <div class="meta">Last updated: 8 December 2026 &middot; OS: Windows (kind on Docker/WSL2)<br>
  Lessons 0&ndash;9 complete &middot; Real 7-service app mapped &middot; Building the platform baseline</div>
</div>
<div class="tracker">
  <h1 class="first">Progress tracker</h1>
  <h2>Lessons (theory + YAML)</h2>
  <table>
  <tr><th>#</th><th>Topic</th><th>Status</th></tr>
  <tr><td>0</td><td>Foundations: ConfigMaps/Secrets, Secret types, apiVersion</td><td>Done</td></tr>
  <tr><td>1</td><td>Stateless vs stateful</td><td>Done</td></tr>
  <tr><td>2</td><td>Services</td><td>Done</td></tr>
  <tr><td>3</td><td>DNS (CoreDNS)</td><td>Done</td></tr>
  <tr><td>4</td><td>Inside vs outside the cluster (Service types)</td><td>Done</td></tr>
  <tr><td>5</td><td>Migrations (Jobs)</td><td>Done</td></tr>
  <tr><td>6</td><td>Seeders</td><td>Done</td></tr>
  <tr><td>7</td><td>CronJobs</td><td>Done</td></tr>
  <tr><td>8</td><td>Ingress</td><td>Done</td></tr>
  <tr><td>9</td><td>Gateway API (Gateway + HTTPRoute, certs)</td><td>Done</td></tr>
  <tr><td>9.x</td><td>Gateway YAML in detail + extra powers</td><td>Planned</td></tr>
  <tr><td>10</td><td>API gateway: a different idea</td><td>Planned</td></tr>
  <tr><td>11+</td><td>Istio in depth, TLS, NetworkPolicy, HPA, GitOps&hellip;</td><td>Planned</td></tr>
  </table>
  <h2>Hands-on lab (my own 7-image microservices app)</h2>
  <table>
  <tr><th>Step</th><th>What</th><th>Status</th></tr>
  <tr><td>&mdash;</td><td>Inspect 7 Docker images &rarr; service map</td><td>Done</td></tr>
  <tr><td>1</td><td>kind cluster `lab` (1 control-plane + 2 workers)</td><td>Done</td></tr>
  <tr><td>2.1</td><td>Platform: Gateway API CRDs</td><td>Done</td></tr>
  <tr><td>2.2</td><td>Platform: Istio (ambient profile)</td><td>Done</td></tr>
  <tr><td>2.3</td><td>Platform: LoadBalancer IPs (cloud-provider-kind / MetalLB)</td><td>Next</td></tr>
  <tr><td>2.4</td><td>Platform: metrics-server</td><td>Planned</td></tr>
  <tr><td>2.5</td><td>Platform: Observability (Prometheus, Grafana, Kiali, Jaeger)</td><td>Planned</td></tr>
  <tr><td>2.6</td><td>Platform: cert-manager</td><td>Planned</td></tr>
  <tr><td>2.7</td><td>Platform: Helm</td><td>Planned</td></tr>
  <tr><td>2.8</td><td>Platform: Argo CD</td><td>Planned</td></tr>
  </table>
</div>
"""


def build():
    parts = [TITLE]
    first = True
    for fname in ORDER:
        path = os.path.join(NOTES, fname)
        if not os.path.exists(path):
            print("skip missing", fname); continue
        md.reset()
        with open(path, encoding="utf-8") as f:
            text = f.read()
        html = md.convert(text)
        html = classify_blockquotes(html)
        # first H1 of the whole body should not force a page break at the very top
        if first:
            html = html.replace("<h1>", '<h1 class="first">', 1)
            first = False
        parts.append(f'<section>{html}</section>')
    body = "\n".join(parts)
    full = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(full)
    print("HTML written:", HTML_OUT, len(full), "chars")
    return HTML_OUT


def to_pdf(html_path):
    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome):
        chrome = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    url = "file:///" + html_path.replace("\\", "/")
    if os.path.exists(PDF_OUT):
        try:
            os.remove(PDF_OUT)
        except PermissionError:
            print("ERROR: close the open PDF first:", PDF_OUT); sys.exit(2)
    cmd = [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={PDF_OUT}", url]
    subprocess.run(cmd, check=True, timeout=120)
    print("PDF written:", PDF_OUT, os.path.getsize(PDF_OUT), "bytes")


if __name__ == "__main__":
    h = build()
    to_pdf(h)
