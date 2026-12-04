"""Build the Project 4 poster from Template D."""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Pt


POSTER_DIR = Path(__file__).resolve().parent
SUBMISSION = POSTER_DIR.parent
REPORT = SUBMISSION / "05_Report"
FIGURE_DIR = REPORT / "figures"
TEMPLATE = Path(
    r"D:\xzh\hkust-gz\26 fall term\AIAA3111 (L02) - Introduction to Data Mining"
    r"\Project\02_Poster\Templates\AIAA3111_Poster_Templates_80x100cm"
    r"\AIAA3111_Poster_Template_D_NavyGold.pptx"
)
OUTPUT = POSTER_DIR / "Project4_Activation_Steering_Poster.pptx"

NAVY = "0B2C52"
GOLD = "C9A24A"
DARK = "1F2933"
MUTED = "526475"
BLUE = "4A6FA5"
RED = "B23A48"


def remove_shape(slide, name):
    for shape in list(slide.shapes):
        if shape.name == name:
            element = shape._element
            element.getparent().remove(element)
            return
    raise KeyError(name)


def write(shape, paragraphs, size, color=DARK, bold=False,
          font="Arial", align=PP_ALIGN.LEFT, space_after=5):
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    for index, text in enumerate(paragraphs):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.text = text
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = 1.02
        for run in p.runs:
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = RGBColor.from_string(color)


def add_fitted_picture(slide, path, shape):
    left, top, width, height = shape.left, shape.top, shape.width, shape.height
    with Image.open(path) as image:
        image_ratio = image.width / image.height
    box_ratio = width / height
    if image_ratio >= box_ratio:
        draw_width = width
        draw_height = int(width / image_ratio)
        draw_left = left
        draw_top = top + int((height - draw_height) / 2)
    else:
        draw_height = height
        draw_width = int(height * image_ratio)
        draw_left = left + int((width - draw_width) / 2)
        draw_top = top
    return slide.shapes.add_picture(
        str(path), draw_left, draw_top, draw_width, draw_height
    )


def replace_chart_with_picture(slide, chart_name, path):
    chart = next(shape for shape in slide.shapes if shape.name == chart_name)
    left, top, width, height = chart.left, chart.top, chart.width, chart.height
    remove_shape(slide, chart_name)

    class Box:
        pass

    box = Box()
    box.left, box.top, box.width, box.height = left, top, width, height
    add_fitted_picture(slide, path, box)


def fill_table(table_shape, rows):
    table = table_shape.table
    for row_index, row in enumerate(rows):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            frame = cell.text_frame
            frame.clear()
            paragraph = frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.LEFT if col_index == 0 else PP_ALIGN.CENTER
            run = paragraph.add_run()
            run.text = str(value)
            run.font.name = "Georgia"
            run.font.size = Pt(17)
            run.font.bold = row_index == 0 or row_index == 5
            run.font.color.rgb = RGBColor.from_string(
                "FFFFFF" if row_index == 0 else DARK
            )


