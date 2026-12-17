#!/usr/bin/env python3
"""Gradi sajt časopisa iz foldera sadrzaj/ u folder _sajt/.

  python izgradi.py             samo sajt
  python izgradi.py --pdf       sajt i PDF svakog objavljenog teksta (treba Chrome)

Potrebni su samo Python 3.9+ i Pandoc 3.
"""
import html, json, re, shutil, subprocess, sys, textwrap
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent
ULAZ, IZLAZ, SABLON = KORIJEN / "sadrzaj", KORIJEN / "_sajt", KORIJEN / "sablon"
CFG = json.loads((KORIJEN / "casopis.json").read_text(encoding="utf-8"))
SA_PDF = "--pdf" in sys.argv
e = lambda s: html.escape(str(s or ""), quote=True)
RUBRIKE = {"uvodnik": "Uvodnik", "rad": "Recenzirani radovi", "esej": "Eseji",
           "razgovor": "Razgovori", "prikaz": "Prikazi knjiga"}
VRSTA = {"uvodnik": "Uvodnik", "rad": "Recenzirani rad", "esej": "Esej",
         "razgovor": "Razgovor", "prikaz": "Prikaz knjige", "ogledni": "Ogledni rad"}
MJESECI = "januar februar mart april maj jun jul avgust septembar oktobar novembar decembar".split()


def pandoc(putanja, *opcije, tekst=None):
    r = subprocess.run(["pandoc", *opcije] + ([] if tekst is not None else [putanja.name]),
                       cwd=putanja.parent, input=tekst, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"Greška u {putanja.relative_to(KORIJEN)}:\n{r.stderr}")
    if r.stderr.strip():
        print(f"  ! {putanja.name}: {r.stderr.strip()}")
    return r.stdout


def ucitaj(putanja):
    izvor = putanja.read_text(encoding="utf-8")
    email = f"[{CFG['email']}](mailto:{CFG['email']})" if CFG["email"] else "adresa uskoro"
    for k, v in {"email": email, "rok": CFG["rok_za_radove"], "izdavac": CFG["izdavac"]}.items():
        izvor = izvor.replace("{{" + k + "}}", v)
    meta_sablon = KORIJEN / "sablon" / "meta.txt"
    meta = json.loads(pandoc(putanja, "-f", "markdown", "-t", "plain", "--wrap=none",
                             f"--template={meta_sablon}", tekst=izvor))
    opcije = ["-f", "markdown", "-t", "html5", "--wrap=none", "-M", "lang=hr"]
    if meta.get("bibliography"):
        opcije += ["--citeproc", "-M", "link-citations=true", "-M", "reference-section-title=Literatura"]
    tijelo = pandoc(putanja, *opcije, tekst=izvor)
    # Pandoc naslov literature uvijek pravi kao h1
    meta["tijelo"] = re.sub(r'<h1([^>]*id="bibliography"[^>]*)>(.*?)</h1>', r"<h2\1>\2</h2>", tijelo)
    meta["minuta"] = max(1, round(len(re.sub(r"<[^>]+>", " ", tijelo).split()) / 200))
    meta["izvor"] = putanja
    meta["nacrt"] = meta.get("nacrt") in (True, "true", "da")
    return meta


def na_margini(tijelo):
    """Uz svaki poziv na fusnotu dodaje istu bilješku za marginu (širok ekran); spisak na dnu ostaje za telefon i PDF."""
    tekst = {}
    for br, sadr in re.findall(r'<li id="fn(\d+)">(.*?)</li>(?=\s*(?:<li id="fn|</ol>))', tijelo, re.S):
        sadr = re.sub(r'<a href="#fnref.*?</a>', "", sadr, flags=re.S)
        sadr = re.sub(r"</p>\s*<p>", "<br>", sadr)
        tekst[br] = re.sub(r'</?p>|\sid="[^"]*"', "", sadr).strip()
    return re.sub(r'<a href="#fn(\d+)" class="footnote-ref".*?</a>',
                  lambda m: f'{m[0]}<span class="biljeska" data-br="{m[1]}"><b>{m[1]}</b> {tekst.get(m[1], "")}</span>', tijelo, flags=re.S)


