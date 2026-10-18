import csv
import json
import pickle
import re
import xml.etree.ElementTree as ET
from html import escape as html_escape
from pathlib import Path

import openpyxl
import pandas as pd
import yaml
from tomlkit import dumps as toml_dumps
from tomlkit import table as toml_table

from playwright.sync_api import sync_playwright

URL = "https://artificialanalysis.ai/leaderboards/models?status=all"
OUTPUT_DIR = Path(__file__).parent

COLUMNS = [
    "model_name",
    "context_window",
    "creator",
    "license",
    "intelligence_index",
    "omniscience_index",
    "gdpval_aa_v2_1",
    "aa_analystagent",
    "terminal_bench_hard",
    "terminal_bench_2_1",
    "terminal_bench_4_0",
    "tau2_bench_telecom",
    "tau3_banking",
    "aa_lcr",
    "aa_omniscience_accuracy",
    "aa_omniscience_non_hallucination_rate",
    "humanitys_last_exam",
    "gpqa_diamond",
    "scicode",
    "ifbench",
    "critpt",
    "apex_agents_aa",
    "itbench_aa",
    "mmmu_pro",
    "cost_per_task_usd",
    "input_price_usd_per_1m",
    "output_price_usd_per_1m",
    "cache_hit_price_usd_per_1m",
    "cache_write_price_usd_per_1m",
    "median_tokens_per_s",
    "p5_tokens_per_s",
    "p25_tokens_per_s",
    "p75_tokens_per_s",
    "p95_tokens_per_s",
    "latency_first_chunk_s",
    "first_answer_s",
    "p5_first_chunk_s",
    "p25_first_chunk_s",
    "p75_first_chunk_s",
    "p95_first_chunk_s",
    "total_response_s",
    "reasoning_time_s",
]

EXTRACT_SCRIPT = """
() => {
    const table = document.querySelector('table');
    if (!table) return [];
    const rows = table.rows;
    const result = [];
    for (let i = 2; i < rows.length; i++) {
        const cells = rows[i].cells;
        if (cells.length < 42) continue;
        const name = cells[0]?.textContent.trim() || '';
        if (!name) continue;
        const creatorCell = cells[2];
        const creator = creatorCell?.querySelector('img')?.alt || creatorCell?.textContent.trim() || '';
        const values = [];
        for (let j = 0; j <= 41; j++) {
            if (j === 0) {
                values.push(name);
            } else if (j === 2) {
                values.push(creator);
            } else {
                values.push(cells[j]?.textContent.trim() || '');
            }
        }
        result.push(values);
    }
    return result;
}
"""


def parse_numeric(value):
    if not value or value in ("--", "*"):
        return None
    cleaned = value.replace("\u2212", "-")
    cleaned = re.sub(r"[^\d.\-]", "", cleaned)
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def parse_context_window(value):
    if not value or value == "--":
        return None
    value = value.strip().lower()
    multipliers = {"k": 1000, "m": 1_000_000, "b": 1_000_000_000}
    match = re.match(r"^([\d.]+)\s*([kmb]?)$", value)
    if not match:
        return None
    number = float(match.group(1))
    suffix = match.group(2)
    if suffix in multipliers:
        number *= multipliers[suffix]
    return int(number)


def clean_models(raw_models):
    cleaned = []
    for raw in raw_models:
        model = {"model_name": raw[0]}
        model["context_window"] = raw[1]
        model["context_window_tokens"] = parse_context_window(raw[1])
        model["creator"] = raw[2]
        model["license"] = raw[3] if raw[3] not in ("--", "") else None
        for idx, col in enumerate(COLUMNS[4:], start=4):
            model[col] = parse_numeric(raw[idx])
        cleaned.append(model)
    return cleaned


