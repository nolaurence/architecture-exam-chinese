#!/usr/bin/env python3
"""Convert the known 32-hour architecture exam PDF into VitePress Markdown."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import pymupdf
import pymupdf4llm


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
IMAGE_REFERENCE = re.compile(r"!\[\]\(([^)]+\.png)\)")
FIGURE_CAPTION = re.compile(r"^图\s*(\d+)\s*[.．]\s*(\d+)")
PICTURE_TEXT = re.compile(
    r"(?P<image>!\[\]\((?P<path>[^)]+\.png)\))\s*"
    r"<!-- Start of picture text -->(?P<text>.*?)<!-- End of picture text -->",
    flags=re.DOTALL,
)
VECTOR_CAPTION_GAP = 42
VECTOR_HORIZONTAL_MARGIN = 8
VECTOR_VERTICAL_MARGIN = 6


@dataclass(frozen=True)
class FigureFallback:
    figure: str
    caption: str
    name: str
    source_images: frozenset[str]


def is_page_chrome_text(text: str) -> bool:
    compact = re.sub(r"<[^>]+>|\s+", "", text)
    if "系统架构设计师考试32小时通关" in compact:
        return True
    if re.fullmatch(r"(?:第)?\d+小时(?:第)?|小时\d+第", compact):
        return True
    return len(compact) <= 32 and bool(re.fullmatch(r".*第\d+小时", compact))


def picture_caption(text: str) -> str | None:
    plain = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    plain = re.sub(r"\s+", " ", plain).strip()
    match = re.search(r"图\s*\d+\s*[.．]\s*\d+.*", plain)
    return match.group(0).strip() if match else None


def clean_picture_text(markdown: str) -> tuple[str, set[str]]:
    chrome_names: set[str] = set()

    def replace(match: re.Match[str]) -> str:
        image = match.group("image")
        if is_page_chrome_text(match.group("text")):
            chrome_names.add(Path(match.group("path")).name)
            return ""
        caption = picture_caption(match.group("text"))
        return f"{image}\n\n{caption}\n" if caption else image

    markdown = PICTURE_TEXT.sub(replace, markdown)
    markdown = re.sub(
        r"<!-- Start of picture text -->.*?<!-- End of picture text -->",
        "",
        markdown,
        flags=re.DOTALL,
    )
    return markdown, chrome_names


def markdown_figure_captions(markdown: str) -> set[str]:
    captions = set()
    for line in markdown.splitlines():
        match = FIGURE_CAPTION.match(line.lstrip("# ").strip())
        if match:
            captions.add(f"{match.group(1)}.{match.group(2)}")
    return captions


def public_image_name(name: str) -> str:
    """Use a URL-safe filename because hosting platforms may decode '+' in paths."""
    _, marker, suffix = name.rpartition(".pdf-")
    if marker:
        return f"page-{suffix}"
    if re.fullmatch(r"[A-Za-z0-9._-]+", name):
        return name
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]
    return f"image-{digest}{Path(name).suffix.lower()}"


def normalize_public_image_names(image_dir: Path) -> dict[str, str]:
    renamed: dict[str, str] = {}
    for image in sorted(image_dir.glob("*.png")):
        target_name = public_image_name(image.name)
        if target_name == image.name:
            continue
        target = image.with_name(target_name)
        if target.exists():
            raise RuntimeError(f"Image filename collision: {target_name}")
        image.rename(target)
        renamed[image.name] = target_name
    return renamed


def source_picture_boxes(
    pdf_path: Path, pages: list[int]
) -> dict[int, list[tuple[int, pymupdf.Rect]]]:
    """Map pymupdf4llm's generated image names back to their source bounds."""
    chunks = pymupdf4llm.to_markdown(
        str(pdf_path), pages=pages, page_chunks=True, write_images=False
    )
    boxes: dict[int, list[tuple[int, pymupdf.Rect]]] = {}
    for chunk in chunks:
        page_number = chunk["metadata"]["page_number"]
        boxes[page_number] = [
            (box["index"], pymupdf.Rect(box["bbox"]))
            for box in chunk["page_boxes"]
            if box["class"] == "picture"
        ]
    return boxes


