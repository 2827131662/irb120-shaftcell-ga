"""Render the report/PPT figures from the reproducible result bundle using Pillow."""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shaftcell.config import OPS_PER_UNIT, STATIONS  # noqa: E402
from shaftcell.workstation import (  # noqa: E402
    WorkstationModel,
    sequential_chromosome,
)

OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
DATA = json.loads((ROOT / "out" / "summary.json").read_text(encoding="utf-8"))

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
NAVY = "#0B1F3A"
INK = "#172B4D"
MUTED = "#52637A"
BLUE = "#2563EB"
CYAN = "#0891B2"
TEAL = "#0F766E"
AMBER = "#D97706"
GREEN = "#059669"
RED = "#DC2626"
VIOLET = "#7C3AED"
LINE = "#D9E2EC"
PALE = "#F4F7FB"
WHITE = "#FFFFFF"

OP_COLORS = {
    "S2P": "#2563EB",
    "A2P": "#0891B2",
    "P2F": "#0F766E",
    "G2F": "#D97706",
    "F2P": "#EA580C",
    "B2P": "#7C3AED",
    "P2O": "#DC2626",
}
UNIT_COLORS = ["#2563EB", "#0F766E", "#7C3AED", "#D97706", "#DB2777", "#059669"]
POLICY_COLORS = {
    "sequential": "#64748B",
    "roundrobin": "#94A3B8",
    "random": "#D97706",
    "ga": "#2563EB",
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def canvas(w: int, h: int, bg: str = WHITE) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def label(draw, xy, text, size, fill=INK, bold=False, anchor="la", spacing=10):
    draw.multiline_text(xy, text, font=font(size, bold), fill=fill, anchor=anchor, spacing=spacing)


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, p1, p2, fill, width=4, head=16):
    draw.line([p1, p2], fill=fill, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    pts = [
        p2,
        (
            p2[0] - head * math.cos(ang) + head * 0.55 * math.sin(ang),
            p2[1] - head * math.sin(ang) - head * 0.55 * math.cos(ang),
        ),
        (
            p2[0] - head * math.cos(ang) - head * 0.55 * math.sin(ang),
            p2[1] - head * math.sin(ang) + head * 0.55 * math.cos(ang),
        ),
    ]
    draw.polygon(pts, fill=fill)


def dashed_line(draw, p1, p2, fill, width=3, dash=14, gap=10):
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist == 0:
        return
    ux, uy = (x2 - x1) / dist, (y2 - y1) / dist
    d = 0.0
    while d < dist:
        end = min(d + dash, dist)
        draw.line((x1 + ux * d, y1 + uy * d, x1 + ux * end, y1 + uy * end), fill=fill, width=max(1, int(round(width))))
        d += dash + gap


def dashed_circle(draw, center, radius, fill, width=3, dash_deg=1.4, gap_deg=1.1):
    cx, cy = center
    start = 0.0
    while start < 360:
        end = min(start + dash_deg, 360)
        draw.arc((cx - radius, cy - radius, cx + radius, cy + radius), start, end, fill=fill, width=width)
        start += dash_deg + gap_deg


def save(im, name):
    im.save(OUT / name, dpi=(220, 220))
    print("wrote", OUT / name)


def fig01_framework():
    im, d = canvas(2400, 1300, PALE)
    label(d, (92, 58), "研究框架：从管理目标到可执行排程", 64, NAVY, True)
    label(d, (94, 150), "管理科学 · 先进制造 · 机械设计制造及其自动化 的交叉", 32, MUTED)
    cards = [
        (92, "01  管理目标", BLUE, "产能 与  交付", [
            "• 订单：同一批次 6 台轴系模块",
            "• 交期：以批次完工时间衡量",
            "• 效率：节拍、理论产能、机器人利用率",
            "• 代价：在制品 WIP 与平均流程时间",
        ], "目标函数  J = T_batch + 0.04·T_travel"),
        (854, "02  工程对象", TEAL, "IRB 120\n轴系装配工作站", [
            "• 每台 7 道机器人取放/装配工序",
            "• 每台 2 次自动压装（A/B 轴承）",
            "• 1 台六轴机器人 + 1 台共享压机",
            "• 2 工位装配缓冲台，阻止在制死锁",
        ], "参数依据：ABB 规格书 + DH 几何 + 显式假设"),
        (1616, "03  算法决策", AMBER, "遗传算法\n约束排程", [
            "• 基因：每个单号出现 7 次的排列",
            "• 解码：优先列表 + 资源可行性判断",
            "• 评价：同步 PTP 时间 + 排程仿真",
            "• 输出：动作序列、甘特图、KPI",
        ], "搜索设置：种群 80 × 140 代；10 个独立种子"),
    ]
    for x, kicker, accent, title, bullets, foot in cards:
        rounded(d, (x + 8, 272, x + 682, 904), 28, "#E9EFF6")
        rounded(d, (x, 264, x + 674, 892), 28, WHITE, LINE, 2)
        rounded(d, (x, 264, x + 674, 284), 10, accent)
        label(d, (x + 38, 316), kicker, 31, accent, True)
        label(d, (x + 38, 390), title, 51 if "\n" not in title else 47, NAVY, True, spacing=14)
        yy = 540 if "\n" not in title else 575
        for line in bullets:
            label(d, (x + 40, yy), line, 29, INK)
            yy += 62
        rounded(d, (x + 32, 806, x + 642, 866), 15, "#F1F5F9")
        label(d, (x + 56, 836), foot, 25, MUTED, anchor="lm")
    for x in (788, 1550):
        arrow(d, (x - 8, 590), (x + 58, 590), "#94A3B8", 8, 26)
    rounded(d, (92, 962, 2312, 1192), 26, NAVY)
    label(d, (130, 1010), "管理闭环", 31, "#93C5FD", True)
    label(d, (130, 1080), "计划 Plan  →  执行 Do  →  度量 Check  →  改进 Act", 43, WHITE, True)
    label(d, (1650, 1032), "仿真结果不是产线绩效承诺，\n而是用于决策和验证机制的数字实验。", 25, "#CBD5E1", anchor="ra")
    label(d, (94, 1232), "注：任务级路径规划使用 GA 搜索作业访问顺序；局部轨迹采用关节空间同步 PTP 时间模型。图中不包含真实企业数据。", 25, MUTED)
    save(im, "fig01_research_framework.png")


def fig02_layout():
    im, d = canvas(2200, 1700, WHITE)
    label(d, (86, 50), "工作站俯视布局与可达性校核", 60, NAVY, True)
    label(d, (88, 136), "单位：mm；原点为 IRB 120 基座中心；圆点为工具尖端在接触位形的正运动学位置", 29, MUTED)
    scale = 1.20
    ox, oy = 760.0, 890.0
    def pt(xmm, ymm):
        return (ox + xmm * scale, oy - ymm * scale)
    # soft center cross and reach envelope
    for k in range(-5, 6):
        x = ox + k * 100 * scale
        y = oy - k * 100 * scale
        dashed_line(d, (x, 220), (x, 1600), "#E2E8F0", 1.5, 6, 12)
        dashed_line(d, (72, y), (1540, y), "#E2E8F0", 1.5, 6, 12)
    dashed_circle(d, (ox, oy), 580 * scale, "#60A5FA", 5, 1.3, 1.0)
    label(d, (900, 205), "580 mm 额定腕心可达边界", 27, BLUE, True)
    # arrows of primary flow (light, behind markers)
    flow = [
        ("RAW", "PRESS", "#94A3B8", 3),
        ("PRESS", "FIXTURE", "#0F766E", 3),
        ("GEAR", "FIXTURE", "#D97706", 3),
        ("BA", "PRESS", "#9333EA", 2),
        ("BB", "PRESS", "#7C3AED", 2),
        ("FIXTURE", "PRESS", "#EA580C", 2),
        ("PRESS", "OUT", "#DC2626", 2),
    ]
    pts = {k: pt(v.tip_xyz_m[0] * 1000, v.tip_xyz_m[1] * 1000) for k, v in STATIONS.items() if k != "HOME"}
    for a, b, c, w in flow:
        pa, pb = pts[a], pts[b]
        if a == "FIXTURE" or b == "FIXTURE":
            # offset the reverse flow slightly so both directions are visible
            dx, dy = pb[0] - pa[0], pb[1] - pa[1]
            ln = math.hypot(dx, dy)
            off = 22 if a == "FIXTURE" else -22
            pa = (pa[0] - dy / ln * off, pa[1] + dx / ln * off)
            pb = (pb[0] - dy / ln * off, pb[1] + dx / ln * off)
        arrow(d, pa, pb, c, w, 19)
    # base
    rounded(d, (ox - 65, oy - 27, ox + 65, oy + 27), 10, NAVY)
    label(d, (ox, oy), "IRB 120", 24, WHITE, True, anchor="mm")
    label(d, (ox - 70, oy + 52), "基座原点 (0, 0)", 24, MUTED, anchor="ra")
    arrow(d, (ox, oy), (ox + 210, oy), "#94A3B8", 3, 16)
    arrow(d, (ox, oy), (ox, oy - 210), "#94A3B8", 3, 16)
    label(d, (ox + 224, oy - 6), "X", 28, MUTED, True, anchor="lm")
    label(d, (ox - 14, oy - 228), "Y", 28, MUTED, True, anchor="rm")
    names = {
        "RAW": "毛坯轴料盘", "BA": "轴承A料盘", "BB": "轴承B料盘", "GEAR": "齿轮料盘",
        "PRESS": "压装机", "FIXTURE": "装配缓冲台", "OUT": "成品托盘",
    }
    offsets = {
        "RAW": (40, -74), "BA": (95, -54), "FIXTURE": (125, -8), "PRESS": (95, 15),
        "GEAR": (72, 44), "BB": (50, 67), "OUT": (-115, 66),
    }
    for name, p in pts.items():
        color = STATIONS[name].color
        r = 43
        d.ellipse((p[0] - r - 4, p[1] - r - 4, p[0] + r + 4, p[1] + r + 4), fill=WHITE, outline=color, width=4)
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=color)
        label(d, p, name if name != "FIXTURE" else "FIX", 23 if name != "FIXTURE" else 26, WHITE, True, anchor="mm")
        tx, ty = p[0] + offsets[name][0], p[1] + offsets[name][1]
        # two-line callout; anchor left for most, right for OUT
        anchor = "ra" if name == "OUT" else "la"
        if name == "OUT":
            tx -= 45
        label(d, (tx, ty), names[name], 27, color, True, anchor=anchor)
        radius_mm = math.hypot(STATIONS[name].tip_xyz_m[0], STATIONS[name].tip_xyz_m[1]) * 1000
        label(d, (tx, ty + 33), f"r = {radius_mm:.0f} mm", 22, MUTED, anchor=anchor)
    # radius marker inside envelope
    rr = 580 * scale
    arrow(d, (ox, oy), (ox + rr * math.cos(math.radians(130)), oy - rr * math.sin(math.radians(130))), "#93C5FD", 4, 18)
    label(d, (110, 1510), "服务点半径 330–344 mm", 27, MUTED, True)
    # legend panel
    rounded(d, (1600, 260, 2170, 1450), 28, "#F8FAFC", LINE, 2)
    label(d, (1640, 300), "模型校核", 36, NAVY, True)
    rows = [
        ("●", "料盘（4 个）", "#64748B"),
        ("●", "共享压装机", STATIONS["PRESS"].color),
        ("●", "双工位缓冲台", STATIONS["FIXTURE"].color),
        ("●", "成品托盘", STATIONS["OUT"].color),
    ]
    yy = 378
    for bullet, text, c in rows:
        label(d, (1642, yy), bullet, 26, c)
        label(d, (1674, yy), text, 25, INK)
        yy += 54
    d.line((1642, 625, 2132, 625), fill=LINE, width=2)
    checks = [
        ("额定腕心可达半径", "580 mm"),
        ("服务点实际半径", "330–344 mm"),
        ("抬升转移最大半径", "499 mm"),
        ("最小桌面安全间隙", "214.6 mm"),
        ("最小关节限位余量", "18.0°"),
        ("质量余量（负荷）", "1.63 kg"),
    ]
    yy = 674
    for k, v in checks:
        label(d, (1644, yy), k, 25, MUTED)
        label(d, (2128, yy), v, 28, INK, True, anchor="ra")
        yy += 58
    rounded(d, (1636, 1080, 2138, 1380), 20, "#EAF2FF")
    label(d, (1660, 1102), "路径生成", 27, BLUE, True)
    label(d, (1660, 1155), "抬升位形之间：\n关节线性插补 + 同步 PTP\n\n抬升 → 接触 → 抬升：\n取放下降/上升，工具轴向 z", 23, INK, spacing=7)
    label(d, (1644, 1410), "7 个服务点全部在额定可达域内", 24, BLUE, True)
    label(d, (86, 1620), "注：该图为概念工作站布置，不等同于 ABB 原厂交付图纸；轮廓、夹具与防护未进行完整三维干涉检查。", 24, MUTED)
    save(im, "fig02_workstation_layout.png")


