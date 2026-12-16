# -*- coding: utf-8 -*-
"""新增：第八部 T04-T06、第九部 U02-U06。"""
from mkbook import *

# ───────────────────────── 第八部 实战训练营 ─────────────────────────

add("t04-proto.html", "T04", "训练营四：从抓包到签名算法复现", "一个请求、一个 sign 参数，把整条链路走通并交付可复现脚本",
    "这次训练的目标不是“破解某个 App”，而是完整走一遍协议分析的闭环：抓到一个带签名的请求，定位签名生成点，复现算法，并用多组样本验证到 100% 一致。",
    "<p>你手上只有一个能联网的 App 和一台测试机。它发出的请求里有一个 <code>sign</code> 字段，改一个参数签名就不对。你要做的是把这个 sign 的生成规则还原出来，并能用自己的脚本算出同样的值。</p>",
    [
      ("任务目标与靶场准备", [
        P("靶场使用自写的最小 App 或公开练习靶场：它只有一个登录接口，参数为 <code>username</code>、<code>timestamp</code>、<code>nonce</code>、<code>sign</code>，其中 sign 由 username + timestamp + nonce + 固定盐做哈希得到。"),
        TBL(["交付物", "验收标准"], [
          ["请求结构记录", "能说明每个参数的类型、来源与是否参与签名"],
          ["签名定位证据", "指出签名在 Java 层还是 native 层、对应函数与调用栈"],
          ["复现脚本", "输入相同参数，输出与 App 完全一致的 sign"],
          ["回归样本", "至少 20 组样本，复现成功率 100%"],
        ]),
        NOTE("先写清楚验收标准再动手。没有样本集的“复现成功”，很可能只是刚好对了一次。"),
      ]),
      ("第一步：抓包看清请求结构", [
        P("把测试机代理到 mitmproxy / Reqable，安装并信任证书。启动 App 观察登录请求。你需要回答：请求方法、URL、请求头里有哪些字段、body 是 JSON 还是表单、sign 的长度与字符集（hex？Base64？）。"),
        OL([
          "抓 3 次以上同样的请求，只改一个参数，观察哪些字段变化。",
          "记录 sign 的长度与字符集，初步判断是 MD5/SHA1/SHA256/HMAC。",
          "尝试删掉某个字段或改时间戳，看服务端返回什么错误码。",
          "保存原始请求到样本目录，后续用同一批样本验证。",
        ]),
        FLOW("t04_capture", "从抓包到定位签名的流程", "抓包 → 改参对比 → 定位生成点 → 复现 → 回归", [
          "配置代理与证书，抓取登录请求",
          "重复请求并单变量修改参数",
          "记录 sign 长度、字符集与变化规律",
          "在 Java/native 层定位签名函数",
          "在 hook 中记录签名入参与返回值",
          "用 Python 复现并与样本对拍",
        ]),
      ]),
      ("第二步：定位签名生成点", [
        P("如果抓包工具能直接看到明文 sign，下一步就是找它在哪里被算出来。优先从常见入口下手："),
        UL([
          "<strong>Java 层</strong>：搜索 <code>sign</code>、<code>signature</code>、<code>hmac</code>、<code>md5</code>、<code>MessageDigest</code>、<code>Mac.getInstance</code>。",
          "<strong>网络库</strong>：OkHttp 的 <code>Interceptor</code> 链、Retrofit 的 <code>Converter</code>、自研请求工具类。",
          "<strong>native 层</strong>：抓包后如果 Java 层搜不到，用 Frida hook <code>MessageDigest.digest</code>、<code>Mac.doFinal</code>，看调用栈落在哪个 so。",
          "<strong>字符串线索</strong>：在 jadx 与 so 里搜 URL 路径、参数名、盐值候选。",
        ]),
        CODE("Frida 追踪常见哈希调用", '''Java.perform(function () {
  var MessageDigest = Java.use("java.security.MessageDigest");
  MessageDigest.digest.overload("[B").implementation = function (data) {
    var ret = this.digest(data);
    console.log("digest alg=" + this.getAlgorithm() + " in=" + Java.array("byte", data));
    console.log("  out=" + bytesToHex(ret));
    console.log(Java.use("android.util.Log").getStackTraceString(Java.use("java.lang.Exception").$new()));
    return ret;
  };
  function bytesToHex(arr) {
    var s = "";
    for (var i = 0; i < arr.length; i++) s += ("0" + (arr[i] & 0xff).toString(16)).slice(-2);
    return s;
  }
});'''),
      ]),
      ("第三步：把输入参数与算法对应起来", [
        P("找到哈希调用不一定等于找到签名函数：可能先做参数拼接，再排序，再加密。你需要在 hook 里把<strong>真正进入哈希的字节串</strong>打印出来，并把它和请求参数逐个对照。"),
        TBL(["观测点", "要记录什么", "判断"], [
          ["业务方法入口", "全部参数、当前时间、随机数", "哪些字段真正参与签名"],
          ["拼接结果", "字符串原文（含分隔符与顺序）", "参数排序规则、是否包含盐"],
          ["哈希函数", "算法名、输入字节、输出字节", "最终 sign 的生成方式"],
          ["二次处理", "大小写、Base64、截断、urlencode", "与线上 sign 格式对齐"],
        ]),
        NOTE("很多“复现对不上”的问题不在算法，而在细节：参数排序、空值是否参与、时间戳是秒还是毫秒、十六进制大小写。把中间值打印出来一比就清楚了。"),
      ]),
      ("第四步：复现并做全样本回归", [
        P("拿到规则后写成最小 Python 脚本，关键是把中间变量与 App 里的中间值逐项对比，而不是只比最后的 sign。"),
        CODE("复现脚本的骨架（Python）", '''import hashlib, time, secrets

def make_sign(username: str, timestamp: int, nonce: str, salt: str) -> str:
    raw = f"username={username}&timestamp={timestamp}&nonce={nonce}&salt={salt}"
    return hashlib.sha256(raw.encode()).hexdigest()

if __name__ == "__main__":
    print(make_sign("demo", int(time.time() * 1000), secrets.token_hex(8), "demo-salt"))'''),
        OL([
          "从 hook 日志导出 20 组样本：输入参数 + App 产出的 sign。",
          "用复现脚本逐条计算，对比输出。",
          "如果有不一致，回到上一步对比中间拼接串，定位差异原因。",
          "把样本集保存成 JSON，作为后续改动的回归测试。",
        ]),
      ]),
      ("第五步：升级难度，面对风控字段", [
        P("真实 App 的签名往往不只一个 sign：还可能有设备 ID、时间戳、随机数、版本号、渠道号。它们统称为风控参数，其中一部分来自设备环境，另一部分由 native so 计算。"),
        P("处理方式与本章一致：逐个参数问三个问题——它从哪来、它在哪个函数被组装、它是否参与最终签名。遇到 native 计算就转入 unidbg 路线（见第九部）。"),
        TBL(["参数类型", "来源", "复现要点"], [
          ["时间戳/随机数", "系统时钟 / SecureRandom", "格式与单位要对齐"],
          ["设备标识", "ANDROID_ID、构建属性、传感器", "可能需要模拟器补环境"],
          ["版本/渠道", "Manifest / 签名证书 / 渠道文件", "从 APK 里读取"],
          ["native 签名", "so 导出函数或 JNI", "Frida 调用或 unidbg 模拟"],
        ]),
      ]),
      ("交付：写一份别人能复现的报告", [
        P("训练营的交付物不是“我会了”，而是一份能被他人照着复现的记录：请求样本、hook 脚本、复现脚本、差异分析、回归结果。把过程里踩过的坑写下来，比结论更有价值。"),
        P("最后检查两件事：一是脚本在没有 Frida、没有手机的情况下能否独立运行；二是回归样本能否在 CI 里一键跑完。"),
      ]),
    ],
    ["这个训练营的四个交付物是什么？", "抓包后怎样快速判断 sign 可能是哪种哈希？", "Java 层搜不到签名函数时，下一步怎么定位？", "复现对不上时，最先该检查哪几类细节？", "为什么要把中间值一起对比而不是只对比最终 sign？"],
    "协议分析的核心是“输入—中间值—输出”逐项对齐。把中间值打出来对比，比盯着最终 sign 猜算法快得多。")

