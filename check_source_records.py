"""检查抽样清单是否准确对应已下载的原始 JSON 记录。"""

import csv
import json
from pathlib import Path

from prepare_corpus import four_seven_character_lines


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INPUT = ROOT / "output" / "selected_for_review.csv"
OUTPUT = ROOT / "output" / "source_record_check.csv"


def main():
    rows = list(csv.DictReader(INPUT.open(encoding="utf-8-sig", newline="")))
    records = {}
    for path in DATA.glob("poet.tang.*.json"):
        with path.open(encoding="utf-8") as handle:
            for index, record in enumerate(json.load(handle)):
                records[(path.name, str(index))] = record

    checked = []
    for row in rows:
        record = records.get((row["source_file"], row["source_index"]))
        lines = four_seven_character_lines(record.get("paragraphs")) if record else None
        matched = bool(
            record
            and record.get("author") == row["author"]
            and record.get("title", "") == row["title"]
            and lines
            and "\n".join(lines) == row["text"]
        )
        checked.append({
            **row,
            "source_record_match": "是" if matched else "否",
            "human_review": "仍需核对体裁、异文和归属" if matched else "需检查",
        })

    fields = list(checked[0])
    with OUTPUT.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(checked)
    counts = {name: sum(row["source_record_match"] == "是" for row in checked
                        if row["author"] == name) for name in ("李白", "杜甫")}
    print(f"原始记录匹配：{counts}")
    print(f"核查表：{OUTPUT}")


if __name__ == "__main__":
    main()
