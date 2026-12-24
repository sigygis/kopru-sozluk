"""Convert FreeDict eng-tur / tur-eng TEI into compact JSON for the offline app."""
import json, re, sys, unicodedata
import xml.etree.ElementTree as ET

SRC, SRC_TR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
NS = {"t": "http://www.tei-c.org/ns/1.0"}

LABELS = {
 "bot":"Botanik","zool":"Zooloji","çoğ":"Çoğul","argo":"Argo","slang":"Argo","tıb":"Tıp","kıs":"Kısaltma",
 "kdili":"Konuşma dili","colloq":"Konuşma dili","informal":"Konuşma dili","bak":"Bkz.","abd":"ABD",
 "huk":"Hukuk","müz":"Müzik","den":"Denizcilik","anat":"Anatomi","ing":"İngiltere","eski":"Eski",
 "biyol":"Biyoloji","kim":"Kimya","mat":"Matematik","ask":"Askerî","lat":"Latince","ünlem":"Ünlem",
 "fr":"Fransızca","önek":"Önek","mak":"Mekanik","mim":"Mimarlık","gen":"Genellikle","fiz":"Fizik",
 "jeol":"Jeoloji","astr":"Astronomi","matb":"Matbaacılık","gram":"Dilbilgisi","dilb":"Dilbilgisi",
 "edat":"Edat","geom":"Geometri","şiir":"Şiir","spor":"Spor","fels":"Felsefe","tic":"Ticaret",
 "elek":"Elektrik","zam":"Zamir","psik":"Psikoloji","sonek":"Sonek","leh":"Lehçe","tiyatro":"Tiyatro",
 "hav":"Havacılık","foto":"Fotoğrafçılık","mit":"Mitoloji","bağlaç":"Bağlaç","min":"Mineraloji",
 "iskambil":"İskambil","mad":"Madencilik","man":"Mantık","yu":"Yunanca","oto":"Otomotiv",
 "beysbol":"Beyzbol","al":"Almanca","nad":"Nadir","ecza":"Eczacılık","pol":"Politika","iskoç":"İskoçya",
 "biyokim":"Biyokimya","aşağ":"Aşağılayıcı","bayt":"Veterinerlik","tar":"Tarih","güzsan":"Güzel sanatlar",
 "radyo":"Radyo","it":"İtalyanca","mec":"Mecaz","fig":"Mecaz","kaba":"Kaba","coğr":"Coğrafya",
 "bakt":"Bakteriyoloji","meteor":"Meteoroloji","kil":"Kilise","bh":"Büyük harfle","kh":"Küçük harfle",
 "kriket":"Kriket","sig":"Sigortacılık","fot":"Fotoğrafçılık","ekon":"Ekonomi","jeom":"Geometri",
 "bilg":"Bilişim","haç":"","fizyol":"Fizyoloji","eczacılık":"Eczacılık","kuş":"Kuş","futbol":"Futbol",
}

def norm_label(raw):
    k = raw.strip().replace("İ", "i").lower()
    k = re.sub(r"[\s.]", "", k)
    return LABELS.get(k, raw.strip().rstrip("."))

def clean(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("(sig.)", "sig").replace("one' ", "one's ")
    return re.sub(r"\s+", " ", s).strip()

LEAD = re.compile(r"^\(([^)]{1,16})\)\s*")

def split_sense(quotes):
    """-> (labels, translations, phrases)"""
    labels, trans, phrases = [], [], []
    for i, q in enumerate(quotes):
        q = clean(q)
        while True:
            m = LEAD.match(q)
            if not m: break
            lab = norm_label(m.group(1))
            if lab and lab not in labels: labels.append(lab)
            q = q[m.end():]
        # a ". " inside the last quote starts phrase/idiom text
        parts = re.split(r"\.\s+", q)
        head = parts[0].rstrip(".").strip()
        if head: trans.append(head)
        for p in parts[1:]:
            p = p.rstrip(".").strip()
            if p: phrases.append(p)
    return labels, trans, phrases

def parse(path):
    root = ET.parse(path).getroot()
    out = {}
    for e in root.iter("{%s}entry" % NS["t"]):
        orth = e.find("t:form/t:orth", NS)
        if orth is None or not orth.text: continue
        w = clean(orth.text)
        senses, phrases = [], []
        for s in e.findall("t:sense", NS):
            qs = [q.text or "" for q in s.iter("{%s}quote" % NS["t"])]
            labels, trans, ph = split_sense(qs)
            if trans: senses.append([", ".join(labels), "; ".join(trans)])
            phrases += ph
        if not senses and not phrases: continue
        g = out.setdefault(w, {"h": [], "p": []})
        g["h"].append(senses)
        g["p"] += [p for p in phrases if p not in g["p"]]
    return out

en = parse(SRC)
tr = parse(SRC_TR)
def pack(d):
    rows = []
    for w in sorted(d, key=lambda x: x.lower()):
        g = d[w]
        row = [w, g["h"]]
        if g["p"]: row.append(g["p"])
        rows.append(row)
    return rows
data = {"en": pack(en), "tr": pack(tr)}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print("en", len(data["en"]), "tr", len(data["tr"]))