add("t05-unity.html", "T05", "训练营五：Unity IL2CPP 游戏逆向实战", "从 global-metadata 到 Frida hook，再到改一个角色属性",
    "这是一个完整的 Unity IL2CPP 训练：拿到 APK 后定位 libil2cpp.so 与 global-metadata.dat，dump 出函数符号，找到目标方法地址，用 Frida 挂钩验证效果。",
    "<p>IL2CPP 把 C# 代码编译成 C++ 再编译成 so，所以 jadx 里只能看到一层“启动壳”。真正的游戏逻辑在 <code>libil2cpp.so</code> 里，函数名都还在，只是需要从元数据里恢复。你要做的就是恢复符号、hook、验证。</p>",
    [
      ("任务目标与准备", [
        P("靶场可以选一个公开的练习 Unity 游戏，或自己用 Unity 导出 IL2CPP 工程的 Android 包。目标：找到角色血量/金币的读写函数，用 Frida 读取与修改，且界面数值跟着变。"),
        TBL(["文件", "作用", "检查动作"], [
          ["lib/arm64-v8a/libil2cpp.so", "游戏逻辑 native 代码", "用 file/readelf 看架构与大小"],
          ["assets/bin/Data/Managed/Resources/global-metadata.dat", "IL2CPP 元数据", "看版本号与大小"],
          ["lib/arm64-v8a/libunity.so", "Unity 引擎", "判断 Unity 版本线索"],
          ["classes.dex", "启动与壳层", "确认是否加固，是否只负责加载 so"],
        ]),
        NOTE("先确认加固状态。加固的 Unity 包可能把 metadata 加密或藏起来，需要先脱壳；本章假设已拿到可读的 so 与 metadata。"),
      ]),
      ("第一步：确认 IL2CPP 与元数据版本", [
        P("用十六进制编辑器打开 <code>global-metadata.dat</code>，开头是 <code>AF 1B B1 FA</code> 魔数，紧接着的 4 个字节是版本号（如 24、27、29、31）。版本号决定 dump 工具能否解析。"),
        P("同时确认 <code>libil2cpp.so</code> 的架构（arm64-v8a 还是 armeabi-v7a）与是否是 stripped；IL2CPP 的导出符号本来就不多，主要靠元数据对应。"),
        FLOW("t05_il2cpp", "Unity IL2CPP 逆向的完整路径", "确认版本 → dump → 找到方法 → hook → 验证", [
          "解包 APK，定位 libil2cpp.so 与 global-metadata.dat",
          "读取 metadata 版本与 Unity 版本线索",
          "用 Il2CppDumper 生成 dump.cs 与函数地址",
          "在 dump.cs 中定位目标类字段与方法",
          "计算 so 内偏移并用 Frida 挂钩",
          "修改数值并在游戏界面验证",
        ]),
      ]),
      ("第二步：Il2CppDumper 与符号恢复", [
        P("Il2CppDumper 需要两个输入：so 与 metadata，通常还需要一个 dummy DLL 目录（新版工具会自动处理）。运行后会生成 <code>dump.cs</code>、<code>il2cpp-functions.h</code>、<code>script.json</code> 等文件。"),
        CODE("Il2CppDumper 的典型输出", '''dump.cs            // 按类组织的方法、字段与 RVA 注释
il2cpp-functions.h // 函数名到 RVA 的映射
script.json        // IDA/Ghidra 用的符号脚本
stringliteral.json // 字符串字面量列表'''),
        P("打开 <code>dump.cs</code>，搜索目标关键字（例如 <code>HP</code>、<code>Coin</code>、<code>TakeDamage</code>、<code>addCoin</code>）。方法旁边通常会标出 RVA，例如 <code>// RVA: 0x1A2B3C Offset: 0x1A2B3C</code>。"),
      ]),
      ("第三步：Frida hook IL2CPP 方法", [
        P("由于 IL2CPP 函数都在 <code>libil2cpp.so</code> 里，基址加上 RVA 就是运行期地址。用 Frida 的 <code>Module.findBaseAddress</code> 找到模块基址，再 <code>add(rva)</code> 即可。"),
        CODE("按 RVA 挂钩 IL2CPP 方法的通用骨架", '''function hookIl2Cpp(rva, onEnter, onLeave) {
  var base = Module.findBaseAddress("libil2cpp.so");
  if (!base) { console.log("libil2cpp.so not loaded"); return; }
  var addr = base.add(rva);
  Interceptor.attach(addr, { onEnter: onEnter, onLeave: onLeave });
  console.log("hooked " + addr + " (base=" + base + ", rva=" + rva + ")");
}

// 示例：打印第一个参数（this 指针）
hookIl2Cpp(0x1A2B3C, function (args) {
  console.log("this=" + args[0] + " arg1=" + args[1]);
}, function (retval) {
  console.log("ret=" + retval);
});'''),
        P("注意 ARM64 调用约定：前 8 个参数在 <code>x0–x7</code>，Frida 的 <code>args[0..]</code> 已经按 ABI 取好；浮点参数可能走 <code>v0–v7</code>，需要读 <code>this.context</code> 或使用 <code>args[i].toFloat()</code> 可能不对，最好用 <code>NativeFunction</code> 或 <code>this.context</code> 读取浮点寄存器。"),
      ]),
      ("第四步：从“会 hook”到“改得动”", [
        P("很多 IL2CPP 方法是属性 getter/setter 或静态字段访问。修改数值有三条路："),
        OL([
          "**改返回值**：hook getter 的 <code>onLeave</code>，把 <code>retval</code> 改成目标值。",
          "**改字段内存**：从对象指针（第一个参数是 <code>this</code>）加字段偏移，直接写内存；偏移可从 dump.cs 的字段布局推算，或用工具辅助。",
          "**调用 setter**：用 <code>NativeFunction</code> 按 ABI 直接调用目标 setter，走游戏自己的逻辑避免状态不一致。",
        ]),
        TBL(["方式", "适用", "风险"], [
          ["改返回值", "getter、只读属性", "UI 可能走缓存字段，不刷新"],
          ["改内存字段", "字段被多处读取", "偏移错会崩，生命周期要算准"],
          ["调 setter", "有副作用与校验", "参数类型要完全匹配"],
        ]),
        NOTE("先找 getter 验证你能读到值，再找 setter 改写。读成功是写成功的前提。"),
      ]),
      ("第五步：Lua / 热更与资源", [
        P("有些游戏用 IL2CPP + Lua（xLua/tolua/slua）组合：C# 层只是框架，业务逻辑在 Lua 脚本里。这时除了 il2cpp dump，还要定位 Lua 状态机与脚本来源："),
        UL([
          "Lua 脚本可能在 assets、StreamingAssets 或下载目录，常见后缀 <code>.lua</code>、<code>.bytes</code>、加密的自定义格式。",
          "hook <code>luaL_loadbuffer</code>、<code>lua_pcall</code> 一类 API，打印脚本内容与注册函数名。",
          "xLua 的方法热更通常在 C# 里通过 <code>LuaTable</code>/<code>LuaFunction</code> 调用，可以 hook Lua 调用入口拿到脚本函数名。",
          "Unity 热更 DLL（Mono 后端）可以找 <code>Assembly-CSharp.dll</code> 并用 dnSpy 反编译；IL2CPP 后端没有 DLL 逻辑，但可能有热更资源。",
        ]),
      ]),
      ("第六步：封包与协议", [
        P("训练营的加分项是抓到一个游戏协议并说明它的结构。游戏常用自定义 TCP 或 UDP，头部包含 magic、版本、长度、序列号、校验，负载可能用 protobuf、msgpack 或自研二进制序列化。"),
        P("抓包时先看明文特征，再在 <code>libil2cpp.so</code> 里搜端口、协议 key、序列化函数；IL2CPP 的字符串常量都在 metadata 里，结合 stringliteral.json 能找到「握手」「加密」一类线索。"),
      ]),
      ("交付与边界", [
        P("交付物包括：dump 出来的符号表、目标方法的 RVA 与 hook 脚本、修改前后截图、对游戏版本的说明。注意记录 Unity 版本与 metadata 版本，版本不同偏移会全部变化。"),
        P("切记只在本地练习靶场做验证。真实游戏还有反作弊与服务器校验，客户端改数值只会被服务器拒绝或封号。"),
      ]),
    ],
    ["IL2CPP 程序的核心文件是哪两个？", "metadata 文件开头的魔数是什么？为什么版本号重要？", "Il2CppDumper 生成哪些文件？", "Frida 挂钩 IL2CPP 方法时，RVA 与模块基址的关系是什么？", "改游戏数值的三种方法各有什么风险？"],
    "IL2CPP 逆向的流程很固定：dump 出符号，按 RVA 挂钩，先读后写。难点在版本匹配与对象布局，不在工具本身。")