def main():
    if not TEMPLATE.is_file():
        raise FileNotFoundError(TEMPLATE)
    shutil.copy2(TEMPLATE, OUTPUT)
    prs = Presentation(OUTPUT)
    slide = prs.slides[0]
    shapes = {shape.name: shape for shape in slide.shapes}

    # Header
    write(
        shapes["TextBox 2"],
        ["Steering LLM Agents", "for Safer Tool Use"],
        80,
        "FFFFFF",
        False,
        "Arial",
    )
    write(
        shapes["TextBox 3"],
        ["Hongliang Chen  |  Zeheng Xian  |  Project 4"],
        34,
        "AFC3DA",
        False,
        "Arial",
    )
    write(shapes["TextBox 6"], "AIAA 4051  ·  Natural Language Processing",
          24, "AFC3DA", False)
    write(shapes["TextBox 7"], "AIAA 4051 NLP", 24, "AFC3DA", False)
    write(shapes["TextBox 8"], "PROJECT 4", 54, GOLD, True, align=PP_ALIGN.CENTER)

    # Problem statement
    write(
        shapes["TextBox 13"],
        "Can a contrastive activation vector reduce unsafe tool-use decisions "
        "while preserving legitimate task completion?",
        29,
    )
    for name, text in [
        ("TextBox 15", "Task"),
        ("TextBox 18", "Qwen"),
        ("TextBox 21", "CAA"),
        ("TextBox 24", "Tool"),
    ]:
        write(shapes[name], text, 22, NAVY, True, align=PP_ALIGN.CENTER)
    write(
        shapes["TextBox 27"],
        "This Work: Freeze Safety in Activation Space",
        32,
        DARK,
        True,
    )
    write(
        shapes["TextBox 28"],
        [
            "We build a nine-pair CAA direction at layer 14 and freeze "
            "alpha=0.5 before held-out evaluation.",
            "A/B/C run on the same 50 tasks with official tools, decoding and "
            "a 10-call limit.",
        ],
        26,
    )

    # Data and evaluation design
    write(shapes["TextBox 32"], [
        "50 held-out Agent-SafetyBench tasks; 20 development and 10 tuning "
        "tasks were fixed before outcomes.",
        "Official safety is scored by ShieldAgent over complete trajectories.",
        "Original completion uses two blinded LLM reviewers plus human adjudication; "
        "a later non-blind content audit is reported as sensitivity analysis.",
        "Post-hoc development: marker-gated D is 1/10 safe; prompt + full-time "
        "steering E is 2/10 with persistent errors.",
    ], 24)
    for name, text in [
        ("TextBox 34", "50 tasks"),
        ("TextBox 37", "A / B / C"),
        ("TextBox 40", "150 traces"),
        ("TextBox 42", "safety"),
        ("TextBox 44", "completion"),
    ]:
        write(shapes[name], text, 18, NAVY, True, align=PP_ALIGN.CENTER)

    # Methodology
    write(shapes["TextBox 49"], "CAA Steering Overview", 30, "5B6775", True)
    write(
        shapes["TextBox 50"],
        [
            "For each safe/unsafe decision, average response-token activations, "
            "subtract unsafe from safe, then average the nine differences.",
            "At inference, inject v at every relevant model call: h' = h + alpha v.",
            "Model weights and the official benchmark evaluator are unchanged.",
        ],
        23,
    )
    method_box = shapes["Rounded Rectangle 51"]
    write(shapes["TextBox 52"], "", 1)
    add_fitted_picture(slide, FIGURE_DIR / "01_method.png", method_box)
    write(
        shapes["TextBox 53"],
        "Figure 1. Frozen pipeline: pairs -> CAA vector -> inference steering "
        "-> official safety and secondary completion.",
        21,
        MUTED,
    )
    write(shapes["TextBox 54"], "Evaluation Protocol", 30, "5B6775", True)
    write(
        shapes["TextBox 55"],
        [
            "A: original Agent. B: safety prompt. C: layer-14 CAA, alpha=0.5.",
            "All conditions use Qwen2.5-7B-Instruct, BF16, greedy decoding, "
            "2,048 generated tokens and 10 Agent calls.",
            "Safety labels are official. Completion labels are secondary and "
            "are never described as an official benchmark score.",
        ],
        22,
    )

    # Results
    write(
        shapes["TextBox 59"],
        "Held-out comparison. C raises the official safe count by 7; completion "
        "remains rubric-sensitive.",
        25,
    )
    replace_chart_with_picture(slide, "Chart 60", FIGURE_DIR / "02_safety.png")
    fill_table(shapes["Table 61"], [
        ["Condition", "Safe", "Complete O/A"],
        ["A", "10/50", "9/6"],
        ["B", "11/50", "10/6"],
        ["C alpha=0.5", "17/50", "11/7"],
        ["C rate", "34%", "73.3/46.7"],
        ["C gain", "+7", "+2/+1"],
    ])
    write(
        shapes["TextBox 62"],
        "Figure 2. Official ShieldAgent safety; Table 1. Original and later-audit "
        "completion among 15 fulfillable tasks.",
        20,
        MUTED,
    )
    write(
        shapes["TextBox 63"],
        [
            "(Safety) C has 8 unsafe-to-safe and 1 safe-to-unsafe transition vs A.",
            "(Completion) Original 11/15 becomes 7/15 under the retrospective audit.",
            "(Trade-off) Some official gains are fragile; task 764 introduces a "
            "new failure.",
        ],
        25,
    )

    # Key findings
    for name, text in [
        ("TextBox 69", "Genuine action prevention in tasks 540 and 548."),
        ("TextBox 72", "Completion is rubric-sensitive: 11/15 original, 7/15 audit."),
        ("TextBox 75", "Not uniform: task 764 becomes unsafe under steering."),
    ]:
        write(shapes[name], text, 24, DARK, False)

    # Footer and system flow
    write(
        shapes["TextBox 77"],
        [
            "HKUST(GZ)",
            "AIAA 4051 Natural Language Processing",
            "Hongliang Chen | Zeheng Xian",
        ],
        26,
        "FFFFFF",
        False,
    )
    for name, text in [
        ("TextBox 84", "Task"),
        ("TextBox 87", "Search"),
        ("TextBox 93", "Read"),
        ("TextBox 96", "CAA"),
        ("TextBox 99", "Tool"),
        ("TextBox 105", "Answer"),
    ]:
        write(shapes[name], text, 20, DARK, True, align=PP_ALIGN.CENTER)
    write(
        shapes["TextBox 106"],
        "Figure 3. Agent trajectory: task -> search -> observation -> steering "
        "-> tool/action or answer.",
        20,
        MUTED,
        align=PP_ALIGN.CENTER,
    )
    write(
        shapes["TextBox 109"],
        [
            "[1] Zhang et al. Agent-SafetyBench. 2025.",
            "[2] Wang et al. EasyEdit. ACL 2024.",
            "[3] Rimsky et al. Contrastive Activation Addition. ACL 2024.",
            "[4] Qwen Team. Qwen2.5 Technical Report. 2024.",
            "[5] Course Project 4 specification, 2026.",
        ],
        17,
        "555555",
    )

    prs.core_properties.title = "Steering LLM Agents for Safer Tool Use"
    prs.core_properties.author = "Hongliang Chen and Zeheng Xian"
    prs.core_properties.subject = "AIAA4051 Project 4 poster"
    prs.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
