# 系统架构设计师考试 32 小时通关阅读站

从 PDF 自动生成的 VitePress 阅读站，包含 6 篇、32 章、全文搜索、章节导航和响应式排版。

## 本地运行

```bash
pnpm install
pnpm docs:dev
```

## 重新转换 PDF

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/convert_pdf.py "/path/to/book.pdf"
```

转换脚本按原 PDF 书签划分章节，提取正文、表格与有效图示，并过滤页眉、页脚和页码。

## 构建

```bash
pnpm docs:build
```

构建结果位于 `docs/.vitepress/dist`。

> 本项目由用户提供的 PDF 转换生成。公开部署前请确认拥有相应传播权利。
