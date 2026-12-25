"""Machine-translate missing WordNet lemmas and their glosses EN->TR, most frequent first.
Appends JSONL lines {"k": kind, "s": source, "t": translation} so partial output is usable."""
import json, sys, os, warnings
warnings.filterwarnings("ignore")
import ctranslate2
from transformers import MarianTokenizer

SRC, OUT = sys.argv[1], sys.argv[2]
tok = MarianTokenizer.from_pretrained("/home/claude/models/hf-en-tr")
tr = ctranslate2.Translator("/home/claude/models/ct2-en-tr", device="cpu", inter_threads=2, intra_threads=1)

done = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try: done.add(json.loads(l)["s"])
        except Exception: pass

rows = json.load(open(SRC, encoding="utf-8"))
queue, seen = [], set(done)
for lemma, senses, z in rows:
    if "(" in lemma: continue
    for item in ([lemma] if " " in lemma else []) + [g for _, g in senses[:2]]:
        if item and item not in seen:
            seen.add(item); queue.append(item)
print("to translate", len(queue), "already", len(done), flush=True)

out = open(OUT, "a", encoding="utf-8")
B = 96
for i in range(0, len(queue), B):
    batch = queue[i:i + B]
    toks = [tok.convert_ids_to_tokens(tok(">>tur<< " + s, truncation=True, max_length=96).input_ids) for s in batch]
    res = tr.translate_batch(toks, beam_size=1, max_decoding_length=96, repetition_penalty=1.2, max_batch_size=48, asynchronous=False)
    for s, r in zip(batch, res):
        t = tok.decode(tok.convert_tokens_to_ids(r.hypotheses[0]), skip_special_tokens=True).strip()
        out.write(json.dumps({"s": s, "t": t}, ensure_ascii=False) + "\n")
    out.flush()
    if i % (B * 50) == 0: print(i, flush=True)
print("MTDONE", flush=True)