add("t06-flutter.html", "T06", "训练营六：Flutter 应用逆向实战", "没有 smali、没有 dex，逻辑全在 libapp.so 里",
    "Flutter 用 Dart 编写业务，AOT 编译成 libapp.so。传统 Java/native 逆向方法在这里会失灵：需要先识别 Flutter 的特征，再用 Dart 专用工具恢复类与函数，最后用 Frida 或 uprobe 挂钩。",
    "<p>用 jadx 打开一个 Flutter 包，会看到 MainActivity 很薄，启动 <code>libflutter.so</code>，然后加载 <code>libapp.so</code>。Java 层几乎没有业务逻辑，字符串和类名都消失在 Dart AOT 快照里。这不是壳，而是语言变了。</p>",
    [
      ("Flutter 包的结构", [
        P("一个 Android Flutter 包的核心文件："),
        TBL(["文件", "作用", "特征"], [
          ["lib/arm64-v8a/libflutter.so", "Flutter 引擎", "完整引擎，导出大量 dart 相关符号"],
          ["lib/arm64-v8a/libapp.so", "Dart AOT 业务代码", "体积大、字符串在快照中"],
          ["assets/flutter_assets/kernel_blob.bin", "调试模式下存在", "JIT 内核快照，可直接用工具解析"],
          ["assets/flutter_assets/AssetManifest.json", "资源清单", "可看图片/字体/配置"],
          ["lib/arm64-v8a/libvmservice.so 等", "调试/Profile 相关", "Release 包通常裁剪"],
        ]),
        NOTE("Flutter 的 Release 包走 AOT，核心逻辑全在 libapp.so；Debug 包有 kernel_blob.bin，难度完全不同。先判断包类型。"),
      ]),
      ("确认它是 Flutter，并看版本", [
        P("Flutter 包很好认：<code>libflutter.so</code>、<code>flutter_assets</code> 目录、Dart VM 相关字符串。版本信息可以从引擎字符串或 <code>engine.version</code> 一类资源里看。版本很重要，因为 Dart 快照与函数偏移随版本变化。"),
        P("在 Frida 里确认 <code>libflutter.so</code> 与 <code>libapp.so</code> 是否加载，以及是否存在关联的 Dart 符号（如 <code>Dart_Initialize</code>、<code>dart::</code> 命名空间）。"),
      ]),
      ("用工具还原 Dart 类与函数", [
        P("主流工具是 blutter 与 reFlutter：blutter 直接分析 libapp.so 的 Dart 快照，输出类、方法、字段、字符串与调用关系；reFlutter 通过 patch 引擎生成更容易分析的快照或开启 VM service。"),
        CODE("blutter 的典型使用方式（概念示例）", '''# 从 APK 提取 libapp.so 与 libflutter.so（arm64-v8a）
# blutter 会根据 flutter 版本下载对应 Dart SDK 快照
./blutter path/to/apk_dir out_dir
# 输出：asm/ 目录（每个 Dart 函数的反汇编）、classes.json、strings.json'''),
        P("拿到 <code>out_dir</code> 后重点看三个东西：<strong>字符串</strong>（接口路径、参数名、错误提示）、<strong>类与字段</strong>（业务对象）、<strong>函数列表与偏移</strong>（用于 Frida hook）。"),
        FLOW("t06_flutter", "Flutter 逆向工作流", "确认 Flutter → 识别版本 → blutter/reFlutter → 定位 → hook", [
          "解包 APK，确认 libapp.so 与 libflutter.so 的架构",
          "识别 Dart/Flutter 引擎版本",
          "用 blutter 或 reFlutter 还原类、字符串与函数",
          "根据字符串线索定位关键函数与偏移",
          "Frida 按模块偏移挂钩或使用 uprobe",
          "抓包验证请求参数与业务逻辑",
        ]),
      ]),
      ("定位关键逻辑", [
        P("Flutter 的字符串常量是定位入口的金矿。比如搜索 <code>/api/</code>、<code>sign</code>、<code>token</code>、<code>encrypt</code>，找到引用这些字符串的函数，再顺着调用图找核心方法。"),
        TBL(["线索", "用途"], [
          ["接口路径", "找网络请求与签名拼接位置"],
          ["字段名（如 password）", "找模型类与序列化方法"],
          ["错误文案", "找校验逻辑与分支"],
          ["Dart 类名", "判断状态管理、业务模块划分"],
        ]),
        P("拿到函数后记录它在 <code>libapp.so</code> 里的偏移。与 IL2CPP 类似，Frida 用模块基址 + 偏移来挂 hook。"),
      ]),
      ("hook Dart 函数：Frida 与 uprobe", [
        P("Frida 直接 attach 到 release 版 Dart 函数会遇到两个问题：函数地址是快照里的相对偏移、调用约定与 C 不同。常见做法："),
        OL([
          "**按偏移直接拦截**：用 <code>Module.findBaseAddress(\"libapp.so\").add(offset)</code> 下 <code>Interceptor.attach</code>，只读参数寄存器或观察执行，先确认不会崩。",
          "**uprobe**：在 Linux 层用 uprobe 挂到 libapp.so 的函数偏移，通过打印寄存器/栈内容观察参数，绕过进程内 hook 的复杂度。",
          "**Flutter 引擎层 hook**：hook <code>libflutter.so</code> 里 JNI/网络相关函数，或 Dart runtime 的常见入口，间接观察业务。",
          "**VM service**：Debug/Profile 包可能开启 VM service，可直接通过 Dart VM API 观察对象与调用栈（Release 默认关闭）。",
        ]),
        NOTE("Dart 的函数调用约定与 C ABI 不同，不要直接拿 <code>args[0]</code> 当 C 参数解释。先确认函数用途，hook 时以观察与打印为主，修改返回值要非常谨慎。"),
      ]),
      ("网络与证书", [
        P("Flutter 自带网络栈不经过 Java 的 <code>OkHttp</code>，常规的 Java 层 SSL Pinning hook 可能完全看不到请求。抓包思路："),
        UL([
          "代理仍可用于 HTTP/HTTPS，因为底层大多还是走系统 socket；但要处理 Dart 层自己的证书校验（<code>badCertificateCallback</code>）。",
          "证书校验可以通过 patch 或 hook 对应回调绕过，前提是确认 App 使用了自定义校验。",
          "如果 App 用了 Flutter 静态编译的 TLS 库，Java 层 Frida hook 无效，需要从 libapp.so 定位 ssl 相关函数或使用内核/网卡层抓包。",
          "抓包后记录协议结构，再回 libapp.so 找序列化与签名函数。",
        ]),
      ]),
      ("边界与交付", [
        P("Flutter 逆向的交付物：Flutter 版本与文件清单、blutter 输出、目标函数偏移、hook 脚本、抓包与协议说明。它的工具链更新很快，版本对不上就要换工具或换策略。"),
        P("如果 libapp.so 还加了壳或混淆，先按企业壳章节处理壳层，再做 Dart 层还原；不要混在一起排查。"),
      ]),
    ],
    ["Flutter 与普通 Android 应用的代码结构差异是什么？", "Release 与 Debug 版 Flutter 包的逆向难度为什么不同？", "blutter/reFlutter 的主要用途是什么？", "为什么 Flutter 的网络层 Java hook 可能失效？", "hook Dart 函数时，uprobe 与 Frida Interceptor 各有什么注意点？"],
    "Flutter 逆向不是“更强的壳”，而是换了一门语言的运行时。先恢复 Dart 符号与字符串，再谈 hook 与协议。")