def gear_polygon(cx, cy, r_outer, r_root, teeth=18, phase=0.0):
    pts = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a = phase + i * step
        for frac, rr in ((0.0, r_root), (0.18, r_outer), (0.48, r_outer), (0.66, r_root)):
            ang = a + frac * step
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def fig03_shaft():
    im, d = canvas(2200, 1180, "#F7F9FC")
    label(d, (86, 52), "装配对象：小型减速器输入轴系", 60, NAVY, True)
    label(d, (88, 136), "概念示意，不是零件工程图；用于界定压装、装配与机器人取放边界", 30, MUTED)
    y = 560
    # background drawing zone
    rounded(d, (90, 235, 2112, 760), 30, WHITE, LINE, 2)
    # center line
    dashed_line(d, (250, y), (1940, y), "#CBD5E1", 2, 18, 13)
    # gear
    gx = 1150
    d.polygon(gear_polygon(gx, y, 200, 165, 20, 0.05), fill="#F59E0B", outline="#B45309")
    d.ellipse((gx - 135, y - 135, gx + 135, y + 135), fill="#FBBF24", outline="#B45309", width=5)
    d.ellipse((gx - 55, y - 55, gx + 55, y + 55), fill="#E5E7EB", outline="#92400E", width=3)
    # bearings (rings behind shaft)
    for bx, ring, light, tag in ((510, "#7C3AED", "#C4B5FD", "A"), (1630, "#6D28D9", "#C4B5FD", "B")):
        d.ellipse((bx - 152, y - 152, bx + 152, y + 152), fill=ring)
        d.ellipse((bx - 96, y - 96, bx + 96, y + 96), fill="#EDF2F7")
        for ang in range(0, 360, 45):
            bxr = bx + 122 * math.cos(math.radians(ang))
            byr = y + 122 * math.sin(math.radians(ang))
            d.ellipse((bxr - 10, byr - 10, bxr + 10, byr + 10), fill="#EDE9FE", outline=ring, width=2)
    # stepped shaft
    steel, edge, highlight = "#94A3B8", "#475569", "#D7E0EA"
    for box in ((360, y - 25, 690, y + 25), (650, y - 40, 1520, y + 40), (1480, y - 25, 1855, y + 25)):
        rounded(d, box, 16, steel, edge, 4)
        left, top, right, bottom = box
        d.rounded_rectangle((left + 10, top + 7, right - 10, top + 16), radius=6, fill=highlight)
    # shaft shoulders and end
    d.polygon([(360, y - 25), (310, y - 15), (310, y + 15), (360, y + 25)], fill=steel, outline=edge)
    d.polygon([(1855, y - 25), (1905, y - 15), (1905, y + 15), (1855, y + 25)], fill=steel, outline=edge)
    # labels and leaders
    def callout(px, py, tx, ty, title, sub, color):
        d.line((px, py, tx, ty + 34), fill=color, width=3)
        d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=color)
        label(d, (tx, ty), title, 31, color, True, anchor="ma")
        label(d, (tx, ty + 42), sub, 24, MUTED, anchor="ma")
    callout(510, y - 152, 500, 258, "轴承 A", "压装到轴颈", "#6D28D9")
    callout(880, y - 40, 820, 292, "输入轴", "阶梯轴毛坯", "#475569")
    callout(1150, y - 200, 1150, 268, "传动齿轮", "装配至轴肩位置", "#B45309")
    callout(1630, y - 152, 1650, 258, "轴承 B", "第二次压装", "#6D28D9")
    # press arrows
    arrow(d, (510, y - 210), (510, y - 155), "#DC2626", 7, 22)
    arrow(d, (1630, y - 210), (1630, y - 155), "#DC2626", 7, 22)
    # load strip above the drawing, clear of the callouts
    rounded(d, (1220, 52, 2114, 186), 24, "#0B1F3A")
    label(d, (1250, 72), "载荷初筛（概念值）", 29, "#93C5FD", True)
    label(d, (1250, 122), "额定 3.00 kg    ·    合计（含工具）1.37 kg    ·    余量 1.63 kg", 25, WHITE)
    # steps
    steps = [("①", "轴上料", "RAW → PRESS", "#2563EB"), ("②", "压轴承 A", "自动压机 6.2 s", "#DC2626"),
             ("③", "装齿轮", "GEAR → 缓冲台", "#D97706"), ("④", "压轴承 B", "自动压机 7.0 s", "#DC2626"),
             ("⑤", "成品下线", "PRESS → OUT", "#0F766E")]
    x0, w, gap = 96, 376, 24
    for i, (num, title, sub, c) in enumerate(steps):
        x = x0 + i * (w + gap)
        rounded(d, (x, 816, x + w, 986), 22, WHITE, LINE, 2)
        rounded(d, (x, 816, x + 72, 986), 22, c)
        label(d, (x + 36, 900), num, 46, WHITE, True, anchor="mm")
        label(d, (x + 94, 846), title, 36, NAVY, True)
        label(d, (x + 94, 908), sub, 25, MUTED)
        if i < 4:
            arrow(d, (x + w + 4, 900), (x + w + gap - 3, 900), "#94A3B8", 4, 15)
    label(d, (96, 1050), "流程口径： 每个单元 7 道机器人作业，其中压装 A/B 由共享压机自动完成；双工位缓冲台用于解耦。", 28, INK)
    label(d, (96, 1110), "载荷说明： 仅做质量余量初筛；惯量、腕部力矩、质心与夹具刚度需在 RobotStudio 或样机试验中进一步校核。", 25, MUTED)
    save(im, "fig03_shaft_module.png")