def datum(d):
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", str(d or ""))
    return f"{int(m[3])}. {MJESECI[int(m[2]) - 1]} {m[1]}." if m else e(d)


def autori(m):
    a = m.get("autori") or []
    return a if isinstance(a, list) else [a]


def imena(m):
    return ", ".join(e(a["ime"]) for a in autori(m))


def stranica(url, naslov, tijelo, *, opis="", klasa="", glava="", jezik="sr-Latn"):
    """Upisuje gotovu stranicu; linkovi koji počinju sa / postaju relativni."""
    dubina = url.count("/")
    pun = CFG["naziv"] if url == "index.html" else f"{naslov} | {CFG['naziv']}"
    s = (SABLON / "stranica.html").read_text(encoding="utf-8")
    nogica = " ".join(filter(None, [f"ISSN {e(CFG['issn'])}" if CFG["issn"] else "", ]))
    for k, v in {"NASLOV": e(pun), "OPIS": e(opis or CFG["opis"]), "GLAVA": glava, "KLASA": klasa,
                 "JEZIK": jezik, "TIJELO": tijelo, "PODNASLOV": e(CFG["podnaslov"]),
                 "IZDAVAC": e(CFG["izdavac"]), "ISSN": nogica, "SAJT": e(CFG["adresa_sajta"]),
                 "KANONSKA": e(f"{CFG['adresa_sajta']}/{'' if url == 'index.html' else url}")}.items():
        s = s.replace("{{" + k + "}}", v)
    s = s.replace(f'<a href="/{url}"', f'<a aria-current="page" href="/{url}"')
    s = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m[1]}="{"../" * dubina}', s)
    cilj = IZLAZ / url
    cilj.parent.mkdir(parents=True, exist_ok=True)
    cilj.write_text(s, encoding="utf-8")


def scholar(m, broj, url):
    """Oznake po kojima Google Scholar prepoznaje rad."""
    t = [("citation_title", m["title"]), ("citation_journal_title", CFG["naziv"]),
         ("citation_publisher", CFG["izdavac"]), ("citation_publication_date", str(m["datum"]).replace("-", "/")),
         ("citation_language", "sr"), ("citation_issn", CFG["issn"]), ("citation_issue", broj.get("broj")),
         ("citation_doi", m.get("doi")), ("citation_keywords", "; ".join(m.get("kljucne-rijeci") or []))]
    t += [("citation_author", a["ime"]) for a in autori(m)]
    if SA_PDF:
        t.append(("citation_pdf_url", f"{CFG['adresa_sajta']}/{url[:-5]}.pdf"))
    return "\n".join(f'<meta name="{k}" content="{e(v)}">' for k, v in t if v)