# ───────────────────────── 第九部 模拟执行 ─────────────────────────

add("u02-env.html", "U02", "补环境专题：JNI、syscall、属性与文件", "unidbg 真正难的部分是让系统调用返回合理的结果",
    "把 so 加载进 Unicorn 只是开始，真实 so 一运行就会 open 文件、读属性、调 JNI、开线程。补环境就是把这些行为一件件补上，让模拟器里的执行结果与真机一致。",
    "<p>真机上这些都由操作系统完成：文件在 <code>/proc</code>、属性在 <code>__system_property_get</code>、JNI 由 JavaVM 提供。模拟器里没有系统，你得像搭布景一样，把它会碰到的每一块背景都摆出来。</p>",
    [
      ("先搞清补环境的优先级", [
        P("不要一次把所有环境补一遍，按报错驱动：先用最小配置跑，记录第一个失败点，补上，再跑。通常失败会按以下顺序出现："),
        OL([
          "**缺文件**：openat 返回 -1，读到空内容。",
          "**缺符号**：外部 so 没加载，<code>dlsym</code> 返回 0。",
          "**缺属性**：<code>__system_property_get</code> 返回空串，逻辑走入错误分支。",
          "**JNI 调用失败**：需要 Java 环境或回调对象。",
          "**线程/信号/时钟异常**：死循环、超时或结果不稳定。",
        ]),
        NOTE("按报错顺序补，比一次写满 <code>AbstractJni</code> 的所有方法更省时间，也更容易知道每个补丁对应哪个行为。"),
      ]),
      ("文件与目录虚拟化", [
        P("Android so 常访问 <code>/proc/self/maps</code>、<code>/proc/self/status</code>、<code>/system/build.prop</code>、<code>/data/local/tmp</code> 等路径。unidbg 通过虚拟文件系统把路径映射到真实文件或内存字节。"),
        CODE("添加虚拟文件的思路（Java 示例，按 unidbg 风格）", '''// 伪代码：把常见 /proc 文件指向可控内容
emulator.getSyscallHandler().addIOResolver(new IOResolver<AndroidFileIO>() {
    @Override
    public AndroidFileIO resolve(Emulator<AndroidFileIO> emulator, String pathname, int oflags) {
        if (pathname.equals("/proc/self/cmdline")) {
            return new ByteArrayFileIO(oflags, pathname, "com.example.app\\0".getBytes());
        }
        return null;
    }
});'''),
        P("关键点：<code>/proc/self/maps</code> 这类文件会被用于反调试与完整性校验，返回内容要尽量真实，不能简单给空。遇到缺失文件，先在真机上 <code>adb shell cat</code> 看实际内容。"),
      ]),
      ("系统属性", [
        P("<code>__system_property_get</code> 是高频入口：<code>ro.build.version.sdk</code>、<code>ro.product.model</code>、<code>ro.debuggable</code>、<code>ro.secure</code> 等都会被用于设备判断与分支选择。"),
        TBL(["属性", "常见用途", "补法"], [
          ["ro.build.version.sdk", "选择 Android 版本分支", "设为目标真机版本号"],
          ["ro.product.model/brand", "设备指纹", "填目标机型"],
          ["ro.debuggable / ro.secure", "检测调试环境", "通常 0 / 1"],
          ["ro.boot.verifiedbootstate", "判断 BL 锁/AVB", "按测试环境填"],
          ["自定义属性", "壳或 SDK 自己的检测", "从真机 getprop 抄"],
        ]),
        P("如果 so 反复读取某个属性导致分支不对，在 <code>__system_property_get</code> 的 hook 里打印 key 与返回值，直接对照真机。"),
      ]),
      ("syscall 分发与 errno", [
        P("ARM64 下系统调用走 <code>svc #0</code>，系统调用号在 <code>x8</code>，参数在 <code>x0–x5</code>。unidbg 的 <code>SyscallHandler</code> 负责拦截并模拟。补 syscall 时要同时处理返回值与 <code>errno</code> 的语义："),
        UL([
          "<strong>openat</strong>：返回 fd 或 -ENOENT；不要只返回 fd 却没有对应文件内容。",
          "<strong>mmap/mprotect</strong>：内存权限与对齐要正确，否则后续执行会崩。",
          "<strong>getpid/getppid/gettid</strong>：返回固定但合理的一组值，避免反调试判断异常。",
          "<strong>clock_gettime</strong>：可注入固定时间，便于结果可复现。",
          "<strong>futex/nanosleep</strong>：模拟线程同步时要小心，可能导致卡死。",
        ]),
        CODE("在 SyscallHandler 里打印未知 syscall", '''// 伪代码：遇到未实现的 syscall 时记录 nr 与参数，再决定补哪个
@Override
public boolean handleSyscall(Emulator<?> emulator, int nr) {
    if (!implemented.contains(nr)) {
        System.out.printf("unhandled syscall nr=%d x0=%x x1=%x x2=%x%n",
            nr, emulator.getBackend().reg_read(ARM64_X0), ...);
    }
    return super.handleSyscall(emulator, nr);
}'''),
      ]),
      ("JNI 环境：Java 侧的回调", [
        P("当 so 在 JNI_OnLoad 里动态注册方法，或者在运行中回调 Java 方法（比如取 Context、拿签名、读加密字符串），就需要模拟 JavaVM 与 JNIEnv。unidbg 提供 <code>AbstractJni</code> 的钩子，让 Java 层补上返回值。"),
        TBL(["JNI 调用类型", "常见用途", "补法"], [
          ["FindClass", "找 Java 类", "返回模拟类或真实加载的 Class"],
          ["GetMethodID/GetStaticMethodID", "找方法", "按类名方法名返回占位 ID"],
          ["CallObjectMethod/CallStaticObjectMethod", "回调 Java 取数据", "返回合理 Java 对象（String/Context 包装）"],
          ["GetStringUTFChars", "读 Java 字符串", "返回内存中的 UTF-8 字节"],
          ["NewStringUTF", "构造 Java 字符串", "分配 Native 内存并记录"],
        ]),
        P("JNI 补得越真实，越能过风控 SDK 的 Java 层校验。优先从报错日志里找是哪一个 JNI 调用失败，再去补对应方法。"),
      ]),
      ("线程、TLS 与时钟", [
        P("so 内部可能创建线程（pthread_create）、使用 TLS（<code>__thread</code> 变量）、读取系统时间。Unicorn 默认单线程执行，所以这些行为需要额外处理："),
        OL([
          "**线程**：要么在单线程里顺序执行并手动触发子线程逻辑，要么用 unidbg 的线程调度/自行调度。先确认子线程是否参与返回值计算。",
          "**TLS**：确认 <code>pthread_getspecific</code> / <code>pthread_setspecific</code> 是否被正确模拟，壳常用 TLS 存反调试状态。",
          "**时钟**：如果算法里混入时间戳，注入固定时间并与真机样本对齐，保证可复现。",
        ]),
        NOTE("遇到“真机有结果、模拟器卡住”的情况，先开 instruction trace 看它最后停在哪个调用上，十有八九是在等线程、futex 或时钟。"),
      ]),
      ("排错方法论", [
        P("把补环境当成调试而不是配置：每次只改一个东西，记录前后差异。"),
        FLOW("u02_debug", "补环境的排错闭环", "报错 → 定位调用 → 查真机值 → 补最小实现 → 回归", [
          "运行最小用例并捕获第一个失败点",
          "从日志和堆栈定位是文件/属性/JNI/syscall 哪一类",
          "在真机上取同一位置的真实返回值",
          "在模拟器里做最小实现补齐",
          "重跑并确认进入下一阶段",
          "把补齐内容加入回归用例",
        ]),
        P("最后把这些补丁沉淀为可复用的 Emulator 配置类，而不是散落在一次性的 main 函数里。"),
      ]),
    ],
    ["补环境为什么应按报错顺序推进？", "/proc/self/maps 为什么不能用空内容敷衍？", "系统属性里哪几项最常被用于环境检测？", "syscall 模拟时除了返回值还要注意什么？", "真机有结果而模拟器卡死，优先排查哪几类问题？"],
    "补环境的本质是把 so 当成一个“依赖 Android 的服务”，按需给它一个最小可用的假 Android。每次只补一个缺口，并用真机值做基准。")

