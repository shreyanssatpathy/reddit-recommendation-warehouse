"""Profile the sampled corpus. Answers PRD OQ-1 and OQ-3."""
import duckdb, re, json

con = duckdb.connect()
con.execute("""
CREATE VIEW r AS SELECT * FROM read_json_auto('data/spike/reviews_sample.jsonl',
    format='newline_delimited', ignore_errors=true)
""")

def q(sql): return con.execute(sql).fetchall()

print("=" * 68)
print("VOLUME & SHAPE")
print("=" * 68)
for label, sql in [
    ("reviews",            "SELECT count(*) FROM r"),
    ("distinct products",  "SELECT count(DISTINCT parent_asin) FROM r"),
    ("distinct users",     "SELECT count(DISTINCT user_id) FROM r"),
    ("verified purchase",  "SELECT round(100.0*avg(CASE WHEN verified_purchase THEN 1 ELSE 0 END),1) FROM r"),
    ("empty/blank text",   "SELECT round(100.0*avg(CASE WHEN coalesce(trim(text),'')='' THEN 1 ELSE 0 END),2) FROM r"),
]:
    print(f"  {label:22} {q(sql)[0][0]:>12}")

print("\n  reviews per product:")
for k, v in q("""SELECT quantile_cont(c,[0.5,0.9,0.99,1.0]), max(c) FROM
                 (SELECT count(*) c FROM r GROUP BY parent_asin)""")[0][0].__iter__().__class__ and \
             [("p50/p90/p99/max", q("""SELECT quantile_cont(c,[0.5,0.9,0.99,1.0]) FROM
                 (SELECT count(*) c FROM r GROUP BY parent_asin)""")[0][0])]:
    print(f"    {k:20} {v}")

print("\n" + "=" * 68); print("TEXT LENGTH (chars)"); print("=" * 68)
print("  p10/p25/p50/p75/p90/p99:",
      [round(x) for x in q("SELECT quantile_cont(length(text),[0.1,0.25,0.5,0.75,0.9,0.99]) FROM r")[0][0]])
for lo, hi, lbl in [(0,50,"< 50 chars"),(50,200,"50-200"),(200,600,"200-600"),(600,10**9,"600+")]:
    pct = q(f"SELECT round(100.0*avg(CASE WHEN length(text)>={lo} AND length(text)<{hi} THEN 1 ELSE 0 END),1) FROM r")[0][0]
    print(f"  {lbl:14} {pct:5}%")

print("\n" + "=" * 68); print("TEMPORAL"); print("=" * 68)
for y, n in q("""SELECT year(to_timestamp(timestamp/1000)) y, count(*) FROM r
                 GROUP BY 1 ORDER BY 1"""):
    if y and y >= 2013: print(f"  {y}  {n:>7}  {'#'*int(n/1200)}")

print("\n" + "=" * 68); print("RATINGS"); print("=" * 68)
for rt, n, pct in q("""SELECT rating, count(*), round(100.0*count(*)/sum(count(*)) OVER (),1)
                       FROM r GROUP BY 1 ORDER BY 1"""):
    print(f"  {rt}  {n:>7}  {pct:5}%")

# ---- OQ-1: cross-product mention heuristic ----
print("\n" + "=" * 68); print("OQ-1  CROSS-PRODUCT MENTION SIGNALS"); print("=" * 68)
PATTERNS = {
  "comparative":  r"\b(better|worse|cheaper|louder|clearer|nicer) than\b|\bnot as (good|nice|loud|clear) as\b",
  "vs/compare":   r"\b(vs\.?|versus)\b|\bcompared to\b|\bcomparison (to|with)\b",
  "replacement":  r"\breplac(ed|ing|ement for) (my|the|our)\b|\bupgrad(ed|ing) from\b|\bswitched from\b|\binstead of (the|my)\b",
  "prior owned":  r"\bmy (old|previous|last|former)\b|\bI (had|owned|used to have|used) (a|an|the|my)\b|\bprevious(ly)? (used|owned|had)\b",
  "returned":     r"\breturned (the|my|these|this)\b|\bsent (it |them )?back\b",
  "brandish":     r"\b(Sony|Bose|Anker|Samsung|Apple|JBL|Logitech|Sennheiser|Beats|Jabra|Panasonic|Philips|LG|TCL|Roku|Netgear|TP-?Link|Belkin|Corsair|Razer|SanDisk|Seagate|Kingston|Canon|Nikon|GoPro|Fitbit|Garmin|Amazon ?Basics|Skullcandy|Audio-?Technica|Klipsch|Yamaha|Denon|Epson|Brother|HP|Dell|Lenovo|Asus|Acer|Toshiba|Western Digital|Crucial|Motorola|Nokia|OnePlus|Xiaomi|Huawei)\b",
}
rows = [json.loads(l) for l in open("data/spike/reviews_sample.jsonl")]
texts = [(r.get("text") or "") for r in rows]
n = len(texts)
compiled = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}
hits = {k: 0 for k in PATTERNS}
any_hit = 0
any_strong = 0          # excludes bare brand mentions
strong_keys = [k for k in PATTERNS if k != "brandish"]
for t in texts:
    h = {k: bool(c.search(t)) for k, c in compiled.items()}
    for k, v in h.items(): hits[k] += v
    if any(h.values()): any_hit += 1
    if any(h[k] for k in strong_keys): any_strong += 1

for k in PATTERNS:
    print(f"  {k:14} {hits[k]:>7}  {100.0*hits[k]/n:5.2f}%")
print(f"  {'-'*40}")
print(f"  {'ANY signal':14} {any_hit:>7}  {100.0*any_hit/n:5.2f}%")
print(f"  {'ANY (no brand)':14} {any_strong:>7}  {100.0*any_strong/n:5.2f}%")

# Longer reviews are far likelier to carry a mention; report the interaction.
print("\n  strong-signal rate by text length:")
import statistics
for lo, hi, lbl in [(0,100,"< 100"),(100,300,"100-300"),(300,800,"300-800"),(800,10**9,"800+")]:
    sub = [t for t in texts if lo <= len(t) < hi]
    if not sub: continue
    s = sum(1 for t in sub if any(compiled[k].search(t) for k in strong_keys))
    print(f"    {lbl:10} n={len(sub):>7}  {100.0*s/len(sub):5.2f}%")
