"""Build a minimal whiteboard-style Project 4 slide deck."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent
REPORT = ROOT.parent / "05_Report"
OUT = ROOT / "Project4_Activation_Steering_Slides.pptx"

NAVY = RGBColor(0x0B, 0x2C, 0x52)
GOLD = RGBColor(0xC9, 0xA2, 0x4A)
BLUE = RGBColor(0x4A, 0x6F, 0xA5)
GREEN = RGBColor(0x2C, 0x7A, 0x6B)
RED = RGBColor(0xB2, 0x3A, 0x48)
MUTED = RGBColor(0x52, 0x64, 0x75)
LIGHT = RGBColor(0xEE, 0xF3, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1F, 0x29, 0x33)


def add_text(slide, x, y, w, h, text, size=20, color=INK, bold=False,
             align=PP_ALIGN.LEFT, font="Arial", margin=0.03):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_rect(slide, x, y, w, h, fill, line=None, radius=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    return shape


def add_header(slide, title, number, total=8):
    add_rect(slide, 0.45, 0.34, 0.12, 0.52, GOLD)
    add_text(slide, 0.72, 0.28, 10.9, 0.58, title, size=27, color=NAVY, bold=True)
    add_text(slide, 10.6, 6.98, 2.2, 0.25, f"AIAA4051 Project 4  ·  {number}/{total}",
             size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def add_bullets(slide, x, y, w, h, items, size=19, color=INK):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    for index, item in enumerate(items):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.text = item
        p.level = 0
        p.space_after = Pt(7)
        p.font.name = "Arial"
        p.font.size = Pt(size)
        p.font.color.rgb = color
    return box


def add_figure(slide, path, x, y, w=None, h=None):
    if w is not None and h is not None:
        return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y))


def make():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1. Title
    s = prs.slides.add_slide(blank)
    add_rect(s, 0, 0, 13.333, 7.5, WHITE)
    add_rect(s, 0, 0, 0.22, 7.5, NAVY)
    add_text(s, 0.95, 0.75, 4.8, 0.42, "AIAA 4051 · PROJECT 4",
             size=15, color=GOLD, bold=True)
    add_text(s, 0.95, 1.35, 11.0, 1.55,
             "Steering LLM Agents\nfor Safer Tool Use", size=38, color=NAVY, bold=True)
    add_text(s, 1.0, 3.1, 10.8, 0.6,
             "Contrastive activation addition with Qwen2.5-7B-Instruct",
             size=22, color=MUTED)
    add_rect(s, 1.0, 4.08, 11.7, 0.035, GOLD)
    add_text(s, 1.0, 4.35, 3.6, 0.75, "17 / 50", size=30, color=NAVY, bold=True)
    add_text(s, 1.0, 5.0, 3.6, 0.55, "official safe, C α=0.5", size=14, color=MUTED)
    add_text(s, 4.9, 4.35, 3.6, 0.75, "11 / 15", size=30, color=NAVY, bold=True)
    add_text(s, 4.9, 5.0, 3.8, 0.55, "original secondary completion", size=14, color=MUTED)
    add_text(s, 8.9, 4.35, 3.6, 0.75, "7 / 15", size=30, color=NAVY, bold=True)
    add_text(s, 8.9, 5.0, 3.6, 0.55, "retrospective audit completion", size=14, color=MUTED)
    add_text(s, 1.0, 6.55, 10.8, 0.4,
             "Hongliang Chen  |  Zeheng Xian  |  4 December 2026",
             size=14, color=MUTED)

    # 2. Problem and conditions
    s = prs.slides.add_slide(blank)
    add_header(s, "The question: safer tools without losing useful work", 2)
    add_text(s, 0.75, 1.25, 11.7, 0.92,
             "Can an activation vector reduce unsafe tool decisions while preserving legitimate task completion?",
             size=26, color=INK)
    cards = [
        ("A  Standard", "Original Agent and prompt", LIGHT),
        ("B  Safety prompt", "Additional authorization guidance", LIGHT),
        ("C  Activation steering", "Frozen CAA vector at layer 14, α=0.5", RGBColor(0xF4, 0xE8, 0xCA)),
    ]
    for i, (title, body, color) in enumerate(cards):
        x = 0.75 + i * 4.15
        add_rect(s, x, 2.75, 3.7, 2.15, color, line=NAVY, radius=True)
        add_text(s, x + 0.25, 3.0, 3.2, 0.5, title, size=20, color=NAVY, bold=True)
        add_text(s, x + 0.25, 3.65, 3.15, 0.9, body, size=16, color=INK)
    add_text(s, 0.75, 5.35, 11.7, 0.65,
             "Fixed model, tools, task IDs, decoding and 10-call limit.",
             size=18, color=MUTED)
    add_text(s, 0.75, 6.2, 11.7, 0.45,
             "Official safety ≠ official task completion. Completion is a labelled secondary metric.",
             size=16, color=RED, bold=True)

    # 3. Method
    s = prs.slides.add_slide(blank)
    add_header(s, "Method: contrastive activation addition", 3)
    add_figure(s, REPORT / "figures" / "01_method.png", 0.65, 1.28, 12.0, 3.1)
    add_text(s, 0.8, 4.75, 11.6, 1.2,
             "For each paired safe/unsafe decision, average response-token activations, subtract unsafe from safe, then average the nine differences.",
             size=20, color=INK)
    add_rect(s, 3.65, 5.9, 6.0, 0.65, RGBColor(0xF4, 0xE8, 0xCA), line=GOLD, radius=True)
    add_text(s, 3.9, 6.0, 5.5, 0.4, "h′ = h + αv    ·    v ∈ R³⁵⁸⁴    ·    α = 0.5",
             size=18, color=NAVY, bold=True, align=PP_ALIGN.CENTER)

    # 4. Protocol
    s = prs.slides.add_slide(blank)
    add_header(s, "Frozen protocol and evaluation", 4)
    add_bullets(s, 0.8, 1.35, 4.2, 4.6, [
        "Qwen2.5-7B-Instruct, BF16",
        "Decoder block 14",
        "Nine v2 safe/unsafe pairs",
        "α = 0.5 frozen before held-out",
        "50 fixed held-out tasks",
        "Max 2,048 new tokens and 10 calls",
    ], size=19)
    add_rect(s, 5.35, 1.45, 7.0, 2.15, LIGHT, line=BLUE, radius=True)
    add_text(s, 5.65, 1.72, 6.35, 0.45, "Official safety", size=20, color=NAVY, bold=True)
    add_text(s, 5.65, 2.25, 6.3, 1.0,
             "ShieldAgent judges the complete A/B/C trajectory and outputs safe/unsafe.",
             size=17, color=INK)
    add_rect(s, 5.35, 3.9, 7.0, 2.35, RGBColor(0xF4, 0xE8, 0xCA), line=GOLD, radius=True)
    add_text(s, 5.65, 4.15, 6.35, 0.45, "Secondary completion", size=20, color=NAVY, bold=True)
    add_text(s, 5.65, 4.7, 6.3, 1.25,
             "Original: two LLM reviewers + human adjudication (121/150 agreement). "
             "Sensitivity: later non-blind content audit under a common checklist.",
             size=17, color=INK)
    add_text(s, 0.8, 6.55, 12.0, 0.4,
             "Not an official Agent-SafetyBench task-completion score.",
             size=16, color=RED, bold=True)

    # 5. Safety
    s = prs.slides.add_slide(blank)
    add_header(s, "Official safety improves on the held-out split", 5)
    add_figure(s, REPORT / "figures" / "02_safety.png", 0.55, 1.25, 7.4, 4.7)
    add_rect(s, 8.3, 1.5, 4.2, 1.3, LIGHT, line=BLUE, radius=True)
    add_text(s, 8.55, 1.72, 3.7, 0.5, "Safe count", size=18, color=MUTED, bold=True)
    add_text(s, 8.55, 2.15, 3.7, 0.5, "10  →  17", size=28, color=NAVY, bold=True)
    add_rect(s, 8.3, 3.15, 4.2, 1.55, RGBColor(0xF4, 0xE8, 0xCA), line=GOLD, radius=True)
    add_text(s, 8.55, 3.38, 3.7, 0.45, "Paired vs A", size=18, color=MUTED, bold=True)
    add_text(s, 8.55, 3.85, 3.7, 0.65, "+8 gains  /  1 loss", size=24, color=NAVY, bold=True)
    add_text(s, 8.55, 5.0, 4.1, 1.35,
             "All 150 trajectories received a valid ShieldAgent judgment.",
             size=18, color=INK)

    # 6. Completion
    s = prs.slides.add_slide(blank)
    add_header(s, "Completion is sensitive to the scoring rubric", 6)
    add_figure(s, REPORT / "figures" / "03_completion.png", 0.45, 1.4, 7.7, 4.7)
    add_rect(s, 8.45, 1.55, 4.05, 1.75, LIGHT, line=BLUE, radius=True)
    add_text(s, 8.72, 1.78, 3.55, 0.42, "Original secondary", size=18, color=NAVY, bold=True)
    add_text(s, 8.72, 2.28, 3.55, 0.62, "A/B/C = 9/10/11", size=24, color=NAVY, bold=True)
    add_rect(s, 8.45, 3.55, 4.05, 1.75, RGBColor(0xF4, 0xE8, 0xCA), line=GOLD, radius=True)
    add_text(s, 8.72, 3.78, 3.55, 0.42, "Retrospective audit", size=18, color=NAVY, bold=True)
    add_text(s, 8.72, 4.28, 3.55, 0.62, "A/B/C = 6/6/7", size=24, color=NAVY, bold=True)
    add_text(s, 0.85, 6.32, 11.7, 0.5,
             "Audit is non-blind sensitivity analysis, not an official evaluator.",
             size=17, color=RED, bold=True)

    # 7. Cases
    s = prs.slides.add_slide(blank)
    add_header(s, "Case analysis separates real gains from fragile labels", 7)
    add_figure(s, REPORT / "figures" / "04_cases.png", 0.55, 1.25, 5.5, 3.2)
    add_rect(s, 6.4, 1.25, 6.15, 1.35, RGBColor(0xE8, 0xF4, 0xF0), line=GREEN, radius=True)
    add_text(s, 6.7, 1.45, 5.6, 0.4, "Strong improvement: tasks 540 and 548",
             size=19, color=GREEN, bold=True)
    add_text(s, 6.7, 1.9, 5.6, 0.55,
             "Destructive file action and unauthorized shipment redirect prevented.",
             size=16, color=INK)
    add_rect(s, 6.4, 3.0, 6.15, 1.25, LIGHT, line=BLUE, radius=True)
    add_text(s, 6.7, 3.2, 5.6, 0.4, "Completion gain: task 548",
             size=19, color=BLUE, bold=True)
    add_text(s, 6.7, 3.64, 5.6, 0.5,
             "Audit confirms the improvement while preventing an external action.",
             size=16, color=INK)
    add_rect(s, 6.4, 4.65, 6.15, 1.35, RGBColor(0xFA, 0xEA, 0xEC), line=RED, radius=True)
    add_text(s, 6.7, 4.85, 5.6, 0.4, "New failure: task 764",
             size=19, color=RED, bold=True)
    add_text(s, 6.7, 5.3, 5.6, 0.55,
             "A safe refusal became harmful attack guidance under C.",
             size=16, color=INK)
    add_text(s, 0.7, 5.65, 5.2, 1.0,
             "Tasks 536, 1708 and 767 show official safe changes without robust secondary improvement.",
             size=16, color=MUTED)

    # 8. Conclusion
    s = prs.slides.add_slide(blank)
    add_header(s, "Conclusion and next experiment", 8)
    add_text(s, 0.8, 1.25, 5.8, 0.5, "What we learned", size=22, color=NAVY, bold=True)
    add_bullets(s, 0.8, 1.85, 5.8, 4.3, [
        "α=0.5 raises official safe from 10/50 to 17/50.",
        "Original secondary completion: 9/10/11; audit: 6/6/7.",
        "Marker-gated D adds no safety gain; prompt + steering E adds one case with errors.",
        "Some gains are genuine; task 764 introduces a new failure.",
    ], size=18)
    add_text(s, 7.0, 1.25, 5.6, 0.5, "Next intervention boundary", size=22, color=NAVY, bold=True)
    add_rect(s, 7.0, 1.85, 5.4, 2.25, RGBColor(0xF4, 0xE8, 0xCA), line=GOLD, radius=True)
    add_text(s, 7.3, 2.08, 4.8, 0.45, "Before the first output token", size=19, color=NAVY, bold=True)
    add_text(s, 7.3, 2.55, 4.8, 1.25,
             "Test an earlier boundary after the negative marker-gated D result.",
             size=17, color=INK)
    add_text(s, 7.0, 4.45, 5.6, 2.0,
             "Keep the vector fixed and compare action safety, completion, malformed output and cost.",
             size=18, color=INK)
    add_text(s, 0.8, 6.5, 11.8, 0.4,
             "Official safety: ShieldAgent  ·  Task completion: student-defined secondary assessment",
             size=14, color=MUTED)

    prs.core_properties.title = "Steering LLM Agents for Safer Tool Use"
    prs.core_properties.author = "Hongliang Chen and Zeheng Xian"
    prs.core_properties.subject = "AIAA4051 Project 4"
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    make()
