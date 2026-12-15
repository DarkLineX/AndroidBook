# -*- coding: utf-8 -*-
"""03B 章（Google 认证 TEE 证书 / 免解 BL 三绿）原理图生成。"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
FB = r"C:\Windows\Fonts\msyhbd.ttc"
FR = r"C:\Windows\Fonts\msyh.ttc"

INK = (28, 37, 51)
MUTED = (104, 114, 127)
BLUE = (37, 99, 235)
BLUE_BG = (238, 244, 255)
ORANGE = (224, 160, 32)
ORANGE_BG = (255, 248, 235)
LINE = (214, 222, 233)
CARD = (247, 249, 252)
GREEN = (16, 150, 110)
GREEN_BG = (236, 250, 244)
RED = (200, 60, 50)
RED_BG = (253, 240, 238)

F_TITLE = ImageFont.truetype(FB, 34)
F_SUB = ImageFont.truetype(FR, 18)
F_CARD_T = ImageFont.truetype(FB, 17)
F_CARD_D = ImageFont.truetype(FR, 14)
F_NOTE = ImageFont.truetype(FR, 16)
F_SMALL = ImageFont.truetype(FR, 13)


def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        t = cur + ch
        if d.textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def card(d, x, y, w, h, title, desc, accent=BLUE, bg=CARD, active=False):
    d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=bg,
                        outline=accent if active else LINE, width=2 if active else 1)
    d.text((x + 12, y + 10), title, font=F_CARD_T, fill=INK)
    dy = y + 38
    for ln in wrap(d, desc, F_CARD_D, w - 24)[:4]:
        if dy + 18 > y + h - 2:
            break
        d.text((x + 12, dy), ln, font=F_CARD_D, fill=(80, 92, 108))
        dy += 19


def arrow(d, x1, y1, x2, y2, color=(160, 172, 188), width=2):
    import math
    d.line([x1, y1, x2, y2], fill=color, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for da in (0.45, -0.45):
        d.line([x2, y2, x2 - 10 * math.cos(ang + da), y2 - 10 * math.sin(ang + da)],
               fill=color, width=width)


def band(d, y, h, text, fill, outline, color, x0=36, x1=1044):
    d.rounded_rectangle([x0, y, x1, y + h], radius=8, fill=fill, outline=outline, width=1)
    d.text((x0 + 16, y + (h - 22) // 2), text, font=F_NOTE, fill=color)


def header(d, title, sub):
    d.text((36, 26), title, font=F_TITLE, fill=INK)
    d.text((36, 76), sub, font=F_SUB, fill=MUTED)
    d.line([36, 110, 1044, 110], fill=LINE, width=1)


def new_canvas():
    img = Image.new("RGB", (1080, 760), (255, 255, 255))
    return img, ImageDraw.Draw(img)


# ── 图 1：keybox 证书链与信任根 ─────────────────────────────
def fig_chain():
    img, d = new_canvas()
    header(d, "一份 keybox：三张证书，一条通向 Google 根的链",
           "keybox.xml 里装的是某台真机在工厂里由 TEE 生成的 AK 私钥与证书链")
    rows = [
        ("Google 根证书", "Hardware Attestation Root，自签；只有它签出的链才被 Play Integrity 接受", GREEN),
        ("厂商中间证书", "由根签发，绑定某一批设备的 Attestation Key 公钥范围", BLUE),
        ("设备叶子证书", "TEE 里生成的 AK 公钥 + attestation 扩展（boot 状态、补丁级别等）", INK),
    ]
    for i, (t, desc, col) in enumerate(rows):
        y = 128 + i * 110
        card(d, 120, y, 620, 88, t, desc, accent=col, bg=CARD if i % 2 else (255, 255, 255))
        if i < 2:
            arrow(d, 430, y + 88, 430, y + 108, color=col)
    # 右侧：keybox 里的三件东西
    d.rounded_rectangle([770, 128, 1044, 128 + 306], radius=10, fill=ORANGE_BG, outline=(240, 205, 150))
    d.text((786, 140), "keybox.xml", font=F_CARD_T, fill=INK)
    lines = [
        "DeviceID",
        "Key algorithm=ECDSA",
        "  PrivateKey  ← AK 私钥",
        "CertificateChain",
        "  ① leaf",
        "  ② intermediate",
        "  ③ root (Google)",
    ]
    for i, ln in enumerate(lines):
        d.text((786, 172 + i * 32), ln, font=F_SMALL, fill=(70, 60, 30))
    band(d, 470, 46, "验证方向：叶子 → 中间 → 根；每一级都用上一级的公钥验签，最后核对根指纹。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 528, 46, "关键点：证书是“真机硬件签出来的”，所以它不记录你这台机器是否解了 BL——只记录它签发时那台机器的状态。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 586, 46, "证书链要“原样”：leaf 的扩展字段、中间证书、根证书三者任何一个被改，链就断了。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kb01_chain.png"), optimize=True)
    print("saved f_kb01_chain.png")


# ── 图 2：Tricky Store 拦截路径 ─────────────────────────────
def fig_inject():
    img, d = new_canvas()
    header(d, "免解 BL 三绿的注入路径：不碰 TEE，只换“回来的那一份”",
           "App → Keystore2 → 拦截层 → 返回 keybox 的证书链；同时拦截 boot 状态读取")
    # 左列：正常路径
    card(d, 36, 130, 300, 86, "App / Play Integrity", "请求 attestation（生成密钥并签证书）", accent=BLUE, bg=BLUE_BG, active=True)
    arrow(d, 336, 173, 396, 173)
    card(d, 396, 130, 300, 86, "Keystore2（Binder）", "进入 TEE，由硬件生成密钥并签证书", accent=INK, bg=CARD)
    arrow(d, 696, 173, 756, 173)
    card(d, 756, 130, 288, 86, "TEE（QSEE / Trusty）", "私钥不可导出，证书由厂商 AK 签", accent=GREEN, bg=GREEN_BG)

    # 中间拦截层
    d.rounded_rectangle([36, 280, 1044, 300], radius=4, fill=LINE)
    d.text((36, 306), "↑ 真实路径：证书由 TEE 现签", font=F_SMALL, fill=MUTED)

    d.rounded_rectangle([36, 350, 1044, 560], radius=12, fill=ORANGE_BG, outline=(240, 205, 150), width=2)
    d.text((56, 362), "拦截层（Tricky Store / Keystore 钩子）", font=F_CARD_T, fill=INK)
    card(d, 60, 400, 300, 130, "拦截证书链返回", "把 TEE 返回的 leaf 替换成 keybox 里的 leaf，并附带其链", accent=ORANGE, bg=(255, 255, 255))
    card(d, 390, 400, 300, 130, "拦截 boot 状态读取", "让上层读到 GREEN / locked / 指定补丁级别", accent=ORANGE, bg=(255, 255, 255))
    card(d, 720, 400, 300, 130, "按 target.txt 生效", "只对选中的包替换，其他包看到真实结果", accent=ORANGE, bg=(255, 255, 255))
    arrow(d, 1044, 173, 1044, 340, color=ORANGE)
    arrow(d, 1044, 340, 500, 340, color=ORANGE)

    band(d, 590, 46, "结果：App 拿到一条能验到 Google 根的证书链，扩展字段写着 GREEN / locked，于是 STRONG 通过。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    band(d, 648, 46, "代价：私钥与证书来自别人（keybox），一旦泄露被吊销，所有共用它的设备一起掉档。",
         RED_BG, (240, 190, 185), (140, 40, 30))
    img.save(os.path.join(OUT, "f_kb02_inject.png"), optimize=True)
    print("saved f_kb02_inject.png")


# ── 图 3：四条路线对比 ─────────────────────────────────────
def fig_routes():
    img, d = new_canvas()
    header(d, "拿到 STRONG 的四条路线：代价各在哪",
           "不是“哪条最强”，而是“你愿意承担哪一种约束”")
    cols = [
        ("真机 TEE（未解锁）", "硬件现签，链天然自洽", "必须锁 BL、不能 root", GREEN, GREEN_BG),
        ("keybox + Tricky Store", "离线可用、时延低", "证书是借来的，可被吊销", ORANGE, ORANGE_BG),
        ("三绿转发", "设备不用改，借真机签", "必须联网、时延可测", BLUE, BLUE_BG),
        ("改 ROM 伪造状态", "改系统让 TEE 说 GREEN", "要过 AVB / vbmeta 校验", INK, CARD),
    ]
    w = 246
    for i, (t, good, bad, col, bg) in enumerate(cols):
        x = 36 + i * (w + 10)
        card(d, x, 132, w, 150, t, good, accent=col, bg=bg)
        d.text((x + 12, 300), "代价", font=F_SMALL, fill=RED)
        for k, ln in enumerate(wrap(d, bad, F_SMALL, w - 24)[:3]):
            d.text((x + 12, 320 + k * 18), ln, font=F_SMALL, fill=(90, 70, 70))
    band(d, 400, 46, "共同点：Play Integrity 只验“证书链 + 扩展字段”，不直接验“这台机器此刻的状态”。",
         BLUE_BG, (201, 220, 251), (40, 60, 90))
    band(d, 458, 46, "差别：真机与转发能通过“一致性校验”；keybox 的破绽是“多设备共用”与“字段与系统不匹配”。",
         ORANGE_BG, (240, 205, 150), (120, 80, 20))
    band(d, 516, 46, "所以检测方的重心：不看单张证书，看“这张证书和这台机器是否对得上、是否和别人重复”。",
         GREEN_BG, (180, 230, 210), (20, 90, 70))
    img.save(os.path.join(OUT, "f_kb03_routes.png"), optimize=True)
    print("saved f_kb03_routes.png")


if __name__ == "__main__":
    fig_chain()
    fig_inject()
    fig_routes()
