"""Merge FreeDict + Wiktionary (English & Turkish editions) into en.json and tr.json.

en.json rows: [word, [[src, pos, [[ctx, text], ...]], ...], phrases?]
   src: W = English Wiktionary translation table (ctx = English sense gloss, text = Turkish words)
        T = Turkish Wiktionary (ctx = Turkish domain label, text = Turkish definition)
        F = FreeDict (ctx = Turkish domain label, text = Turkish equivalents)
tr.json rows: [word, [[src, pos, [[ctx, text], ...]], ...]]
   src: W = English Wiktionary Turkish entry (ctx = domain, text = English gloss)
        R = reverse of EN tables (ctx = English sense gloss, text = English word)
"""
import gzip, json, re, sys, os
from collections import OrderedDict

FD, EN_TR, TR_EXTRACT, TR_EN, OUTDIR = sys.argv[1:6]

POS = {"noun":"isim","verb":"fiil","adj":"sıfat","adv":"zarf","prep":"edat","conj":"bağlaç","intj":"ünlem",
       "pron":"zamir","name":"özel isim","phrase":"deyim","abbrev":"kısaltma","prefix":"önek","suffix":"sonek",
       "num":"sayı","det":"belirleyici","article":"tanımlık","particle":"edat","proverb":"atasözü",
       "prep_phrase":"edat öbeği","postp":"edat","contraction":"kısaltma","symbol":"sembol","character":"karakter",
       "adj_noun":"sıfat","affix":"ek","interfix":"ek","circumfix":"ek","infix":"ek"}
TOPIC = {"law":"Hukuk","medicine":"Tıp","military":"Askerî","war":"Askerî","physics":"Fizik","chemistry":"Kimya",
 "biology":"Biyoloji","anatomy":"Anatomi","mathematics":"Matematik","economics":"Ekonomi","commerce":"Ticaret",
 "business":"İş","finance":"Finans","politics":"Siyaset","government":"Yönetim","religion":"Din","Islam":"İslam",
 "Christianity":"Hristiyanlık","philosophy":"Felsefe","linguistics":"Dilbilim","grammar":"Dilbilgisi",
 "computing":"Bilişim","informatics":"Bilişim","programming":"Yazılım","software":"Yazılım","Internet":"İnternet",
 "İnternet":"İnternet","electronics":"Elektronik","engineering":"Mühendislik","astronomy":"Astronomi",
 "astronomi":"Astronomi","geography":"Coğrafya","geology":"Jeoloji","meteorology":"Meteoroloji",
 "aviation":"Havacılık","nautical":"Denizcilik","denizcilik":"Denizcilik","sports":"Spor","music":"Müzik",
 "botany":"Botanik","zoology":"Zooloji","pharmacology":"Farmakoloji","psychology":"Psikoloji",
 "sociology":"Sosyoloji","architecture":"Mimarlık","physiology":"Fizyoloji","cooking":"Mutfak",
 "food":"Mutfak","agriculture":"Tarım","history":"Tarih","mythology":"Mitoloji","art":"Sanat",
 "slang":"Argo","informal":"Konuşma dili","colloquial":"Konuşma dili","vulgar":"Kaba","derogatory":"Aşağılayıcı",
 "archaic":"Eski","obsolete":"Eski","dated":"Eski","rare":"Nadir","poetic":"Şiirsel","literary":"Edebî",
 "formal":"Resmî","figuratively":"Mecaz","humorous":"Şaka","ABD":"ABD","US":"ABD","UK":"İngiltere",
 "British":"İngiltere","abbreviation":"Kısaltma","transport":"Ulaşım","media":"Medya","entertainment":"Eğlence",
 "mysticism":"Tasavvuf","statistics":"İstatistik","accounting":"Muhasebe","insurance":"Sigorta",
 "kuşlar":"Kuşlar","uzay":"Uzay","meslekler":"Meslekler","country":"Ülke","language":"Dil",
 "card-games":"Kâğıt oyunları","chess":"Satranç","photography":"Fotoğraf","printing":"Matbaa","textiles":"Tekstil",
 "veterinary":"Veterinerlik","dentistry":"Diş hekimliği","surgery":"Cerrahi","pathology":"Patoloji",
 "genetics":"Genetik","ecology":"Ekoloji","mineralogy":"Mineraloji","geometry":"Geometri","logic":"Mantık",
}
SKIP_TAGS = {"form-of","alt-of","no-gloss"}

def labels(s):
    out = []
    for t in (s.get("topics") or []) + (s.get("tags") or []) + (s.get("raw_tags") or []):
        lab = TOPIC.get(t)
        if lab and lab not in out: out.append(lab)
    return ", ".join(out[:2])

def clean(s): return re.sub(r"\s+", " ", (s or "")).strip()

en = OrderedDict()   # word -> list of blocks
en_ph = {}
def eblock(w, src, pos, senses):
    if not senses: return
    en.setdefault(w, []).append([src, pos, senses])