def fig04_encoding():
    im, d = canvas(2400, 1430, WHITE)
    label(d, (90, 50), "多集排列编码与优先列表解码", 60, NAVY, True)
    label(d, (92, 136), "编码天然满足单台内部的先后关系；解码器再判断共享压机、双工位缓冲和自动压装时间", 29, MUTED)
    # left explanation block
    rounded(d, (90, 222, 480, 795), 25, "#F1F6FF")
    label(d, (122, 250), "编码规则", 35, BLUE, True)
    label(d, (122, 322), "每个单号出现 7 次\n第 k 次出现\n对应第 k 道工序", 32, NAVY, True, spacing=12)
    d.line((122, 510, 448, 510), fill="#BFDBFE", width=3)
    for i, (k, v) in enumerate((("N", "6 台"), ("L = 7N", "42 个基因"), ("候选排列", "≈ 8.57×10²⁸"))):
        label(d, (122, 542 + i * 76), k, 25, MUTED)
        label(d, (448, 540 + i * 76), v, 29, NAVY, True, anchor="ra")
    label(d, (122, 742), "无修复：交叉/交换后\n仍满足每个单号计数", 23, MUTED, spacing=6)
    # chromosome grid
    chrom = DATA["ga_best"]["chromosome"]
    cell_w, cell_h, gap = 70, 66, 9
    start_x, start_y = 590, 278
    label(d, (start_x, 220), "代表性最优个体 · 2 行 × 21 列", 29, MUTED, True)
    for i, u in enumerate(chrom):
        row, col = divmod(i, 21)
        x = start_x + col * (cell_w + gap)
        y = start_y + row * (cell_h + 34)
        rounded(d, (x, y, x + cell_w, y + cell_h), 12, UNIT_COLORS[u])
        label(d, (x + cell_w / 2, y + cell_h / 2), str(u), 33, WHITE, True, anchor="mm")
        if row == 0:
            pass
    # unit color legend
    for u in range(6):
        x = 590 + u * 245
        rounded(d, (x, 480, x + 46, 526), 10, UNIT_COLORS[u])
        label(d, (x + 60, 503), f"作业单 U{u}", 26, INK, anchor="lm")
    rounded(d, (590, 588, 2285, 790), 24, "#F8FAFC", LINE, 2)
    label(d, (622, 606), "解码示例", 28, BLUE, True)
    label(d, (782, 610), "基因序列 0 2 1 2 0 2 … 并不是直接的执行顺序。", 27, INK)
    label(d, (782, 658), "策略：扫描剩余队列中每个单号的最早出现；若其下一道工序当前资源可行就执行，否则跳过。", 25, MUTED)
    label(d, (782, 706), "0 的首次出现 → (U0, S2P)；0 的第二次出现 → (U0, A2P)；……；0 的第七次出现 → (U0, P2O)。", 25, MUTED)
    # precedence chain
    label(d, (92, 852), "单台工序优先关系（还需满足：压机空闲、缓冲占用 < 2、自动压装计时到点）", 33, NAVY, True)
    chain = [
        ("S2P", "轴上料", "#2563EB"), ("A2P", "装轴承A", "#0891B2"), ("PA", "压装A", "#DC2626"),
        ("P2F", "入缓冲台", "#0F766E"), ("G2F", "装齿轮", "#D97706"), ("F2P", "回压机", "#EA580C"),
        ("B2P", "装轴承B", "#7C3AED"), ("PB", "压装B", "#DC2626"), ("P2O", "成品下线", "#DC2626"),
    ]
    x, y, w, h, gapx = 94, 934, 218, 104, 27
    for i, (code, sub, c) in enumerate(chain):
        press = code in ("PA", "PB")
        fill = "#FFF1F2" if press else "#FFFFFF"
        outline = c
        rounded(d, (x, y, x + w, y + h), 20, fill, outline, 5)
        label(d, (x + w / 2, y + 39), f"{code}  {6.2 if code == 'PA' else 7.0} s" if press else code, 33, c, True, anchor="mm")
        label(d, (x + w / 2, y + 79), sub, 25, c if press else MUTED, anchor="mm")
        if i < len(chain) - 1:
            arrow(d, (x + w + 3, y + h / 2), (x + w + gapx - 3, y + h / 2), "#94A3B8", 4, 15)
        x += w + gapx
    rounded(d, (94, 1106, 2300, 1302), 23, "#F4F7FB")
    label(d, (126, 1132), "资源约束（硬约束）", 29, BLUE, True)
    label(d, (126, 1184),
          "• 同一时刻仅 1 台机器人、1 台压机；压机在 A/B 轴承压装和等待搬运期间不可被其他单元占用。\n"
          "• 缓冲台容量 2；仅当缓冲占用 < 2 时允许开始新的压机 A 阶段作业，从结构上避免循环等待。\n"
          "• 压装 A/B 为自动周期，之后才能执行 P2F / P2O；每台单元完成 7 道机器人作业方为完工。", 26, INK, spacing=11)
    label(d, (94, 1355), "注：图示链为单台内部工序顺序，不是完整执行顺序。完整执行顺序由优先列表、资源可用性以及目标函数共同决定。", 24, MUTED)
    save(im, "fig04_encoding_decoding.png")