add("u03-call.html", "U03", "unidbg 加载 so 与调用导出函数", "从零跑通第一个 so，再把调用约定和 JNI_OnLoad 摆平",
    "这一章给出一个可操作的最小工程：创建 AndroidEmulator、加载 so、解析导出符号、按 ARM64 调用约定调用函数，并处理 JNI_OnLoad 与常见初始化问题。",
    "<p>跑通第一个函数的意义，比读十篇原理都大。你会遇到符号找不到、JNI_OnLoad 崩、返回值不对，这些都是正常的，解决它们的过程就是理解 unidbg 的过程。</p>",
    [
      ("最小工程结构", [
        P("在普通 Java/Maven 项目里引入 unidbg 依赖，准备一个目标 so 和一个 <code>main</code> 类即可。核心对象两个：<code>AndroidEmulator</code> 负责模拟 Android 环境，<code>Module</code> 代表加载后的 so。"),
        CODE("最小的 unidbg 骨架（Java，概念示例）", '''public class FirstRun {
    public static void main(String[] args) throws Exception {
        AndroidEmulator emulator = new AndroidEmulatorBuilder(true)
            .setProcessName("com.example.target")
            .build();
        emulator.getMemory().setLibraryResolver(new AndroidResolver(23));
        Memory memory = emulator.getMemory();

        Module module = emulator.loadLibrary(new File("libs/libtarget.so"));
        System.out.println("loaded base=" + module.base + " size=" + module.size);

        // 直接按符号调用，参数与返回值由 unidbg 按 ABI 包装
        Number ret = module.callFunction(emulator, "add", 3, 4);
        System.out.println("add(3,4)=" + ret.intValue());
    }
}'''),
        NOTE("先跑无参或纯算术的导出函数，确认加载与调用链通了，再上 JNI_OnLoad 与真实业务函数。"),
      ]),
      ("加载 so 时发生了什么", [
        P("unidbg 的加载器会解析 ELF 的 program headers、在模拟内存里映射段、处理重定位与依赖库（<code>libc.so</code>、<code>liblog.so</code>、<code>libandroid.so</code> 等），最后执行 <code>init_array</code> 与 <code>JNI_OnLoad</code>（如果调用了）。"),
        TBL(["阶段", "失败表现", "排查点"], [
          ["ELF 解析", "读取头失败/架构不符", "so 是否完整、是否 arm64"],
          ["映射与重定位", "访问非法地址", "依赖库是否缺失、版本是否匹配"],
          ["init_array", "构造阶段崩", "是否访问了未模拟的 JNI/文件"],
          ["JNI_OnLoad", "RegisterNatives 失败", "JNI 环境是否被正确处理"],
        ]),
      ]),
      ("找到要调用的导出函数", [
        P("unidbg 的 <code>module.callFunction(emulator, symbolName, args...)</code> 默认按导出符号找；也可以按地址调用 <code>module.callFunction(emulator, offset, args...)</code>。先列出模块符号确认名字："),
        CODE("打印模块的导出符号与大小", '''Map<String, ExportSymbol> exports = module.getExportedSymbols();
exports.forEach((name, sym) -> System.out.println(name + " @ 0x" + Long.toHexString(sym.getAddress())));
System.out.println("module.base=0x" + Long.toHexString(module.base));'''),
        P("如果符号被 strip，就只能按偏移调用：先用 IDA 等工具定位函数在 so 里的文件偏移/RVA，再传 <code>base + rva</code>。"),
      ]),
      ("调用约定：参数到底怎么传", [
        P("ARM64 下前 8 个整型/指针参数放 <code>x0–x7</code>，浮点参数在 <code>v0–v7</code>，返回值在 <code>x0</code>/<code>v0</code>。unidbg 的 <code>callFunction</code> 会按传入的 Java Number 类型粗略映射；涉及浮点、结构体、指针、64 位整数时要更小心。"),
        TBL(["参数类型", "unidbg 传法", "注意"], [
          ["int/long", "Number 自动放 x0–x7", "long 用 64 位"],
          ["指针/内存", "传入地址（long）", "先分配内存并写入数据"],
          ["float/double", "部分版本自动区分，建议验证", "可读 v0 寄存器确认"],
          ["结构体", "传地址，自己布置内存布局", "注意对齐与大小"],
          ["返回值指针", "返回地址，再 mem_read 读内容", "确认生命周期"],
        ]),
        P("调用前后打印 <code>x0–x7</code> 与 <code>v0</code> 是排查调用约定问题最快的方法。"),
      ]),
      ("JNI_OnLoad 与动态注册", [
        P("很多 so 在 <code>JNI_OnLoad</code> 里调用 <code>RegisterNatives</code> 注册真实方法，并在注册时做初始化。unidbg 在加载后会尝试调用 JNI_OnLoad，需要正确实现 JNI 环境（见 U02）。"),
        P("如果 JNI_OnLoad 因为缺少 Java 类或 Context 而失败，可以先临时屏蔽它，直接调用你要的导出函数；但要注意某些全局变量是在 JNI_OnLoad 里初始化的，跳过可能导致结果不对。"),
        CODE("查看 JNI_OnLoad 是否成功（伪代码）", '''Module module = emulator.loadLibrary(new File("libs/libtarget.so"));
// 若 unidbg 自动调用失败，日志里会出现 JNI 调用缺失
// 也可以手动查找并调用：
long jniOnLoad = module.findSymbolByName("JNI_OnLoad").getAddress();
// 需要传入一个有效的 JavaVM* 占位，具体按 unidbg JNI 实现填'''),
      ]),
      ("处理反调试与检测", [
        P("so 一加载就检测 Frida、ptrace、maps、属性怎么办？在 unidbg 里这些检测根本看不到真实的手机，但会看到你补的假值，所以关键是<strong>补出一致的环境</strong>："),
        UL([
          "<code>ptrace(PTRACE_TRACEME)</code> 按真机返回值模拟；",
          "<code>/proc/self/status</code> 里 <code>TracerPid: 0</code>；",
          "属性里 <code>ro.debuggable=0</code>、<code>ro.secure=1</code>；",
          "不要在模拟器里 hook Frida 相关符号（本来也没有），但要把 so 里对这些符号的 <code>dlsym</code> 结果返回 0 或合理值。",
        ]),
        P("如果检测代码导致执行路径绕开核心逻辑，最简单的定位办法是搜索汇编里对检测函数的 <code>cbz/cbnz</code> 分支，看它检测了什么，再针对性补环境。"),
      ]),
      ("常见错误清单", [
        P("把下面的表贴在显示器旁边，遇到报错先对照："),
        TBL(["现象", "常见原因", "处理"], [
          ["NullPointerException: libraryResolver", "没设置 AndroidResolver", "setLibraryResolver(new AndroidResolver(版本))"],
          ["symbol not found", "名字被 strip 或需按偏移", "查导出符号或改用 RVA"],
          ["Invalid memory access", "指针参数未分配/地址无效", "先 malloc 并写入数据"],
          ["返回值明显不对", "参数类型/浮点约定不对", "打印寄存器并核对 ABI"],
          ["执行卡死", "线程/futex/时钟", "补时钟、简化线程或用超时终止"],
          ["JNI 调用崩", "AbstractJni 未覆盖方法", "从日志定位并补对应 JNI 方法"],
        ]),
        FLOW("u03_calls", "unidbg 调用一个导出函数的完整检查表", "加载 → 符号 → 参数 → 执行 → 读返回", [
          "创建 AndroidEmulator 并设置 LibraryResolver",
          "loadLibrary 加载目标 so 并记录基址",
          "确认导出符号或计算目标函数 RVA",
          "按 ABI 分配内存并准备参数",
          "调用函数，处理 JNI/线程/时钟依赖",
          "读取返回值与输出内存，与真机结果对拍",
        ]),
      ]),
    ],
    ["unidbg 的最小工程需要哪些核心对象？", "so 加载阶段可能有哪些失败点？", "符号被 strip 后怎样调用目标函数？", "ARM64 下整型参数、浮点参数分别通过哪些寄存器传递？", "遇到执行卡死应优先排查哪些原因？"],
    "先让最简单的导出函数返回正确结果，再逐步增加依赖。每次报错都是精确的线索，把补丁沉淀成配置，下一次就能复用。")