# --- English Wiktionary translation tables
for line in open(EN_TR, encoding="utf-8"):
    e = json.loads(line); w = clean(e["w"])
    if not w: continue
    senses = [[clean(t["g"]), ", ".join(t["tr"])] for t in e["t"] if t["tr"]]
    eblock(w, "W", POS.get(e.get("pos"), e.get("pos") or ""), senses)

# --- Turkish Wiktionary: English entries with Turkish definitions
with gzip.open(TR_EXTRACT, "rt", encoding="utf-8") as f:
    for line in f:
        if '"lang_code": "en"' not in line: continue
        e = json.loads(line)
        if e.get("lang_code") != "en": continue
        w = clean(e.get("word"))
        senses = []
        for s in e.get("senses", []):
            if SKIP_TAGS & set(s.get("tags") or []) and not s.get("glosses"): continue
            g = clean("; ".join(s.get("glosses") or []))
            if g and [labels(s), g] not in senses: senses.append([labels(s), g])
        eblock(w, "T", POS.get(e.get("pos"), e.get("pos") or ""), senses)

# --- FreeDict
fd = json.load(open(FD, encoding="utf-8"))
for row in fd["en"]:
    w = row[0]
    for h in row[1]:
        eblock(w, "F", "", [[lab, t] for lab, t in h])
    if len(row) > 2: en_ph.setdefault(w, []).extend(row[2])

# --- Turkish -> English
tr = OrderedDict()
def tblock(w, src, pos, senses):
    if senses: tr.setdefault(w, []).append([src, pos, senses])

with gzip.open(TR_EN, "rt", encoding="utf-8") as f:
    for line in f:
        e = json.loads(line)
        if e.get("lang_code") != "tr": continue
        w = clean(e.get("word")); senses = []
        for s in e.get("senses", []):
            tags = set(s.get("tags") or [])
            if "form-of" in tags or "alt-of" in tags: continue
            g = clean("; ".join(s.get("glosses") or []))
            if g and len(g) < 300: senses.append([labels(s), g])
        tblock(w, "W", POS.get(e.get("pos"), e.get("pos") or ""), senses)

for row in fd["tr"]:
    for h in row[1]: tblock(row[0], "F", "", [[lab, t] for lab, t in h])

# reverse: Turkish word -> English words (from W and F of en)
rev = {}
def addrev(trw, enw, ctx):
    trw = trw.strip().strip(".").strip()
    if not trw or len(trw) > 40 or "(" in trw: return
    k = trw.lower().replace("I", "ı").replace("İ", "i")
    lst = rev.setdefault(k, [])
    if len(lst) < 40 and not any(x[1] == enw and x[0] == ctx for x in lst): lst.append([ctx, enw])
for w, blocks in en.items():
    for src, pos, senses in blocks:
        if src not in ("W", "F"): continue
        for ctx, text in senses:
            for p in re.split(r"[;,]\s*", text):
                if src == "F" and len(p.split()) > 3: continue
                addrev(p, w, ctx if src == "W" else ctx)
for k, lst in rev.items():
    tblock(k, "R", "", lst)

# Turkish WordNet KeNet, linked to Princeton WordNet 3.1 (CC BY-SA)
KENET = os.environ.get("KENET")
if KENET:
    WNPOS = {"n": "isim", "v": "fiil", "a": "sıfat", "s": "sıfat", "b": "zarf", "r": "zarf"}
    def syn_iter(path):
        for m in re.finditer(r"<SYNSET>(.*?)</SYNSET>", open(path, encoding="utf-8").read(), re.S):
            yield m.group(1)
    def tag(x, t):
        m = re.search(r"<%s>(.*?)</%s>" % (t, t), x, re.S); return clean(m.group(1)) if m else ""
    def lits(x):
        out = []
        for l in re.findall(r"<LITERAL>(.*?)<SENSE>", x, re.S):
            l = clean(re.sub(r"<.*", "", l)).replace("_", " ")
            if l and not l.startswith("(") and l not in out: out.append(l)
        return out
    eng = {}
    for x in syn_iter(os.path.join(KENET, "english_wordnet_version_31.xml")):
        eng[tag(x, "ID")] = (lits(x), tag(x, "DEF"))
    linked = 0
    for x in syn_iter(os.path.join(KENET, "turkish_wordnet.xml")):
        tl = lits(x)
        if not tl: continue
        pos = WNPOS.get(tag(x, "POS"), "")
        d, ex = tag(x, "DEF"), tag(x, "EXAMPLE")
        if d and "|" not in d and len(d) <= 200:
            for w in tl[:3]: tblock(w, "M", pos, [["", d]])
        for eid in re.findall(r"<ILR>(ENG31-[^<]+)<TYPE>SYNONYM", x):
            if eid not in eng: continue
            el, edef = eng[eid]; linked += 1
            short = edef.split(";")[0][:120]
            for w in tl: tblock(w, "R", pos, [[short, ", ".join(el[:5])]])
            for e in el: eblock(e, "W", pos, [[short, ", ".join(tl)]])
    print("kenet linked synsets", linked)