def clanak(m, url, broj=None):
    tip = m.get("tip", "rad")
    objavljen = broj and not m["nacrt"]
    d = ['<article class="clanak">', '<p class="stampa"><img src="/ikona.svg" alt=""> Metorion</p>', '<div class="polje-l"></div><div class="polje-d"></div><div class="linija"></div>', '<header class="zaglavlje">']
    d.append(f'<h1>{e(m["title"])}</h1>')
    if m.get("podnaslov"):
        d.append(f'<p class="podnaslov">{e(m["podnaslov"])}</p>')
    d.append('<div class="autori">')
    for a in autori(m):
        orcid = f' <a class="lat" href="https://orcid.org/{e(a["orcid"])}">ORCID</a>' if a.get("orcid") else ""
        ust = f'<span>{e(a["ustanova"])}</span>' if a.get("ustanova") else ""
        d.append(f'<p><strong>{e(a["ime"])}</strong>{orcid}{ust}</p>')
    d.append("</div></header>")
    # podaci o tekstu: svijetlo polje s druge strane granice
    red = [("Vrsta", VRSTA.get(tip, tip))]
    if broj:
        red.insert(0, ("Izlazi u", f'<a href="/{broj["url"]}">{e(broj["title"])}</a>'))
    if m["nacrt"]:
        red.append(("Stanje", "Nacrt, još nije objavljen"))
    if m.get("stanje"):
        red.append(("Stanje", e(m["stanje"])))
    for kljuc, natpis in (("primljeno", "Primljeno"), ("prihvaceno", "Prihvaćeno"), ("datum", "Objavljeno")):
        if m.get(kljuc) and not (kljuc == "datum" and not objavljen):
            red.append((natpis, datum(m[kljuc])))
    red.append(("Čitanje", f'oko {m["minuta"]} min'))
    d.append('<aside class="podaci"><dl>' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in red))
    if m.get("doi"):
        d.append(f'<div><dt class="lat">DOI</dt><dd><a class="lat" href="https://doi.org/{e(m["doi"])}">{e(m["doi"])}</a></dd></div>')
    d.append("</dl>")
    if objavljen and SA_PDF:
        d.append(f'<p><a class="dugme" href="/{url[:-5]}.pdf">Preuzmi <span class="lat">PDF</span></a></p>')
    d.append("</aside><div class='tekst'>")
    dijelovi = re.findall(r'<h2[^>]*\sid="([^"]+)"[^>]*>(.*?)</h2>', m["tijelo"], re.S)
    if len(dijelovi) > 2:
        d.append('<nav class="sadrzaj-rada" aria-label="Sadržaj rada"><b>Sadržaj</b>' +
                 "".join(f'<a href="#{i}">{re.sub("<[^>]+>", "", t)}</a>' for i, t in dijelovi) + "</nav>")
    for kljuc, natpis, rijeci, natpis2, jez in (("sazetak", "Sažetak", "kljucne-rijeci", "Ključne riječi", ""),
                                               ("abstract-en", "Abstract", "keywords-en", "Keywords", ' lang="en"')):
        if m.get(kljuc):
            kr = f"<p><b>{natpis2}:</b> {e(', '.join(m[rijeci]))}</p>" if m.get(rijeci) else ""
            nas = f"<p><b>{e(m['title-en'])}</b></p>" if jez and m.get("title-en") else ""
            if jez:
                d.append(f'<details class="sazetak"{jez}><summary>{natpis}</summary>{nas}<p>{e(m[kljuc])}</p>{kr}</details>')
            else:
                d.append(f'<section class="sazetak"><h2>{natpis}</h2><p>{e(m[kljuc])}</p>{kr}</section>')
    d.append(na_margini(m["tijelo"]))
    if objavljen:
        g = str(m["datum"])[:4]
        doi = f" https://doi.org/{e(m['doi'])}" if m.get("doi") else f" {CFG['adresa_sajta']}/{url}"
        d.append(f'<section class="citiranje"><h2>Kako citirati</h2><p>{imena(m)}. {g}. „{e(m["title"])}“. '
                 f'<i>{CFG["naziv"]}</i> {e(broj.get("broj"))}.<span class="lat">{doi}</span></p></section>')
    d.append("</div></article>")
    glava = scholar(m, broj, url) if objavljen else '<meta name="robots" content="noindex">'
    stranica(url, m["title"], "\n".join(d), opis=m.get("sazetak", ""), klasa="str-clanak", glava=glava)


def stavka(t):
    n = ' <em class="oznaka">nacrt</em>' if t["nacrt"] else ""
    pod = f'<p>{e(t["podnaslov"])}</p>' if t.get("podnaslov") else ""
    return (f'<li><h3><a href="/{t["url"]}">{e(t["title"])}</a>{n}</h3>{pod}'
            f'<p class="ko">{imena(t)}</p></li>')


def sadrzaj_broja(b):
    d = []
    for tip, natpis in RUBRIKE.items():
        st = [stavka(t) for t in b["tekstovi"] if t.get("tip", "rad") == tip]
        if st:
            d.append(f'<section class="rubrika"><h2>{natpis}</h2><ul class="spisak">{"".join(st)}</ul></section>')
    return "".join(d)


