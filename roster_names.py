"""Extract canonical brand names from the corpus, mapping section 9c.

9c: the name is taken from the disclosure text where creators render it as the
advertiser presents it, not supplied. Where the corpus yields more than one
rendering the most frequent is used and alternatives are recorded. A name that
cannot be sourced from the corpus is not invented.

Mechanical procedure. A domain label like `epidemicsound` is a concatenation.
Every single-split variant is tested against the corpus text (epidemic sound,
epidemics ound, ...), plus the unsplit form; the variant appearing most often
wins, and the winning variant's most frequent actual casing is the canonical
name. No dictionary, no judgement, and it either finds a rendering in the
corpus or reports that it could not.
"""
import gzip, json, re, sys
from collections import Counter
from pathlib import Path

CANDIDATES = [
    "epidemicsound.com", "skool.com", "betterhelp.com", "webull.com",
    "whatnot.com", "zocdoc.com", "saily.com", "capcut.com", "accio.com",
]

def variants(label):
    out = [label]
    for i in range(2, len(label) - 1):
        out.append(label[:i] + " " + label[i:])
    return out

def main():
    texts = []
    with gzip.open("data/corpus.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            v = json.loads(line)
            texts.append(v["title"] + "\n" + v["description"])
    blob = "\n".join(texts)
    # Strip URLs before counting. The domain appears inside its own link, so
    # counting raw text scores the lowercase URL spelling rather than the
    # rendering a creator typed. 9c asks for the disclosure text adjacent to
    # the link, which is what remains once the link itself is removed.
    blob = re.sub(r"https?://\S+", " ", blob)
    low = blob.lower()

    results = {}
    for dom in CANDIDATES:
        label = dom.split(".")[0]
        best, best_n = None, 0
        for var in variants(label):
            n = low.count(var.lower())
            if n > best_n:
                best, best_n = var, n
        if not best or best_n == 0:
            results[dom] = {"name": None, "reason": "no rendering found in corpus"}
            continue
        # most frequent actual casing of the winning variant
        pat = re.compile(re.escape(best).replace(r"\ ", r"\s"), re.IGNORECASE)
        cas = Counter(m.group(0) for m in pat.finditer(blob))
        canonical, cn = cas.most_common(1)[0]
        alts = [c for c, _ in cas.most_common(5)[1:]]
        results[dom] = {"name": canonical.strip(), "occurrences": cn,
                        "variant": best, "alternatives": alts}
    print(f"{'domain':<22} {'canonical':<22} {'n':>6}  alternatives")
    for d, r in results.items():
        if r.get("name"):
            print(f"{d:<22} {r['name']:<22} {r['occurrences']:>6}  {r['alternatives'][:3]}")
        else:
            print(f"{d:<22} {'-- NOT SOURCED --':<22}        {r['reason']}")
    Path("data/roster_names.json").write_text(json.dumps(results, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
