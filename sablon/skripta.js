// 1. Latinica <-> ćirilica. Ne dira: grčki, engleski, citate, literaturu, kod i sve sa klasom .lat
{
  const par = {a:"а",b:"б",v:"в",g:"г",d:"д","đ":"ђ",e:"е","ž":"ж",z:"з",i:"и",j:"ј",k:"к",l:"л",m:"м",n:"н",o:"о",p:"п",r:"р",s:"с",t:"т","ć":"ћ",u:"у",f:"ф",h:"х",c:"ц","č":"ч","š":"ш"};
  // riječi u kojima nj, lj i dž nisu jedno slovo
  const razdvoj = /(in|kon|an|van)(j)(?=ekci|unk|ekti|ug|ezi)|(na|po|i|o)(d)(ž)(?=iv|et|al|up|vak)/gi;
  const slovo = c => par[c] || (par[c.toLowerCase()] ? par[c.toLowerCase()].toUpperCase() : c);
  const uCir = s => s.trim() === "th" ? s.replace("th", "т") : s
    .replace(/Methorion/g, "Metorion") // ime: Methorion na latinici, Меторион na ćirilici
    .replace(razdvoj, m => m.replace(/j/gi, x => x + "\u2060").replace(/d(?=ž)/gi, "$&\u2060").replace(/n(?=j)/gi, "$&\u2060"))
    .replace(/dž/g, "џ").replace(/D[žŽ]/g, "Џ").replace(/lj/g, "љ").replace(/L[jJ]/g, "Љ").replace(/nj/g, "њ").replace(/N[jJ]/g, "Њ")
    .replace(/(?<!\p{L})([IVX]{2,}|[VX])(?!\p{L})|[A-Za-zČčĆćŽžŠšĐđ]/gu, (m, rimski) => rimski ? m : slovo(m))
    .replace(/\u2060/g, "");
  const PRESKOCI = "script,style,code,pre,.lat,.citation,.csl-entry,[lang=en],[lang=grc],[lang=la],[lang=de],[lang=fr]";
  const dugme = document.getElementById("pismo"), izvorno = new Map();
  const tekstovi = () => {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), r = [];
    while (w.nextNode()) if (w.currentNode.data.trim() && !w.currentNode.parentElement.closest(PRESKOCI)) r.push(w.currentNode);
    return r;
  };
  const postavi = cir => {
    if (cir) for (const t of tekstovi()) { if (!izvorno.has(t)) izvorno.set(t, t.data); t.data = uCir(izvorno.get(t)); }
    else for (const [t, s] of izvorno) t.data = s;
    if (document.documentElement.lang !== "en") document.documentElement.lang = cir ? "sr-Cyrl" : "sr-Latn";
    dugme.textContent = cir ? "Latinica" : "Ћирилица";
    dugme.lang = cir ? "sr-Latn" : "sr-Cyrl";
  };
  let cir = false;
  try { cir = localStorage.getItem("pismo") === "cir"; } catch {}
  self.primijeniPismo = () => cir && postavi(true);
  if (!dugme) self.primijeniPismo = () => {};
  else dugme.addEventListener("click", () => { cir = !cir; postavi(cir); try { localStorage.setItem("pismo", cir ? "cir" : "lat"); } catch {} });
}
// 2. Prag na naslovnoj: granica klizi između osam slova latiničnog i osam slova grčkog imena
{
  const prag = document.querySelector(".prag");
  if (prag) {
    const lat = ["M", "e", "th", "o", "r", "i", "o", "n"], grc = [..."μεθόριον"], drzac = prag.querySelector(".medja button");
    prag.querySelectorAll(".rijec").forEach((r, sloj) => lat.forEach((l, i) => {
      const s = document.createElement("span");
      [l, grc[i]].forEach((z, k) => {
        const g = document.createElement("i");
        g.textContent = z; if (k) g.lang = "grc"; g.hidden = k !== sloj;
        s.append(g);
      });
      r.append(s);
    }));
    const slova = [...prag.querySelectorAll(".lijevo .rijec span")];
    let k = 8;
    const centriraj = () => { // granica između četvrtog i petog slova stoji tačno na sredini
      prag.style.setProperty("--pomak", "0px");
      const o = prag.getBoundingClientRect();
      prag.style.setProperty("--pomak", o.width / 2 - (slova[4].getBoundingClientRect().left - o.left) + "px");
    };
    const x = n => {
      const o = prag.getBoundingClientRect();
      if (n <= 0) return 26; if (n >= 8) return o.width - 26;
      return slova[n].getBoundingClientRect().left - o.left;
    };
    const idi = (n, odmah) => {
      k = Math.max(0, Math.min(8, n));
      if (odmah) prag.style.transition = "none";
      prag.style.setProperty("--g", x(k) + "px");
      if (odmah) { prag.offsetWidth; prag.style.transition = ""; }
      drzac.setAttribute("aria-valuenow", k);
      drzac.setAttribute("aria-valuetext", lat.slice(0, k).join("") + grc.slice(k).join(""));
    };
    const najblizi = cx => { let b = 0; const p = cx - prag.getBoundingClientRect().left; for (let n = 1; n < 9; n++) if (Math.abs(x(n) - p) < Math.abs(x(b) - p)) b = n; return b; };
    drzac.addEventListener("keydown", ev => {
      const d = {ArrowLeft: k - 1, ArrowDown: k - 1, ArrowRight: k + 1, ArrowUp: k + 1, Home: 0, End: 8}[ev.key];
      if (d !== undefined) { ev.preventDefault(); idi(d); }
    });
    drzac.addEventListener("pointerdown", ev => drzac.setPointerCapture(ev.pointerId));
    drzac.addEventListener("pointermove", ev => { if (drzac.hasPointerCapture(ev.pointerId)) { const n = najblizi(ev.clientX); if (n !== k) idi(n); } });
    prag.addEventListener("click", ev => { if (!drzac.contains(ev.target)) idi(najblizi(ev.clientX)); });
    self.primijeniPismo();
    const kreni = () => { centriraj(); idi(8, true); setTimeout(() => idi(4), 500); };
    const spremno = document.fonts ? Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 1500))]) : Promise.resolve();
    spremno.then(matchMedia("(prefers-reduced-motion:reduce)").matches ? () => idi(4, true) : kreni);
    new ResizeObserver(() => { centriraj(); idi(k, true); }).observe(prag.querySelector(".rijec"));
  } else self.primijeniPismo();
}
// 3. Klik na broj fusnote ističe bilješku na margini i dovodi je uz broj
document.querySelectorAll(".footnote-ref").forEach(a => a.addEventListener("click", ev => {
  const b = a.nextElementSibling;
  if (!b?.offsetParent) return;
  ev.preventDefault();
  document.querySelectorAll(".zove").forEach(z => { if (z !== b) z.classList.remove("zove"); z.style.top = ""; });
  // kad je napomena zbog gustine odmakla, otvorena se vraća uz svoj broj
  if (b.classList.toggle("zove")) {
    const pomak = b.getBoundingClientRect().top - a.getBoundingClientRect().top;
    if (Math.abs(pomak) > 40) b.style.top = -Math.round(pomak) + "px";
  }
}));
// 4. Noćno čitanje: uključuje čitalac, pamti se u njegovom pregledaču
{
  const d = document.getElementById("tema"), h = document.documentElement;
  const osvjezi = () => d.setAttribute("aria-pressed", h.dataset.tema === "noc");
  osvjezi();
  d.addEventListener("click", () => {
    if (h.dataset.tema) delete h.dataset.tema; else h.dataset.tema = "noc";
    osvjezi();
    try { localStorage.setItem("tema", h.dataset.tema || "dan"); } catch {}
  });
  addEventListener("beforeprint", () => document.querySelectorAll("details").forEach(x => x.open = true));
}
// 5. Orijentacija u dugom radu: traka sa trenutnim poglavljem i napretkom
{
  const tekst = document.querySelector(".clanak .tekst"), gl = tekst ? [...tekst.querySelectorAll("h2[id]")] : [];
  if (gl.length > 2) {
    const t = document.createElement("div"), n = document.createElement("span"), p = document.createElement("i");
    t.className = "traka lat"; t.setAttribute("aria-hidden", "true"); t.append(n, p); document.body.append(t);
    const veze = [...document.querySelectorAll(".sadrzaj-rada a")];
    let ceka = false;
    const mjeri = () => {
      ceka = false;
      const r = tekst.getBoundingClientRect(), sad = gl.filter(g => g.getBoundingClientRect().top < 120).pop();
      t.classList.toggle("vidi", !!sad && r.bottom > 80);
      if (sad) n.textContent = sad.textContent;
      p.style.scale = Math.max(0, Math.min(1, -r.top / (r.height - innerHeight))) + " 1";
      veze.forEach(a => a.classList.toggle("ovdje", !!sad && a.hash === "#" + sad.id));
    };
    addEventListener("scroll", () => { if (!ceka) { ceka = true; requestAnimationFrame(mjeri); } }, {passive: true});
    mjeri();
  }
}
