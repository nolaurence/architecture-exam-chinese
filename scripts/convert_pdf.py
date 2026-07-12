#!/usr/bin/env python3
"""Convert the known 32-hour architecture exam PDF into VitePress Markdown."""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

import pymupdf4llm
from PIL import Image


PARTS = [
    ("第一篇 架构设计基础", 1, 3),
    ("第二篇 架构设计专业知识", 4, 8),
    ("第三篇 架构设计高级知识", 9, 14),
    ("第四篇 架构设计实践知识", 15, 22),
    ("第五篇 架构设计补充知识", 23, 26),
    ("第六篇 架构设计模拟试题", 27, 32),
]

CHAPTERS = [
    (1, "计算机系统基础知识", 10),
    (2, "嵌入式基础知识", 21),
    (3, "计算机网络基础知识", 28),
    (4, "信息系统基础知识", 36),
    (5, "信息安全技术基础知识", 43),
    (6, "系统工程基础知识", 50),
    (7, "软件工程基础知识", 55),
    (8, "数据库设计基础知识", 68),
    (9, "系统架构设计基础知识", 87),
    (10, "系统质量属性与架构评估", 97),
    (11, "软件可靠性基础知识", 105),
    (12, "软件架构的演化和维护", 112),
    (13, "未来信息综合技术", 119),
    (14, "系统规划", 125),
    (15, "信息系统架构设计理论与实践", 129),
    (16, "层次式架构设计理论与实践", 136),
    (17, "云原生架构设计理论与实践", 144),
    (18, "面向服务架构设计理论与实践", 151),
    (19, "嵌入式系统架构设计理论与实践", 160),
    (20, "通信系统架构设计理论与实践", 171),
    (21, "安全架构设计理论与实践", 177),
    (22, "大数据架构设计理论与实践", 188),
    (23, "知识产权", 199),
    (24, "应用数学", 208),
    (25, "专业英语", 222),
    (26, "论文写作", 226),
    (27, "模拟试题 I（上午基础知识）", 234),
    (28, "模拟试题 I（下午案例分析）", 251),
    (29, "模拟试题 I（下午论文）", 261),
    (30, "模拟试题 II（上午基础知识）", 265),
    (31, "模拟试题 II（下午案例分析）", 283),
    (32, "模拟试题 II（下午论文）", 293),
]

PART_DIVIDER_PAGES = {35, 86, 128, 198, 233}


def image_is_noise(path: Path) -> bool:
    with Image.open(path) as image:
        width, height = image.size
    if height <= 70 and width >= 700:
        return True
    if width <= 230 and height <= 150:
        return True
    if width / max(height, 1) >= 9:
        return True
    return False


def clean_markdown(markdown: str, chapter: int, title: str, image_dir: Path) -> str:
    markdown = re.sub(
        r"<!-- Start of picture text -->.*?<!-- End of picture text -->",
        "",
        markdown,
        flags=re.DOTALL,
    )
    markdown = markdown.replace("<u>", "").replace("</u>", "")
    markdown = markdown.replace("<<", "&lt;&lt;").replace(">>", "&gt;&gt;")

    noise_names = set()
    for image in image_dir.glob("*.png"):
        if image_is_noise(image):
            noise_names.add(image.name)
            image.unlink()

    def rewrite_image(match: re.Match[str]) -> str:
        name = Path(match.group(1)).name
        if name in noise_names or not (image_dir / name).exists():
            return ""
        return f"![](/images/ch{chapter:02d}/{name})"

    markdown = re.sub(r"!\[\]\(([^)]+\.png)\)", rewrite_image, markdown)
    markdown = re.sub(r"^# .*?$", f"# 第 {chapter} 小时 {title}", markdown, count=1, flags=re.MULTILINE)
    markdown = re.sub(r"^\*\*\d{1,3}\*\*\s*$", "", markdown, flags=re.MULTILINE)
    markdown = re.sub(
        r"^\s*[-*]\s+((?:（\d+）|\d+．))",
        r"\1",
        markdown,
        flags=re.MULTILINE,
    )
    markdown = re.sub(r"<br>第\s*\d+\s*小时", "", markdown)
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    markdown = markdown.strip()

    frontmatter = (
        "---\n"
        f"title: 第 {chapter} 小时 {title}\n"
        f"description: 系统架构设计师考试第 {chapter} 小时学习内容\n"
        "---\n\n"
        f"<div class=\"chapter-meta\">第 {chapter} / 32 小时</div>\n\n"
    )
    return frontmatter + markdown + "\n"


def write_contents(docs_dir: Path) -> None:
    lines = ["# 全部章节", "", "按原书六篇结构整理，共 32 个学习单元。", ""]
    chapter_map = {number: title for number, title, _ in CHAPTERS}
    for part_title, start, end in PARTS:
        lines.extend([f"## {part_title}", ""])
        for number in range(start, end + 1):
            lines.append(f"- [第 {number} 小时 {chapter_map[number]}](./chapters/{number:02d})")
        lines.append("")
    (docs_dir / "contents.md").write_text("\n".join(lines), encoding="utf-8")


def convert(pdf_path: Path, project_dir: Path) -> None:
    docs_dir = project_dir / "docs"
    chapters_dir = docs_dir / "chapters"
    public_images = docs_dir / "public" / "images"
    chapters_dir.mkdir(parents=True, exist_ok=True)
    public_images.mkdir(parents=True, exist_ok=True)

    for number, title, start_page in CHAPTERS:
        next_start = CHAPTERS[number][2] if number < len(CHAPTERS) else 297
        end_page = next_start - 1
        if end_page in PART_DIVIDER_PAGES:
            end_page -= 1
        image_dir = public_images / f"ch{number:02d}"
        if image_dir.exists():
            shutil.rmtree(image_dir)
        image_dir.mkdir(parents=True)

        print(f"[{number:02d}/32] PDF pages {start_page}-{end_page}: {title}", flush=True)
        markdown = pymupdf4llm.to_markdown(
            str(pdf_path),
            pages=list(range(start_page - 1, end_page)),
            write_images=True,
            image_path=str(image_dir),
            image_format="png",
            dpi=160,
            page_chunks=False,
        )
        cleaned = clean_markdown(markdown, number, title, image_dir)
        (chapters_dir / f"{number:02d}.md").write_text(cleaned, encoding="utf-8")

    write_contents(docs_dir)
    print("Conversion complete.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path, help="Source PDF path")
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="VitePress project directory",
    )
    args = parser.parse_args()
    if not args.pdf.is_file():
        parser.error(f"PDF does not exist: {args.pdf}")
    convert(args.pdf.resolve(), args.project_dir.resolve())


if __name__ == "__main__":
    main()