add("u04-pure.html", "U04", "算法还原：从 trace 到纯算移植", "让模拟器当显微镜，把循环、表和常数一个个看出来",
    "模拟执行的最终目标通常是把算法移植成脱离 so 的纯代码。这一章讲怎样选 trace、怎样从指令流里识别算法骨架、怎样用差分测试确认“纯算”与原实现完全一致。",
    "<p>跑通 unidbg 只是说明“能算”，并不说明“看懂了”。纯算移植要求你能在没有 so、没有模拟器的环境里，用几十行 Python 复现同样的输出。这中间的桥，就是 trace 与差分测试。</p>",
    [
      ("什么叫“纯算”", [
        P("这里的纯算是指：不依赖目标 so、不依赖 Android、不依赖网络，给定同样输入就能得到同样输出的算法实现。它可以是 Python、Go 或 C，关键是要可读、可验证、可批量运行。"),
        TBL(["阶段", "产物", "能力"], [
          ["会调用 so", "Frida/unidbg 脚本", "能算，但慢、依赖环境"],
          ["会看指令", "trace 记录 + 注释", "能解释每一步"],
          ["纯算移植", "独立函数/库", "可批量、可审计、可优化"],
        ]),
        NOTE("不是所有算法都值得纯算移植：如果包含大量系统调用或每次结果不同，保留模拟执行可能更划算。先评估收益。"),
      ]),
      ("trace 的类型与选择", [
        P("unidbg/Unicorn 能记录三类 trace："),
        UL([
          "<strong>指令 trace</strong>：每条执行的 PC 与指令（或机器码）。信息最全、体积最大。",
          "<strong>内存 trace</strong>：读写地址、大小与值。适合看表查找、缓冲区操作。",
          "<strong>调用 trace</strong>：函数进入/退出与参数。适合先找关键子函数，再对关键段开指令 trace。",
        ]),
        P("实战建议分层：先用调用 trace 找到核心函数，再只对该函数开指令/内存 trace，避免把整个进程跑出几个 GB 的日志。"),
      ]),
      ("识别算法骨架", [
        P("看 trace 时先找这些结构："),
        TBL(["结构", "特征", "可能算法"], [
          ["固定次数循环", "计数器上限是常量，步长固定", "哈希轮函数、Base64、置换"],
          ["256 字节表", "读取 256 个字节做替换", "S 盒（AES/SM4）或自定义替换表"],
          ["64 项数组", "循环 64 次，每次移位/混合", "SHA-256/512 一类"],
          ["大整数乘法/模运算", "连续 mul/adc 或 64 位乘", "RSA/ECC 或校验"],
          ["异或链", "滚动 xor 伪随机字节", "RC4/流密码/简单混淆"],
          ["魔数常量", "0x9E3779B9、0x5A827999 等", "TEA/XTEA、SHA 常数"],
        ]),
        P("先猜家族，再找具体参数（初始向量、轮数、密钥、常量），比从第一条指令硬读高效得多。"),
      ]),
      ("从内存 trace 还原表与常数", [
        P("很多算法把表放在只读数据段或运行时解密到堆。内存 trace 可以告诉你：这张表在什么地址、什么时候被读、表里实际的值是什么。"),
        CODE("从内存 trace 中提取表（伪代码）", '''reads = [e for e in mem_trace if start <= e.addr < start + 0x100]
for e in reads:
    print(hex(e.addr - start), hex(e.value), "pc=" + hex(e.pc))'''),
        P("拿到表后与原函数的输出对照：如果改表能线性影响结果，说明表就是置换/查找表；如果表由密钥派生，再往前追生成表的循环。"),
      ]),
      ("符号化与公式提取", [
        P("对核心轮函数做符号执行，可以把寄存器里的值变成关于输入的表达式。对小函数这一步很有用：把输入设为符号，执行若干轮，得到输出表达式（可能很大，需要约束求解或代数化简）。"),
        OL([
          "把输入字节符号化，其余内存按真实值初始化。",
          "只执行核心轮函数（跳过文件、属性等环境调用）。",
          "收集输出表达式，必要时用 Z3 化简。",
          "把表达式翻译成 Python，先对几组输入验证。",
          "再手工整理成可读结构（循环、轮数、常量表）。",
        ]),
        NOTE("符号执行不是所有算法都吃。遇到大量查表与非线性运算时，直接读轮函数 + 用 Python 逐步追更实际。"),
      ]),
      ("移植成 Python 与差分测试", [
        P("移植的每一步都要和模拟器的中间值对上。最稳的方法是：用 unidbg 对同一输入在函数出口打印结果，再在 Python 里打印相同的中间状态。"),
        CODE("差分测试的骨架", '''def check(impl, ref_cases):
    bad = 0
    for x, expected in ref_cases:
        got = impl(x)
        if got != expected:
            bad += 1
            print("MISMATCH", x.hex(), got.hex(), "!=", expected.hex())
    print("passed", len(ref_cases) - bad, "/", len(ref_cases))'''),
        P("参考样本至少覆盖：空输入、全零、边界长度、随机 100 组。只测一两个样本很容易把巧合当正确。"),
        FLOW("u04_pure", "从 so 到纯算的还原流程", "定位函数 → 分层 trace → 识别骨架 → 移植 → 差分验证", [
          "用调用 trace 找到核心函数与调用点",
          "对核心函数开指令/内存 trace",
          "识别循环、表、常数与轮函数",
          "把轮函数逐段翻译成 Python",
          "用同一输入对比中间值",
          "跑 100 组以上差分测试通过",
        ]),
      ]),
      ("边界与反例", [
        P("纯算移植失败的常见原因："),
        UL([
          "输入里包含时间戳或随机数，样本不可复现；注入固定值再测。",
          "算法依赖全局状态（比如在 JNI_OnLoad 里初始化的表）；确认初始化流程被复现。",
          "字节序/符号扩展问题：ARM64 是小端，注意有无符号转换。",
          "浮点精度差异：Python float 是 64 位，与原实现 float32 可能不一致；用 <code>struct</code> 模拟 float32。",
        ]),
        P("把失败样本保存为回归用例，往往比成功样本更有价值。"),
      ]),
    ],
    ["纯算移植与“调用 so 算”相比有什么优势？", "指令 trace、内存 trace、调用 trace 各自适合什么？", "常见算法在 trace 里有哪些结构特征？", "为什么差分测试至少要覆盖边界与随机样本？", "移植时有哪些常见陷阱？"],
    "纯算还原就是“看懂 + 重写 + 证明等价”。先用 trace 把结构看清，再用差分测试把错误锁死，最后得到的才是可交付的算法。")