def save_json(models, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(models, f, ensure_ascii=False, indent=2)


def save_csv(models, path, delimiter=","):
    if not models:
        return
    fields = list(models[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter=delimiter)
        writer.writeheader()
        writer.writerows(models)


def save_tsv(models, path):
    save_csv(models, path, delimiter="\t")


def save_pickle(models, path):
    with open(path, "wb") as f:
        pickle.dump(models, f)


def save_parquet(models, path):
    pd.DataFrame(models).to_parquet(path, index=False)


def save_yaml(models, path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(models, f, allow_unicode=True, default_flow_style=False)


def save_xml(models, path):
    root = ET.Element("models")
    for m in models:
        elem = ET.SubElement(root, "model")
        for key, val in m.items():
            child = ET.SubElement(elem, key)
            child.text = str(val) if val is not None else ""
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def save_toml(models, path):
    doc = toml_table()
    models_arr = []
    for m in models:
        model_table = toml_table()
        for key, val in m.items():
            if val is not None:
                model_table[key] = val
        models_arr.append(model_table)
    doc["models"] = models_arr
    with open(path, "w", encoding="utf-8") as f:
        f.write(toml_dumps(doc))


def save_markdown(models, path):
    if not models:
        return
    fields = list(models[0].keys())
    lines = ["| " + " | ".join(fields) + " |"]
    lines.append("| " + " | ".join("---" for _ in fields) + " |")
    for m in models:
        row = []
        for f in fields:
            val = m[f]
            row.append(str(val) if val is not None else "")
        lines.append("| " + " | ".join(row) + " |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def save_html(models, path):
    if not models:
        return
    fields = list(models[0].keys())
    rows_html = []
    for m in models:
        cells = "".join(
            f"<td>{html_escape(str(m[f])) if m[f] is not None else ''}</td>"
            for f in fields
        )
        rows_html.append(f"<tr>{cells}</tr>")
    header = "".join(f"<th>{html_escape(f)}</th>" for f in fields)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AI Models Leaderboard</title>
<style>
body {{ font-family: sans-serif; margin: 20px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 6px 10px; text-align: right; }}
th {{ background: #f4f4f4; position: sticky; top: 0; }}
td:nth-child(1), td:nth-child(2), td:nth-child(4), td:nth-child(5) {{ text-align: left; }}
tr:nth-child(even) {{ background: #fafafa; }}
</style>
</head>
<body>
<table>
<thead><tr>{header}</tr></thead>
<tbody>
{chr(10).join(rows_html)}
</tbody>
</table>
</body>
</html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def save_xlsx(models, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Models"
    fields = list(models[0].keys())
    ws.append(fields)
    for col_idx in range(1, len(fields) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = openpyxl.styles.Font(bold=True)
        cell.fill = openpyxl.styles.PatternFill("solid", fgColor="DDDDDD")
    for m in models:
        ws.append([m[f] for f in fields])
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)
    wb.save(path)


SAVERS = {
    "models.json": save_json,
    "models.csv": save_csv,
    "models.tsv": save_tsv,
    "models.pkl": save_pickle,
    "models.parquet": save_parquet,
    "models.yaml": save_yaml,
    "models.xml": save_xml,
    "models.toml": save_toml,
    "models.md": save_markdown,
    "models.html": save_html,
    "models.xlsx": save_xlsx,
}


def parse():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(URL, wait_until="networkidle", timeout=60000)
            page.wait_for_selector("table", timeout=30000)
            expand_button = page.locator("button:has-text('Expand columns')")
            if expand_button.count() > 0:
                expand_button.first.click()
                page.wait_for_timeout(1000)
            raw_models = page.evaluate(EXTRACT_SCRIPT)
        finally:
            browser.close()
    models = clean_models(raw_models)
    for filename, saver in SAVERS.items():
        path = OUTPUT_DIR / filename
        saver(models, path)
        print(f"{filename}: {path}")
    print(f"Parsed {len(models)} models, {len(models[0])} fields")
    return models


if __name__ == "__main__":
    parse()
