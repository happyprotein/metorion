# Methorion

Časopis za teologiju, psihologiju, antropologiju i filozofiju.

Tekstovi se pišu u Markdownu. Na svaku izmjenu GitHub sam izgradi sajt i PDF svakog objavljenog teksta. Na računaru ne treba ništa instalirati.

## Prvo postavljanje

1. Na GitHubu napravi javni repozitorijum `metorion`.
2. Otpremi sve iz ovog foldera (**Add file → Upload files**, prevuci sadržaj). Provjeri da je otpremljen i folder `.github`.
3. **Settings → Pages → Source: GitHub Actions**.
4. **Actions → Objavi sajt → Run workflow**. Za par minuta sajt je na `https://KORISNIK.github.io/metorion/`.

Ako folder `.github` nije otpremljen: **Add file → Create new file**, za ime upiši `.github/workflows/objavi.yml` i zalijepi sadržaj tog fajla.

## Podešavanja: `casopis.json`

Email redakcije, ISSN, rok za radove, izdavač i adresa sajta. Dok je `email` prazan, na sajtu piše „adresa uskoro“. Rok se na engleskom ispisuje sam.

## Novi tekst

1. Kopiraj `novi-tekst.md` u folder broja, npr. `sadrzaj/brojevi/2027-1/volja-i-navika.md`. Ime fajla postaje adresa stranice, zato koristi mala slova bez kvačica.
2. Literaturu stavi u `.bib` fajl pored teksta (Zotero: desni klik → Export → BibTeX).
3. Dok stoji `nacrt: da`, tekst je na sajtu vidljiv i označen kao nacrt, ali bez PDF-a, i pretraživači ga ne indeksiraju. Kad obrišeš taj red, objavljen je.

Word u Markdown: `pandoc rad.docx -o rad.md`.

Grčki, latinski i strane riječi koje ne treba prebacivati u ćirilicu označi ovako: `[ἕξις]{lang=grc}`, `[habitus]{lang=la}`, `[Bourdieu]{.lat}`.

## Engleska verzija

Sajt ima srpsku i englesku stranu (`/en/`). Engleski tekst stoji pored srpskog, sa istim imenom i nastavkom `.en.md`, npr. `poziv.md` i `poziv.en.md`. U engleskom fajlu upiši samo ono što se prevodi (naslov, podnaslov, tekst); autore, datum, literaturu i stanje nacrta sajt uzima iz srpskog. Rad bez engleskog fajla na engleskoj strani ima naslov iz polja `title-en` i vodi na srpski tekst.

Kad mijenjaš srpsku stranicu, promijeni i englesku. Natpisi sajta (meni, dugmad, naslovna) prevode se u `sablon/engleski.json`.

## Novi broj

Napravi folder `sadrzaj/brojevi/2028-2/` sa fajlovima `broj.md` i `broj.en.md` (kopiraj postojeće). Najnoviji broj se sam pojavljuje na naslovnoj.

Naslovnica se pravi sama iz naslova i teme. Ako želiš sliku, stavi je u folder broja i u `broj.md` upiši `slika: ime.jpg` (uspravna, najmanje 1240 x 1860) i `granica:`, mjesto gdje ime prelazi iz bijele u plavu, od 0 do 1240. Imena autora na naslovnici dodaješ u `broj.md`: `na-naslovnici: ["Ime Prezime", "Ime Prezime"]`, do osam. Ispod naslovnice stoji `citat` i `citat-izvor`.

Ime časopisa piši `Methorion`; u ćirilici se samo pretvara u `Меторион`.

## DOI

Na zenodo.org otpremi PDF rada (Resource type: Journal article), uzmi DOI i upiši ga u polje `doi` u zaglavlju teksta. DOI se može rezervisati i prije objave.

## Pregled na svom računaru

Potrebni su Python i Pandoc: `python izgradi.py`, pa otvori `_sajt/index.html`.