add("u05-risk.html", "U05", "风控 SDK 与签名参数模拟", "设备指纹、环境检测、加密上报：补环境从“能跑”走到“算得对”",
    "真实 App 里的签名参数往往不是单纯哈希，而是风控 SDK 综合设备信息、环境状态、行为参数算出来的。这一章以安全 SDK/风控 SDK 为对象，讲它的结构、模拟点与验证方法。",
    "<p>你在抓包里看到的 <code>x-sign</code>、<code>sig</code>、<code>token</code> 往往只是结果。它背后是一个 SDK：采集设备指纹、检测是否 root/改机/代理、读取应用签名、拼装加密串，再在 so 里做摘要或加密。要用 unidbg 复现它，得把这套输入都摆对。</p>",
    [
      ("风控 SDK 的输入画像", [
        P("一个典型的移动安全 SDK 会采集下面几类信息："),
        TBL(["类别", "例子", "模拟难度"], [
          ["设备标识", "Android ID、IMEI/OAID、序列号、MAC", "中：需要固定值并保证格式合法"],
          ["构建属性", "品牌、型号、指纹、SDK 版本", "低：属性 hook 就能给"],
          ["应用信息", "包名、版本、签名证书哈希", "低：静态可知"],
          ["运行环境", "root、模拟器、Xposed/Frida、代理、VPN", "中：检测点需要逐个补"],
          ["行为/时间", "时间戳、随机数、调用序列", "低：可注入固定值"],
          ["传感器/存储", "传感器列表、SD 卡状态、电池", "高：依赖 Android API，需 JNI/Java 层补"],
        ]),
        NOTE("风控参数对“一致性”极度敏感：型号是 Pixel 但 SDK 版本是 Android 5，或者 OAID 格式不对，都会导致结果与真机不同。补出来的环境要内部自洽。"),
      ]),
      ("签名参数的常见结构", [
        P("从算法看，常见组合是：<strong>拼接</strong>（参数排序 + 固定盐）、<strong>哈希/摘要</strong>（MD5/SHA1/SHA256/HMAC）、<strong>对称加密</strong>（AES/DES/RC4/XXTEA）、<strong>非对称/白盒</strong>（RSA 签名、白盒 AES）、<strong>编码变换</strong>（Base64/hex/URL encode）。"),
        P("在 unidbg 里复现时，不必自己重写整个算法：直接调用 so 的导出函数（或通过 JNI 调 Java 层方法）拿到最终结果，再逐步向前观察输入，确认你补的环境值与真机一致。"),
        CODE("用 unidbg 调 SDK 的典型思路（伪代码）", '''// 1. 建立与真机一致的属性与设备标识
// 2. 加载 SDK so，触发 JNI_OnLoad 初始化
// 3. 调用导出函数（或通过 JNI 调用 Java 入口），传入业务参数
// 4. 打印返回值，与真机 Frida hook 拿到的结果对比'''),
      ]),
      ("补 JNI 回调与环境对象", [
        P("很多 SDK 的 <code>init(Context)</code> 或 <code>getToken(Context, params)</code> 会回调 Java 的 <code>context.getPackageManager()</code>、<code>getContentResolver()</code>、<code>Settings.Secure</code> 等。unidbg 要接住这些 JNI 调用并返回可用对象。"),
        UL([
          "先用一个真实的 <code>AbstractJni</code> 雏形跑，把每次未实现的 JNI 方法打印出来。",
          "优先补 <code>getPackageName</code>、<code>getPackageManager</code>、<code>getApplicationContext</code>、<code>getContentResolver</code>、<code>getSharedPreferences</code> 这些高频入口。",
          "对 <code>getSystemService</code> 返回模拟对象，并补上后续调用的方法。",
          "如果 SDK 读取签名证书，提前在模拟器里配置 APK 路径，让 <code>PackageManager.getPackageInfo</code> 的签名返回真实证书信息。",
        ]),
        P("最省力的做法通常是让 unidbg 加载真实 APK 文件（设置 <code>APK</code> 路径），这样包名、版本、签名都从真实包里读，减少手工捏造。"),
      ]),
      ("反模拟检测", [
        P("安全 SDK 会检测运行环境是否异常：是否在模拟器中、是否被 hook、是否直接调用 so。unidbg 本身是一个异常环境（没有真正的 Android 框架、内存布局不同），可能被识别。"),
        TBL(["检测点", "表现", "应对"], [
          ["时间差异", "某段代码在真机 10ms，模拟器 2s", "不要只看结果，检查是否有计时分支"],
          ["内存指纹", "扫描 maps 或可执行段", "补虚拟文件；必要时 patch 分支"],
          ["JNI 完整性", "发现 JNI 回调返回值异常", "补全上下文对象，让返回值自洽"],
          ["调用顺序", "要求先 init 再 sign", "严格按真机调用顺序执行"],
          ["反调用", "检查调用栈来自 Java 还是 native", "通过 JNI 入口调用而非直接调导出函数"],
        ]),
        NOTE("很多“模拟器结果不对”并不是算法错了，而是 SDK 走了检测分支返回了假值。先确认执行路径与真机一致，再对比结果。"),
      ]),
      ("真机对拍：Frida 与 unidbg 双跑", [
        P("验证模拟是否正确的唯一标准是：同一组输入，真机 SDK 的输出与 unidbg 的输出完全相同。做法："),
        OL([
          "在真机用 Frida hook SDK 的入口与出口，打印完整输入（设备参数、业务参数）与输出（签名串）。",
          "把同样的输入喂给 unidbg 的模拟入口，打印输出与中间关键值。",
          "逐字段对比，找到第一个不一致的位置：是设备标识、属性、证书，还是某个随机数。",
          "修正环境后重新对拍，直到 100 组样本一致。",
        ]),
        FLOW("u05_verify", "风控 SDK 的模拟与对拍流程", "真机采样 → 补环境 → 模拟调用 → 逐字段对比 → 收敛", [
          "真机 hook SDK 入口/出口，采集 100 组样本",
          "整理设备属性、证书、上下文等环境值",
          "unidbg 按真实调用顺序初始化 SDK",
          "喂入相同参数，输出签名结果",
          "与真机逐字段对拍，定位差异来源",
          "修正环境后回归，直到全样本一致",
        ]),
      ]),
      ("性能与批量", [
        P("unidbg 单次调用的成本在几十到几百毫秒，批量时可以做三件事：复用同一个 Emulator 实例（注意状态污染）、缓存初始化结果、对纯算部分移植出去。如果每天只需要算少量签名，直接保留模拟即可。"),
        P("另外，风控 SDK 可能有时间窗口或序列号校验（比如同一 token 不能复用），批量调用时要模拟真实的时间间隔与序列。"),
      ]),
      ("合规与研究边界", [
        P("风控 SDK 的逆向分析常用于安全评估、兼容性测试、竞品研究与漏洞报告。研究者应遵守目标平台的条款与法律要求：只分析自己有授权的样本，不批量绕过他人平台的风控，不生成用于欺诈的签名服务。"),
        P("从工程角度，建议把模拟环境限制在离线测试环境，记录所有实验数据与用途，避免工具被滥用。"),
      ]),
    ],
    ["风控 SDK 一般采集哪几类输入？", "为什么补环境要强调“内部自洽”？", "调用 SDK 的入口为什么优先走 JNI 而不是直接调导出函数？", "真机与 unidbg 对拍时，第一个不一致点该怎么找？", "批量模拟时要注意哪些状态与时间因素？"],
    "风控签名不是孤立算法，而是“环境 + 逻辑”的函数。把环境补到与真机一致，再用对拍确认每一步，才能稳定复现。")

