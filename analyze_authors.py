"""对已核对的李白、杜甫诗作运行统一 Jieba + TF-IDF 分析。"""

import csv
import importlib.metadata
import json
import re
from collections import defaultdict
from pathlib import Path

import jieba
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from sklearn.feature_extraction.text import TfidfVectorizer


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "output" / "source_record_check.csv"
OUTPUT = ROOT / "output"
AUTHORS = ("李白", "杜甫")
STOP_WORDS = frozenset("之 其 而 於 以 乎 也 爲 與 乃 所 者 焉".split())
TOP_N = 10
MIN_DOCUMENT_FREQUENCY = 2


def tokenize(text):
    return [
        token.strip() for token in jieba.lcut(text, HMM=True)
        if token.strip() and re.fullmatch(r"[\u3400-\u9fff]+", token.strip())
        and token.strip() not in STOP_WORDS
    ]


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    with INPUT.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or any(row["source_record_match"] != "是" for row in rows):
        raise SystemExit("原始记录核对未全部通过，停止分析。")
    counts = {author: sum(row["author"] == author for row in rows) for author in AUTHORS}
    if any(count < 10 for count in counts.values()):
        raise SystemExit(f"每位作者至少需要 10 首，当前为 {counts}")

    texts = [row["text"] for row in rows]
    tokenized = [tokenize(text) for text in texts]
    vectorizer = TfidfVectorizer(
        tokenizer=str.split,
        preprocessor=None,
        token_pattern=None,
        lowercase=False,
        min_df=MIN_DOCUMENT_FREQUENCY,
        max_df=0.8,
        use_idf=True,
        smooth_idf=True,
        norm="l2",
    )
    matrix = vectorizer.fit_transform([" ".join(tokens) for tokens in tokenized])
    terms = vectorizer.get_feature_names_out()
    author_scores = {}
    for author in AUTHORS:
        indices = [i for i, row in enumerate(rows) if row["author"] == author]
        author_scores[author] = np.asarray(matrix[indices].mean(axis=0)).ravel()

    mean_rows = []
    keyword_rows = []
    selected_terms = set()
    for author in AUTHORS:
        ranking = np.argsort(author_scores[author])[::-1]
        for rank, term_index in enumerate(ranking[:TOP_N], start=1):
            term = terms[term_index]
            selected_terms.add(term)
            keyword_rows.append({
                "author": author,
                "rank": rank,
                "keyword": term,
                "mean_tfidf": f"{author_scores[author][term_index]:.6f}",
                "document_frequency": int((matrix[:, term_index] > 0).sum()),
            })
    for term_index, term in enumerate(terms):
        mean_rows.append({
            "keyword": term,
            "li_bai_mean_tfidf": f"{author_scores['李白'][term_index]:.8f}",
            "du_fu_mean_tfidf": f"{author_scores['杜甫'][term_index]:.8f}",
            "difference_li_bai_minus_du_fu": f"{author_scores['李白'][term_index] - author_scores['杜甫'][term_index]:.8f}",
            "document_frequency": int((matrix[:, term_index] > 0).sum()),
        })

    context_rows = []
    for keyword_row in keyword_rows:
        term = keyword_row["keyword"]
        found = 0
        for row, tokens in zip(rows, tokenized):
            if row["author"] == keyword_row["author"] and term in tokens:
                source_lines = row["text"].splitlines()
                line = next((line for line in source_lines if term in tokenize(line)), "")
                context_rows.append({
                    **keyword_row,
                    "title": row["title"],
                    "context_line": line,
                    "human_interpretation": "",
                })
                found += 1
                if found == 3:
                    break

    write_csv(OUTPUT / "keywords_top10.csv", keyword_rows,
              ["author", "rank", "keyword", "mean_tfidf", "document_frequency"])
    write_csv(OUTPUT / "keyword_means_all.csv", mean_rows,
              ["keyword", "li_bai_mean_tfidf", "du_fu_mean_tfidf",
               "difference_li_bai_minus_du_fu", "document_frequency"])
    write_csv(OUTPUT / "keyword_context_check.csv", context_rows,
              ["author", "rank", "keyword", "mean_tfidf", "document_frequency",
               "title", "context_line", "human_interpretation"])
    write_csv(OUTPUT / "segmented_corpus.csv",
              [{**row, "tokens": " ".join(tokens)} for row, tokens in zip(rows, tokenized)],
              [*rows[0].keys(), "tokens"])

    plot_indices = []
    for term in selected_terms:
        idx = int(np.where(terms == term)[0][0])
        plot_indices.append(idx)
    plot_indices.sort(key=lambda i: max(author_scores[a][i] for a in AUTHORS))
    y = np.arange(len(plot_indices))
    fig_height = max(7, len(plot_indices) * 0.38)
    if Path(r"C:\Windows\Fonts\msyh.ttc").exists():
        plt.rcParams["font.family"] = font_manager.FontProperties(
            fname=r"C:\Windows\Fonts\msyh.ttc").get_name()
    elif Path(r"C:\Windows\Fonts\simsun.ttc").exists():
        plt.rcParams["font.family"] = font_manager.FontProperties(
            fname=r"C:\Windows\Fonts\simsun.ttc").get_name()
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(11, fig_height))
    ax.barh(y - 0.18, [author_scores["李白"][i] for i in plot_indices],
            height=0.35, label="李白", color="#3B82F6")
    ax.barh(y + 0.18, [author_scores["杜甫"][i] for i in plot_indices],
            height=0.35, label="杜甫", color="#F97316")
    ax.set_yticks(y, [terms[i] for i in plot_indices])
    ax.set_xlabel("平均 TF-IDF（每首诗为一篇文档）")
    ax.set_title("李白与杜甫七言四句诗关键词对照")
    ax.legend()
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig(OUTPUT / "author_tfidf_comparison.png", dpi=180)
    plt.close(fig)

    settings = {
        "documents_per_author": counts,
        "tokenizer": "jieba.lcut(text, HMM=True)",
        "package_versions": {
            name: importlib.metadata.version(name)
            for name in ("jieba", "scikit-learn", "matplotlib", "numpy")
        },
        "stop_words": sorted(STOP_WORDS),
        "punctuation": "removed during corpus selection",
        "titles_in_vectorizer": False,
        "vectorizer": {
            "min_df": MIN_DOCUMENT_FREQUENCY,
            "max_df": 0.8,
            "ngram_range": [1, 1],
            "use_idf": True,
            "smooth_idf": True,
            "norm": "l2",
        },
        "ranking": "mean document TF-IDF by author, fit on the combined corpus",
        "interpretation_caveat": "keywords require checking against original poem contexts",
    }
    with (OUTPUT / "analysis_settings.json").open("w", encoding="utf-8") as handle:
        json.dump(settings, handle, ensure_ascii=False, indent=2)
    print(f"完成：作者篇数 {counts}; 词表大小 {len(terms)}")
    print(f"关键词表：{OUTPUT / 'keywords_top10.csv'}")
    print(f"图表：{OUTPUT / 'author_tfidf_comparison.png'}")


if __name__ == "__main__":
    main()