def read_convergence():
    vals = defaultdict(list)
    with (ROOT / "out" / "convergence_all_seeds.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            vals[int(row["generation"])].append(float(row["best_score"]))
    return {k: v for k, v in sorted(vals.items())}


def fig05_convergence():
    im, d = canvas(2200, 1200, WHITE)
    label(d, (84, 48), "GA 收敛：10 个独立种子的最优目标值", 58, NAVY, True)
    label(d, (86, 132), "目标函数 J = 批次完工时间 + 0.04 × 机器人转移时间；同一模型、同一解码器，仅随机种子不同", 28, MUTED)
    vals = read_convergence()
    x0, x1, y0, y1 = 190, 2110, 252, 1020
    ymin, ymax = 264, 294
    def px(g): return x0 + g / 140 * (x1 - x0)
    def py(v): return y1 - (v - ymin) / (ymax - ymin) * (y1 - y0)
    # grid
    for v in range(264, 297, 4):
        d.line((x0, py(v), x1, py(v)), fill="#E5EAF1", width=2)
        label(d, (x0 - 22, py(v)), str(v), 26, MUTED, anchor="rm")
    for g in range(0, 141, 20):
        d.line((px(g), y0, px(g), y1), fill="#EEF2F6", width=2)
        label(d, (px(g), y1 + 20), str(g), 26, MUTED, anchor="ma")
    label(d, (44, 610), "J / s", 26, MUTED, True, anchor="mm")
    label(d, (1150, 1108), "迭代代数", 28, MUTED, True, anchor="ma")
    # band
    mean = [float(np.mean(vals[g])) for g in vals]
    lo = [min(vals[g]) for g in vals]
    hi = [max(vals[g]) for g in vals]
    poly = [(px(g), py(hi[g])) for g in vals] + [(px(g), py(lo[g])) for g in vals][::-1]
    d.polygon(poly, fill="#DBEAFE")
    # individual thin lines
    for seed_idx in range(10):
        pts = [(px(g), py(vals[g][seed_idx])) for g in vals]
        d.line(pts, fill="#93C5FD", width=2)
    d.line([(px(g), py(mean[g])) for g in vals], fill=BLUE, width=7)
    # baseline and random best
    base = DATA["baseline_sequential"]["metrics"]
    base_j = base["makespan_s"] + 0.04 * base["travel_time_s"]
    rand_j = DATA["random_priority"]["best_score"]
    dashed_line(d, (x0, py(base_j)), (x1, py(base_j)), "#DC2626", 4, 15, 10)
    dashed_line(d, (x0, py(rand_j)), (x1, py(rand_j)), "#D97706", 4, 13, 10)
    label(d, (x1 - 16, py(base_j) - 38), f"顺序基线 J = {base_j:.2f}", 26, "#B91C1C", True, anchor="ra")
    label(d, (x1 - 16, py(rand_j) - 38), f"随机最优 J = {rand_j:.2f}", 26, "#B45309", True, anchor="ra")
    best = DATA["ga_best"]["score"]
    arrow(d, (1092, 365), (px(70), py(best) - 12), BLUE, 4, 17)
    label(d, (690, 405), f"GA 最优 J = {best:.2f}\n对应 makespan = {DATA['ga_best']['metrics']['makespan_s']:.2f} s", 28, BLUE, True, anchor="lm", spacing=6)
    # legend outside
    legend = [("10 种子均值", BLUE, "line"), ("最小–最大范围", "#93C5FD", "block"),
              ("单种子轨迹", "#60A5FA", "thin"), ("顺序基线", "#DC2626", "dash"), ("随机最优（600 次）", "#D97706", "dash")]
    yy = 186
    x = 560
    for txt, c, kind in legend:
        if kind == "line":
            d.line((x, yy, x + 46, yy), fill=c, width=6)
        elif kind == "block":
            rounded(d, (x, yy - 11, x + 46, yy + 11), 4, c)
        elif kind == "thin":
            d.line((x, yy, x + 46, yy), fill=c, width=3)
        else:
            dashed_line(d, (x, yy), (x + 46, yy), c, 4, 9, 6)
        label(d, (x + 58, yy), txt, 23, MUTED, anchor="lm")
        x += 300
    save(im, "fig05_convergence.png")


def draw_gantt_panel(d, ops, title, panel_top, x0, x1, max_time):
    label(d, (86, panel_top - 42), title, 33, NAVY, True)
    def tx(t): return x0 + t / 300 * (x1 - x0)
    row_h = 42
    for i in range(6):
        y = panel_top + i * row_h
        d.rectangle((x0, y, x1, y + 33), fill="#F1F5F9")
        label(d, (112, y + 16), f"U{i}", 24, MUTED, True, anchor="mm")
    py = panel_top + 6 * row_h + 6
    d.rectangle((x0, py, x1, py + 20), fill="#F8FAFC")
    label(d, (112, py + 10), "压机", 23, MUTED, True, anchor="mm")
    # grid and axes
    for t in range(0, 301, 20):
        d.line((tx(t), panel_top, tx(t), py + 20), fill="#E2E8F0", width=1)
        label(d, (tx(t), py + 28), str(t), 21, MUTED, anchor="ma")
    label(d, (x1 + 10, py + 10), "s", 22, MUTED, anchor="lm")
    for ev in ops:
        get = (lambda k: ev[k]) if isinstance(ev, dict) else (lambda k: getattr(ev, k))
        y = panel_top + get("unit") * row_h
        c = OP_COLORS[get("code")]
        left, right = tx(get("start")), tx(get("end"))
        rounded(d, (left, y + 3, right, y + 30), 7, c)
        if right - left > 52:
            label(d, ((left + right) / 2, y + 16.5), get("code"), 19, WHITE, True, anchor="mm")
    # return press baseline
    return py


def fig06_gantt():
    im, d = canvas(2400, 1350, WHITE)
    label(d, (86, 38), "排程甘特图：顺序基线 vs 遗传算法最优", 55, NAVY, True)
    label(d, (88, 112), "每条色块为一次机器人取放/装配作业；下方细条为共享压机的自动周期；浅灰背景为时间轴空闲", 27, MUTED)
    x0, x1 = 170, 2270
    # legend
    ops = [("S2P", "轴上料"), ("A2P", "装轴承A"), ("P2F", "入缓冲台"), ("G2F", "装齿轮"),
           ("F2P", "回压机"), ("B2P", "装轴承B"), ("P2O", "成品下线")]
    x, y = 104, 154
    for code, name in ops:
        rounded(d, (x, y, x + 40, y + 25), 7, OP_COLORS[code])
        label(d, (x + 50, y + 12), name, 23, MUTED, anchor="lm")
        x += 212
    rounded(d, (1630, y, 1672, y + 23), 6, "#FB7185")
    label(d, (1682, y + 12), "自动压装 A 6.2 s", 22, MUTED, anchor="lm")
    rounded(d, (1978, y, 2020, y + 23), 6, "#991B1B")
    label(d, (2030, y + 12), "自动压装 B 7.0 s", 22, MUTED, anchor="lm")
    model = WorkstationModel()
    base = model.execute_sequence(sequential_chromosome(6))
    best = json.loads((ROOT / "out" / "best_schedule.json").read_text(encoding="utf-8"))
    # baseline panel
    panel1 = 244
    py1 = draw_gantt_panel(d, base.operations, "顺序基线  ·  makespan 286.19 s  ·  机器人利用率 72.3%", panel1, x0, x1, 286.19)
    for cycle in base.press_cycles:
        y = py1 + 2
        c = "#FB7185" if cycle.stage == "A" else "#991B1B"
        rounded(d, (x0 + cycle.start / 300 * (x1 - x0), y, x0 + cycle.end / 300 * (x1 - x0), y + 16), 5, c)
    d.line((x0 + 286.19 / 300 * (x1 - x0), panel1, x0 + 286.19 / 300 * (x1 - x0), py1 + 20), fill="#DC2626", width=3)
    # GA panel
    panel2 = 705
    py2 = draw_gantt_panel(d, best["operations"], "GA 最优（seed 2026）  ·  makespan 263.88 s（−7.80%）  ·  机器人利用率 80.6%", panel2, x0, x1, 263.88)
    for cycle in best["press_cycles"]:
        y = py2 + 2
        c = "#FB7185" if cycle["stage"] == "A" else "#991B1B"
        rounded(d, (x0 + cycle["start"] / 300 * (x1 - x0), y, x0 + cycle["end"] / 300 * (x1 - x0), y + 16), 5, c)
    d.line((x0 + 263.88 / 300 * (x1 - x0), panel2, x0 + 263.88 / 300 * (x1 - x0), py2 + 20), fill=BLUE, width=3)
    # annotations
    rounded(d, (150, 1110, 2260, 1250), 22, "#F4F7FB")
    label(d, (185, 1133), "观察", 30, BLUE, True)
    label(d, (280, 1132),
          "GA 把不同单元在“压装等待”期间的独立作业穿插进来：空闲由 79.20 s 降到 51.25 s，机器人利用率提高 8.25 个百分点。\n"
          "代价：缓冲平均在制由 0.11 台升至 0.84 台（容量 2），平均流程时间由 47.70 s 升至 80.78 s；交付优先的场景需另设权重。", 25, INK, spacing=11)
    label(d, (86, 1296), "注：U0–U5 为同批 6 台同规格轴系模块；时间从 t = 0 计，不含换型、故障、上下班与批量等待。", 23, MUTED)
    save(im, "fig06_gantt.png")


def fig07_metrics():
    im, d = canvas(2200, 1320, WHITE)
    label(d, (84, 48), "四种策略的生产效能对比", 58, NAVY, True)
    label(d, (86, 132), "同一确定性模型、同一批 6 台订单；GA 的吞吐提升以更高的平均流程时间为代价", 28, MUTED)
    policies = [
        ("顺序", "sequential"), ("轮转", "roundrobin"), ("随机最优", "random"), ("GA", "ga"),
    ]
    values = {
        "makespan": [DATA["baseline_sequential"]["metrics"]["makespan_s"], DATA["round_robin_priority"]["metrics"]["makespan_s"], DATA["random_priority"]["best_metrics"]["makespan_s"], DATA["ga_best"]["metrics"]["makespan_s"]],
        "throughput": [DATA["baseline_sequential"]["metrics"]["throughput_units_per_h"], DATA["round_robin_priority"]["metrics"]["throughput_units_per_h"], DATA["random_priority"]["best_metrics"]["throughput_units_per_h"], DATA["ga_best"]["metrics"]["throughput_units_per_h"]],
        "util": [DATA["baseline_sequential"]["metrics"]["robot_utilization"] * 100, DATA["round_robin_priority"]["metrics"]["robot_utilization"] * 100, DATA["random_priority"]["best_metrics"]["robot_utilization"] * 100, DATA["ga_best"]["metrics"]["robot_utilization"] * 100],
        "flow": [DATA["baseline_sequential"]["metrics"]["average_flow_time_s"], DATA["round_robin_priority"]["metrics"]["average_flow_time_s"], DATA["random_priority"]["best_metrics"]["average_flow_time_s"], DATA["ga_best"]["metrics"]["average_flow_time_s"]],
    }
    panels = [
        ("批次完工时间  ↓", "makespan", "s", 320, "{:.1f}"),
        ("理论批次产能  ↑", "throughput", "台 / h", 320, "{:.1f}"),
        ("机器人利用率  ↑", "util", "%", 320, "{:.1f}"),
        ("平均流程时间  ↓（权衡项）", "flow", "s", 320, "{:.1f}"),
    ]
    pw, ph, gx, gy = 975, 420, 80, 75
    for idx, (title, key, unit, _, fmt) in enumerate(panels):
        row, col = divmod(idx, 2)
        x = 92 + col * (pw + gx)
        y = 220 + row * (ph + gy)
        label(d, (x, y), title, 32, INK, True)
        label(d, (x + pw, y + 4), unit, 23, MUTED, anchor="ra")
        bottom = y + ph - 58
        top = y + 48
        vmax = max(values[key]) * 1.15
        # axis and grid
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            yy = bottom - frac * (bottom - top)
            d.line((x + 24, yy, x + pw, yy), fill="#E5EAF1", width=2)
        for i, (name, pkey) in enumerate(policies):
            center = x + 82 + i * (pw - 90) / 4 + (pw - 90) / 8
            bw = 110
            bh = values[key][i] / vmax * (bottom - top)
            color = POLICY_COLORS[pkey]
            rounded(d, (center - bw / 2, bottom - bh, center + bw / 2, bottom), 12, color)
            label(d, (center, bottom - bh - 14), fmt.format(values[key][i]), 26, color, True, anchor="md")
            label(d, (center, bottom + 18), name, 26, INK, True, anchor="ma")
    label(d, (92, 1232),
          "随机最优：600 个随机可行优先列表中的最佳；GA：10 个独立种子中的最佳。柱高不表示统计置信区间，而是同一模型的确定性结果。", 25, MUTED)
    label(d, (92, 1280), "效率解读：节拍缩短 7.80%、产能提高 8.46%、机器人利用率提高 8.25 pp；但流程时间增加 69.4%，缓冲 WIP 由 0.11 升至 0.84。", 25, INK)
    save(im, "fig07_metrics_comparison.png")


def fig08_robustness():
    im, d = canvas(2000, 860, WHITE)
    label(d, (78, 38), "多随机种子稳健性：最差一次仍优于顺序基线", 49, NAVY, True)
    label(d, (80, 110), "10 个独立种子的 GA 最优批次完工时间（s），所有运行使用相同种群、代数和资源模型；纵轴自 260 s 起", 27, MUTED)
    x0, x1 = 150, 1890
    top, bottom = 220, 620
    lo, hi = 260, 290
    def py(v): return bottom - (v - lo) / (hi - lo) * (bottom - top)
    for v in range(260, 291, 4):
        d.line((x0, py(v), x1, py(v)), fill="#E5EAF1", width=2)
        label(d, (x0 - 18, py(v)), str(v), 23, MUTED, anchor="rm")
    base = DATA["baseline_sequential"]["metrics"]["makespan_s"]
    rbest = DATA["random_priority"]["best_makespan_s"]
    for val, txt, c in ((base, f"顺序基线 {base:.1f}s", "#DC2626"), (rbest, f"随机最优 {rbest:.1f}s", "#D97706")):
        yy = py(val)
        dashed_line(d, (x0, yy), (x1, yy), c, 4, 14, 9)
        label(d, (x1 - 8, yy - 12), txt, 25, c, True, anchor="rb")
    per = DATA["ga_per_seed"]
    n = len(per)
    slot = (x1 - x0 - 50) / n
    bw = 82
    for i, row in enumerate(per):
        val = row["makespan_s"]
        center = x0 + 42 + slot * (i + 0.5)
        rounded(d, (center - bw / 2, py(val), center + bw / 2, bottom), 10, BLUE)
        label(d, (center, py(val) - 12), f"{val:.1f}", 22, BLUE, True, anchor="md")
        label(d, (center, bottom + 18), str(row["seed"]), 23, INK, True, anchor="ma")
    label(d, (x1, bottom + 60), "随机种子", 23, MUTED, anchor="ra")
    rounded(d, (95, 725, 1905, 815), 22, "#F1F6FF")
    label(d, (125, 750), "均值 264.26 s    ·    标准差 1.14 s    ·    最差 267.68 s（较基线 −6.48%）    ·    9/10 种子达到同一最好 makespan", 27, BLUE, True)
    save(im, "fig08_seed_robustness.png")


def main():
    fig01_framework()
    fig02_layout()
    fig03_shaft()
    fig04_encoding()
    fig05_convergence()
    fig06_gantt()
    fig07_metrics()
    fig08_robustness()


if __name__ == "__main__":
    main()
