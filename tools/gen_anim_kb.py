# -*- coding: utf-8 -*-
"""03B 章动图：keybox 证书链、拦截替换、服务器验签、一致性检测。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_anim as G

NEW_ANIMS = {
    "a_kb_chain": {
        "title": "keybox 证书链：从叶子一路验到 Google 根",
        "sub": "看签名 → 查有效期 → 验扩展 → 对根指纹",
        "delay": 880,
        "note": "keybox 里的证书链是真机在工厂里签出来的，所以它天然自洽。",
        "cards": [
            ("取叶子证书", "attestation 返回的第一张"),
            ("验中间证书", "用中间公钥验叶子的签名"),
            ("验根证书", "用 Google 根公钥验中间签名"),
            ("核对根指纹", "与内置的根证书逐字节比对"),
            ("读出扩展", "boot 状态、补丁级别、challenge"),
        ],
        "labels": [
            "App 收到 attestation 证书链，第一张是绑定当前公钥的叶子证书",
            "用中间证书的公钥验证叶子证书的签名，确认叶子确实由它签发",
            "再用 Google 硬件证明根证书的公钥验证中间证书的签名",
            "把链尾的根证书与本地内置的根做逐字节比对，防止换根",
            "验签通过后读出叶子里的 KeyDescription 扩展：GREEN、locked、补丁级别",
        ],
    },
    "a_kb_inject": {
        "title": "拦截替换：不碰 TEE，只换回来的那份证书",
        "sub": "请求照发 → 返回被换 → 上层以为 TEE 说了 GREEN",
        "delay": 900,
        "note": "难点不在“换”，而在换完之后整条链、所有字段都还要对得上。",
        "cards": [
            ("App 发起请求", "generateKey / attestKey"),
            ("请求到达 Keystore", "真实请求进入 TEE 生成"),
            ("拦截返回结果", "把 leaf 换成 keybox 的 leaf"),
            ("附带完整链", "中间证书与根一起塞回去"),
            ("上层验签通过", "链自洽，扩展写着 GREEN"),
        ],
        "labels": [
            "App 通过 Keystore 发起 attestation 请求，带上 challenge 与密钥参数",
            "请求照常进入 Keystore2，TEE 也会真的生成一份证明",
            "在结果返回给上层的路上，拦截层把叶子证书换成 keybox 里的那一张",
            "替换时把 keybox 的中间证书与根证书一起附上，保证链能走通",
            "上层验签成功，读到的 boot 状态是 GREEN、deviceLocked 为 true，于是 STRONG 通过",
        ],
    },
    "a_kb_verify": {
        "title": "服务器那一侧：Play Integrity 到底验了什么",
        "sub": "验链 → 验 challenge → 验字段 → 看设备指纹",
        "delay": 900,
        "note": "服务端只看你交上来的证明，它无法直接看到你的手机。",
        "cards": [
            ("验证书链", "能追到 Google 硬件根"),
            ("验 challenge", "与本次请求的随机数一致"),
            ("验 boot 状态", "verifiedBootState = GREEN"),
            ("验锁定状态", "deviceLocked = true"),
            ("验设备指纹", "型号、补丁级别与认证记录相符"),
        ],
        "labels": [
            "第一步验链：叶子 → 中间 → Google 硬件证明根，任何一级签名不对直接拒",
            "第二步验 challenge：证书里的 attestationChallenge 必须等于本次下发的随机数，防重放",
            "第三步验启动状态：verifiedBootState 必须是 GREEN",
            "第四步验锁定：deviceLocked 必须是 true，解锁过的设备拿不到 STRONG",
            "第五步看设备指纹：型号、补丁级别等要与 Google 的认证记录对得上，否则降档",
        ],
    },
    "a_kb_detect": {
        "title": "检测方的翻盘：不看结果，看一致性",
        "sub": "证书 vs 运行时 → 多次请求 → 多设备 → 时延分布",
        "delay": 900,
        "note": "伪造一张证书容易，伪造一整套互相自洽的事实很难。",
        "cards": [
            ("证书 vs 运行时", "Build.MODEL、补丁级别要对得上"),
            ("多次请求", "challenge 与 uniqueId 要稳定且唯一"),
            ("多设备对比", "不能多台共用同一份 keybox"),
            ("看时延", "替换路径通常快得不像话"),
            ("离线行为", "断网还能签，说明是本地替换"),
        ],
        "labels": [
            "把证书里的机型、补丁级别与运行时能读到的 Build 信息逐项比对，矛盾即露馅",
            "连续发起多次请求：challenge 必须每次不同，uniqueId 必须稳定但不与他人重复",
            "在多台设备上收集证书链，若出现完全相同的序列号或公钥，说明共用了同一份 keybox",
            "统计 attestation 调用耗时：真实 TEE 有固定开销，拦截替换往往快一个数量级",
            "断开网络再请求：能立刻成功说明是本地替换，需要联网才成功则可能是转发",
        ],
    },
}


def main():
    for key, spec in NEW_ANIMS.items():
        G.build(key, spec)
    idx_path = os.path.join(G.ANIM_DIR, "index.json")
    data = json.load(open(idx_path, encoding="utf-8"))
    for key, spec in NEW_ANIMS.items():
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
