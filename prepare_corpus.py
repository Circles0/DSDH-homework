"""从 chinese-poetry 的《全唐诗》提取李白、杜甫七言四句候选诗。"""

import csv
import hashlib
import json
import random
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "chinese-poetry"
TANG = SOURCE / "全唐诗" if (SOURCE / "全唐诗").exists() else ROOT / "data"
OUTPUT = ROOT / "output"
AUTHORS = ("李白", "杜甫")
SEED = 20261112
N_PER_AUTHOR = 15
HAN7 = re.compile(r"[\u3400-\u9fff]{7}\Z")
FIELDS = (
    "author", "title", "text", "source_file", "source_index", "source_id",
    "review_status", "review_note",
)
SERIES_SUFFIX = re.compile(r"\s+[一二三四五六七八九十]+\Z")


def four_seven_character_lines(paragraphs):
    if not isinstance(paragraphs, list):
        return None
    lines = [part.strip() for p in paragraphs if isinstance(p, str)
             for part in re.split(r"[，。！？；;,.!?]", p) if part.strip()]
    if len(lines) == 4 and all(HAN7.fullmatch(line) for line in lines):
        return lines
    return None


def source_commit():
    if not (SOURCE / ".git").exists():
        return "not available (individual raw JSON files)"
    result = subprocess.run(
        ["git", "-C", str(SOURCE), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    files = sorted(TANG.glob("poet.tang.*.json"),
                   key=lambda p: int(p.stem.split(".")[-1]))
    if not files:
        raise SystemExit(f"没有找到唐诗 JSON：{TANG}\n请先克隆仓库到 {SOURCE}")

    candidates = {author: [] for author in AUTHORS}
    seen = {author: set() for author in AUTHORS}
    for path in files:
        with path.open(encoding="utf-8") as handle:
            records = json.load(handle)
        for index, record in enumerate(records):
            author = record.get("author")
            if author not in AUTHORS:
                continue
            lines = four_seven_character_lines(record.get("paragraphs"))
            if not lines:
                continue
            body = "\n".join(lines)
            if body in seen[author]:
                continue
            seen[author].add(body)
            candidates[author].append({
                "author": author,
                "title": record.get("title", ""),
                "text": body,
                "source_file": path.name,
                "source_index": index,
                "source_id": record.get("id", ""),
                "review_status": "待核对",
                "review_note": "",
            })

    counts = {author: len(candidates[author]) for author in AUTHORS}
    if any(count < N_PER_AUTHOR for count in counts.values()):
        raise SystemExit(f"候选数量不足：{counts}。请检查数据或调整选篇标准。")

    rng = random.Random(SEED)
    selected = []
    for author in AUTHORS:
        series = {}
        for row in candidates[author]:
            key = SERIES_SUFFIX.sub("", row["title"])
            series.setdefault(key, []).append(row)
        if len(series) < N_PER_AUTHOR:
            raise SystemExit(f"{author} 的独立标题组不足 {N_PER_AUTHOR} 组")
        chosen_series = rng.sample(list(series), N_PER_AUTHOR)
        selected.extend(rng.choice(series[key]) for key in chosen_series)
    OUTPUT.mkdir(exist_ok=True)
    write_csv(OUTPUT / "all_candidates.csv",
              [row for author in AUTHORS for row in candidates[author]])
    write_csv(OUTPUT / "selected_for_review.csv", selected)
    manifest = {
        "source_url": "https://github.com/chinese-poetry/chinese-poetry",
        "source_commit": source_commit(),
        "source_collection": "全唐诗",
        "source_files": len(files),
        "source_file_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files
        },
        "authors": list(AUTHORS),
        "selection": "正文按中文标点拆为四句，每句恰好七个汉字；同作者按正文去重；同一标题连作最多抽一首",
        "candidate_counts": counts,
        "selected_per_author": N_PER_AUTHOR,
        "random_seed": SEED,
        "title_in_analysis": False,
        "review_required": True,
    }
    with (OUTPUT / "corpus_manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    print(f"候选数量：{counts}")
    print(f"已生成 {OUTPUT / 'selected_for_review.csv'}，请先逐首核对。")


if __name__ == "__main__":
    main()
