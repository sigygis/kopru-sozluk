"""Read English-Wiktionary JSONL on stdin, keep English entries with Turkish translations.
Writes compact JSONL: {"w","pos","t":[{"g":sense gloss,"tr":[words]}]}"""
import sys, json
out = open(sys.argv[1], "w", encoding="utf-8")
n = kept = 0
for line in sys.stdin:
    n += 1
    if '"tr"' not in line and '"Turkish"' not in line:
        continue
    try:
        e = json.loads(line)
    except Exception:
        continue
    if e.get("lang_code") != "en":
        continue
    groups = {}
    for t in e.get("translations", []) or []:
        if t.get("code") != "tr" and t.get("lang") != "Turkish":
            continue
        w = (t.get("word") or "").strip()
        if not w:
            continue
        g = (t.get("sense") or "").strip()
        lst = groups.setdefault(g, [])
        if w not in lst:
            lst.append(w)
    if not groups:
        continue
    kept += 1
    out.write(json.dumps({"w": e.get("word"), "pos": e.get("pos"),
                          "t": [{"g": g, "tr": v} for g, v in groups.items()]}, ensure_ascii=False) + "\n")
out.close()
print("lines", n, "kept", kept, file=sys.stderr)
