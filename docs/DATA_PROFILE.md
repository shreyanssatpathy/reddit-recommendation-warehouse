# Data Profile — Amazon Reviews 2023, Electronics

Phase 2 output. All figures from a 163,375-review sample drawn across the full
22.6 GB corpus via HTTP range requests at 40 pseudo-random offsets (seed 20260826,
0.371% of the file). Reproduce with `scripts/spike/sample_reviews.py`.

Item metadata: all 10 `raw_meta_Electronics` parquet shards, 1,610,012 items.
**Catalog join coverage is 100%** — every sampled review resolves to a catalog item.

## Shape

| Measure | Value |
|---|---|
| Reviews sampled | 163,375 |
| Distinct products | 80,955 |
| Distinct users | 75,795 |
| Verified purchase | 92.4% |
| Blank / empty text | 0.14% |
| Reviews per product | p50 **1**, p90 3, p99 14, max 1,662 |

The reviews-per-product median of 1 is the single most consequential number in this
profile. See "Graph density" below.

## Text length

| Percentile | p10 | p25 | p50 | p75 | p90 | p99 |
|---|---|---|---|---|---|---|
| Chars | 18 | 46 | **118** | 260 | 530 | 1,810 |

| Bucket | Share |
|---|---|
| < 50 chars | 26.6% |
| 50–200 | 40.7% |
| 200–600 | 24.5% |
| 600+ | 8.3% |

Two thirds of the corpus is under 200 characters — "Works great", "Ok", "as
described". These carry no extractable comparison content.

## Temporal and rating distribution

Reviews span 2013–2023 in usable volume, peaking in 2020 (21,625). Coverage tails
off in 2023 because the corpus ends in September.

Ratings are the classic J-shape: **63.0% five-star**, 12.8% one-star, and only 6.5%
three-star. Confirms the PRD premise — the rating is a coarse, heavily skewed signal.

## Cross-product mention signals (OQ-1)

Regex families over review text. "Brandish" (a known brand name appearing anywhere)
is reported separately because on its own it is a weak signal.

| Signal family | Hits | Rate |
|---|---|---|
| prior owned (`my old`, `I had a`) | 3,912 | 2.39% |
| comparative (`better than`, `not as good as`) | 3,511 | 2.15% |
| vs / compare | 1,558 | 0.95% |
| replacement (`replaced my`, `upgraded from`) | 1,188 | 0.73% |
| returned | 683 | 0.42% |
| brand name present | 14,918 | 9.13% |
| **ANY strong signal (excl. brand)** | **9,922** | **6.07%** |

### Length is the dominant covariate

| Text length | n | Strong-signal rate |
|---|---|---|
| < 100 chars | 72,657 | 1.42% |
| 100–300 | 55,799 | 5.42% |
| 300–800 | 26,564 | 12.51% |
| 800+ | 8,355 | **30.45%** |

A 21x spread. Length is free to compute, so it belongs in the cheap filter ahead of
any regex or model call.

## Subcategory breakdown (OQ-2)

| Reviews | Products | Rev/prod | Signal | Subcategory |
|---|---|---|---|---|
| 63,588 | 33,134 | 1.92 | 5.13% | Computers & Accessories |
| 17,905 | 6,798 | 2.63 | 6.05% | Headphones, Earbuds & Accessories |
| 16,231 | 10,107 | 1.61 | 5.54% | Camera & Photo |
| 16,113 | 4,285 | 3.76 | 5.04% | *(null category path)* |
| 12,469 | 6,562 | 1.90 | 6.63% | Television & Video |
| 8,815 | 3,890 | 2.27 | 5.48% | Portable Audio & Video |
| 6,620 | 3,534 | 1.87 | 6.19% | Home Audio |
| 4,496 | 3,069 | 1.46 | 6.61% | Car & Vehicle Electronics |

**The signal rate is flat at 5–6.6% across every subcategory.** Narrowing the
category does *not* raise mention density. This contradicts the working hypothesis
in PRD OQ-2 and is corrected in `SPIKE.md`.

Within Headphones, level 3 separates real products from accessories:

| Reviews | Products | Signal | Level-3 category |
|---|---|---|---|
| 14,142 | 4,475 | 6.52% | **Headphones & Earbuds** |
| 1,650 | 1,031 | 2.30% | Cases |
| 915 | 543 | 7.10% | Earpads |
| 888 | 541 | 4.73% | Adapters |

Accessories must be excluded — they dilute the catalog without contributing edges.

## Graph density — the finding that matters

Cheap filter (`length >= 200 AND strong signal`) over Headphones & Earbuds gives a
**5.06% pass-through**. Projected to a 200,000-review build:

| Sampling strategy | Products | Candidates | Mean degree |
|---|---|---|---|
| **Random** 200k reviews | ~63,286 | ~10,111 | **0.16** |
| Top 500 products by volume | 500 | 8,638 | 17.3 |
| Top 1,000 products | 1,000 | 9,033 | **9.0** |
| Top 2,000 products | 2,000 | 9,582 | 4.8 |
| Top 4,000 products | 4,000 | 9,980 | 2.5 |

Random sampling yields a graph of almost entirely isolated nodes and would fail
SM-4 outright. Concentrating on the most-reviewed products costs nothing extra —
the candidate count barely moves — and raises mean degree by ~56x.

## Data quality notes for later phases

- ~10% of reviews have a category path shorter than 2 levels (the null row above).
  Needs an explicit `unknown` bucket, not a silent drop.
- `price` is `VARCHAR` in the catalog, not numeric. Parsing required, with nulls.
- Review text contains literal `<br />` sequences.
- Reviews carry both `asin` and `parent_asin`; `parent_asin` is the variant-level
  key and is what the catalog joins on.
