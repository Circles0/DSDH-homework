# 课堂作业：李白与杜甫诗歌文本特征比较

本目录是可上传到 GitHub 的作业材料包。请上传本目录中的文件和 `data/`、`output/` 两个子目录，并保持目录结构。

## 主要报告

- `作者文本特征比较报告.md`：完整报告，包含语料说明、方法、结果表、原文抽查、图表和结论。
- 图表位于 `output/author_tfidf_comparison.png`，报告使用相对路径嵌入。

## 其他材料

- `data/`：本次使用的三个原始唐诗 JSON 分片和来源许可文件。
- `output/`：候选语料、抽样表、分词结果、关键词表、语境核查表、参数和来源哈希记录。
- `prepare_corpus.py`、`check_source_records.py`、`analyze_authors.py`：语料筛选、来源核对和分析脚本。
- `requirements.txt`：分析依赖及固定版本。

本材料包不含 Python 虚拟环境。依赖清单仅用于需要重新运行分析时安装。