def figure_fallbacks(
    pdf_path: Path,
    pages: list[int],
    image_dir: Path,
    existing_captions: set[str],
    picture_boxes: dict[int, list[tuple[int, pymupdf.Rect]]],
) -> dict[str, FigureFallback]:
    """Render vector figures and figures whose caption was omitted by extraction."""
    fallbacks: dict[str, FigureFallback] = {}
    document = pymupdf.open(pdf_path)
    try:
        for page_number in pages:
            page = document[page_number]
            paths = [
                path
                for path in page.get_drawings()
                if path["rect"] in page.rect
                and path["rect"].width < page.rect.width * 0.9
                and path["rect"].height < page.rect.height * 0.65
                and (path["rect"].width > 3 or path["rect"].height > 3)
            ]
            clusters = [
                rect
                for rect in page.cluster_drawings(
                    drawings=paths, x_tolerance=20, y_tolerance=20
                )
                if rect.width >= 30 and rect.height >= 30
            ]
            image_rects = [
                pymupdf.Rect(info["bbox"])
                for info in page.get_image_info()
                if info["bbox"][2] - info["bbox"][0] < page.rect.width * 0.75
                and info["bbox"][3] - info["bbox"][1] < page.rect.height * 0.65
            ]
            graphics = [(rect, True) for rect in clusters] + [
                (rect, False) for rect in image_rects
            ]

            for block in page.get_text("dict")["blocks"]:
                if block["type"] != 0:
                    continue
                for line in block["lines"]:
                    text = "".join(span["text"] for span in line["spans"]).strip()
                    match = FIGURE_CAPTION.match(text)
                    if not match:
                        continue

                    figure = f"{match.group(1)}.{match.group(2)}"
                    caption = pymupdf.Rect(line["bbox"])
                    candidates = [
                        (rect, is_vector)
                        for rect, is_vector in graphics
                        if 0 <= caption.y0 - rect.y1 <= VECTOR_CAPTION_GAP
                        and rect.x1 >= caption.x0 - 64
                        and rect.x0 <= caption.x1 + 64
                    ]
                    if not candidates or figure in fallbacks:
                        continue

                    vector_candidates = [
                        candidate for candidate in candidates if candidate[1]
                    ]
                    graphic, is_vector = min(
                        vector_candidates or candidates,
                        key=lambda item: (
                            caption.y0 - item[0].y1,
                            abs(item[0].x0 + item[0].x1 - caption.x0 - caption.x1),
                            not item[1],
                        ),
                    )
                    if not is_vector and figure in existing_captions:
                        continue

                    changed = True
                    while changed:
                        changed = False
                        nearby = graphic + (-32, -32, 32, 32)
                        for image_rect in image_rects:
                            if (
                                image_rect.y1 > caption.y0 - 4
                                or image_rect.y0 < graphic.y0 - 12
                                or not image_rect.intersects(nearby)
                            ):
                                continue
                            merged = graphic | image_rect
                            if merged != graphic:
                                graphic = merged
                                changed = True

                    clip = pymupdf.Rect(
                        graphic.x0 - VECTOR_HORIZONTAL_MARGIN,
                        graphic.y0 - VECTOR_VERTICAL_MARGIN,
                        graphic.x1 + VECTOR_HORIZONTAL_MARGIN,
                        min(graphic.y1 + 4, caption.y0 - 2),
                    )
                    clip &= page.rect
                    name = f"{pdf_path.name}-{page.number + 1:04d}-vector-{figure.replace('.', '-')}.png"
                    page.get_pixmap(clip=clip, dpi=160, alpha=False).save(image_dir / name)
                    source_images = frozenset(
                        f"{pdf_path.name}-{page.number + 1:04d}-{index:02d}.png"
                        for index, image_box in picture_boxes.get(page.number + 1, [])
                        if clip.contains(image_box)
                    )
                    fallbacks[figure] = FigureFallback(
                        figure, text, name, source_images
                    )
    finally:
        document.close()
    return fallbacks