# Turkish Wiktionary: Turkish entries' English translation tables, both directions
with gzip.open(TR_EXTRACT, "rt", encoding="utf-8") as f:
    for line in f:
        if '"lang_code": "en"' not in line and '"code": "en"' not in line: continue
        e = json.loads(line)
        if e.get("lang_code") != "tr": continue
        w = clean(e.get("word"))
        ts = [t for t in e.get("translations", []) if (t.get("lang_code") or t.get("code")) == "en" and t.get("word")]
        if not ts: continue
        pos = POS.get(e.get("pos"), e.get("pos") or "")
        tblock(w, "R", "", [[clean(t.get("sense")), clean(t["word"])] for t in ts])
        for t in ts:
            ew = clean(t["word"])
            if ew: eblock(ew, "W", pos, [[clean(t.get("sense")), w]])

# Turkish Wiktionary: Turkish definitions in Turkish (helps words with no English entry yet)
KEEP_POS = {"noun","adj","adv","phrase","proverb","intj","pron","conj","postp","num"}
with gzip.open(TR_EXTRACT, "rt", encoding="utf-8") as f:
    for line in f:
        if '"lang_code": "tr"' not in line: continue
        e = json.loads(line)
        if e.get("lang_code") != "tr": continue
        w = clean(e.get("word")); k = w.lower().replace("I", "ı").replace("İ", "i")
        if e.get("pos") not in KEEP_POS and k not in tr and w not in tr: continue
        senses = []
        for s in e.get("senses", []):
            if set(s.get("tags") or []) & {"form-of", "alt-of"}: continue
            g = clean("; ".join(s.get("glosses") or []))
            if g and len(g) <= 160 and [labels(s), g] not in senses: senses.append([labels(s), g])
            if len(senses) >= 3: break
        tblock(w, "M", POS.get(e.get("pos"), e.get("pos") or ""), senses)

# Hand-written entries (TSV: word, pos, Turkish)
import glob, difflib
for path in sorted(glob.glob(os.environ.get("MINE", "/nonexistent/*.tsv"))):
    for line in open(path, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) != 3 or not p[2]: continue
        w, pos, t = clean(p[0]), clean(p[1]), clean(p[2])
        eblock(w, "C", pos, [["", t]])
        for part in re.split(r"[;,]\s*", re.sub(r"\([^)]*\)", "", t)):
            part = part.strip()
            if ":" in part or not part or len(part.split()) > 3: continue
            k = part.lower().replace("I", "ı").replace("İ", "i")
            tblock(k, "R", "", [["", w]])

# Irregular English forms -> lemma (abode -> abide, forgotten -> forget)
if KENET:
    for m in re.finditer(r'name="([^"]+)" root="([^"]+)"', open(os.path.join(KENET, "english_exception.xml"), encoding="utf-8").read()):
        form, root = m.group(1), m.group(2)
        if form not in en and root in en: eblock(form, "L", "", [["", root]])

# Machine translations of remaining WordNet lemmas (gloss and, when usable, the word)
MT, WNMISS = os.environ.get("MT"), os.environ.get("WNMISS")
if MT and WNMISS:
    mt = {}
    for l in open(MT, encoding="utf-8"):
        try: o = json.loads(l); mt[o["s"]] = o["t"]
        except Exception: pass
    added = 0
    PMAP = {"noun": "isim", "verb": "fiil", "adj": "sıfat", "adv": "zarf"}
    for lemma, senses, z in json.load(open(WNMISS, encoding="utf-8")):
        if lemma in en or "(" in lemma: continue
        out = []
        wt = mt.get(lemma, "")
        if wt and difflib.SequenceMatcher(None, wt.lower(), lemma.lower()).ratio() < 0.6 and len(wt) < 60:
            out.append(["olası karşılık", wt])
        for pos, g in senses:
            if g and mt.get(g): out.append([g, mt[g]])
        if out:
            eblock(lemma, "A", PMAP.get(senses[0][0], ""), out); added += 1
    print("machine-translated lemmas", added)

# keep Turkish definitions short: at most 3 per word, de-duplicated
for w, blocks in tr.items():
    seen, kept = set(), []
    for b in blocks:
        if b[0] != "M": kept.append(b); continue
        ss = []
        for c, g in b[2]:
            k = g.lower()[:60]
            if k in seen or len(seen) >= 3: continue
            seen.add(k); ss.append([c, g[:140]])
        if ss: kept.append([b[0], b[1], ss])
    tr[w] = kept

def pack(d, ph=None):
    rows = []
    for w in sorted(d, key=lambda x: x.lower()):
        r = [w, d[w]]
        if ph and ph.get(w): r.append(ph[w])
        rows.append(r)
    return rows

os.makedirs(OUTDIR, exist_ok=True)
json.dump(pack(en, en_ph), open(os.path.join(OUTDIR, "en.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(pack(tr), open(os.path.join(OUTDIR, "tr.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("en words", len(en), "tr words", len(tr))