add("u06-verify.html", "U06", "模拟执行与真机互验", "没有基准的模拟，只是自说自话",
    "模拟器跑通不等于结果正确。这一章建立一套可执行的互验流程：用真机采集基准输入输出，用模拟器对拍，差异定位，回归自动化，最后把结论写成可复现报告。",
    "<p>模拟执行最大的陷阱是：环境是编的，所以它算出来的可能也是编的。要避免自欺欺人，必须有一条硬规则——<strong>每一组模拟结果都能在真机上找到对应的真实输出</strong>。</p>",
    [
      ("互验的三层基准", [
        P("互验不只是比最终返回值，至少分三层："),
        TBL(["层级", "基准", "检验什么"], [
          ["输入层", "真机同一组参数", "是否喂了同样的东西"],
          ["中间层", "关键函数入参/内存表/循环变量", "执行路径是否一致"],
          ["输出层", "返回值/签名串/文件输出", "最终结果是否一致"],
        ]),
        P("只比输出层会出现“碰巧对了”的情况；中间层一致才能说明算法路径真的复现了。"),
      ]),
      ("在真机采集基准", [
        P("真机侧用 Frida 在关键函数入口/出口打点，把输入参数、返回值、必要时的内存快照保存成 JSON。注意：采集脚本本身会改变执行时序，尽量只读参数，不做重计算。"),
        CODE("真机采集的 JSON 样本格式", '''{
  "case_id": "case-001",
  "input": {"a": "demo", "b": 1730000000000, "c": "8f3a"},
  "output": {"sign": "9c1e..."},
  "trace": [{"fn": "entry", "ret": "..."}]
}'''),
      ]),
      ("模拟器对拍", [
        P("把同样的输入喂给 unidbg/Unicorn，记录相同位置的返回值与中间值。建议把对拍写成表格：每一行一个 case，每一列一个检查点，失败用红字标出。"),
        P("如果输出不一致，不要立刻改算法，按下面顺序排查："),
        OL([
          "输入是否完全相同（编码、类型、时间戳单位）。",
          "执行路径是否相同（在关键分支打 call trace，对比命中序列）。",
          "环境值是否相同（属性、设备标识、文件内容）。",
          "内存中的表/常量是否相同（dump 出表做 diff）。",
          "浮点/SIMD 是否受精度或指令模拟差异影响。",
        ]),
      ]),
      ("差异定位：从第一处分叉开始", [
        P("最有效的定位方法是“二分”：在真机与模拟器的 trace 里找到<strong>第一个开始不同的调用或指令地址</strong>，那里就是根因所在。"),
        FLOW("u06_diff", "模拟与真机的差异定位流程", "样本对拍 → 找第一处分叉 → 查环境/路径 → 修复 → 回归", [
          "准备同一组输入的真机与模拟输出",
          "输出不一致时比对关键调用序列",
          "定位第一个分叉的调用/指令",
          "检查该处依赖的环境值、文件、JNI 返回值",
          "修正模拟环境或调用方式",
          "重跑全部样本确认收敛",
        ]),
        P("第一个分叉之前的差异都可以忽略，第一个分叉之后的一切不一致都可能是它的连锁反应。"),
      ]),
      ("自动化回归", [
        P("把真机样本存成 <code>cases/</code> 目录，模拟器写一个命令行入口读入样本、输出结果、逐项对比。这样做有三个好处：换 so 版本能立刻知道是否失效、修环境不会引入回归、团队里谁都能复跑。"),
        CODE("回归脚本的输出约定", '''PASS 48 / 50
FAIL case-017 at checkpoint output.sign
FAIL case-031 at checkpoint mid.table_hash'''),
        P("对失败案例保留现场：模拟器的日志、关键内存 dump、当时的寄存器快照。没有现场，下次还得重跑一遍。"),
      ]),
      ("把结论写成报告", [
        P("报告应包含：目标 so 的版本与哈希、样本覆盖范围、环境补丁清单、已知差异与限制、复现步骤。特别是限制要写清楚，比如“仅适用于 arm64-v8a”“依赖固定时间戳”“某版本 so 会检测模拟器，当前未绕过”。"),
        P("这样报告才能被复核，也能提醒后来者不要在不适用的版本上硬套结论。"),
      ]),
      ("互验不是一次性的", [
        P("App 升级、so 更新、Android 版本变化都会让环境假设失效。建议给每个项目保存一份“互验基线”，每次变更都重跑。把互验流程写进团队规范，比写一个复杂的脚本更持久。"),
      ]),
    ],
    ["互验为什么至少要比输入、中间、输出三层？", "真机采集样本时要注意什么？", "模拟输出不一致时的排查顺序是什么？", "什么是“第一个分叉”？为什么它最重要？", "回归报告必须写清哪些限制？"],
    "模拟器的可信度来自真机基准。把“对拍—找分叉—修正—回归”做成习惯，模拟执行才从玩具变成可依赖的工具。")