def insert_figure_fallbacks(
    markdown: str, fallbacks: dict[str, FigureFallback]
) -> tuple[str, set[str], set[str]]:
    """Replace image fragments, or insert a complete figure after its reference."""
    replaced_names: set[str] = set()
    used_fallbacks: set[str] = set()
    for fallback in fallbacks.values():
        chapter, number = fallback.figure.split(".")
        caption = re.compile(
            rf"(?m)^(?:#{{1,6}}\s*)?图\s*{chapter}\s*[.．]\s*{number}(?=\s|$|[^\d]).*$"
        ).search(markdown)
        if caption:
            references = list(IMAGE_REFERENCE.finditer(markdown, 0, caption.start()))
            image_group = []
            cursor = caption.start()
            for reference in reversed(references):
                if markdown[reference.end() : cursor].strip():
                    break
                image_group.append(reference)
                cursor = reference.start()

            if image_group:
                first = image_group[-1]
                start = first.start()
                replaced_names.update(Path(reference.group(1)).name for reference in image_group)
            else:
                start = caption.start()

            markdown = markdown[:start] + f"![]({fallback.name})\n\n" + markdown[caption.start() :]
            replaced_names.update(fallback.source_images)
            used_fallbacks.add(fallback.name)
            continue

        reference = re.compile(
            rf"(?m)^.*?图\s*{chapter}\s*[.．]\s*{number}(?=\s|$|[^\d]).*$"
        ).search(markdown)
        if reference:
            image_group = []
            cursor = reference.end()
            for image in IMAGE_REFERENCE.finditer(markdown, cursor):
                if markdown[cursor : image.start()].strip():
                    break
                image_group.append(image)
                cursor = image.end()
            replaced_names.update(Path(image.group(1)).name for image in image_group)
            insertion = f"\n\n![]({fallback.name})\n\n{fallback.caption}\n"
            markdown = markdown[: reference.end()] + insertion + markdown[cursor:]
            replaced_names.update(fallback.source_images)
            used_fallbacks.add(fallback.name)
    return markdown, replaced_names, used_fallbacks


def clean_markdown(
    markdown: str,
    chapter: int,
    title: str,
    image_dir: Path,
    fallbacks: dict[str, FigureFallback],
    chrome_names: set[str],
) -> str:
    markdown = markdown.replace("<u>", "").replace("</u>", "")
    markdown = markdown.replace("<<", "&lt;&lt;").replace(">>", "&gt;&gt;")
    markdown = re.sub(r"^\*\*\d{1,3}\*\*\s*$", "", markdown, flags=re.MULTILINE)
    markdown, replaced_names, used_fallbacks = insert_figure_fallbacks(markdown, fallbacks)

    noise_names = chrome_names | replaced_names | {
        fallback.name for fallback in fallbacks.values() if fallback.name not in used_fallbacks
    }
    for image in image_dir.glob("*.png"):
        if image.name in noise_names:
            noise_names.add(image.name)
            image.unlink()

    renamed_images = normalize_public_image_names(image_dir)

    def rewrite_image(match: re.Match[str]) -> str:
        name = Path(match.group(1)).name
        if name in noise_names:
            return ""
        public_name = renamed_images.get(name, name)
        if not (image_dir / public_name).exists():
            return ""
        return f"![](/images/ch{chapter:02d}/{public_name})"

    markdown = IMAGE_REFERENCE.sub(rewrite_image, markdown)
    markdown = re.sub(r"^# .*?$", f"# 第 {chapter} 小时 {title}", markdown, count=1, flags=re.MULTILINE)
    markdown = re.sub(
        r"^\s*[-*]\s+((?:（\d+）|\d+．))",
        r"\1",
        markdown,
        flags=re.MULTILINE,
    )
    markdown = re.sub(r"<br>第\s*\d+\s*小时", "", markdown)
    markdown = re.sub(r"[ \t]+$", "", markdown, flags=re.MULTILINE)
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
        pages = list(range(start_page - 1, end_page))
        markdown = pymupdf4llm.to_markdown(
            str(pdf_path),
            pages=pages,
            write_images=True,
            image_path=str(image_dir),
            image_format="png",
            dpi=160,
            page_chunks=False,
        )
        markdown, chrome_names = clean_picture_text(markdown)
        picture_boxes = source_picture_boxes(pdf_path, pages)
        fallbacks = figure_fallbacks(
            pdf_path,
            pages,
            image_dir,
            markdown_figure_captions(markdown),
            picture_boxes,
        )
        cleaned = clean_markdown(
            markdown, number, title, image_dir, fallbacks, chrome_names
        )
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
