# 06 On.com markdowns

**Question.** Did On start discounting after it cut US shipments?

**Data.** On's US product pages as saved by Common Crawl, 21 monthly crawls from February 2025 to October 2026. `data/on_variants.csv` has one row per colorway per crawl, with its price.

**Method.** A colorway is marked down when its price is at least 10% below the highest most-common price its model has shown so far. A model is outgoing once its successor is on the site. In 2026 we drew models at random in each crawl and weighted the draws by models available ÷ models drawn.

**Result.** Share of shoe colorways marked down at least 10%:

| | 2025 (Feb-Oct) | 2026 (Jan-Oct) |
|---|---:|---:|
| All colorways | 22% | 16% |
| Current generation | 16% | 15% |
| Outgoing generation | 54% | 43% |

On discounted less in 2026 than in 2025.

**Files.**
- `census.py`: fetch. Draws models from each crawl's index, downloads their pages and adds rows to `data/on_variants.csv`. Uses `common/cc_lib.py` and `common/cc_direct.py`; caches pages in `common/cache/`, not tracked.
- `markdown_share.py`: the shares by crawl; writes `output/markdowns_by_crawl.csv`.
- `data/on_sampling.csv`: models available and drawn in each crawl. `data/models_by_crawl.csv`: every shoe model in each crawl's index.
- `chart_markdowns.png`: Exhibit 5 in the memo.

**To check.** From the top folder, run `python 06_markdowns/markdown_share.py`. It reads this folder's `data/` and prints the figures above.
