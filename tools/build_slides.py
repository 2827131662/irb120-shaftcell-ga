"""Build the 20-slide course-defense deck from the verified experiment bundle."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "slide_assets"
ASSETS.mkdir(parents=True, exist_ok=True)
SUMMARY = json.loads((ROOT / "out" / "summary.json").read_text(encoding="utf-8"))
BEST = json.loads((ROOT / "out" / "best_schedule.json").read_text(encoding="utf-8"))

# Palette
NAVY = "0B1F3A"
INK = "172B4D"
MUTED = "52637A"
BLUE = "2563EB"
CYAN = "0891B2"
TEAL = "0F766E"
AMBER = "D97706"
ORANGE = "EA580C"
RED = "DC2626"
VIOLET = "7C3AED"
GREEN = "059669"
PINK = "DB2777"
LIGHT = "F6F8FC"
WHITE = "FFFFFF"
LINE = "D9E2EC"
PALE_BLUE = "EAF2FF"
PALE_TEAL = "E7F5F2"
PALE_AMBER = "FFF5DE"
PALE_RED = "FEF2F2"
OP_COLORS = {"S2P": BLUE, "A2P": CYAN, "P2F": TEAL, "G2F": AMBER, "F2P": ORANGE, "B2P": VIOLET, "P2O": RED}
UNIT_COLORS = ["2563EB", "0F766E", "7C3AED", "D97706", "DB2777", "059669"]
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
TOTAL = 20


def col(h):
    return RGBColor.from_string(h)


def set_run(run, size, color=INK, bold=False, name=FONT, italic=False):
    run.font.size = Pt(size)
    run.font.color.rgb = col(color)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = name
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = rpr.makeelement(qn(tag), {})
            rpr.append(el)
        el.set("typeface", name)


def fill_shape(shape, fill, line=None, line_width=1.0):
    shape.fill.solid()
    shape.fill.fore_color.rgb = col(fill)
    if line:
        shape.line.color.rgb = col(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    try:
        shape.shadow.inherit = False
    except Exception:
        pass


def card(slide, x, y, w, h, fill=WHITE, line=LINE, radius=0.07, line_width=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        sh.adjustments[0] = radius
    except Exception:
        pass
    fill_shape(sh, fill, line, line_width)
    return sh


def rect(slide, x, y, w, h, fill, line=None, line_width=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    fill_shape(sh, fill, line, line_width)
    return sh


def circle(slide, x, y, d, fill, line=None, line_width=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    fill_shape(sh, fill, line, line_width)
    return sh


def text(slide, x, y, w, h, value, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, margin=0.0, spacing=1.05):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0)
    tf.vertical_anchor = anchor
    for i, line in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
        set_run(r, size, color, bold, FONT, italic)
    return tb


def bullets(slide, x, y, w, h, items, size=15, color=INK, accent=BLUE, gap=7, bullet_char="•"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.12
        p.space_before = Pt(0)
        p.space_after = Pt(gap)
        r = p.add_run()
        r.text = bullet_char + "  "
        set_run(r, size, accent, True)
        r = p.add_run()
        r.text = item
        set_run(r, size, color, False)
    return tb


def add_notes(slide, value):
    slide.notes_slide.notes_text_frame.text = value


def bg(slide, color=LIGHT):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = col(color)


def new_slide(color=LIGHT):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, color)
    return s


def header(slide, kicker, title, accent=BLUE, title_size=27):
    # small accent square and section kicker
    rect(slide, 0.65, 0.38, 0.10, 0.22, accent)
    text(slide, 0.84, 0.34, 8.0, 0.28, kicker, 10.5, accent, True)
    text(slide, 8.8, 0.34, 3.88, 0.25, "IRB 120  ×  GA  ×  SHAFT CELL", 8.5, "94A3B8", True, PP_ALIGN.RIGHT)
    text(slide, 0.65, 0.66, 12.05, 0.65, title, title_size, NAVY, True)
    rect(slide, 0.65, 1.39, 0.95, 0.035, accent)
    rect(slide, 1.69, 1.399, 10.99, 0.012, LINE)


def footer(slide, number, source=None, dark=False):
    c_line = "27405F" if dark else LINE
    c_muted = "A9BCD3" if dark else MUTED
    rect(slide, 0.65, 7.075, 12.03, 0.012, c_line)
    text(slide, 0.65, 7.14, 7.5, 0.22, "企业管理与先进制造生产 · 课程大作业", 8.0, c_muted)
    if source:
        text(slide, 4.8, 7.14, 6.5, 0.22, source, 7.7, c_muted, False, PP_ALIGN.CENTER)
    text(slide, 11.55, 7.14, 1.13, 0.22, f"{number:02d} / {TOTAL:02d}", 8.0, c_muted, True, PP_ALIGN.RIGHT)


def arrow_shape(slide, x, y, w, h, color="#94A3B8"):
    sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    fill_shape(sh, color)
    return sh


def pill(slide, x, y, w, h, value, fill, color=WHITE, size=12, bold=True, radius=0.25):
    sh = card(slide, x, y, w, h, fill, None, radius)
    tf = sh.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.03)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = value
    set_run(r, size, color, bold)
    return sh


def process_node(slide, x, y, w, h, code, sub, color, press=False):
    fill = PALE_RED if press else color
    outline = RED if press else None
    c_main = RED if press else WHITE
    c_sub = "B91C1C" if press else WHITE
    card(slide, x, y, w, h, fill, outline, 0.12, 1.2)
    text(slide, x + 0.02, y + 0.13, w - 0.04, 0.35, code, 19, c_main, True, PP_ALIGN.CENTER)
    text(slide, x + 0.02, y + 0.55, w - 0.04, 0.32, sub, 9.3, c_sub, False, PP_ALIGN.CENTER)


def picture(slide, path, x, y, w=None, h=None):
    if w is not None and h is None:
        with Image.open(path) as im:
            h = w * im.height / im.width
    if h is not None and w is None:
        with Image.open(path) as im:
            w = h * im.width / im.height
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return pic, w, h


def cropped_asset(name, top_px):
    src = ROOT / "figures" / name
    dst = ASSETS / ("slide_" + name)
    with Image.open(src) as im:
        im.crop((0, top_px, im.width, im.height)).save(dst, dpi=(220, 220))
    return dst


def kpi_card(slide, x, y, w, h, label, value, detail, color, detail_color=None, accent_top=True):
    card(slide, x, y, w, h, WHITE, LINE, 0.07)
    if accent_top:
        rect(slide, x + 0.07, y + 0.015, w - 0.14, 0.055, color)
    text(slide, x + 0.2, y + 0.16, w - 0.4, 0.3, label, 11, MUTED, True)
    text(slide, x + 0.2, y + 0.48, w - 0.4, 0.6, value, 29, color, True)
    text(slide, x + 0.2, y + h - 0.47, w - 0.4, 0.35, detail, 10.2, detail_color or MUTED)


M = SUMMARY
BASE = M["baseline_sequential"]["metrics"]
GA = M["ga_best"]["metrics"]
RR = M["round_robin_priority"]["metrics"]
RAND = M["random_priority"]
RANDM = RAND["best_metrics"]
ROB = M["ga_robustness"]
CHROM = M["ga_best"]["chromosome"]


# ---------------------------------------------------------------------------
# 1 Cover
# ---------------------------------------------------------------------------
s = new_slide(NAVY)
# abstract planning network on the right
c = "173752"
for xx, yy, dd in ((9.2, 0.55, 3.95), (9.95, 1.3, 2.45), (10.65, 2.0, 1.05)):
    shape = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(xx), Inches(yy), Inches(dd), Inches(dd))
    shape.fill.background()
    shape.line.color.rgb = col(c)
    shape.line.width = Pt(1.2)
# path nodes / lines, deliberately abstract
nodes = [(8.55, 3.25, BLUE), (9.55, 2.15, TEAL), (11.15, 2.65, AMBER), (10.35, 4.7, VIOLET), (11.85, 4.25, RED), (9.35, 5.15, CYAN)]
for a, b in zip(nodes, nodes[1:] + nodes[:1]):
    ln = s.shapes.add_connector(1, Inches(a[0]), Inches(a[1]), Inches(b[0]), Inches(b[1]))
    ln.line.color.rgb = col("31577A")
    ln.line.width = Pt(1.4)
for xx, yy, cc in nodes:
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(xx - 0.07), Inches(yy - 0.07), Inches(0.14), Inches(0.14))
    fill_shape(sh, cc)
for i, lab in enumerate(["S2P", "P2F", "G2F", "B2P", "P2O"]):
    xx, yy = [(8.55, 3.25), (9.55, 2.15), (11.15, 2.65), (10.35, 4.7), (11.85, 4.25)][i]
    text(s, xx - 0.25, yy - 0.34, 0.65, 0.24, lab, 7.5, "8FAFC8", True, PP_ALIGN.CENTER)
    text(s, xx + 0.12, yy - 0.04, 1.0, 0.24, "", 8, "8FAFC8")

rect(s, 0.65, 0.66, 0.12, 0.35, BLUE)
text(s, 0.95, 0.66, 8.5, 0.3, "企业管理与先进制造生产  /  课程大作业答辩", 12, "A9C7EA", True)
text(s, 0.65, 1.43, 8.7, 2.6,
     "基于遗传算法的\nABB IRB 120 工业机器人\n减速器轴系装配工作站", 31, WHITE, True, spacing=1.12)
rect(s, 0.68, 4.2, 0.9, 0.06, CYAN)
text(s, 0.65, 4.5, 8.2, 0.88, "路径规划与生产效能优化", 31, WHITE, True)
text(s, 0.68, 5.55, 8.2, 0.45, "—— 管理目标与工程约束耦合的建模、算法与仿真", 15, "A9C7EA")
rect(s, 0.68, 6.52, 1.35, 0.03, "31577A")
text(s, 0.68, 6.68, 5.1, 0.28, "机械设计制造及其自动化  ·  2026 年 12 月", 10.5, "A9C7EA")
text(s, 0.68, 7.04, 5.7, 0.25, "答辩汇报  /  irb120-shaftcell-ga", 8.5, "7190B2")
text(s, 9.05, 6.28, 3.15, 0.3, "PATH  /  PLAN  /  PERFORM", 9, "6E93B8", True, PP_ALIGN.RIGHT)
add_notes(s, "开场：各位老师好，我汇报的题目是《基于遗传算法的ABB IRB 120工业机器人减速器轴系装配工作站路径规划与生产效能优化》。这份作业不只写代码，也不是只谈管理，而是尝试把管理目标、机械装配约束和遗传算法放进一个可复现的模型里。")


# ---------------------------------------------------------------------------
# 2 Executive summary
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "结论先行  /  EXECUTIVE SUMMARY", "一页速览｜把压装等待变成有效作业，但代价同样真实", BLUE, 26.5)
cards = [
    ("批次完工时间", f"{GA['makespan_s']:.2f} s", f"基线 {BASE['makespan_s']:.2f} s  ·  ↓ 7.80%", BLUE, BLUE),
    ("理论批次产能", f"{GA['throughput_units_per_h']:.2f} 台/h", f"基线 {BASE['throughput_units_per_h']:.2f}  ·  ↑ 8.46%", TEAL, TEAL),
    ("机器人利用率", f"{GA['robot_utilization']*100:.2f}%", f"基线 {BASE['robot_utilization']*100:.2f}%  ·  ↑ 8.25 pp", GREEN, GREEN),
    ("平均流程时间", f"{GA['average_flow_time_s']:.2f} s", f"基线 {BASE['average_flow_time_s']:.2f} s  ·  ↑ 69.4%  ⚠", AMBER, RED),
]
for i, (lab, val, det, cc, dc) in enumerate(cards):
    kpi_card(s, 0.65 + i * 3.03, 1.62, 2.82, 1.85, lab, val, det, cc, dc)
card(s, 0.65, 3.77, 12.0, 1.48, NAVY, None, 0.08)
rect(s, 0.92, 4.02, 0.12, 0.96, CYAN)
text(s, 1.18, 3.97, 11.0, 0.33, "核心发现  /  WHY IT WORKS", 11.5, "8FE3EF", True)
text(s, 1.18, 4.36, 11.0, 0.72,
     "GA 没有找到更短的路：空程 99.70 → 105.33 s。但它把机器人空闲 79.20 → 51.25 s，\n"
     "用跨单元的齿轮装配填进了压装等待。", 17.5, WHITE, True, spacing=1.12)
card(s, 0.65, 5.52, 5.91, 1.16, WHITE, LINE, 0.07)
text(s, 0.9, 5.7, 5.45, 0.25, "方法", 10.5, BLUE, True)
text(s, 0.9, 6.02, 5.45, 0.46, "多集排列编码 GA  ×  资源状态解码  ×  同步 PTP 时间模型", 12.2, INK, True)
card(s, 6.74, 5.52, 5.91, 1.16, WHITE, LINE, 0.07)
text(s, 6.99, 5.7, 5.4, 0.25, "稳健性", 10.5, TEAL, True)
text(s, 6.99, 6.02, 5.4, 0.46, "10 个种子中 9 个到达同一最好 makespan；最差仍较基线短 6.48%", 12.2, INK, True)
text(s, 0.65, 6.86, 12.0, 0.2, "口径：6 台同规格轴系；确定性仿真；不含故障、换型与报废；结果为模型内相对比较。", 9.0, MUTED)
footer(s, 2, "数据：out/summary.json")
add_notes(s, "这一页先给结论。相对于顺序基线，GA 把批次时间降了7.80%、理论产能提高8.46%、机器人利用率提高8.25个百分点。但平均流程时间增加了69.4%，这是后面必须讨论的代价。请注意，空程时间反而更长，所以提升不是‘走更短路’，而是‘让等待期间有活干’。")


# ---------------------------------------------------------------------------
# 3 Why this cell?
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "01  /  问题提出", "从“机器换人”到“系统提效”：一个管理—工程耦合问题", BLUE, 26)
card(s, 0.65, 1.6, 5.88, 3.08, WHITE, LINE, 0.07)
rect(s, 0.65, 1.6, 0.09, 3.08, BLUE)
text(s, 0.95, 1.82, 5.0, 0.38, "管理视角  /  Management", 16, BLUE, True)
bullets(s, 0.96, 2.35, 5.2, 2.08, [
    "交期、产能、成本、现金占用往往同时约束",
    "设备利用率 ≠ OEE：流程时间与 WIP 同样是绩效",
    "局部提效，可能只是把等待转移给下游或客户",
], 14.2, INK, BLUE, 10)
card(s, 6.77, 1.6, 5.88, 3.08, WHITE, LINE, 0.07)
rect(s, 6.77, 1.6, 0.09, 3.08, TEAL)
text(s, 7.07, 1.82, 5.0, 0.38, "工程视角  /  Engineering", 16, TEAL, True)
bullets(s, 7.08, 2.35, 5.2, 2.08, [
    "IRB 120-3/0.6：3 kg 载荷、580 mm 腕心可达、0.01 mm 重复性",
    "7 道机器人取放/装配 + 2 次自动压装 + 双工位缓冲",
    "任务顺序会改变压机占用与缓冲 WIP，进而改变节拍",
], 14.2, INK, TEAL, 10)
card(s, 0.65, 4.95, 12.0, 1.34, PALE_BLUE, "BFDBFE", 0.08)
rect(s, 0.97, 5.22, 0.08, 0.8, BLUE)
text(s, 1.25, 5.1, 10.9, 0.32, "研究问题  /  RESEARCH QUESTION", 11, BLUE, True)
text(s, 1.25, 5.45, 10.9, 0.65,
     "在轴系装配先后关系、共享压机和有限缓冲约束下，如何规划机器人任务级访问路径，\n"
     "使批次节拍尽量短，并解释其对交付与在制品的代价？", 16.2, NAVY, True, spacing=1.1)
text(s, 0.65, 6.57, 12.0, 0.28, "关键词：任务级路径规划  ·  遗传算法  ·  生产效能  ·  在制品—交期权衡", 11.2, MUTED)
footer(s, 3, "依据：ABB 公开规格 [1-2]；OEE/精益/工厂物理 [24-27]")
add_notes(s, "管理上我们关心交期、产能、成本、库存和流程时间；工程上这些指标必须落到轴系装配顺序和机器人动作上。问题是：怎么安排 6 台单元的访问次序，并明确给出效率与在制品/流程时间的权衡。")


# ---------------------------------------------------------------------------
# 4 Framework, drawn natively
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "01  /  研究框架", "三层视角，一个闭环：从管理目标到可执行排程", BLUE, 27)
cols = [
    (0.65, "01  管理目标", BLUE, "产能 与\n交付", [
        "订单：6 台同规格轴系",
        "交期：批次完工时间",
        "效率：节拍、产能、机器人利用率",
        "代价：流程时间与在制品 WIP",
    ], "目标函数  J = T_batch + 0.04·T_travel"),
    (4.62, "02  工程对象", TEAL, "IRB 120\n轴系工作站", [
        "7 道机器人取放/装配工序",
        "2 次自动压装：轴承 A / B",
        "1 台共享压机 + 1 台机器人",
        "双工位缓冲，容量 2",
    ], "依据：ABB 规格书 + DH 几何 + 显式假设"),
    (8.59, "03  算法决策", AMBER, "遗传算法\n约束排程", [
        "多集排列：每个单号出现 7 次",
        "优先列表 + 资源可行性解码",
        "同步 PTP 时间嵌入适应度",
        "输出：动作序列、甘特图、KPI",
    ], "80 个体 × 140 代 × 10 个独立种子"),
]
for xx, kicker, cc, big, items, foot in cols:
    card(s, xx, 1.6, 3.44, 4.68, WHITE, LINE, 0.06)
    rect(s, xx + 0.18, 1.6, 1.02, 0.065, cc)
    text(s, xx + 0.25, 1.86, 2.95, 0.3, kicker, 11.2, cc, True)
    text(s, xx + 0.25, 2.3, 2.95, 0.9, big, 23, NAVY, True, spacing=1.08)
    bullets(s, xx + 0.25, 3.4, 2.94, 1.9, items, 12.6, INK, cc, 8)
    card(s, xx + 0.2, 5.55, 3.04, 0.49, "F1F5F9", None, 0.18)
    text(s, xx + 0.3, 5.68, 2.85, 0.24, foot, 8.8, MUTED, False, PP_ALIGN.CENTER)
for xx in (4.17, 8.14):
    arrow_shape(s, xx, 3.55, 0.36, 0.35, "94A3B8")
card(s, 0.65, 6.47, 12.0, 0.48, NAVY, None, 0.18)
text(s, 0.9, 6.53, 11.5, 0.34,
     "Plan  →  Do  →  Check  →  Act    ｜     可复现 · 可审计 · 可讨论", 15.5, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
footer(s, 4)
add_notes(s, "研究框架是三根柱子：管理目标定义评价，工程对象定义约束，算法决策负责在可行域里搜索。底部是 PDCA 闭环：模型结果不是结论的终点，要回到标准作业和现场验证。")


# ---------------------------------------------------------------------------
# 5 Object / shaft figure
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "02  /  工程对象", "研究对象｜一根输入轴、两只轴承、一个齿轮，两次压装", TEAL, 26)
p, ww, hh = picture(s, ROOT / "figures" / "fig03_shaft_module.png", 1.56, 1.5, w=10.2)
footer(s, 5, "示意为非零件图；载荷仅做质量初筛 [1-2]")
add_notes(s, "这就是被装配的对象：输入轴、轴承 A、齿轮、轴承 B。流程是先压 A、装齿轮、再压 B。图上的载荷卡只是质量初筛：本体额定3公斤，工具加最大零件1.37公斤，余量1.63公斤。真正的腕部力矩、惯量和压装工艺还需要工程校核。")


# ---------------------------------------------------------------------------
# 6 Layout / checks
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "02  /  工作站布局", "布局与可达性｜7 个服务点都在 580 mm 腕心域内", TEAL, 26)
picture(s, ROOT / "figures" / "fig02_workstation_layout.png", 0.56, 1.43, w=7.2)
# right panel
card(s, 8.24, 1.54, 4.45, 5.17, WHITE, LINE, 0.06)
text(s, 8.52, 1.76, 3.8, 0.3, "关键校核  /  VERIFICATION", 11.2, TEAL, True)
checks = [
    ("0", "零位法兰误差 / 与公开 DH 一致", TEAL),
    ("499.3 / 580", "最大转移半径 / 腕心可达半径（mm）", BLUE),
    ("214.6", "最小桌面间隙（工具尖端，mm）", GREEN),
    ("18°", "最小关节限位余量", AMBER),
]
for i, (v, lab, cc) in enumerate(checks):
    yy = 2.24 + i * 1.02
    text(s, 8.52, yy, 3.75, 0.47, v, 25, cc, True)
    text(s, 8.52, yy + 0.48, 3.75, 0.3, lab, 10.3, MUTED)
    if i < 3:
        rect(s, 8.52, yy + 0.9, 3.82, 0.012, LINE)
text(s, 8.52, 6.25, 3.85, 0.34, "FK 校核 + 限位检查；非完整三维碰撞检测", 8.8, MUTED)
footer(s, 6, "据：config.py / verify 输出")
add_notes(s, "7 个工位是概念设计：4 个料盘、1 个压机、一个双工位缓冲台、一个成品托盘。用标准 DH 做正运动学，零位法兰位置与公开推导一致；所有示教位形在关节限位内，最小余量 18°；抬升路径最小桌面间隙 214.6 毫米。这里的路径安全只检查工具尖端，不等于完整三维碰撞检测。")


# ---------------------------------------------------------------------------
# 7 Process and resources
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "02  /  工艺与资源", "工艺路线｜7 道机器人作业，2 次自动压装，1 个有限缓冲", TEAL, 26)
text(s, 0.65, 1.54, 7.8, 0.27, "A 阶段：轴上料 → 压轴承 A", 12, RED, True)
top_nodes = [
    ("S2P", "轴上料", BLUE, False),
    ("A2P", "装轴承 A", CYAN, False),
    ("PA", "压装 A · 6.2 s", RED, True),
    ("P2F", "压后入缓冲", TEAL, False),
]
for i, (code, sub, cc, press) in enumerate(top_nodes):
    x = 0.65 + i * 2.02
    process_node(s, x, 1.91, 1.72, 0.98, code, sub, cc, press)
    if i < 3:
        arrow_shape(s, x + 1.76, 2.3, 0.20, 0.20, "94A3B8")
text(s, 0.65, 2.98, 7.8, 0.3, "↓  压后轴进入 FIXTURE（不是结束，而是缓冲/装配）", 11.2, TEAL, True)
text(s, 0.65, 3.36, 7.8, 0.27, "B 阶段：装齿轮 → 二次压装 → 成品下线", 12, RED, True)
bottom_nodes = [
    ("G2F", "装齿轮", AMBER, False),
    ("F2P", "回压机", ORANGE, False),
    ("B2P", "装轴承 B", VIOLET, False),
    ("PB", "压装 B · 7.0 s", RED, True),
    ("P2O", "成品下线", RED, False),
]
for i, (code, sub, cc, press) in enumerate(bottom_nodes):
    x = 0.65 + i * 1.60
    process_node(s, x, 3.74, 1.39, 0.98, code, sub, cc, press)
    if i < 4:
        arrow_shape(s, x + 1.43, 4.13, 0.14, 0.18, "94A3B8")
card(s, 8.95, 1.56, 3.74, 3.88, WHITE, LINE, 0.06)
rect(s, 8.95, 1.56, 3.74, 0.06, TEAL)
text(s, 9.22, 1.78, 3.2, 0.28, "资源规则  /  CONSTRAINTS", 10.8, TEAL, True)
bullets(s, 9.2, 2.2, 3.25, 2.8, [
    "1 台机器人：一次只做一项作业",
    "1 台共享压机：计时到点仍要机器人取走",
    "FIXTURE 容量 2：可同时等待 / 装配",
    "S2P 开始前缓冲占用 < 2 → 无循环等待",
], 12.2, INK, TEAL, 10)
card(s, 8.98, 4.47, 3.68, 0.74, PALE_TEAL, None, 0.12)
text(s, 9.18, 4.57, 3.36, 0.52, "任何一台的先后：S2P<A2P<PA<P2F<G2F<F2P<B2P<PB<P2O", 9.8, TEAL, True, spacing=1.06)
card(s, 0.65, 5.38, 7.92, 1.12, WHITE, LINE, 0.06)
text(s, 0.9, 5.54, 7.4, 0.28, "为什么需要“有限缓冲”？", 12, NAVY, True)
text(s, 0.9, 5.86, 7.4, 0.47,
     "压机 A 阶段结束后，必须有空工位接收 P2F；容量 2 也让前一单元的齿轮装配与后一单元的压装部分重叠。",
     11.0, INK, False, spacing=1.1)
text(s, 0.65, 6.72, 12.0, 0.22, "注：P_A / P_B 的自动周期是显式假设；不是 ABB 厂商参数。", 8.6, MUTED)
footer(s, 7, "据：config.py / workstation.py")
add_notes(s, "一台单元实际上有 7 道机器人动作和 2 段自动压装。压机不是计时结束就自动释放，还需要机器人把轴取走。缓冲台容量 2 很关键：它既解耦了压机和机器人，也促成后面 GA 找到的工序穿插。")


# ---------------------------------------------------------------------------
# 8 Optimization model
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "03  /  优化模型", "优化模型｜在硬约束下，用完工时间与空程共同打分", AMBER, 26)
card(s, 0.65, 1.57, 12.0, 0.92, NAVY, None, 0.11)
text(s, 0.98, 1.76, 8.9, 0.5, "min   J  =  T_batch  +  0.04 · T_travel", 27, WHITE, True)
text(s, 9.4, 1.82, 2.95, 0.38, "空程只作次级排序", 10.8, "A9C7EA", False, PP_ALIGN.RIGHT)
cards8 = [
    ("决策变量", BLUE, "42", "个优先位", ["6 个单号 × 7 次出现", "每个单号第 k 次出现 = 第 k 道工序", "候选排列约 8.57×10²⁸ 个"]),
    ("硬约束", TEAL, "4 类", "不可违反", ["单机器人、单压机容量为 1", "缓冲容量 ≤ 2 且防循环等待", "自动压装计时与单台工艺先后"]),
    ("评价指标", AMBER, "6 项", "一起看", ["T_batch、Q=3600/T_batch", "机器人利用率、压机利用率", "WIP_bar、平均流程时间 F_bar"]),
]
for i, (title, cc, big, small, items) in enumerate(cards8):
    xx = 0.65 + i * 4.05
    card(s, xx, 2.72, 3.9, 2.66, WHITE, LINE, 0.06)
    text(s, xx + 0.24, 2.9, 3.35, 0.26, title, 11.2, cc, True)
    text(s, xx + 0.24, 3.23, 3.25, 0.5, big, 25, cc, True)
    text(s, xx + 0.24 + len(big) * 0.28, 3.38, 2.2, 0.3, small, 10.2, MUTED)
    bullets(s, xx + 0.24, 3.91, 3.42, 1.28, items, 11.3, INK, cc, 5)
card(s, 0.65, 5.64, 12.0, 0.82, PALE_AMBER, "F5D48A", 0.1)
rect(s, 0.92, 5.83, 0.08, 0.43, AMBER)
text(s, 1.17, 5.78, 11.1, 0.5,
     "路径口径：GA 搜索任务级访问序列；局部由同步 PTP 时间模型估计；不做连续几何轨迹优化，也不替代 RobotStudio / 真机安全验证。",
     11.9, "7C4A03", True, spacing=1.06)
footer(s, 8, "公式见报告式 (3-1)–(3-6)、(4-1)–(4-2)")
add_notes(s, "模型是一个单目标离散优化：目标以批次完工时间为主，空程时间只作很小的次级排序。约束有四个层次：机器人、压机、缓冲容量和单台工艺先后。评价指标不只看时间，还看利用率、WIP 和平均流程时间，这是管理学视角的体现。")


# ---------------------------------------------------------------------------
# 9 Encoding + GA
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "03  /  遗传算法", "多集排列编码｜让交叉和变异天然不破坏工序顺序", AMBER, 26)
text(s, 0.65, 1.49, 12.0, 0.26, "代表性最优个体（seed 2026）  ·  长度 42，每个单号恰好出现 7 次", 10.8, MUTED, True)
cell_w, gap, ch = 0.512, 0.037, 0.39
for i, u in enumerate(CHROM):
    row, column = divmod(i, 21)
    xx = 0.65 + column * (cell_w + gap)
    yy = 1.82 + row * 0.47
    sh = card(s, xx, yy, cell_w, ch, UNIT_COLORS[u], None, 0.18)
    text(s, xx, yy + 0.035, cell_w, 0.28, str(u), 13, WHITE, True, PP_ALIGN.CENTER)
for u in range(6):
    xx = 0.65 + u * 1.06
    circle(s, xx, 2.82, 0.14, UNIT_COLORS[u])
    text(s, xx + 0.19, 2.77, 0.75, 0.24, f"作业单 U{u}", 9.6, MUTED)
card(s, 0.65, 3.2, 4.04, 2.38, WHITE, LINE, 0.07)
text(s, 0.92, 3.4, 3.4, 0.28, "编码规则", 11.2, AMBER, True)
bullets(s, 0.92, 3.75, 3.48, 1.55, [
    "第 k 次出现 = 第 k 道工序",
    "任何多集排列都满足单台先后",
    "8.57×10²⁸ 个候选；编码无需工序号",
], 11.7, INK, AMBER, 6)
card(s, 4.93, 3.2, 3.72, 2.38, WHITE, LINE, 0.07)
text(s, 5.2, 3.4, 3.1, 0.28, "选择与算子", 11.2, AMBER, True)
bullets(s, 5.2, 3.75, 3.24, 1.55, [
    "锦标赛 3；精英 4；交叉率 0.9",
    "OX：保留 A 的片段，按 B 补足计数",
    "变异 0.30：交换两个不同单号",
], 11.7, INK, AMBER, 6)
card(s, 8.89, 3.2, 3.77, 2.38, WHITE, LINE, 0.07)
text(s, 9.16, 3.4, 3.2, 0.28, "搜索规模", 11.2, AMBER, True)
text(s, 9.16, 3.73, 3.2, 0.48, "80 × 140", 28, AMBER, True)
text(s, 9.16, 4.25, 3.15, 0.3, "个体 × 代，每个种子独立初始化", 10.6, MUTED)
text(s, 9.16, 4.73, 3.12, 0.5, "10 个种子  ·  11281 次评价 / 种子\n缓存后 89833 个不同染色体", 10.8, INK, True, spacing=1.15)
card(s, 0.65, 5.86, 12.0, 0.62, PALE_AMBER, "F5D48A", 0.11)
text(s, 0.9, 5.99, 11.5, 0.36,
     "染色体是优先级的排列，不是最终执行顺序：解码器会跳过当前资源不可行的作业。", 13.4, "7C4A03", True)
footer(s, 9, "编码与算子：genetic.py")
add_notes(s, "染色体只放单号，每个单号出现7次。第k次出现自动就是第k道工序，所以不用复杂修复。交叉用计数感知的OX，变异是交换两个不同单号。这样每个个体都是合法的工序优先列表，但实际执行顺序由解码器根据资源状态决定。")


# ---------------------------------------------------------------------------
# 10 Decoder
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "03  /  约束排程", "资源解码｜先看“现在能不能做”，再按优先顺序执行", AMBER, 26)
card(s, 0.65, 1.57, 7.05, 3.6, WHITE, LINE, 0.06)
text(s, 0.92, 1.77, 5.8, 0.28, "压机状态机  /  PRESS STATE MACHINE", 10.8, RED, True)
rows = [
    ("FREE", "S2P", "WAIT_A", "压机空闲"),
    ("WAIT_A", "A2P", "PROCESSING_A · 6.2 s", "轴与轴承 A 就位"),
    ("PROCESSING_A 到点", "P2F", "FREE，轴进缓冲台", "必须先取走才能再进料"),
    ("WAIT_B", "B2P", "PROCESSING_B · 7.0 s", "带齿轮轴与轴承 B 就位"),
    ("PROCESSING_B 到点", "P2O", "FREE，成品下线", "清空压机完成"),
]
y0 = 2.24
for i, (a1, a2, a3, a4) in enumerate(rows):
    yy = y0 + i * 0.55
    fill = "F8FAFC" if i % 2 == 0 else WHITE
    card(s, 0.91, yy, 6.55, 0.48, fill, None, 0.04)
    text(s, 1.04, yy + 0.1, 1.55, 0.28, a1, 9.5, INK, True)
    text(s, 2.68, yy + 0.1, 0.45, 0.28, "→", 12, MUTED, True)
    text(s, 3.08, yy + 0.1, 0.68, 0.28, a2, 10.0, RED, True)
    text(s, 3.95, yy + 0.1, 1.38, 0.28, "→", 9.5, MUTED, True)
    text(s, 4.3, yy + 0.1, 2.1, 0.28, a3, 8.8, INK, True)
    # Put the note as second tiny line over the right part
    text(s, 3.95, yy + 0.26, 2.75, 0.2, a4, 7.8, MUTED)
card(s, 7.92, 1.57, 4.73, 3.6, WHITE, LINE, 0.06)
text(s, 8.19, 1.77, 4.0, 0.28, "优先列表解码  /  DECODER", 10.8, AMBER, True)
steps = [
    ("①", "对每个单号，只看其剩余最早出现位置"),
    ("②", "下一道工序当前可行且最靠前 → 立即执行"),
    ("③", "都不可行但压机计时中 → t 推进到最近完成点"),
    ("④", "输出 42 条机器人事件 + 12 个压机周期"),
]
for i, (n, st) in enumerate(steps):
    yy = 2.25 + i * 0.69
    circle(s, 8.2, yy, 0.34, PALE_AMBER, None)
    text(s, 8.2, yy + 0.02, 0.34, 0.28, n, 12, AMBER, True, PP_ALIGN.CENTER)
    text(s, 8.68, yy - 0.01, 3.68, 0.52, st, 10.8, INK, True, spacing=1.05)
card(s, 0.65, 5.42, 12.0, 1.08, PALE_TEAL, "9AD5CA", 0.08)
rect(s, 0.93, 5.65, 0.08, 0.62, TEAL)
text(s, 1.18, 5.55, 11.2, 0.3, "防死锁规则：S2P 开始前缓冲占用必须 < 2", 12.8, TEAL, True)
text(s, 1.18, 5.89, 11.2, 0.44,
     "A 压装期间压机被该单元占用，其他单元不能继续入缓冲；因此 A 完成时至少一空位供 P2F。",
     11.5, INK, True)
text(s, 0.65, 6.67, 12.0, 0.22, "所有优先级都经同一状态机解码；若染色体计数错误，直接抛出异常而不是输出伪排程。", 8.6, MUTED)
footer(s, 10, "状态机：shaftcell/workstation.py")
add_notes(s, "解码器是可行性核心。压机有五个状态，每个状态只允许特定动作。它扫描优先列表，先执行最靠前的当前可行项；都不行时只推进到最近的压装完成时刻。缓冲容量为2的进入规则同时防止了循环等待：如果压机做着B，缓冲又满了并等压机，会出问题，所以 S2P 开始前要求缓冲占用小于2。")


# ---------------------------------------------------------------------------
# 11 Kinematics / validation
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "03  /  运动时间", "运动模型｜公开几何 + 保守时间假设，连接机械与排程", AMBER, 26)
geo = [
    ("0", "零位法兰误差 / m", "与公开 DH 推导一致", TEAL),
    ("499.3 / 580", "最大转移半径 / 腕心可达 / mm", "42 条转移全部在可达域内", BLUE),
    ("214.6", "最小桌面间隙 / mm", "工具尖端，25 点插补", GREEN),
    ("18°", "最小关节限位余量", "7 个接触 + 抬升位形", AMBER),
]
for i, (v, lab, det, cc) in enumerate(geo):
    xx = 0.65 + i * 3.03
    kpi_card(s, xx, 1.6, 2.82, 1.58, lab, v, det, cc, MUTED)
card(s, 0.65, 3.46, 7.05, 2.1, WHITE, LINE, 0.06)
text(s, 0.92, 3.65, 5.8, 0.28, "停止—走同步 PTP  /  TIME MODEL", 10.8, AMBER, True)
text(s, 0.92, 4.08, 6.35, 0.46, "t_j(Δq_j) = 2√(Δq_j/a_j)     （短位移三角曲线）", 15.3, INK, True)
text(s, 0.92, 4.48, 6.35, 0.36, "t_j(Δq_j) = Δq_j/v_j + v_j/a_j   （长位移梯形曲线）", 13.5, INK, True)
text(s, 0.92, 4.98, 6.28, 0.34, "T_PTP = max_{j=1…6} t_j(Δq_j)", 16, BLUE, True)
card(s, 7.9, 3.46, 4.75, 2.1, WHITE, LINE, 0.06)
text(s, 8.16, 3.65, 3.9, 0.28, "显式假设（可替换）", 10.8, RED, True)
bullets(s, 8.16, 4.02, 3.95, 1.28, [
    "工具长 85 mm，质量 0.55 kg；最大零件集合 0.82 kg",
    "加速度 a_j = 1.6 s⁻¹ × v_j（无公开数据）",
    "停—走、无加加速度限制；未做完整 3D 碰撞/力矩校核",
], 10.5, INK, RED, 5)
card(s, 0.65, 5.77, 12.0, 0.68, PALE_BLUE, "BFDBFE", 0.1)
text(s, 0.92, 5.92, 11.45, 0.36,
     "用途：比较不同动作序列的相对快慢。不能当作 ABB 控制器承诺的节拍；上线前需 RobotStudio / 真机标定。",
     11.5, NAVY, True, PP_ALIGN.CENTER)
footer(s, 11, "几何：ABB 规格 [2] + ETH DH [3]；时间为保守估计")
add_notes(s, "局部运动由标准DH正运动学和同步PTP时间模型给出。用零位法兰位置做已知答案测试，误差在浮点精度内。几何上，所有服务点都在额定腕心范围内。时间上，公开规格没有加速度，所以我明确假设 a=1.6/s×vmax，且每次停到停。这个模型适合比较序列，不是对ABB控制器的节拍预测。")


# ---------------------------------------------------------------------------
# 12 Code / GitHub / upstream
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "04  /  实现", "从一个 MIT 开源 TSP-GA 出发，重写为装配单元优化", VIOLET, 26)
card(s, 0.65, 1.58, 4.47, 4.23, WHITE, LINE, 0.06)
rect(s, 0.65, 1.58, 0.09, 4.23, VIOLET)
text(s, 0.94, 1.8, 3.75, 0.28, "上游参考  /  UPSTREAM", 10.8, VIOLET, True)
text(s, 0.94, 2.2, 3.55, 0.55, "TSP-GA", 31, NAVY, True)
text(s, 0.94, 2.79, 3.6, 0.28, "Lucas C. Casagrande  ·  MIT License", 10.0, MUTED, True)
bullets(s, 0.94, 3.25, 3.7, 1.85, [
    "Gene / Individual / Population",
    "cities + haversine + tour",
    "结构简单，适合作为教学起点",
], 12.0, INK, VIOLET, 7)
text(s, 0.94, 5.04, 3.7, 0.58,
     "third_party/TSP-GA/\n原始快照 + LICENSE 随仓库保留", 9.4, MUTED, False, spacing=1.05)
text(s, 0.94, 5.62, 3.72, 0.23, "commit cd72ff4…  ·  归档 SHA-256 已记录", 7.7, MUTED)
card(s, 5.3, 1.58, 7.35, 4.23, WHITE, LINE, 0.06)
text(s, 5.58, 1.8, 5.7, 0.28, "本项目  /  shaftcell 主包", 10.8, BLUE, True)
modules = [("config.py", 143, "参数 / 工位 / 假设"), ("kinematics.py", 169, "DH / PTP / 间隙"),
           ("workstation.py", 374, "事件 / 状态机 / KPI"), ("genetic.py", 191, "编码 / 算子 / GA"),
           ("experiments.py", 239, "基线 / 10 种子 / 输出"), ("cli.py", 97, "verify / run 入口")]
for i, (name, lines, desc) in enumerate(modules):
    xx = 5.58 + (i % 2) * 3.44
    yy = 2.23 + (i // 2) * 0.82
    text(s, xx, yy, 2.0, 0.25, name, 10.9, INK, True)
    text(s, xx, yy + 0.26, 3.05, 0.22, desc, 8.7, MUTED)
    text(s, xx + 2.65, yy, 0.55, 0.24, str(lines), 10.5, BLUE, True, PP_ALIGN.RIGHT)
    bar_bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(xx), Inches(yy + 0.51), Inches(3.14), Inches(0.065))
    fill_shape(bar_bg, "E2E8F0")
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(xx), Inches(yy + 0.51), Inches(3.14 * lines / 374), Inches(0.065))
    fill_shape(bar, BLUE if name != "workstation.py" else TEAL)
text(s, 5.56, 4.94, 6.5, 0.34, "≈ 1,222 行主包  ·  模型与 GA 核心 877 行  ·  12 个测试通过", 11.4, NAVY, True)
text(s, 5.56, 5.34, 6.65, 0.28, "核心不是字数：是用可审计的状态机和公开数据，把‘路径—排程’打通。", 9.7, MUTED)
card(s, 0.65, 6.02, 12.0, 0.62, NAVY, None, 0.09)
text(s, 0.88, 6.16, 11.65, 0.34,
     "$ python -m shaftcell.cli run --out out --seeds 2026,...,2035 --population 80 --generations 140",
     11.3, "B9D4FF", True)
footer(s, 12, "上游：github.com/lccasagrande/TSP-GA [34]")
add_notes(s, "课程要求基于GitHub代码。我选择MIT许可的TSP-GA作结构参考，保留原始快照和许可证；但它的城市、haversine巡回路程跟装配排程完全不同，所以模型、解码器、运动时间和实验是我重新实现的。主包约1222行，模型与GA核心877行，12个测试，8张插图，均可复现。")


# ---------------------------------------------------------------------------
# 13 Experiment design
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "04  /  实验", "实验设计｜四种策略，同一模型、同一把尺子", VIOLET, 26)
facts = [("6 × 7", "6 台 × 7 道  ·  L = 42", BLUE), ("80 × 140", "个体 × 代  ·  GA", AMBER),
         ("10", "独立种子  ·  2026–2035", TEAL), ("600", "个随机可行优先列表", VIOLET)]
for i, (big, lab, cc) in enumerate(facts):
    xx = 0.65 + i * 3.03
    card(s, xx, 1.6, 2.82, 1.08, WHITE, LINE, 0.08)
    text(s, xx + 0.18, 1.7, 2.4, 0.45, big, 22, cc, True)
    text(s, xx + 0.18, 2.22, 2.38, 0.28, lab, 9.6, MUTED, True)
policies = [
    ("顺序基线", "一件流；不越过未就绪作业，原地等待压装", f"{BASE['makespan_s']:.2f}", "s", "64748B", WHITE, "A"),
    ("轮转优先", "0..5 循环；同一优先列表解码器", f"{RR['makespan_s']:.2f}", "s", "94A3B8", WHITE, "B"),
    ("随机最优", "600 个随机可行优先列表中的最佳", f"{RANDM['makespan_s']:.2f}", "s", AMBER, WHITE, "C"),
    ("GA · 10 种子", "独立初始化；共享只读评价缓存", f"{GA['makespan_s']:.2f}", "s", BLUE, WHITE, "D"),
]
for i, (title, desc, val, unit, cc, tc, letter) in enumerate(policies):
    xx = 0.65 + i * 3.03
    is_ga = i == 3
    card(s, xx, 3.05, 2.82, 2.42, NAVY if is_ga else WHITE, None if is_ga else LINE, 0.07)
    circle(s, xx + 0.22, 3.24, 0.38, cc if not is_ga else CYAN)
    text(s, xx + 0.22, 3.27, 0.38, 0.28, letter, 11, NAVY if is_ga else WHITE, True, PP_ALIGN.CENTER)
    text(s, xx + 0.72, 3.27, 1.95, 0.32, title, 13.0, WHITE if is_ga else NAVY, True)
    text(s, xx + 0.22, 3.77, 2.38, 0.58, desc, 9.7, "D7E3F4" if is_ga else MUTED, False, spacing=1.08)
    text(s, xx + 0.22, 4.5, 2.1, 0.6, val, 27, WHITE if is_ga else cc, True)
    text(s, xx + 2.05, 4.76, 0.55, 0.24, unit, 10, "D7E3F4" if is_ga else MUTED, True)
card(s, 0.65, 5.76, 12.0, 0.62, PALE_BLUE, "BFDBFE", 0.1)
text(s, 0.95, 5.9, 11.35, 0.34,
     "同一模型、同一解码器、同一批 6 台；差异来自调度规则与搜索。10 个种子是算法稳健性，不是需求波动置信区间。", 10.6, NAVY, True, PP_ALIGN.CENTER)
text(s, 0.65, 6.58, 12.0, 0.24, "评价器缓存：114,010 次请求 → 89,833 个不同染色体；完整正式实验约 43 s。", 8.6, MUTED)
footer(s, 13, "策略定义：experiments.py；参数：GAConfig")
add_notes(s, "实验不是只和基线比。我同时比较顺序基线、轮转优先、600个随机优先列表最优、以及10个独立GA种子。它们共享同一模型和同一解码器。注意，基线和另几种策略的调度规则不同，这本身也是管理选择。10个种子只用于看算法稳定性，不是需求置信区间。")


# ---------------------------------------------------------------------------
# 14 Results overview
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "05  /  结果", "结果总览｜节拍降 7.80%，但流程时间升 69.4%", BLUE, 27)
asset = cropped_asset("fig07_metrics_comparison.png", 170)
p, ww, hh = picture(s, asset, 1.36, 1.44, w=10.60)
footer(s, 14, "数据：out/summary.json")
add_notes(s, "这张图把四个策略放在同一坐标系里。GA 的批次完工时间最短、理论产能最高、机器人利用率最高；但右下角的平均流程时间也最高。注意：随机最优也比基线好4.2%左右，说明一部分收益来自允许穿插的调度规则；GA 比随机最优再降低3.76%。")


# ---------------------------------------------------------------------------
# 15 Convergence and robustness
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "05  /  结果", "收敛与稳健性｜9 / 10 个种子到达同一最好解", BLUE, 27)
text(s, 0.65, 1.48, 8.4, 0.24,
     "蓝：10种子均值  ·  阴影：最小–最大范围  ·  红：顺序基线 J=290.18  ·  橙：随机最优 J=278.24", 8.8, MUTED)
asset = cropped_asset("fig05_convergence.png", 198)
picture(s, asset, 0.56, 1.81, w=8.5)
card(s, 9.28, 1.58, 3.37, 4.8, WHITE, LINE, 0.07)
text(s, 9.53, 1.78, 2.9, 0.28, "10 个独立种子  /  ROBUSTNESS", 9.2, BLUE, True)
text(s, 9.53, 2.15, 2.55, 0.76, "9 / 10", 37, BLUE, True)
text(s, 9.53, 2.93, 2.82, 0.5, "种子达到同一最好\nmakespan 263.875 s", 11.6, INK, True, spacing=1.08)
rect(s, 9.53, 3.56, 2.8, 0.015, LINE)
stats = [("均值", "264.256 s", INK), ("总体标准差", "1.142 s", INK), ("最差", "267.683 s", AMBER),
         ("最差较基线", "−6.48%", TEAL), ("随机最优", "274.172 s", AMBER)]
for i, (k, v, cc) in enumerate(stats):
    yy = 3.78 + i * 0.47
    text(s, 9.53, yy, 1.28, 0.28, k, 9.3, MUTED)
    text(s, 10.68, yy, 1.72, 0.28, v, 11.1, cc, True, PP_ALIGN.RIGHT)
text(s, 0.65, 6.28, 8.35, 0.25,
     "代表性种子 2026：J 从 275.635 降至 268.088，在第 10 代达到；GA 优势不是靠挑选“好看的种子”。", 8.9, MUTED)
text(s, 9.28, 6.51, 3.3, 0.25, "曲线平稳 ≠ 已证明全局最优", 9.3, AMBER, True)
footer(s, 15, "收敛数据：out/convergence_all_seeds.csv")
add_notes(s, "种子2026在第0代的最优目标是275.635，第10代降到268.088，然后保持。10个种子中9个达到相同最好 makespan，只有一个停在267.683的makespan，仍比基线好6.48%。因此结果对初始化是稳健的，但不等于证明全局最优。")


# ---------------------------------------------------------------------------
# 16 Gantt mechanism
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "05  /  结果", "最优时序｜收益来自穿插，不是更短的路程", BLUE, 27)
asset = cropped_asset("fig06_gantt.png", 145)
picture(s, asset, 1.14, 1.46, w=11.05)
footer(s, 16, "甘特图：out/best_schedule.json；seed 2026")
add_notes(s, "这张甘特图是最直观的机制解释。上排是顺序基线，下排是GA。GA用两件左右的小批滚动推进：U0压装A的6.2秒里，机器人处理U2；U2压装A时，机器人给U0装齿轮。于是压机等待被填成有效工作，机器人空闲从79.2秒降到51.25秒。")


# ---------------------------------------------------------------------------
# 17 Mechanism and trade-off
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "05  /  讨论", "机制与权衡｜“更快”不等于“更好”", BLUE, 27)
left_gain = [
    (f"−{M['ga_best']['metrics']['makespan_reduction_pct']:.2f}%", "批次完工时间 −22.32 s", BLUE),
    (f"+{M['ga_best']['metrics']['throughput_gain_vs_sequential_pct']:.2f}%", "理论批次产能 +6.38 台/h", TEAL),
    ("+8.25 pp", "机器人利用率 · 空闲 −27.95 s", GREEN),
]
right_cost = [
    ("+69.4%", "平均流程时间 +33.08 s", AMBER),
    ("+0.72 台", "缓冲平均 WIP：0.113 → 0.837", ORANGE),
    ("+5.63 s", "空程时间：99.70 → 105.33（路线反而更长）", RED),
]
card(s, 0.65, 1.58, 5.83, 3.0, WHITE, LINE, 0.07)
rect(s, 0.65, 1.58, 0.09, 3.0, BLUE)
text(s, 0.96, 1.79, 4.9, 0.28, "得到  /  GAIN", 10.8, BLUE, True)
for i, (v, lab, cc) in enumerate(left_gain):
    yy = 2.18 + i * 0.76
    text(s, 0.96, yy, 1.7, 0.48, v, 24, cc, True)
    text(s, 2.55, yy + 0.07, 3.62, 0.36, lab, 11.3, INK, True)
card(s, 6.82, 1.58, 5.83, 3.0, WHITE, LINE, 0.07)
rect(s, 6.82, 1.58, 0.09, 3.0, AMBER)
text(s, 7.13, 1.79, 4.9, 0.28, "付出  /  COST", 10.8, AMBER, True)
for i, (v, lab, cc) in enumerate(right_cost):
    yy = 2.18 + i * 0.76
    text(s, 7.13, yy, 1.72, 0.48, v, 23, cc, True)
    text(s, 8.74, yy + 0.07, 3.67, 0.4, lab, 10.8, INK, True)
card(s, 0.65, 4.84, 12.0, 1.62, NAVY, None, 0.08)
rect(s, 0.92, 5.08, 0.08, 1.02, CYAN)
text(s, 1.18, 5.02, 11.0, 0.28, "管理含义  /  SO WHAT?", 10.8, "8FE3EF", True)
text(s, 1.18, 5.35, 11.0, 0.36,
     "产能最优的排程，不等于交期 / 客户最优的排程。", 17.0, WHITE, True)
text(s, 1.18, 5.8, 11.0, 0.54,
     "例：压装 A（32.64–38.84 s）期间，机器人在 32.64–37.30 s 做 U0 的 G2F；\n"
     "压装 B（53.97–60.97 s）期间，机器人在 53.97–58.63 s 做 U2 的 G2F。", 10.7, "C8D9EE", False, spacing=1.08)
footer(s, 17, "权衡：报告 6.5；甘特图：best_schedule.json")
add_notes(s, "这一页把权衡说清楚。得到的是时间、产能和机器人利用率；付出的是流程时间增加69.4%、缓冲WIP增加0.72台，而且空程时间还更长。为什么？压装等待期间，机器人穿插做其他单元的齿轮装配。管理上，产能最优不等于交期最优；如果企业更在意交期或WIP，就应改变目标权重，做多目标优化。")


# ---------------------------------------------------------------------------
# 18 Management implications
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "06  /  管理启示", "从优化结果到现场：三条管理杠杆 + 一条实施路线", GREEN, 26)
levers = [
    ("作业标准化", BLUE, "蓝", [
        "把优先规则、缓冲状态写入标准作业",
        "缺料/报警/隔离等异常触发滚动重排",
        "让一线理解“为什么这样排”，而非硬塞甘特图",
    ]),
    ("瓶颈与缓冲", TEAL, "青", [
        "机器人是主约束；压机利用率仅约 30%",
        "先问约束在哪里，不盲目添自动化设备",
        "缓冲容量 2 是解耦，不是越多越好",
    ]),
    ("绩效与组织", GREEN, "绿", [
        "分层看板：产出/交付 → 利用率/WIP → 质量/安全",
        "OEE ≠ 机器人利用率；需要可用率、性能率、合格率",
        "跨职能团队 + 一线培训 + 变更管理",
    ]),
]
for i, (title, cc, chn, items) in enumerate(levers):
    xx = 0.65 + i * 4.03
    card(s, xx, 1.56, 3.87, 2.69, WHITE, LINE, 0.06)
    rect(s, xx, 1.56, 3.87, 0.06, cc)
    circle(s, xx + 0.22, 1.8, 0.42, cc)
    text(s, xx + 0.22, 1.84, 0.42, 0.28, chn, 11, WHITE, True, PP_ALIGN.CENTER)
    text(s, xx + 0.76, 1.82, 2.8, 0.34, title, 14.0, NAVY, True)
    bullets(s, xx + 0.24, 2.42, 3.39, 1.58, items, 10.7, INK, cc, 6)
text(s, 0.65, 4.48, 10.5, 0.28, "建议实施路线  ·  先测量，再离线校核，最后才上真机", 11.2, INK, True)
road = [
    ("0", "现状测量", "2–4 周 · 节拍 / 故障 / 质量 / 流程时间", BLUE),
    ("1", "离线校核", "2–3 周 · 夹具 / 力矩 / 3D 碰撞 / 安全", TEAL),
    ("2", "小批试点", "2–6 周 · 非生产试运行 → 小批生产", AMBER),
    ("3", "推广与 PDCA", "持续 · 标准作业 / TPM / 滚动排程", GREEN),
]
for i, (num, title, desc, cc) in enumerate(road):
    xx = 0.65 + i * 3.03
    card(s, xx, 4.92, 2.82, 1.28, WHITE, LINE, 0.08)
    circle(s, xx + 0.18, 5.13, 0.38, cc)
    text(s, xx + 0.18, 5.17, 0.38, 0.28, num, 11, WHITE, True, PP_ALIGN.CENTER)
    text(s, xx + 0.68, 5.07, 2.02, 0.32, title, 12.0, NAVY, True)
    text(s, xx + 0.22, 5.56, 2.4, 0.45, desc, 8.9, MUTED, False, spacing=1.04)
text(s, 0.65, 6.39, 12.0, 0.25, "治理底线：安全要求 ISO 10218-1 / 企业风险评估 [6]；模型透明、人机边界清楚、分阶段验证。", 9.2, MUTED)
footer(s, 18, "管理框架：[24-27]；数字孪生/实施：[28-29]")
add_notes(s, "管理上我提炼三条杠杆：第一，把优化结果写成标准作业和滚动重排规则；第二，用瓶颈思维看机器人、压机和缓冲，压机利用率只有30%，不代表要再买压机；第三，用分层看板管理绩效，不要把机器人利用率叫成OEE。最后给出四阶段路线：先测量，离线校核，小批试点，再谈推广。")


# ---------------------------------------------------------------------------
# 19 Conclusion and limits
# ---------------------------------------------------------------------------
s = new_slide()
header(s, "06  /  结论", "结论｜模型内提效成立，离真实产线还有三步", GREEN, 27)
conclusions = [
    ("01", "可计算", "多集排列 + 优先列表解码，让单台先后与共享资源同时进入模型。12 个测试通过，10 个种子可复现。", BLUE),
    ("02", "可解释", "makespan −7.80%、产能 +8.46%；收益来自压装等待期间的跨单元齿轮装配，不是更短的路径。", TEAL),
    ("03", "可权衡", "流程时间 +69.4%、缓冲 WIP +0.72 台。产能、交付与在制品没有免费的午餐；要按管理目标选排程。", AMBER),
]
for i, (num, title, body, cc) in enumerate(conclusions):
    xx = 0.65 + i * 4.04
    card(s, xx, 1.58, 3.82, 2.29, WHITE, LINE, 0.06)
    rect(s, xx, 1.58, 3.82, 0.06, cc)
    text(s, xx + 0.22, 1.83, 0.7, 0.4, num, 19, cc, True)
    text(s, xx + 0.94, 1.82, 2.6, 0.38, title, 16, NAVY, True)
    text(s, xx + 0.24, 2.39, 3.3, 1.2, body, 11.1, INK, False, spacing=1.15)
card(s, 0.65, 4.23, 5.82, 1.73, WHITE, LINE, 0.06)
text(s, 0.92, 4.42, 4.8, 0.28, "边界  /  WHAT WE DID NOT PROVE", 9.7, RED, True)
text(s, 0.92, 4.83, 5.17, 0.88,
     "无完整 3D 碰撞与力矩校核  ·  无故障/换型/废品\n"
     "压装周期、加速度为显式假设  ·  未标定能耗与质量损失", 10.5, INK, False, spacing=1.16)
card(s, 6.76, 4.23, 5.89, 1.73, WHITE, LINE, 0.06)
text(s, 7.03, 4.42, 5.2, 0.28, "下一步  /  NEXT", 9.7, GREEN, True)
text(s, 7.03, 4.83, 5.26, 0.88,
     "RobotStudio / 真机标定  ·  NSGA-II 多目标：产能—交期—能耗\n"
     "随机/滚动重排版  ·  工艺与布局联合优化", 10.5, INK, False, spacing=1.16)
card(s, 0.65, 6.18, 12.0, 0.55, NAVY, None, 0.1)
text(s, 0.95, 6.29, 11.4, 0.32,
     "一句话：先把模型做诚实，再讨论‘最优’。", 15.2, WHITE, True, PP_ALIGN.CENTER)
footer(s, 19)
add_notes(s, "结论三点：可计算——编码解码和测试保证；可解释——增益来自把等待填成齿轮装配，而不是更短路径；可权衡——流程时间和WIP上升，不建议只报产量。局限也很明确：没有完整3D碰撞，没有故障/换型，压装时间和加速度是假设，未标定能耗和质量。下一步是RobotStudio/实测校准、多目标优化和随机滚动排程。")


# ---------------------------------------------------------------------------
# 20 Closing
# ---------------------------------------------------------------------------
s = new_slide(NAVY)
for xx, yy, dd in ((8.85, 0.7, 3.6), (9.75, 1.6, 1.9)):
    shape = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(xx), Inches(yy), Inches(dd), Inches(dd))
    shape.fill.background()
    shape.line.color.rgb = col("24435F")
    shape.line.width = Pt(1.2)
rect(s, 0.66, 1.38, 0.1, 0.55, CYAN)
text(s, 0.66, 1.95, 10.8, 0.38, "THANK YOU  /  Q & A", 13, "8FE3EF", True)
text(s, 0.66, 2.55, 10.8, 0.9, "谢谢聆听，敬请指正", 38, WHITE, True)
text(s, 0.68, 3.58, 10.8, 0.7, "用可复现的模型，把“提效”变成可讨论的取舍。", 20, "C8D9EE")
rect(s, 0.68, 4.66, 1.0, 0.035, "60A5FA")
text(s, 0.68, 4.94, 10.9, 0.82,
     "基于遗传算法的 ABB IRB 120 工业机器人减速器轴系装配工作站\n路径规划与生产效能优化", 14.5, "D7E3F4", True, spacing=1.2)
text(s, 0.68, 6.37, 10.9, 0.28,
     "交付：GitHub 项目包（约 1,200 行主包代码、测试、结果与复现说明）  ·  2 万字研究报告  ·  本答辩 PPT", 9.5, "93B0CE")
text(s, 0.68, 6.95, 10.0, 0.25, "2026 年 12 月  ·  irb120-shaftcell-ga", 8.8, "6E93B8")
text(s, 11.55, 7.14, 1.13, 0.22, f"20 / {TOTAL:02d}", 8.0, "6E93B8", True, PP_ALIGN.RIGHT)
add_notes(s, "结束页。回顾一句话：先把模型做诚实，再讨论最优。谢谢各位老师，欢迎提问。")


def main():
    out = DOCS / "slides.pptx"
    prs.save(out)
    print("wrote", out, out.stat().st_size, "bytes; slides:", len(prs.slides))


if __name__ == "__main__":
    main()
