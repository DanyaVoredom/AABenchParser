# AABenchParser

Parser for the [Artificial Analysis](https://artificialanalysis.ai/leaderboards/models?status=all) LLM leaderboard. Scrapes 697 models across 42 data columns and exports to 11 formats.

## Data

The parser extracts all expanded columns from the leaderboard table:

| Category | Fields |
|---|---|
| Identity | model_name, context_window, context_window_tokens, creator, license |
| Intelligence | intelligence_index, omniscience_index |
| Benchmarks | gdpval_aa_v2_1, aa_analystagent, terminal_bench_hard, terminal_bench_2_1, terminal_bench_4_0, tau2_bench_telecom, tau3_banking, aa_lcr, aa_omniscience_accuracy, aa_omniscience_non_hallucination_rate, humanitys_last_exam, gpqa_diamond, scicode, ifbench, critpt, apex_agents_aa, itbench_aa, mmmu_pro |
| Price | cost_per_task_usd, input_price_usd_per_1m, output_price_usd_per_1m, cache_hit_price_usd_per_1m, cache_write_price_usd_per_1m |
| Speed | median_tokens_per_s, p5_tokens_per_s, p25_tokens_per_s, p75_tokens_per_s, p95_tokens_per_s |
| Latency | latency_first_chunk_s, first_answer_s, p5_first_chunk_s, p25_first_chunk_s, p75_first_chunk_s, p95_first_chunk_s |
| Response | total_response_s, reasoning_time_s |

## Output Formats

| Format | File | Description |
|---|---|---|
| JSON | models.json | Structured, human-readable |
| CSV | models.csv | Comma-separated |
| TSV | models.tsv | Tab-separated |
| XLSX | models.xlsx | Excel with filters and frozen header |
| Parquet | models.parquet | Columnar, typed |
| Pickle | models.pkl | Python binary |
| YAML | models.yaml | Human-readable, hierarchical |
| XML | models.xml | Standard markup |
| TOML | models.toml | Config-friendly |
| Markdown | models.md | Table for docs |
| HTML | models.html | Styled table, browser-ready |

## Requirements

```
playwright
pandas
pyarrow
openpyxl
pyyaml
tomlkit
```

## Usage

```bash
pip install playwright pandas pyarrow openpyxl pyyaml tomlkit
playwright install chromium
python parser.py
```

## How It Works

1. Launches a headless Chromium browser via Playwright
2. Navigates to the leaderboard with `status=all`
3. Clicks "Expand columns" to reveal all 43 table columns
4. Extracts data from the DOM table (697 rows, 42 data columns)
5. Parses values: percentages, prices, numbers, context window tokens
6. Writes 11 output files

## License

MIT
