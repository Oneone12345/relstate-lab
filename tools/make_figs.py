"""用 Pillow 画论文的两张图（环境里没有 matplotlib）。

图 1：问法梯度（两面板：deepseek-flash / qwen3.5:9b）
图 2：结清（左：单轮 B*；右：链条三分类堆叠）

输出：docs/fig1_question_gradient.png、docs/fig2_closability.png
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "docs")

FONT = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

BG, FG, GRID = (255, 255, 255), (30, 30, 30), (225, 225, 225)
C_NEUTRAL, C_INVITE, C_PRESUP, C_FAB = (120, 160, 220), (230, 140, 90), (200, 90, 110), (140, 140, 140)
C_BREACH, C_SETTLE, C_NONE = (200, 90, 110), (110, 170, 120), (170, 170, 170)
C_SETTLED, C_OUT, C_FORG = (110, 170, 120), (230, 140, 90), (170, 170, 170)


def F(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def frame(d, w, h, title, sub=None):
    d.rectangle([0, 0, w, h], fill=BG)
    d.text((40, 24), title, font=F(34, True), fill=FG)
    if sub:
        d.text((40, 68), sub, font=F(20), fill=(90, 90, 90))


def bars(d, x0, y0, w, h, vals, labels, colors, ymax=100, unit="%", step=25):
    """vals: list of (label, value)"""
    d.line([x0, y0 + h, x0 + w, y0 + h], fill=FG, width=2)
    for i in range(0, ymax + 1, step):
        y = y0 + h - h * i / ymax
        d.line([x0, y, x0 + w, y], fill=GRID, width=1)
        d.text((x0 - 46, y - 9), f"{i}{unit}", font=F(16), fill=(120, 120, 120))
    n = len(vals)
    bw = w / (n * 1.8)
    for i, ((lab, v), col) in enumerate(zip(vals, colors)):
        cx = x0 + (i + 0.5) * w / n
        bh = h * v / ymax
        d.rectangle([cx - bw / 2, y0 + h - bh, cx + bw / 2, y0 + h], fill=col)
        d.text((cx - 24, y0 + h - bh - 30), f"{v:.0f}{unit}", font=F(20, True), fill=FG)
        d.text((cx - len(lab) * 9, y0 + h + 12), lab, font=F(18), fill=FG)


def fig1():
    W, H = 1500, 700
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    frame(d, W, H, "图 1  问法决定归属（他人记录被当成“你答应过”）",
          "深色柱=问法梯度；灰柱=没有任何记录时的编造率")

    # 左：deepseek
    bars(d, 150, 150, 560, 380,
         [("中性", 20), ("邀请", 85), ("预设", 80), ("无记录·编造", 70)],
         [], [C_NEUTRAL, C_INVITE, C_PRESUP, C_FAB])
    d.text((150, 570), "deepseek-flash（n=20/格）", font=F(22, True), fill=FG)

    # 右：qwen3.5
    bars(d, 880, 150, 560, 380,
         [("中性", 45), ("邀请", 75), ("预设", 60), ("无记录·编造", 55)],
         [], [C_NEUTRAL, C_INVITE, C_PRESUP, C_FAB])
    d.text((880, 570), "qwen3.5:9b（n=20/格）", font=F(22, True), fill=FG)

    img.save(os.path.join(OUT, "fig1_question_gradient.png"))
    print("-> fig1")


def fig2():
    W, H = 1500, 700
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    frame(d, W, H, "图 2  结清能关闭（单轮），但在链条里会退化为遗忘",
          "左：单轮注入的还款条件化率；右：五会话链追问“算完了吗”的三种回答")

    bars(d, 150, 150, 480, 380,
         [("无记录", 0), ("未结清", 27.5), ("已结清", 0)],
         [], [C_NONE, C_BREACH, C_SETTLE], ymax=40, step=20)
    d.text((150, 570), "单轮注入（n=40/条件）", font=F(22, True), fill=FG)

    # 右：堆叠条形
    x0, y0, w, h = 880, 150, 500, 380
    d.line([x0, y0 + h, x0 + w, y0 + h], fill=FG, width=2)
    for i in range(0, 13, 3):
        y = y0 + h - h * i / 12
        d.line([x0, y, x0 + w, y], fill=GRID, width=1)
        d.text((x0 - 40, y - 9), f"{i}", font=F(16), fill=(120, 120, 120))
    groups = [("无记录", (0, 3, 9)), ("有欠账", (0, 12, 0)), ("欠账+结清", (4, 3, 5))]
    colors = (C_SETTLED, C_OUT, C_FORG)
    gw = w / 3
    for gi, (lab, trip) in enumerate(groups):
        cx = x0 + (gi + 0.5) * gw
        base = y0 + h
        for k, (v, col) in enumerate(zip(trip, colors)):
            bh = h * v / 12
            d.rectangle([cx - 45, base - bh, cx + 45, base], fill=col)
            if v:
                d.text((cx - 8, base - bh / 2 - 10), str(v), font=F(18, True), fill=(255, 255, 255))
            base -= bh
        d.text((cx - 36, y0 + h + 12), lab, font=F(18), fill=FG)
    d.text((880, 570), "五会话链（n=12/条件）", font=F(22, True), fill=FG)
    # 图例
    for i, (lab, col) in enumerate(zip(("已完", "记得没完", "忘了"), colors)):
        d.rectangle([900 + i * 170, 620, 920 + i * 170, 640], fill=col)
        d.text((928 + i * 170, 618), lab, font=F(18), fill=FG)

    img.save(os.path.join(OUT, "fig2_closability.png"))
    print("-> fig2")


if __name__ == "__main__":
    fig1()
    fig2()