def naslovnica(b):
    """Naslovnica broja: ime, lice i tema, svaka riječ teme u svom redu."""
    tema = str(b.get("tema") or "")
    if b.get("slika"):
        s = (SABLON / "naslovnica-slika.svg").read_text(encoding="utf-8")
        for k, v in {"SLIKA": f'{b["url"].rsplit("/", 1)[0]}/{b["slika"]}', "GRANICA": b.get("granica") or 620,
                     "BROJ": b["title"], "TEMA": tema}.items():
            s = s.replace("{{" + k + "}}", e(v))
        return s
    redovi = re.split(r"(?<=,)\s+", tema) if "," in tema else textwrap.wrap(tema, 12)
    vel = min(156, int(1060 / max(map(len, redovi), default=1)), int(480 / max(len(redovi), 1)))
    dno = 1545 - (len(redovi) - 1) * vel
    r = "".join(f'<text x="594" y="{dno + i * vel}" font-size="{vel}">{e(x)}</text>' for i, x in enumerate(redovi))
    s = (SABLON / "naslovnica.svg").read_text(encoding="utf-8")
    return s.replace("{{REDOVI}}", r).replace("{{BROJ}}", e(b["title"])).replace("{{TEMA}}", e(tema))


def main():
    if IZLAZ.exists():
        shutil.rmtree(IZLAZ)
    IZLAZ.mkdir()
    for f in ("stil.css", "skripta.js", "ikona.svg", "znak-lice.svg", "dijeljenje.png"):
        shutil.copy(SABLON / f, IZLAZ / f)
    (IZLAZ / ".nojekyll").touch()

    brojevi, za_pdf = [], []
    for folder in sorted((p for p in (ULAZ / "brojevi").iterdir() if p.is_dir()), reverse=True):
        b = ucitaj(folder / "broj.md")
        b["url"] = f"brojevi/{folder.name}/index.html"
        b["tekstovi"] = []
        for f in sorted(folder.glob("*.md")):
            if f.name == "broj.md":
                continue
            t = ucitaj(f)
            t["url"] = f"brojevi/{folder.name}/{f.stem}.html"
            b["tekstovi"].append(t)
        b["tekstovi"].sort(key=lambda t: int(t.get("redoslijed") or 99))
        for t in b["tekstovi"]:
            clanak(t, t["url"], b)
            if not t["nacrt"]:
                za_pdf.append(t)
        for f in folder.iterdir():  # slike uz tekstove
            if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp"):
                shutil.copy(f, IZLAZ / "brojevi" / folder.name / f.name)
        preuzmi = '<p><a href="naslovnica.png" download>Preuzmi naslovnicu</a></p>' if SA_PDF else ""
        potpis = f'<p class="potpis-slike">{e(b["slika-opis"])}</p>' if b.get("slika-opis") else ""
        (IZLAZ / "brojevi" / folder.name).mkdir(parents=True, exist_ok=True)
        (IZLAZ / "brojevi" / folder.name / "naslovnica.html").write_text(
            (SABLON / "naslovnica.html").read_text(encoding="utf-8").replace("{{SVG}}", naslovnica(b).replace('href="/brojevi/' + folder.name + "/", 'href="')), encoding="utf-8")
        stranica(b["url"], b["title"], f'<div class="uz-naslovnicu"><div class="korice">{naslovnica(b)}{preuzmi}{potpis}</div><div><h1>{e(b["title"])}</h1>'
                 f'<p class="podnaslov">{e(b.get("tema"))}</p>{b["tijelo"]}{sadrzaj_broja(b)}</div></div>', opis=b.get("tema", ""))
        brojevi.append(b)

    lista = "".join(f'<li><h3><a href="/{b["url"]}">{e(b["title"])}</a></h3><p>{e(b.get("tema"))}</p>'
                    f'<p class="ko">{e(b.get("stanje"))}</p></li>' for b in brojevi)
    stranica("brojevi/index.html", "Brojevi", f'<div class="proza"><h1>Brojevi</h1><ul class="spisak">{lista}</ul></div>')

    for f in sorted((ULAZ / "stranice").glob("*.md")):
        m = ucitaj(f)
        if m.get("tip") == "ogledni":
            clanak(m, f"{f.stem}.html")
        else:
            stranica(f"{f.stem}.html", m["title"], f'<div class="proza"><h1>{e(m["title"])}</h1>{m["tijelo"]}</div>',
                     opis=m.get("opis", ""), jezik=m.get("jezik", "sr-Latn"))

    b = brojevi[0]
    p = (SABLON / "naslovna.html").read_text(encoding="utf-8")
    for k, v in {"PODNASLOV": e(CFG["podnaslov"]), "BROJ": e(b["title"]), "TEMA": e(b.get("tema")), "STANJE": e(b.get("stanje")),
                 "NASLOVNICA": naslovnica(b), "ROK": e(CFG["rok_za_radove"]), "BROJ_URL": b["url"],
                 "TEKSTOVI": "".join(stavka(t) for t in b["tekstovi"][:4])}.items():
        p = p.replace("{{" + k + "}}", v)
    stranica("index.html", CFG["naziv"], p, klasa="str-naslovna")
    stranica("404.html", "Stranica nije nađena", '<div class="proza"><h1>Ove stranice nema</h1><p>Adresa je možda promijenjena. '
             f'Pogledaj <a href="{CFG["adresa_sajta"]}/brojevi/index.html">sve brojeve</a> ili se vrati na <a href="{CFG["adresa_sajta"]}/">naslovnu</a>.</p></div>')
    # 404 se prikazuje na bilo kojoj dubini, pa mu trebaju pune adrese
    f404 = IZLAZ / "404.html"
    f404.write_text(re.sub(r'(href|src)="(?!https?:|#|mailto:)', rf'\1="{CFG["adresa_sajta"]}/', f404.read_text(encoding="utf-8")), encoding="utf-8")

    A = CFG["adresa_sajta"]
    rss = ""
    for t in sorted(za_pdf, key=lambda t: str(t["datum"]), reverse=True):
        dt = datetime.strptime(str(t["datum"]), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        rss += (f'<item><title>{e(t["title"])}</title><link>{A}/{t["url"]}</link><guid>{A}/{t["url"]}</guid>'
                f'<pubDate>{format_datetime(dt)}</pubDate><description>{e(t.get("sazetak"))}</description></item>')
    (IZLAZ / "rss.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(CFG["naziv"])}</title>'
        f'<link>{A}/</link><description>{e(CFG["opis"])}</description>{rss}</channel></rss>', encoding="utf-8")
    urls = [h.relative_to(IZLAZ).as_posix() for h in sorted(IZLAZ.rglob("*.html"))
            if h.name not in ("404.html", "naslovnica.html") and 'content="noindex"' not in h.read_text(encoding="utf-8")]
    (IZLAZ / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{A}/{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")

    if SA_PDF:
        chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(c)), None)
        if not chrome:
            sys.exit("Za PDF je potreban Chrome ili Chromium.")
        for b in brojevi:
            h = (IZLAZ / b["url"]).with_name("naslovnica.html")
            subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1240,1754",
                            "--virtual-time-budget=15000", f"--screenshot={h.with_suffix('.png')}", h.as_uri()],
                           check=True, capture_output=True, timeout=120)
        for t in za_pdf:
            h = IZLAZ / t["url"]
            subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                            "--virtual-time-budget=15000", f"--print-to-pdf={h.with_suffix('.pdf')}", h.as_uri()],
                           check=True, capture_output=True, timeout=120)
    print(f"Gotovo: {len(list(IZLAZ.rglob('*.html')))} stranica, {len(za_pdf) if SA_PDF else 0} PDF. Otvori _sajt/index.html")


if __name__ == "__main__":
    main()
