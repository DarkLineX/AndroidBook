# -*- coding: utf-8 -*-
"""生成新增的逐帧动图（PNG 帧 + GIF），风格与既有 a_* 动画一致。"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM_DIR = os.path.join(ROOT, "assets", "anim")
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_R = r"C:\Windows\Fonts\msyh.ttc"

W, H = 1000, 620
INK = (28, 37, 51)
MUTED = (104, 114, 127)
BLUE = (37, 99, 235)
BLUE_BG = (238, 244, 255)
ORANGE = (224, 160, 32)
LINE = (214, 222, 233)
CARD_BG = (247, 249, 252)

def font(path, size):
    return ImageFont.truetype(path, size)

F_TITLE = font(FONT_B, 32)
F_SUB = font(FONT_R, 18)
F_BADGE = font(FONT_B, 15)
F_NUM = font(FONT_B, 17)
F_CARD_T = font(FONT_B, 17)
F_CARD_D = font(FONT_R, 13.5)
F_NOTE = font(FONT_R, 17)
F_CAP_B = font(FONT_B, 16)
F_CAP = font(FONT_R, 17)
F_STEP = font(FONT_B, 13)

def wrap(draw, text, fnt, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        t = cur + ch
        if draw.textlength(t, font=fnt) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def draw_frame(spec, idx):
    n = len(spec["labels"])
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    # 标题 / 副标题
    d.text((36, 26), spec["title"], font=F_TITLE, fill=INK)
    d.text((36, 76), spec["sub"], font=F_SUB, fill=MUTED)

    # 右上角徽标
    badge = "动图演示 %d / %d" % (idx + 1, n)
    bw = d.textlength(badge, font=F_BADGE) + 28
    bx = 964 - bw
    d.rounded_rectangle([bx, 26, 964, 56], radius=15, fill=BLUE)
    d.text((bx + 14, 31), badge, font=F_BADGE, fill=(255, 255, 255))

    d.line([36, 108, 964, 108], fill=LINE, width=1)

    cards = spec["cards"]
    cols = spec.get("cols") or (4 if len(cards) >= 8 else (3 if len(cards) >= 5 else max(1, len(cards))))
    rows = (len(cards) + cols - 1) // cols
    cw = (928 - (cols - 1) * 16) // cols
    ch = 126 if rows > 1 else 150
    top = 130
    gap_y = 22
    positions = []
    for i, c in enumerate(cards):
        r, cidx = divmod(i, cols)
        x = 36 + cidx * (cw + 16)
        y = top + r * (ch + gap_y)
        positions.append((x, y))
        active = (i == idx)
        done = (i < idx)
        fill = BLUE_BG if active else (CARD_BG if not done else (245, 250, 247))
        border = BLUE if active else ((190, 214, 250) if done else LINE)
        if active:
            d.rounded_rectangle([x - 3, y - 3, x + cw + 3, y + ch + 3], radius=12, outline=ORANGE, width=2)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=10, fill=fill, outline=border, width=2 if active else 1)
        num_color = BLUE if active else (150, 160, 172)
        d.text((x + 12, y + 12), "①②③④⑤⑥⑦⑧⑨"[i] if i < 9 else str(i + 1), font=F_NUM, fill=num_color)
        # 卡片标题
        tlines = wrap(d, c[0], F_CARD_T, cw - 48)
        ty = y + 12
        for ln in tlines[:2]:
            d.text((x + 34, ty), ln, font=F_CARD_T, fill=INK if active else (60, 70, 85))
            ty += 22
        # 卡片描述
        dl = wrap(d, c[1], F_CARD_D, cw - 24)
        dy = max(ty + 4, y + 48)
        for ln in dl[:4]:
            if dy + 18 > y + ch - 4: break
            d.text((x + 12, dy), ln, font=F_CARD_D, fill=(80, 92, 108) if active else (130, 140, 152))
            dy += 19
        # 箭头
        if cidx < cols - 1 and i + 1 < len(cards):
            ax = x + cw + 2
            ay = y + ch // 2
            d.text((ax, ay - 12), "→", font=F_SUB, fill=(160, 172, 188))

    # 底部提示条
    ny = 500
    d.rounded_rectangle([36, ny, 964, ny + 44], radius=8, fill=(242, 247, 255), outline=(201, 220, 251))
    d.text((52, ny + 10), spec["note"], font=F_NOTE, fill=(40, 60, 90))

    # 进度条
    py = 566
    seg_w = (928 - (n - 1) * 4) / n
    for i in range(n):
        sx = 36 + i * (seg_w + 4)
        d.rounded_rectangle([sx, py, sx + seg_w, py + 8], radius=4,
                            fill=ORANGE if i == idx else (230, 236, 244))

    # 步说明
    d.text((36, 588), "第 %d 步" % (idx + 1), font=F_CAP_B, fill=ORANGE)
    d.text((108, 586), spec["labels"][idx], font=F_CAP, fill=INK)
    return img

def build(key, spec):
    out = os.path.join(ANIM_DIR, key)
    os.makedirs(out, exist_ok=True)
    frames = []
    n = len(spec["labels"])
    for i in range(n):
        im = draw_frame(spec, i)
        im.save(os.path.join(out, "f%02d.png" % i), optimize=True)
        frames.append(im.convert("P", palette=Image.ADAPTIVE))
    gif_path = os.path.join(ANIM_DIR, key + ".gif")
    frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                   duration=spec.get("delay", 820), loop=0, optimize=True)
    print("built", key, n, "frames")

ANIMS = {
    "a_plt": {
        "title": "PLT 与 GOT：懒绑定是怎么省掉启动时间的",
        "sub": "第一次调用才解析符号，解析完把地址写回 GOT，之后直接跳",
        "delay": 820,
        "note": "第一次调用走慢路径（解析 + 回填），之后每次都只多一次间接跳转。",
        "cards": [
            ("call puts@plt", "代码里写的是 PLT 桩，不是真实地址"),
            ("jmp *GOT[n]", "GOT 初始指向 resolver 桩"),
            ("_dl_runtime_resolve", "查符号表，算出真实地址"),
            ("回填 GOT[n]", "把真实地址写进 GOT"),
            ("再次调用", "直接 jmp 到真实函数，不再解析"),
        ],
        "labels": [
            "call puts@plt：调用方跳进 PLT 桩",
            "GOT 项还是初始值，间接跳到解析器桩",
            "动态链接器查符号，找到 libc 中的真实 puts",
            "把真实地址写回 GOT，再跳到 puts 执行",
            "下一次调用直接经 GOT 进真实函数，零解析开销",
        ],
    },
    "a_ptrace": {
        "title": "ptrace 注入：attach 之后每一步在做什么",
        "sub": "让目标进程“替你”执行 mmap 与 dlopen，最后恢复现场",
        "delay": 860,
        "note": "注入的本质不是“塞代码”，而是“借目标进程的手，按它的权限调一次函数”。",
        "cards": [
            ("PTRACE_ATTACH", "目标被停住，等待被观察"),
            ("remote mmap", "在目标地址空间分配一块可写内存"),
            ("写 shellcode", "把加载器桩写进那块内存"),
            ("改寄存器", "设置 PC 与参数，恢复执行"),
            ("dlopen + detach", "加载 so，恢复现场并放手"),
        ],
        "labels": [
            "PTRACE_ATTACH 让目标线程停住，ptrace 关系建立",
            "借目标进程调用 remote mmap，拿到一块可执行内存",
            "把一段很小的 shellcode 写进这块内存",
            "改目标寄存器：PC 指向 shellcode，参数指向 so 路径",
            "shellcode 调 dlopen 后返回，恢复现场，PTRACE_DETACH",
        ],
    },
    "a_zygisk": {
        "title": "Zygisk：在 fork 之后、Java 之前插一脚",
        "sub": "preAppSpecialize 回调是模块唯一能安全动手的窗口",
        "delay": 860,
        "note": "时机比技术更重要：早一步系统没起来，晚一步 Java 已经跑起来了。",
        "cards": [
            ("zygote 监听", "socket 收到 fork 请求"),
            ("fork 子进程", "子进程继承预加载的 framework"),
            ("preAppSpecialize", "Zygisk 在 specialize 前回调模块"),
            ("模块 dlopen", "模块 so 进入子进程地址空间"),
            ("进入 Java 世界", "hook 已就位，ActivityThread.main 开始"),
        ],
        "labels": [
            "zygote 在 socket 上收到启动 App 的请求",
            "fork 出子进程，继承 zygote 预加载的全部内容",
            "子进程进入 specialize 之前，Zygisk 回调 preAppSpecialize",
            "模块的 so 被 dlopen 进子进程，完成 native hook 注册",
            "specialize 完成，进入 Java 世界，hook 已生效",
        ],
    },
    "a_art": {
        "title": "ARTMethod：一次 Java 调用怎么找到要执行的代码",
        "sub": "Java Hook 的落点，就在这个结构体的入口指针上",
        "delay": 860,
        "note": "ArtMethod 里存的是“怎么进代码”，换掉入口指针，就等于换了实现。",
        "cards": [
            ("Java 调用", "invoke-virtual 指向一个 ArtMethod"),
            ("读 ArtMethod", "拿到 declaring_class / dex_method_index"),
            ("取入口指针", "entry_point_from_quick_compiled_code"),
            ("进 quick 代码", "或走解释器入口执行字节码"),
            ("Hook 即替换", "改指针或插桩，即可接管调用"),
        ],
        "labels": [
            "Java 层发起一次 invoke-virtual 调用",
            "ART 找到对应的 ArtMethod 结构体",
            "读取 entry_point_from_quick_compiled_code 入口指针",
            "指针指向 quick 编译代码或解释器桥，开始执行",
            "Hook 框架替换这个入口指针，调用就被接管",
        ],
    },
    "a_kaslr": {
        "title": "KASLR：每次开机，内核地址都不一样",
        "sub": "随机基址 + 重定位修正，让写死的地址全部失效",
        "delay": 860,
        "note": "想写内核代码，先拿到运行时基址：泄漏一个指针，反推全部符号。",
        "cards": [
            ("加载内核镜像", "内核被放到物理内存"),
            ("随机基址", "启动时选一个随机偏移"),
            ("重定位修正", "相对地址按新基址批量修补"),
            ("符号地址", "运行时地址 = 基址 + 偏移"),
            ("泄漏反推", "任意一个内核指针就能算出基址"),
        ],
        "labels": [
            "bootloader 把内核镜像加载到内存",
            "内核启动早期选择一个随机偏移作为基址",
            "按重定位表把绝对地址逐个修正到新位置",
            "最终每个符号的运行地址 = 随机基址 + 固定偏移",
            "只要泄漏一个内核指针，就能反推出整个基址",
        ],
    },
    "a_btf": {
        "title": "BTF：内核自己给自己写一份类型说明",
        "sub": "有了类型信息，才能按名字访问结构体字段",
        "delay": 860,
        "note": "BTF 让“按字段名取值”成为可能，而不必把偏移写死在代码里。",
        "cards": [
            ("编译带 BTF", "内核构建时生成 .BTF 段"),
            ("存类型信息", "结构体、成员、偏移都记下来"),
            ("加载与校验", "内核启动时解析并校验 BTF"),
            ("查询类型", "按名字找到结构体与成员"),
            ("取字段偏移", "拿到偏移，安全读写内核数据"),
        ],
        "labels": [
            "编译内核时打开 CONFIG_DEBUG_INFO_BTF，生成 .BTF 段",
            "BTF 段记录了所有结构体、成员名和偏移",
            "内核启动时解析 BTF 并做校验",
            "模块或 eBPF 按类型名查询目标结构体",
            "得到成员偏移后，就能按字段名读写内核数据",
        ],
    },
    "a_arm64exc": {
        "title": "ARM64 异常向量：svc 之后 CPU 去了哪",
        "sub": "从 EL0 陷入 EL1，再 eret 回到用户态",
        "delay": 860,
        "note": "异常向量表是内核的入口总机，所有陷入都先到这里分诊。",
        "cards": [
            ("EL0 执行 svc", "系统调用触发同步异常"),
            ("查向量表", "VBAR_EL1 + 偏移定位入口"),
            ("保存现场", "通用寄存器、返回地址入栈"),
            ("el1_sync", "按异常类型分诊并处理"),
            ("eret 返回", "恢复现场，回到 EL0 下一条"),
        ],
        "labels": [
            "用户态执行 svc 指令，触发同步异常",
            "CPU 查 VBAR_EL1 指向的异常向量表",
            "把寄存器现场保存到内核栈",
            "进入 el1_sync，分诊并执行系统调用处理",
            "eret 恢复现场，回到 EL0 继续执行",
        ],
    },
    "a_kpm": {
        "title": "KPM 模块的一生：从 .kpm 文件到 hook 生效",
        "sub": "装载、重定位、初始化，每一步都可能失败",
        "delay": 860,
        "note": "KPM 不进 /proc/modules，它的存在只在内存里。",
        "cards": [
            ("读 .kpm 文件", "loader 把模块读进用户态"),
            ("校验与解析", "检查头、段表与版本"),
            ("分配内核内存", "把各段拷进内核地址空间"),
            ("符号重定位", "未解析符号填上真实地址"),
            ("调 kpm_init", "注册 hook，模块开始工作"),
        ],
        "labels": [
            "用户态 loader 读取 .kpm 文件",
            "校验模块头、段表与内核版本是否匹配",
            "在内核地址空间分配内存并拷贝各段",
            "对未解析符号逐个填入内核函数真实地址",
            "调用 kpm_init，注册 hook，模块开始工作",
        ],
    },
    "a_hwbp": {
        "title": "硬件断点：一个字节都不改的 hook",
        "sub": "靠 CPU 的调试寄存器触发异常，再转交回调",
        "delay": 860,
        "note": "硬件断点适合只读代码段：不改指令，也就不怕完整性校验。",
        "cards": [
            ("写调试寄存器", "DBGBVR 填地址，DBGBCR 设使能"),
            ("目标地址执行", "CPU 命中断点，触发异常"),
            ("异常处理器", "识别是断点异常，找到对应槽位"),
            ("转交回调", "调用模块注册的 hook 函数"),
            ("恢复执行", "处理后继续执行原指令"),
        ],
        "labels": [
            "把目标地址写入 DBGBVR，并在 DBGBCR 中使能断点",
            "CPU 执行到目标地址时命中硬件断点",
            "触发断点异常，进入内核异常处理器",
            "处理器识别槽位，把控制权转交给模块回调",
            "回调处理完，恢复现场继续执行原指令",
        ],
    },
    "a_classloader": {
        "title": "ClassLoader：一个类是怎么被加载进来的",
        "sub": "从 APK 里的 classes.dex 到内存里的 Class 对象",
        "delay": 860,
        "note": "ClassLoader 决定了“能不能看到某个类”，也是很多检测的入口。",
        "cards": [
            ("加载 APK/DEX", "PathClassLoader 指向 apk 路径"),
            ("打开 DexFile", "解析 dex header 与索引表"),
            ("查 class_def", "按类名在 dex 里定位定义"),
            ("校验与链接", "验证字节码，准备 ArtMethod"),
            ("返回 Class", "类对象进入运行时，可被实例化"),
        ],
        "labels": [
            "PathClassLoader 指向 APK 或 DEX 文件路径",
            "打开 DexFile，解析 dex 头与各类索引表",
            "按类名在 class_def 表中定位类定义",
            "校验字节码并链接，准备对应的 ArtMethod",
            "返回 Class 对象，类正式进入运行时",
        ],
    },
    "a_scrcpy": {
        "title": "scrcpy：手机屏幕怎么跑到电脑上",
        "sub": "adb 通道 + 设备端编码 + 主机端解码显示",
        "delay": 860,
        "note": "画面不走截图轮询，而是设备端持续编码推流，所以延迟很低。",
        "cards": [
            ("adb 建立连接", "主机把 server 推到设备并启动"),
            ("创建虚拟显示", "或镜像真实屏幕，拿到 Surface"),
            ("MediaCodec 编码", "H.264/H.265 硬编码输出码流"),
            ("传输码流", "经 adb 通道发回主机"),
            ("主机解码显示", "解码渲染到窗口，并可回传输入"),
        ],
        "labels": [
            "主机通过 adb 连接设备，推送并启动 scrcpy-server",
            "server 创建虚拟显示或镜像真实屏幕，拿到画面 Surface",
            "MediaCodec 把画面编码成 H.264/H.265 码流",
            "编码后的码流经 adb 通道实时传回主机",
            "主机解码渲染到窗口，同时可把键鼠事件回传设备",
        ],
    },
}

def main():
    only = sys.argv[1:] or None
    for key, spec in ANIMS.items():
        if only and key not in only:
            continue
        build(key, spec)
    # 更新 index.json
    idx_path = os.path.join(ANIM_DIR, "index.json")
    data = json.load(open(idx_path, encoding="utf-8"))
    for key, spec in ANIMS.items():
        data[key] = {
            "key": key,
            "n": len(spec["labels"]),
            "labels": spec["labels"],
            "title": spec["title"],
            "sub": spec["sub"],
            "delay": spec["delay"],
        }
    json.dump(data, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("index.json updated, total", len(data))

if __name__ == "__main__":
    main()
