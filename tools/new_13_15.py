# -*- coding: utf-8 -*-
"""新增：第十三部 APK 工程、第十四部 抓包协议风控、第十五部 游戏与跨平台。"""
from mkbook import *

# ───────────────────────── 第十三部 APK 工程与重打包基础 ─────────────────────────

add("ab01-structure.html", "AB01", "APK / AAB / APKS 的结构与解包", "先看懂一个包由哪些东西组成，再谈修改与重打包",
    "APK 本质上是一个 zip 容器：二进制 Manifest、资源表、多个 dex、native 库、签名文件。新版分发格式又带来了 AAB、APKS 与 split APK。看懂目录结构，是后续所有静态分析的第一步。",
    "<p>把 APK 当黑盒，分析就像盲人摸象。其实它非常规整：清单在 <code>AndroidManifest.xml</code>，代码在 <code>classes*.dex</code>，资源在 <code>resources.arsc</code> 与 <code>res/</code>，native 在 <code>lib/</code>，签名在 <code>META-INF/</code>。每一块都有对应工具。</p>",
    [
      ("APK 是什么：zip 容器里的七块拼图", [
        TBL(["路径", "内容", "分析工具"], [
          ["AndroidManifest.xml", "二进制 XML：包名、组件、权限、入口", "aapt2 dump / apktool / jadx"],
          ["classes.dex …", "Dalvik 字节码，可有多份", "jadx、baksmali、dexdump"],
          ["resources.arsc", "资源索引表：字符串、颜色、布局映射", "apktool、ARSC 工具"],
          ["res/", "布局、图片、XML 资源", "apktool、Android Studio"],
          ["lib/<abi>/", "native so 库", "readelf、IDA、Ghidra"],
          ["assets/", "原始资源：配置、脚本、离线包", "直接解压查看"],
          ["META-INF/", "v1 签名与清单文件", "apksigner verify"],
        ]),
        P("文件按功能各司其职，唯独 <code>META-INF/</code> 只在 v1 签名时出现；v2 以后的签名信息放在 zip 中央目录之前的签名块里，不看结构根本找不到。"),
      ]),
      ("先学会用 unzip -l 和 aapt2 dump", [
        P("分析一个包最省时的前两步：<code>unzip -l app.apk</code> 看顶层结构，<code>aapt2 dump badging app.apk</code> 看包名、版本、SDK、权限与入口 Activity。"),
        CODE("APK 快速体检命令", '''unzip -l app.apk | head -50
aapt2 dump badging app.apk
aapt2 dump permissions app.apk
aapt2 dump xmltree app.apk --file AndroidManifest.xml | head -80'''),
        P("如果 <code>aapt2</code> 报错，往往是 APK 的 Manifest 被壳改坏了或签名块异常；可以先用 <code>apktool</code> 解包再分析。"),
      ]),
      ("AndroidManifest：二进制 XML 的读法", [
        P("Manifest 经过 AXML 编码，不经过解包工具看是乱码。核心标签包括 <code>package</code>、<code>application</code>（<code>android:name</code> 指向壳或自定义 Application）、<code>activity</code> 的 <code>exported</code> 与 <code>intent-filter</code>、<code>uses-permission</code>、<code>meta-data</code> 等。"),
        TBL(["标签/属性", "逆向关注点"], [
          ["application android:name", "是否壳入口；是否开启 debuggable"],
          ["activity android:exported", "是否有可被外部调起的组件"],
          ["meta-data", "渠道号、SDK key、壳配置"],
          ["uses-permission", "越权、风控与设备信息采集能力"],
          ["networkSecurityConfig", "是否信任用户证书、是否做 pinning"],
          ["extractNativeLibs / useEmbeddedDex", "so 加载与 dex 加载方式差异"],
        ]),
      ]),
      ("DEX 与多 dex", [
        P("大型 App 会拆成 <code>classes.dex</code>、<code>classes2.dex</code>… 每个 dex 有 65535 个方法引用的历史上限，所以分 dex 是常态。分析时要注意：核心逻辑可能不在 <code>classes.dex</code>，壳还可能把真正 dex 放在 assets 或运行时解密。"),
        P("用 <code>unzip -l</code> 看 dex 数量与大小，用 <code>jadx</code> 打开整个 APK 时可以切换不同的 dex；如果发现 dex 里方法体大量为空或被抽取，说明已经加壳，转壳对抗部分。"),
      ]),
      ("resources.arsc 与多语言/分包", [
        P("<code>resources.arsc</code> 保存资源 ID 到文件路径和值的映射。资源混淆会把路径改成短名，但 ID 结构通常不变；<code>aapt2 dump resources</code> 可以看到资源 ID、类型、名称与值。"),
        P("修改资源时要特别小心 ID 一致性：Manifest 与 dex 里引用的都是资源 ID（<code>0x7f...</code>），不是文件名。只改资源文件名而不更新引用，运行期就会 <code>Resources$NotFoundException</code>。"),
      ]),
      ("AAB、APKS、split APK", [
        P("Google Play 现在主推 AAB（Android App Bundle），用户安装时由 Play 生成 split APK，包括 base APK 与按 ABI/语言/屏幕密度拆分的配置 APK。这不只是打包方式变化，对逆向的影响更实际："),
        OL([
          "**APK 不完整**：只拿 base APK，可能缺 <code>lib/</code>、缺资源、缺语言包，分析时类或资源找不到。",
          "**APKS 是集合**：用 bundletool 生成或提取的 <code>.apks</code> 本身就是 zip 包，里面多个 APK，需要全部解出来。",
          "**安装顺序与版本**：安装 split APK 需要 <code>adb install-multiple</code>，分析前最好在真机上装完整包确认所有组件可用。",
          "**校验分散**：签名覆盖的是整套包，从 split 里单独抽一个 APK 重签会破坏一致性。",
        ]),
        CODE("安装与解包 APKS", '''# 用 bundletool 生成设备专用 APKS
java -jar bundletool.jar build-apks --bundle=app.aab --output=app.apks --overwrite
# 安装到已连接设备
java -jar bundletool.jar install-apks --apks=app.apks
# 查看 APKS 内容后逐个解压分析
unzip -l app.apks'''),
      ]),
      ("解包工具链与坑", [
        TBL(["工具", "用途", "常见坑"], [
          ["apktool", "完整反编译（Manifest/资源/smali）", "版本太旧解不开新资源、二次打包后资源 ID 变化"],
          ["jadx", "直接打开 APK 看 Java 代码", "大包慢、部分混淆代码反编译失败"],
          ["aapt2", "看清单与资源表", "不同 build-tools 版本参数略不同"],
          ["unzip/7z", "纯解包", "不解码二进制 Manifest"],
          ["baksmali/smali", "dex 与 smali 互转", "多 dex 要指定输出目录"],
        ]),
        P("建议固定一套工具版本并记在项目 README 里。不同版本的 apktool 对同一个包的处理结果可能不同，换成新版本回编失败时，先对照版本号再查原因。"),
      ]),
    ],
    ["APK zip 里常见的七类内容分别是什么？", "aapt2 dump badging 能看到哪些关键信息？", "资源混淆后为什么不能只改文件名？", "split APK / APKS 对逆向分析有什么影响？", "解包工具链里为什么建议固定版本？"],
    "APK 分析从目录与清单开始。先把包拆出来、把 Manifest 读明白、把 dex 数量与资源表看清楚，后面的分析才有地图。")

add("ab02-manifest-arsc.html", "AB02", "AndroidManifest 与 resources.arsc 深入", "二进制 XML、资源索引表与修改后的修复",
    "Manifest 和 resources.arsc 都是二进制格式，不是普通文本。理解 AXML 的 chunk 结构、资源表的 string pool 与 type spec，才能手工定位问题，并在修改后保证资源 ID 与引用一致。",
    "<p>很多人用 apktool 解包、改改 XML、再回编，遇到报错就卡住。其实报错往往来自两处：二进制 XML 的字符串池或命名空间不对，或者资源 ID 在回编时被重排了。看懂格式，才知道该修哪里。</p>",
    [
      ("AXML 的文件头与 chunk", [
        P("AXML 文件由一个 <code>ResXMLTree</code> 头和若干 chunk 组成：<code>RES_STRING_POOL_TYPE</code> 存字符串，<code>RES_XML_RESOURCE_MAP_TYPE</code> 把属性名映射到资源 ID，<code>RES_XML_START_NAMESPACE_TYPE</code>、<code>START_ELEMENT</code>、<code>END_ELEMENT</code> 描述标签树。"),
        TBL(["chunk 类型", "作用", "关键字段"], [
          ["ResChunk_header", "所有 chunk 的通用头", "type、headerSize、size"],
          ["String Pool", "存所有字符串", "字符串数、偏移数组、UTF-8/UTF-16 标志"],
          ["Resource Map", "属性名到资源 ID 的映射", "按顺序排列的 int 资源 ID"],
          ["Start Element", "标签开始", "标签名索引、属性数、属性数组"],
          ["End Element", "标签结束", "匹配开始标签"],
        ]),
        P("手工改 AXML 最容易出错的是：字符串池变化后所有索引都要重排；增加属性时没有在 Resource Map 里加对应 ID。"),
      ]),
      ("resources.arsc 的层次", [
        P("资源表从外到内是：<strong>ResTable_header</strong> → 若干 <strong>StringPool</strong>（全局字符串）→ 若干 <strong>Package</strong>（通常一个 <code>0x7f</code> 包）→ <strong>Type Spec</strong>（每种资源类型的数量与配置）→ <strong>Type</strong>（具体配置下的条目）→ <strong>Entry</strong>（单个资源 ID 的值）。"),
        CODE("aapt2 dump resources 的典型输出（截取）", '''Package name=com.example appId=7f
  type string id=01 entryCount=120
    resource 0x7f010000 string/app_name
      () "Demo"
    resource 0x7f010001 string/hello
      () "Hello"'''),
        P("每一条资源由 <code>0x7f + type + entry</code> 的 32 位 ID 唯一标识。dex 里引用的就是这些 ID，所以资源混淆工具通常保留 ID 只改名字。"),
      ]),
      ("资源混淆与 ID 漂移", [
        P("资源混淆（如 AndResGuard）会把 <code>res/</code> 下的路径改成短名，把资源名改为短名，甚至把 <code>resources.arsc</code> 里的字符串表压缩。它通常不改变资源 ID，但 <strong>apktool 回编译时可能重排 ID</strong>，这是二次打包后崩溃的主要来源之一。"),
        P("预防办法："), 
        UL([
          "回编译时保留原始 <code>resources.arsc</code> 或使用 <code>--keep-raw-resources</code> 一类选项，不要随意让工具重建资源表。",
          "只修改 smali 时，尽量不触发资源重编译。",
          "修改 Manifest 后核对所有 <code>@7f...</code> 引用是否仍然指向同一资源。",
          "用 <code>aapt2 dump resources</code> 对比修改前后 ID 表。",
        ]),
      ]),
      ("Manifest 修改的常见场景", [
        P("逆向研究中常见的 Manifest 修改包括：加 <code>android:debuggable=\"true\"</code>、加 <code>android:exported=\"true\"</code>、注册自己的测试 Activity、去掉权限、修改 <code>networkSecurityConfig</code>。"), 
        P("每一种修改都有副作用：<code>debuggable</code> 会影响运行时行为甚至触发检测；注册新组件可能改变补丁后的启动顺序；去掉权限可能导致 SDK 初始化失败。改完先用 <code>aapt2 dump xmltree</code> 核对结构，再安装验证。"),
        CODE("判断 APK 是否开启 debuggable", '''aapt2 dump xmltree app.apk --file AndroidManifest.xml | grep -i -A1 debuggable'''),
      ]),
      ("手工定位资源报错", [
        P("遇到 <code>Resources$NotFoundException</code> 或 apktool 回编译报“资源未找到”，按以下顺序排查："),
        OL([
          "用 <code>aapt2 dump resources</code> 查目标资源 ID 是否存在，name 是什么。",
          "检查 <code>AndroidManifest.xml</code> 与 <code>res/layout</code> 中引用是否指向同一个 ID。",
          "检查修改过的 XML 是否有非法属性或缺少命名空间声明。",
          "确认是否有多套 <code>values-*</code> 配置导致配置匹配失败。",
          "如果是 split APK，确认对应的配置包也被安装。",
        ]),
      ]),
      ("资源文件本身的逆向价值", [
        P("资源不止是界面："),
        UL([
          "<code>res/raw/</code> 与 <code>assets/</code> 常藏配置、证书、脚本、离线模型；",
          "<code>res/xml/</code> 里有 <code>network_security_config</code>、备份规则、权限配置；",
          "<code>strings.xml</code> 里的文案能反推业务逻辑与风控提示；",
          "<code>colors.xml</code>/<code>styles.xml</code> 看不出逻辑，但能判断界面是否为 WebView/Flutter 容器；",
          "多语言 <code>values-xx</code> 有时会暴露只在某个市场启用的功能与接口。",
        ]),
      ]),
      ("工具与自检清单", [
        TBL(["任务", "命令/工具", "输出检查"], [
          ["看资源 ID", "aapt2 dump resources app.apk", "ID、类型、名称、值"],
          ["看 Manifest 树", "aapt2 dump xmltree --file AndroidManifest.xml", "标签与属性是否合法"],
          ["反编译资源", "apktool d -f app.apk -o out", "smali、res、Manifest 是否完整"],
          ["回编译", "apktool b out -o new.apk", "是否报资源错误"],
          ["核对 ID", "diff <(aapt2 dump resources a) <(aapt2 dump resources b)", "ID 是否漂移"],
        ]),
        NOTE("修改 Manifest 和资源属于“手术”，每次只改一个点并立刻验证。把修改前状态保存为基线，出问题能一键回退。"),
      ]),
    ],
    ["AXML 的常见 chunk 类型有哪些？", "resources.arsc 的包、Type Spec、Type、Entry 是什么关系？", "apktool 回编译后资源 ID 漂移会导致什么后果？", "修改 AndroidManifest 的 debuggable 可能带来哪些副作用？", "定位 Resources$NotFoundException 的排查顺序是什么？"],
    "Manifest 与资源表是二进制结构，改动越小越安全。每次修改都对照 aapt2 输出核验，别让工具悄悄重排了资源 ID。")

add("ab03-smali.html", "AB03", "smali 与 Dalvik 指令补丁模式", "读懂 smali，改对一条 if",
    "smali 是 Dalvik 字节码的可读文本形式。逆向中大量修改发生在 smali 层：改返回值、改条件分支、跳过某个调用、补日志。掌握寄存器规则与常见指令模式，比重打包工具更重要。",
    "<p>jadx 给你看的是近似 Java 的伪代码，但真正打进 APK 的是 smali。当反编译结果不对、或者你想精准改一行逻辑时，最终都要落到 smali 上。</p>",
    [
      ("smali 的基本骨架", [
        CODE("一个最小类的 smali", '''.class public Lcom/example/Demo;
.super Ljava/lang/Object;

.method public static add(II)I
    .locals 1
    add-int v0, p0, p1
    return v0
.end method'''),
        P("几个关键概念：<code>.class</code> 是类型描述符（<code>Lcom/example/Demo;</code>），<code>.method</code> 定义方法，<code>.locals N</code> 声明局部寄存器数量，<code>p0</code> 是第一个参数寄存器，实例方法里 <code>p0</code> 是 <code>this</code>。"),
        TBL(["写法", "含义"], [
          ["v0, v1 …", "局部寄存器（含参数寄存器）"],
          ["p0, p1 …", "参数寄存器，按方法签名分配"],
          [".locals N", "局部寄存器个数（不含参数）"],
          ["I / J / Z / Ljava/lang/String;", "类型描述符：int / long / boolean / 对象"],
          ["[I / [Ljava/lang/String;", "数组类型"],
        ]),
      ]),
      ("Dalvik 常用指令速览", [
        TBL(["类别", "指令", "说明"], [
          ["数据移动", "move / move-result / const", "寄存器赋值，const 加载常量"],
          ["算术逻辑", "add-int / sub-int / xor-int / and-int", "整数运算"],
          ["条件跳转", "if-eq / if-ne / if-lt / if-gt / if-eqz", "比较并跳转"],
          ["无条件跳转", "goto / goto/16 / goto/32", "跳转到 label"],
          ["方法调用", "invoke-virtual / invoke-static / invoke-direct / invoke-super", "不同调用类型"],
          ["返回", "return / return-void / return-object", "方法返回"],
          ["对象", "new-instance / iget / iput / sget / sput", "对象创建与字段访问"],
          ["异常", "try/catch 指令块", "捕获异常"],
        ]),
      ]),
      ("四种最常见的补丁模式", [
        P("绝大多数逻辑修改都落在这四类模式里："),
        OL([
          "**改返回值**：把 <code>return v0</code> 改成 <code>const/4 v0, 0x1</code> + <code>return v0</code>，或直接 <code>return-void</code>。",
          "**改条件**：把 <code>if-ne</code> 改成 <code>if-eq</code>，或删除跳转让流程顺序执行。",
          "**跳过调用**：把 <code>invoke-virtual {p0}, ...</code> 替换成 <code>nop</code> 或注释掉（要注意栈平衡与返回值）。",
          "**强制赋值**：在赋值前插 <code>const</code> 覆盖寄存器，比如把 VIP 状态改成已购买。",
        ]),
        CODE("补丁前后对比：让 checkVip 永远返回 true", '''# 修改前
.method public checkVip()Z
    .locals 1
    invoke-virtual {p0}, Lcom/example/App;->isVip()Z
    move-result v0
    return v0
.end method

# 修改后
.method public checkVip()Z
    .locals 1
    const/4 v0, 0x1
    return v0
.end method'''),
        NOTE("补丁不是改完就完事：调用方可能依赖副作用（比如 isVip 里还初始化了状态），直接改返回值会让其他逻辑缺初始化。优先做最小修改并回归验证。"),
      ]),
      ("寄存器与类型的坑", [
        P("smali 的寄存器分配是最容易改崩的地方："),
        UL([
          "**长类型占两个寄存器**：<code>long</code>（J）与 <code>double</code>（D）占一对寄存器，比如 <code>v0/v1</code>；改指令时不要把第二个寄存器当成独立变量。",
          "**参数寄存器顺序**：方法签名里 <code>this</code> 是 <code>p0</code>（实例方法），静态方法没有 this；long/double 参数占两个参数位。",
          "**invoke 类型要匹配**：<code>invoke-virtual</code> 调私有方法会运行时抛异常；<code>invoke-static</code> 不能传 this。",
          "**move-result 必须紧跟 invoke**：中间插了别的指令，结果会丢。",
        ]),
      ]),
      ("try/catch 与异常处理", [
        P("smali 里的异常块用 <code>:try_start</code>、<code>:try_end</code>、<code>:catch</code> 标注，处理逻辑用 <code>move-exception</code> 取异常对象。修改带 try/catch 的方法时，不要破坏 label 与区间顺序，否则回编译会报 “Invalid try/catch”。"),
        P("如果要在可能抛异常的方法里插日志，先确认插入位置不在受保护块外；否则异常路径会变化，导致线上行为不一致。"),
      ]),
      ("字符串、数组与资源引用", [
        P("字符串在 smali 里用 <code>const-string v0, \"text\"</code> 加载；数组用 <code>new-array</code> 与 <code>aput</code>/<code>aget</code>；资源 ID 形如 <code>const v0, 0x7f0b0012</code>。修改字符串长度不影响文件结构（只要重新回编译），但修改资源 ID 必须确认该 ID 在 <code>resources.arsc</code> 中存在。"),
        P("如果只想替换字符串，直接改 <code>const-string</code> 比改资源表更安全。"),
      ]),
      ("回编译前自检清单", [
        P("每次改完 smali，至少做这些检查："),
        TBL(["检查项", "方法"], [
          ["寄存器数量是否足够", "看 <code>.locals</code> 声明与最大寄存器编号"],
          ["类型是否匹配", "invoke 的签名与参数、return 的类型一致"],
          ["是否破坏栈平衡", "成对出现的 try/catch 与 move-exception 没被拆开"],
          ["label 是否有效", "goto 目标 label 仍然存在"],
          ["回编译是否通过", "smali 组装、apktool b 无错误"],
        ]),
        FLOW("ab03_patch", "一次安全 smali 补丁的流程", "定位 → 最小修改 → 组装检查 → 重签 → 安装验证 → 回归", [
          "用 jadx 找到目标方法，再定位 smali 文件",
          "确认寄存器与类型，写最小补丁",
          "用 smali 组装检查语法",
          "重打包、对齐、重签",
          "安装到测试机验证功能与副作用",
          "保存修改前后 diff 与回归记录",
        ]),
      ]),
    ],
    ["smali 中 v 寄存器与 p 寄存器是什么关系？", "long/double 类型在 smali 寄存器里有什么特殊之处？", "四种常见补丁模式分别怎么下手？", "为什么直接改返回值可能引入回归问题？", "回编译前至少要做哪五项检查？"],
    "smali 修改要“小、准、可回退”。改之前先读懂寄存器和类型，改之后一定用回编译与真机验证兜底。")

add("ab04-sign.html", "AB04", "APK 签名方案 v1–v4 与重签名", "签名不只是 META-INF，v2 以后藏在 zip 的结构里",
    "Android 的 APK 签名经历了 v1（JAR）、v2（整包摘要）、v3（密钥轮转）、v4（增量签名）。理解每一代覆盖的范围，才能知道重打包后为什么会安装失败，以及签名校验在查什么。",
    "<p>重打包后装不上，大多数时候不是 Manifest 的问题，是签名的问题。Android 7.0 之后默认优先校验 v2 签名，而 v2 签名覆盖整个 zip 的字节结构，任何改动——哪怕只是加一个文件——都会让旧签名失效。</p>",
    [
      ("签名方案总览", [
        TBL(["方案", "引入版本", "覆盖范围", "存放位置"], [
          ["v1 JAR", "Android 1.0", "zip 内每个文件摘要", "META-INF/MANIFEST.MF、CERT.SF、CERT.RSA"],
          ["v2 APK Signing Block", "Android 7.0", "整包分块摘要 + 签名块", "zip 中央目录前的签名块"],
          ["v3", "Android 9", "在 v2 基础上支持密钥轮转", "同样在签名块里"],
          ["v4", "Android 11", "增量文件系统签名", ".apk.idsig 附属文件"],
        ]),
        NOTE("一个 APK 可以同时带 v1 与 v2 签名。Android 7.0 以上优先看 v2/v3；只重签 v1 不改 v2，系统会认为签名不一致而拒绝安装。"),
      ]),
      ("v1：JAR 签名", [
        P("v1 沿用 Java JAR 签名：<code>MANIFEST.MF</code> 记录每个文件的 SHA 摘要，<code>CERT.SF</code> 再对 MANIFEST 各段做摘要，<code>CERT.RSA</code>（或 .DSA/.EC）是证书与对 CERT.SF 的签名。"),
        P("它的弱点很明确：只校验“文件中列出的文件”，新增文件不在 MANIFEST 里就可能绕过；并且 META-INF 本身不参与保护。所以 v2 出现了。"),
      ]),
      ("v2 / v3：APK Signing Block", [
        P("v2 的签名块插在 zip 文件条目区与中央目录之间，包含：被签名内容的摘要、证书、签名算法、以及覆盖整包的签名值。它把 APK 分成三个部分（段 1：zip 条目数据；段 2：中央目录；段 3：中央目录结束记录），对每一段分块（1MB）计算摘要，再把这些摘要连同段长度一起签名。"),
        P("v3 的结构类似，多了“密钥轮转”能力：同一个 APK 里可以出现多个签名证书，并用旧密钥给新密钥签名，让 App 换签名后还能覆盖升级。"),
        CODE("查看 APK 签名信息", '''apksigner verify --verbose --print-certs app.apk
# 检查 sig version、证书指纹、是否通过 v1/v2/v3 校验'''),
      ]),
      ("v4 与增量签名", [
        P("v4 不改变 APK 内容，而是生成一个 <code>.apk.idsig</code> 附属文件，把包分成块，支持安装时只校验变化的部分。它主要用于增量安装（adb 或 Play）。手工重打包时通常不需要生成 v4，除非你要测试增量安装流程。"),
      ]),
      ("apksigner、keystore 与 zipalign 顺序", [
        P("重签名的标准工具链是 <code>apksigner</code>（Android SDK build-tools）配合 <code>zipalign</code>。顺序非常关键：<strong>先 zipalign，再 apksigner</strong>。反过来先签名再对齐，对齐过程会移动文件偏移，破坏 v2 签名。"),
        CODE("完整重签流程", '''# 1. 生成或复用 keystore
keytool -genkeypair -keystore debug.jks -alias demo -keyalg RSA -keysize 2048 \\
        -validity 10000 -storepass android -keypass android -dname "CN=Demo"

# 2. 对齐（4 字节边界，或 16KB page 对齐用于新版本原生库）
zipalign -f -p 4 app-unsigned.apk app-aligned.apk

# 3. 签名（同时启用 v1/v2/v3）
apksigner sign --ks debug.jks --ks-key-alias demo \\
        --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \\
        --out app-signed.apk app-aligned.apk

# 4. 校验
apksigner verify --verbose app-signed.apk'''),
        NOTE("新版本 Android 对 16KB 内存页有要求，原生库对齐可能需要 <code>zipalign -P 16</code>。遇到真机安装报“无法解析包”或 native 加载失败，先查对齐。"),
      ]),
      ("重打包后签名校验为什么失败", [
        TBL(["现象", "可能原因", "处理"], [
          ["INSTALL_FAILED_UPDATE_INCOMPATIBLE", "新旧签名证书不同，但包名相同", "先卸载旧版，或使用同一 keystore"],
          ["INSTALL_PARSE_FAILED_NO_CERTIFICATES", "没有签名或 v2 块损坏", "重新 zipalign + 签名"],
          ["安装成功但启动闪退", "App 自签名校验检测到签名变化", "定位签名校验逻辑（见 AB05）"],
          ["Play 覆盖更新失败", "签名不一致且未启用密钥轮转", "使用原签名或走官方轮转"],
          ["v1 校验过、v2 校验失败", "修改了 zip 但只重新签了 v1", "用 apksigner 重签 v2/v3"],
        ]),
      ]),
      ("签名之外：渠道包与 v2 的坑", [
        P("早期多渠道打包会把渠道号写入 <code>META-INF/channel_xxx</code> 空文件，这种做法的副作用就是：v2 签名出现后，往 META-INF 加文件会破坏 v2 签名。因此现代渠道方案改成写入 APK Signing Block 的 ID 值区（v2 签名块的 padding 区）或使用其他不破坏签名的方式。"),
        P("分析渠道包时如果看到 APK Signing Block 里有额外 ID（比如 0x71777777 一类），那不是签名，而是渠道信息。"),
      ]),
    ],
    ["v1、v2、v3、v4 签名分别覆盖什么范围？", "v1 签名的主要安全弱点是什么？", "为什么重打包必须“先 zipalign 后 apksigner”？", "签名不一致导致安装失败时怎么处理？", "渠道信息为什么不再建议写入 META-INF？"],
    "签名是 Android 的信任根。重打包的任何改动都要重新走对齐与签名流程，并且要预料到 App 自身的签名校验会因此报警。")

add("ab05-integrity.html", "AB05", "签名校验与完整性校验", "它到底在查包名、证书、还是文件哈希",
    "签名校验和完整性校验是 App 自我保护最常见的两道门槛。有的在 Java 层调 PackageManager，有的在 native 层读 APK 路径自己算，自校验还可能覆盖 dex、so、assets。先定位它查什么，再决定怎么应对。",
    "<p>重打包后启动闪退或提示“签名异常”，通常不是壳的问题，而是 App 自己在查签名。你需要知道它查的是证书公钥、证书 hash、dex 的 CRC，还是整包的文件大小——不同的查法对应不同的应对方式。</p>",
    [
      ("校验点都有哪些", [
        TBL(["类型", "实现方式", "观测特征"], [
          ["Java 包签名", "PackageManager.getPackageInfo(pkg, GET_SIGNATURES)", "Java 层 Strings 搜 signatures、GET_SIGNING_CERTIFICATES"],
          ["native 包签名", "JNI 回调 Java 获取签名再传回 so", "JNI 里出现 PackageManager 相关方法名"],
          ["DEX 自校验", "读 APK 或自身 dex 算 CRC/SHA", "java.util.zip.CRC32、MessageDigest"],
          ["SO 自校验", "mmap 自身 so 读代码段算 hash", "libc 的 open/read/mmap + 哈希循环"],
          ["整包校验", "读 APK 全文件或签名块摘要", "getPackageCodePath / sourceDir 路径读取"],
          ["环境/重打包检测", "检查安装来源、调试标志、包名", "Settings.Secure、BuildConfig"],
        ]),
      ]),
      ("Java 层签名校验的写法", [
        CODE("常见的签名哈希比较（反编译伪代码）", '''PackageInfo info = getPackageManager().getPackageInfo(getPackageName(), PackageManager.GET_SIGNATURES);
byte[] sign = info.signatures[0].toByteArray();
MessageDigest md = MessageDigest.getInstance("MD5");
byte[] digest = md.digest(sign);
if (!Arrays.equals(digest, EXPECTED)) { finish(); }'''),
        P("观测时先搜字符串：<code>signatures</code>、<code>GET_SIGNATURES</code>、<code>getPackageInfo</code>、<code>toByteArray</code>、<code>MessageDigest</code>，再顺调用栈看比较逻辑。重签名后 MD5 变了，如果不想改校验代码，就要让 <code>signatures</code> 返回原证书——这通常需要 hook 校验方法或改调用点。"),
      ]),
      ("Native 层签名校验的写法", [
        P("native 校验一般不在 so 里直接读 APK（路径与权限复杂），而是通过 JNI 回调 Java 的 <code>getPackageInfo</code>，把 signature 字节传给 so 再用 native 哈希对比。也有的从 <code>/proc/self/maps</code> 找到 APK 路径后用 <code>open</code> 读取 zip 或原始签名块。"),
        P("定位方法：在 <code>JNIEnv->CallObjectMethod</code> 一类调用处下断，或者 hook Java 的 <code>getPackageInfo</code> 打印调用栈，看是哪个 so 里的哪个偏移在调。找到校验函数后，观察它对结果的处理：是直接返回 bool，还是影响后续解密密钥。"),
        NOTE("有些 App 把签名哈希当作解密密钥的一部分，改了签名不仅校验失败，连资源都解不开。这种情况下只改校验分支不够，得让签名返回原值或拿到原密钥。"),
      ]),
      ("DEX/SO 自校验", [
        P("自校验影响重打包的典型现象：只改一个常量或字符串，启动就闪退。原因是 App 在启动时对 <code>classes.dex</code> 或自身 so 做了 CRC/SHA 校验，哈希列表存放在另一个文件或 so 里。"),
        UL([
          "<strong>DEX 校验</strong>：常见做法是用 <code>ZipFile</code> 打开 APK，读取 <code>classes.dex</code> 条目计算 CRC32 或 SHA-1，与硬编码值对比。",
          "<strong>SO 校验</strong>：so 在内存里按 <code>PT_LOAD</code> 段算哈希（注意重定位后的值会变，一般只算代码段或文件原始内容），与内置哈希对比。",
          "<strong>资源/配置校验</strong>：对 assets 里的配置文件算哈希，防止改写配置。",
        ]),
        P("处理这类校验：一是定位哈希表并同步更新成你修改后的值；二是绕过校验函数让比较恒等；三是把校验函数 patch 成直接返回成功。哪种更稳，取决于校验是否影响其他逻辑。"),
      ]),
      ("V2/V3 签名与重打包", [
        P("Android 7.0 之后系统对 v2/v3 的校验在安装时做，运行时 API 返回的 <code>signatures</code> 也来自签名信息。重打包后如果保留原 <code>META-INF</code> 里的 v1 文件但重新签了 v2，返回的签名证书会是新的；反过来只改 v1 不改 v2 会安装失败。"),
        P("所以分析签名校验时先确认：App 校验的是<strong>证书内容</strong>（公钥、sha1、sha256）还是<strong>签名方案</strong>（是否 v2、是否 debug 签）。不同的比较目标会带来不同的绕过点。"),
      ]),
      ("绕过思路与边界", [
        P("面对签名校验，优先选择侵入性最小的方法："),
        OL([
          "**定位校验点**：Java 层搜字符串与 API；native 层 hook JNI 回调看调用栈。",
          "**返回原值**：如果只是比较，hook <code>getPackageInfo</code> 或 <code>Signature.toByteArray</code> 返回原证书；或 hook 比较函数返回 true。",
          "**改校验分支**：patch 掉 <code>if-eq</code> 或把校验函数改成 return true；注意别破坏后续用签名做密钥的逻辑。",
          "**更新哈希表**：如果是自校验且逻辑简单，把哈希表改成新文件的哈希。",
          "**回归**：替换后测试安装、启动、核心功能与多版本系统。",
        ]),
        FLOW("ab05_bypass", "签名/完整性校验的定位与应对", "现象 → 定位校验层 → 识别比较目标 → 选择最小改动 → 回归", [
          "记录现象：安装失败、启动闪退还是功能异常",
          "搜索签名/哈希相关 API 与字符串",
          "在 Java/native 层找到比较函数与调用栈",
          "判断校验目标与结果用途",
          "选择返回原值、改分支或更新哈希表",
          "安装到多版本设备回归验证",
        ]),
        NOTE("改校验代码可能触碰法律与服务条款；这套方法用于自有应用测试、兼容性修复与安全研究，不要用于绕过他人商业授权。"),
      ]),
      ("误报与兼容性", [
        P("校验逻辑写得不严谨时会产生误报：比如把签名哈希写死在代码里，换构建证书就全挂；或者检查安装来源 <code>installerPackageName</code>，在侧载测试时失败。你要区分“真正的校验”与“误报的检测”，不要把所有闪退都归因于校验。"),
        P("排查时看 logcat 里的异常栈：如果崩在 <code>MessageDigest</code> 或 <code>PackageManager</code> 附近，基本能锁定；如果崩在业务初始化里，可能是签名被当作密钥参与解密导致的连锁反应。"),
      ]),
    ],
    ["签名校验、DEX 自校验、SO 自校验分别怎么实现？", "native 层校验签名通常怎么拿到签名数据？", "为什么修改 dex 后 App 启动就闪退？", "重打包后运行时返回的签名证书来自哪里？", "应对校验时为什么优先考虑“返回原值”而不是改返回值？"],
    "签名校验先定位再动手：分清查的是证书、哈希还是整包，分清校验结果是否参与后续逻辑。最小改动 + 多版本回归，才能避免改完就闪退。")

add("ab06-repack.html", "AB06", "重打包、插桩与二次开发", "apktool 回编只是起点：插桩、修错、对齐、签名一条龙",
    "重打包是 Android 逆向最常见的工程动作：改 Manifest、改 smali、插日志、替换资源，然后重新编译、对齐、签名、安装。这一章把完整流程和常见翻车点梳理成可执行的清单。",
    "<p>回编译报错是新手最常遇到的坎。大部分错误并不是你的逻辑写错了，而是 apktool 版本、资源引用、签名与对齐中的某一步没做对。把流程拆成固定的几步，每次都按清单走，反而最快。</p>",
    [
      ("完整重打包流水线", [
        FLOW("ab06_pipeline", "从解包到可安装的完整重打包流程", "解包 → 修改 → 回编 → 对齐 → 签名 → 安装验证", [
          "apktool 解包得到 smali、res、AndroidManifest",
          "按目标做最小修改（smali/资源/Manifest）",
          "apktool 回编译生成 unsigned APK",
          "zipalign 对齐文件边界",
          "apksigner 用 keystore 签名并开启 v1/v2/v3",
          "adb 安装到测试机做功能与回归验证",
        ]),
        P("任何一步跳序都会出问题：先签名后对齐会破坏 v2；回编后直接安装会提示无签名；只用 v1 签名会在新系统上被判定为不安全。"),
      ]),
      ("apktool 解包与回编", [
        CODE("标准解包与回编命令", '''apktool d -f app.apk -o app_src
# 修改 app_src 里的 smali / res / AndroidManifest.xml
apktool b app_src -o app_unsigned.apk
# 新版 apktool 支持指定 framework
apktool if framework-res.apk'''),
        P("常见问题："),
        TBL(["报错", "原因", "处理"], [
          ["资源未找到 / 无法解码", "apktool 版本与目标资源格式不匹配", "升级 apktool 或使用 aapt2 模式"],
          ["回编后资源 ID 变化", "资源表被重写", "保留原始 resources.arsc 或减少资源改动"],
          ["smali 语法错误", "寄存器/类型/label 写错", "用 smali 工具单独组装验证"],
          ["Manifest 属性错误", "命名空间或属性值非法", "aapt2 dump xmltree 核对"],
        ]),
      ]),
      ("手动插桩：把日志或逻辑塞进去", [
        P("插桩有两种方式："),
        OL([
          "**smali 插桩**：在目标方法入口或出口插入 <code>Log.d</code> 一类调用，观察参数与返回值；或用静态变量记录调用次数。",
          "**DEX 插桩**：用 baksmali/smali 或 dexlib2 写工具批量给类加日志、加探针，适合大规模分析。",
        ]),
        CODE("在 smali 方法入口插入一条日志（示意）", '''.method public foo(I)V
    .locals 2
    const-string v0, "DemoTag"
    const-string v1, "foo called"
    invoke-static {v0, v1}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I
    # ... 原有逻辑'''),
        P("插桩要注意寄存器：额外使用的 <code>v0/v1</code> 必须在 <code>.locals</code> 范围内，不能覆盖原有参数寄存器；插在 try/catch 里时要避开 <code>move-exception</code> 的紧邻位置。"),
      ]),
      ("APK 转 Android Studio 项目与从 0 构建 APK", [
        P("有时把 APK 还原成可编译工程比反复改 smali 更高效。常见路线有两种："),
        UL([
          "<strong>反编译导入</strong>：用 jadx 导出 Gradle 工程，再手工修复资源、so、AndroidManifest 与依赖；适合小型 App 或调试模块。",
          "<strong>从 0 构建最小 APK</strong>：不使用 Gradle/Android Studio，用 aapt2、d8、apksigner 命令行构建一个只包含壳 Activity 与测试 so 的 APK，适合写靶场与验证实验。",
        ]),
        CODE("不依赖 Gradle 的最小构建命令（概念）", '''aapt2 compile --dir res -o compiled.zip
aapt2 link -I android.jar --manifest AndroidManifest.xml -o base.apk compiled.zip
javac -source 8 -target 8 -classpath android.jar src/*.java -d classes
d8 classes/ --lib android.jar --output dex_out/
# 将 classes.dex 打进 base.apk，再 zipalign + apksigner'''),
      ]),
      ("多 dex、split 与分包", [
        P("大包可能有多 dex 与 split APK。apktool 会把 smali 拆到 <code>smali/</code>、<code>smali_classes2/</code> 等目录，回编时按目录合并。split APK 则要分别处理 base 与配置包，重签时每个包都要签且证书一致。"),
        P("如果修改的类在分包里，确认安装时对应的 split 也被安装（<code>adb install-multiple</code>）。分析时最好从完整 APKS 或真机导出包开始，而不是单个 base。"),
      ]),
      ("稳定性与兼容性", [
        P("重打包后最常见的问题是“能装不能跑”。除了签名校验，还可能来自："),
        TBL(["问题", "表现", "排查"], [
          ["资源 ID 漂移", "Resources$NotFoundException", "对比修改前后 aapt2 dump resources"],
          ["v2 签名被破坏", "安装失败或启动即拒", "重走 zipalign + apksigner"],
          ["16KB 页对齐", "Android 15+ 原生库加载失败", "zipalign -P 16 或确认 so 对齐"],
          ["文件权限/压缩方式", "assets 读取失败", "检查 zip 压缩与是否有压缩要求"],
          ["targetSdk 行为变化", "权限弹窗/存储访问差异", "在目标系统版本上测试"],
        ]),
      ]),
      ("研究用途与合规", [
        P("重打包既用于兼容性修复、汉化、调试与安全研究，也可能被用于盗版或恶意修改。做技术积累时请使用自有应用、开源靶场或获得授权的样本，并在报告中注明修改目的与边界。"),
        P("建议把每次重打包的输入 APK 哈希、修改清单、签名指纹、测试结果都记录下来，形成可追溯的实验记录。"),
      ]),
    ],
    ["重打包流水线的六个步骤是什么？", "为什么必须先 zipalign 再签名？", "smali 插桩时寄存器要注意什么？", "不使用 Gradle 从 0 构建 APK 需要哪几个工具？", "重打包后“能装不能跑”的常见原因有哪些？"],
    "重打包是可重复的工程流程，不是手工碰运气。按解包、最小修改、回编、对齐、签名、安装回归的固定步骤走，把每次改动记录清楚。")

# ───────────────────────── 第十四部 抓包、协议与风控对抗 ─────────────────────────

add("np01-capture.html", "NP01", "抓包环境与证书体系", "中间人抓包为什么能看到 HTTPS，以及证书该装在哪",
    "HTTPS 抓包的原理是让客户端信任我们的代理证书。Android 从 7.0 起默认不信任用户证书，加上部分 App 还有自己的校验，所以抓包环境要分层配置：代理、证书、系统信任、目标应用。",
    "<p>抓包不是“开个代理就完了”。你要理解三件事：代理让流量走你的机器、证书让客户端愿意和你握手、应用信任规则决定它会不会拒绝。任何一层不对，抓到的就是 CONNECT 失败或加密乱码。</p>",
    [
      ("HTTPS 中间人抓包原理", [
        P("抓包工具作为客户端与 App 握手、作为服务端与目标服务器握手，分别建立两条 TLS 连接。App 看到的证书是抓包工具动态签发的，只要它信任抓包工具的根证书，就不会报错。"),
        TBL(["角色", "看到什么", "需要什么"], [
          ["App → 代理", "代理的伪证书", "信任代理根证书"],
          ["代理 → 服务器", "服务器真实证书", "代理发起正常 TLS"],
          ["抓包工具", "明文 HTTP 请求", "解密后的内容"],
        ]),
        NOTE("如果 App 做了证书/公钥固定（pinning），即使系统信任了代理证书，它也会认为“证书被换了”。这就进入下一章的内容。"),
      ]),
      ("Android 的证书信任规则", [
        P("Android 7.0（Nougat）开始，App 默认只信任系统 CA，不信任用户安装的 CA（除非 <code>targetSdkVersion</code> 低于 24，或 App 在 <code>network_security_config</code> 里显式允许用户证书）。"),
        TBL(["信任来源", "存放位置", "默认是否被 App 信任"], [
          ["系统 CA", "/system/etc/security/cacerts/", "是"],
          ["用户 CA", "/data/misc/user/0/cacerts-added/", "7.0+ 否（可配置允许）"],
          ["App 自带证书", "res/raw 或 assets 中", "仅当代码显式加载"],
          ["网络配置文件", "res/xml/network_security_config.xml", "按配置生效"],
        ]),
        P("因此测试机上把证书装到“用户凭据”只能解决一部分 App；要让所有 App 信任，需要把证书放进系统 CA 目录（root 设备 / 模拟器 / Magisk 模块）。"),
      ]),
      ("配置代理的几种方式", [
        OL([
          "**Wi-Fi 代理**：在系统设置里设置主机与端口，最简单，但部分 App 会检测全局代理。",
          "**adb 设置**：<code>adb shell settings put global http_proxy 10.0.2.2:8080</code>，注意 WiFi 刷新与部分系统版本行为差异。",
          "**透明代理 / 网卡转发**：在网关或本机用 iptables/桌面共享网络把 80/443 重定向到抓包工具，不依赖 App 主动走代理。",
          "**VPN 模式**：抓包工具以本地 VPN 接管流量，再转发到代理；可以绕过部分代理检测，但会遇到 App 自己的 VPN 检测（见 NP03）。",
        ]),
      ]),
      ("把证书装进系统信任区", [
        P("常见方法：模拟器（如 Android Studio AVD）有可写系统分区，可直接复制；真机 root 后把证书按 <code>hash.0</code> 命名放进 <code>/system/etc/security/cacerts/</code>，或做 Magisk 模块挂载覆盖。"),
        CODE("计算证书 subject hash 并命名（概念示例）", '''# 传统系统 CA 目录用旧式 subject hash 文件名
openssl x509 -inform PEM -subject_hash_old -in mitm.pem -noout
# 把证书复制为 <hash>.0 放到系统 CA 目录
cp mitm.pem /system/etc/security/cacerts/<hash>.0'''),
        P("Android 14+ 对系统 CA 存储有 APEX 化变化，路径与挂载方式不同；MT 管理器一类工具或成熟 Magisk 模块会处理这些细节，但也要注意系统版本兼容性。"),
      ]),
      ("常见工具与分工", [
        TBL(["工具", "特点", "适用"], [
          ["mitmproxy", "命令行/脚本化强，可写 addon", "自动化抓包与改包"],
          ["Charles", "GUI 友好、配置简单", "桌面快速排查"],
          ["Reqable", "现代化 UI、移动端支持", "日常开发调试"],
          ["Burp Suite", "安全测试生态完整", "Web/API 安全测试"],
        ]),
        P("无论用哪个，核心都是三件事：导出 CA 证书、装到系统信任、配置代理/透明转发。把这三步写成一份团队环境搭建脚本会省很多时间。"),
      ]),
      ("App 层反抓包的现象", [
        UL([
          "连上代理后 App 提示无网络或一直转圈；",
          "只有设置代理才失败，直连正常（检测 <code>ProxySelector</code> / 代理属性）；",
          "HTTPS 请求返回证书相关错误（pinning 或自签校验）；",
          "特定接口失败但其他接口正常（只对关键接口做 pinning）；",
          "抓包工具里能看到 CONNECT 但看不到明文（客户端不信任证书或用了 QUIC/HTTP3）。",
        ]),
        P("先分清是“证书不信任”还是“代理检测/固定校验”，再决定用系统 CA、透明代理，还是进入 pinning 绕过。"),
      ]),
      ("排错流程", [
        FLOW("np01_debug", "抓包失败的排错顺序", "先看代理 → 再看证书 → 再看 pinning → 最后看底层", [
          "确认设备和电脑在同一网络且能访问代理端口",
          "确认 App 流量确实走了代理（看 CONNECT 记录）",
          "确认证书已装入系统信任并被 App 使用",
          "看是否报证书错误或 pinning 错误",
          "尝试透明代理/网卡层抓包",
          "用 Frida hook TLS 或读取密钥日志验证",
        ]),
        P("每一步只改一个变量，确认生效再进下一步。不然最后你都不知道是哪一步修好的。"),
      ]),
    ],
    ["HTTPS 中间人抓包为什么需要代理证书被信任？", "Android 7.0 之后为什么用户证书不够用？", "有哪几种让流量走抓包工具的方式？", "把证书放进系统 CA 目录的基本步骤是什么？", "抓包只看到 CONNECT 看不到明文，可能是什么原因？"],
    "抓包是环境工程：代理、证书、信任、检测四层逐层确认。先把证书装对，再谈 pinning 与底层抓包。")

add("np02-pinning.html", "NP02", "SSL Pinning 与双向认证", "证书信任了还不够，App 可能只认自己的那一张",
    "SSL Pinning 是 App 在系统 CA 之外再做一层校验：证书、公钥或 SPKI 的哈希必须匹配内置值。双向认证则要求客户端也出示证书。两者会让常规抓包直接失败，需要定位校验点再处理。",
    "<p>系统信任解决了“证书是谁签的”，pinning 解决的是“我只认这一张”。App 在代码里把服务器证书的公钥或哈希写死，握手完成后自己再比一次。要抓包，就得让这次比较通过。</p>",
    [
      ("Pinning 的几种类型", [
        TBL(["类型", "校验对象", "常见实现"], [
          ["证书 pinning", "DER 证书或证书哈希", "TrustManager 自定义 checkServerTrusted"],
          ["公钥 pinning", "证书公钥的哈希（SPKI）", "OkHttp CertificatePinner"],
          ["根 CA pinning", "签发 CA 的证书", "网络库配置或自定义 TrustManager"],
          ["主机名/证书链检查", "CN/SAN 与链", "HostnameVerifier 或底层校验"],
        ]),
      ]),
      ("常见实现位置", [
        P("抓到证书错误后，先按 App 使用的网络栈定位："),
        UL([
          "<strong>OkHttp</strong>：看 <code>CertificatePinner</code>、<code>OkHttpClient.Builder.certificatePinner</code>、<code>Interceptor</code> 里是否自定义 TLS 配置。",
          "<strong>系统 HttpURLConnection / HttpsURLConnection</strong>：看 <code>SSLContext</code>、<code>TrustManager[]</code>、<code>setHostnameVerifier</code>。",
          "<strong>Network Security Config</strong>：<code>res/xml/network_security_config.xml</code> 里的 <code>pin-set</code>。",
          "<strong>native 网络库</strong>：BoringSSL/OpenSSL 在 so 里，Java hook 看不到，需要找 <code>SSL_CTX_set_custom_verify</code>、<code>X509_VERIFY_PARAM_set1_pubkey</code> 一类调用或 hook 底层函数。",
          "<strong>Flutter/RN 等跨平台</strong>：Dart 层的 <code>badCertificateCallback</code> 或引擎内置校验，Java 层 hook 无效。",
        ]),
      ]),
      ("Java 层 pinning 的应对思路", [
        P("在测试环境中，Java 层 pinning 通常可以通过 hook 校验入口绕过：让 <code>checkServerTrusted</code> 不抛异常、让 <code>CertificatePinner.check</code> 直接返回、或替换 <code>TrustManager</code> 为全部信任。"),
        CODE("hook 常见校验入口的骨架（示意，用于自有测试环境）", '''Java.perform(function () {
  var X509TrustManager = Java.use("javax.net.ssl.X509TrustManager");
  var TrustManagerImpl = Java.use("com.android.org.conscrypt.TrustManagerImpl");
  TrustManagerImpl.verifyChain.implementation = function (untrustedChain, anchorChain, authMethod, host) {
    console.log("[pinning] verifyChain bypassed for " + host);
    return untrustedChain;
  };
});'''),
        P("更精准的做法是先定位业务代码里自己做比较的位置（搜 <code>CertificatePinner</code>、<code>sha256/</code>、<code>checkServerTrusted</code>），只改那一处，减少对其他网络行为的影响。"),
      ]),
      ("Network Security Config 与调试覆盖", [
        P("如果 App 使用了 <code>network_security_config.xml</code>，可以检查它是否允许用户证书、是否对某个域名设置了 pin-set。调试构建还可以使用 <code>debug-overrides</code>，但 release 包一般没有。"),
        CODE("network security config 的关键节点（示意）", '''<network-security-config>
  <base-config cleartextTrafficPermitted="false">
    <trust-anchors>
      <certificates src="system" />
      <certificates src="user" />
    </trust-anchors>
  </base-config>
  <domain-config>
    <domain includeSubdomains="true">api.example.com</domain>
    <pin-set expiration="2030-01-01">
      <pin digest="SHA-256">AAAAAAAA...</pin>
    </pin-set>
  </domain-config>
</network-security-config>'''),
        P("如果配置里没有 user 证书信任，用户证书装了也没用；可以重打包改配置，但会遇到签名校验，所以优先用系统 CA 挂载。"),
      ]),
      ("双向认证（mTLS）", [
        P("双向认证中，服务器在握手时要求客户端出示证书。现象是 TLS 握手直接失败，且日志里出现 <code>CertificateRequest</code> 或客户端证书相关错误。"),
        OL([
          "在 APK 里找客户端证书文件：<code>.p12/.pfx/.bks/.jks/.crt/.pem</code>，或放在 <code>assets/raw</code> 中加密存储。",
          "找证书密码：常见于字符串常量、native so 或运行时拼装；可以 hook <code>KeyStore.load</code> 的密码参数。",
          "把证书与密码导出后导入抓包工具（mitmproxy 支持客户端证书配置）。",
          "如果证书是动态下发的，hook 下发接口与 <code>KeyManager</code> 初始化位置，直接取内存里的证书对象。",
        ]),
      ]),
      ("native 层 pinning 的定位", [
        P("native pinning 一般出现在第三方安全 SDK 或自研网络库中。可以这样找："),
        UL([
          "搜索字符串：<code>sha256/</code>、<code>BEGIN CERTIFICATE</code>、域名与 pin 值。",
          "hook 常见 BoringSSL/OpenSSL 函数：<code>SSL_get_peer_certificate</code>、<code>X509_check_host</code>、<code>X509_verify_cert</code>、<code>SSL_CTX_set_verify</code>，看调用栈落在哪个 so。",
          "hook <code>CertificatePinner</code> 无效时，确认是否在 JNI 里自己调了底层校验。",
          "如果 pinning 与反调试绑定（校验失败进入死循环或清数据），先解决检测再处理 pinning。",
        ]),
        NOTE("先确认你抓的接口到底走哪条网络栈。很多 App 同时有 OkHttp、WebView、Flutter 原生网络，不同通道的 pinning 方式完全不同。"),
      ]),
      ("效果验证与边界", [
        P("处理之后要验证三件事：抓包工具能看到目标接口明文、App 业务功能正常、没有触发其他检测（有的 App 在 pinning 被绕过后反而走更严的风控）。验证样本至少覆盖登录、核心查询与提交接口。"),
        FLOW("np02_verify", "Pinning 定位与验证流程", "复现失败 → 定位网络栈与校验点 → 最小绕过 → 验证业务", [
          "复现证书错误并记录具体接口",
          "确认使用的网络库与 pinning 实现位置",
          "在 Java 或 native 层定位校验函数",
          "做最小范围绕过，保留其他校验",
          "抓包确认明文可见且业务正常",
          "记录版本与已知副作用",
        ]),
        P("所有操作针对自有应用测试或授权评估。研究成果应沉淀为检测方法、加固建议与测试用例，而不是用于未经授权的流量截取。"),
      ]),
    ],
    ["SSL Pinning 有哪几类校验对象？", "OkHttp 的 pinning 通常在哪个类里？", "Network Security Config 的 pin-set 作用是什么？", "双向认证抓包需要拿到哪两样东西？", "native 层 pinning 一般怎么定位？"],
    "Pinning 的关键是“先分清网络栈，再定位校验点”。能最小范围绕过就不要全局信任所有证书，改完必须验证业务与风控没有被其他逻辑影响。")

add("np03-kernel-capture.html", "NP03", "网卡层与内核层抓包", "当代理和 Java hook 都失效时，换到更底层看流量",
    "有些 App 不走系统代理、在 native 层自建 TLS、甚至检测 VPN。此时中间人代理看不到了，只能在网卡层抓包，或通过内核观测点在 TLS 加解密前后拿数据。",
    "<p>网络层抓包不依赖 App 配合：tcpdump 直接抓网卡上的 IP 包，eBPF 可以在内核里按进程过滤，uprobe 可以挂在 TLS 库的读写函数上。它的代价是分析更复杂，但能看到最真实的全貌。</p>",
    [
      ("为什么需要底层抓包", [
        TBL(["场景", "代理抓包", "网卡/内核抓包"], [
          ["App 检测系统代理", "会失败或降级", "不依赖代理，能看到全部流量"],
          ["native 自建 TLS 且不信任系统 CA", "看不到明文", "若拿到密钥或 hook TLS 函数可解"],
          ["VPN 检测/冲突", "容易被拒", "可绕开代理层，但仍可能有 VPN 检测"],
          ["UDP/QUIC 流量", "代理支持有限", "原始包都能抓到"],
        ]),
      ]),
      ("tcpdump on Android", [
        P("真机 root 后可以运行 tcpdump 抓 <code>any</code> 或指定网卡；没有 tcpdump 可以用 toybox 的 <code>tcpdump</code> 或交叉编译的静态版本。抓到的 pcap 拉回电脑用 Wireshark 分析。"),
        CODE("Android 上抓包的命令示例", '''adb push tcpdump /data/local/tmp/tcpdump
adb shell chmod 755 /data/local/tmp/tcpdump
adb shell su -c "/data/local/tmp/tcpdump -i any -s 0 -w /data/local/tmp/cap.pcap"
# 复现业务后停止，拉回 pcap
adb pull /data/local/tmp/cap.pcap .'''),
        P("注意：<code>-i any</code> 在部分内核上抓不到环回或产生重复包；遇到代理/本地转发时优先抓 <code>wlan0</code> 与 <code>lo</code> 分别看。"),
      ]),
      ("读原始 TLS：密钥日志与 TLS 库 hook", [
        P("网卡抓到的是密文。要解密 HTTPS，有三条路："),
        OL([
          "**SSLKEYLOGFILE**：如果目标使用的是系统/Chromium 系 TLS 且可注入环境变量或 hook 密钥导出函数（如 <code>SSL_CTX_set_keylog_callback</code>），把 TLS 会话密钥写入日志，Wireshark 可直接解密。",
          "**hook TLS 读写函数**：在 <code>SSL_read</code>、<code>SSL_write</code>（BoringSSL/OpenSSL）下断，直接打印明文缓冲。这对 native 自建 TLS 最有效，但需要定位具体符号。",
          "**uprobe / eBPF**：在 TLS 库的发送/接收函数挂 uprobe，把缓冲区内容读出来；适合不能注入进程的场景。",
        ]),
        NOTE("如果 App 使用 QUIC/HTTP3，传统 TCP 抓包解不出应用层；需要同时看 UDP 443 流量，并评估是否要针对 QUIC 单独处理。"),
      ]),
      ("UDP、QUIC 与 Webrtc 流量", [
        P("游戏、直播、语音常用 UDP 自定义协议或 WebRTC。tcpdump 可以直接抓到 UDP 包，但应用层解析要靠自己：先看头部特征（magic、版本、长度、序号），再判断是否经过 DTLS/SRTP 加密。"),
        P("如果确认是 WebRTC，常见做法是从 so 里找 ICE/DTLS 相关符号、从 native 日志或抓到的 STUN 包判断连接结构，再决定是否值得深入。"),
      ]),
      ("eBPF 按进程过滤流量", [
        P("系统级抓包混杂了其他 App 的流量。用 eBPF 可以按 <code>pid</code>/<code>cgroup</code> 过滤 socket 数据，或者在内核里统计发送/接收字节与连接信息（<code>connect</code>、<code>sendmsg</code>、<code>recvmsg</code> 探针）。"),
        P("这适合做“这个 App 到底连了哪些域名/IP”的普查：把 <code>connect</code> 的目标地址与 DNS 查询关联起来，就能得到完整的网络行为地图，再决定对哪条连接做深度抓包。"),
      ]),
      ("uprobe 与 Flutter 等自研 TLS", [
        P("Flutter、Rust、Go 等应用的 TLS 不一定用系统 BoringSSL，Java 层 Frida hook 无效。此时可以："),
        UL([
          "定位 libapp.so / libflutter.so 中的 TLS 读写函数（通过符号、字符串或调用栈）。",
          "在 PC 上用 uprobe 挂到目标函数地址，读出参数缓冲区；或把 so 拉出来用 IDA 分析协议结构。",
          "如果 TLS 实现是静态链接，优先找字符串线索（如错误信息、库名）定位函数边界。",
        ]),
      ]),
      ("权限、稳定性与工程注意", [
        P("内核层抓包需要较高权限，还可能影响系统稳定性与性能。抓包前评估：抓多长时间、过滤表达式是否正确、磁盘空间是否够、是否会影响被测 App 的时序与检测。"),
        TBL(["风险", "建议"], [
          ["抓包文件过大", "使用 capture filter 只抓目标 IP/端口"],
          ["抓包被检测", "评估是否会被完整性/性能检测发现"],
          ["敏感数据留存", "抓包文件脱敏保存，及时清理"],
          ["权限越界", "只在授权测试设备与自有样本上操作"],
        ]),
      ]),
    ],
    ["什么情况下代理抓包会失效？", "Android 上用 tcpdump 抓包的基本步骤是什么？", "网卡抓到的 TLS 密文有哪三种解密思路？", "eBPF 按进程过滤流量能解决什么问题？", "Flutter 应用的 TLS 抓包为什么 Java hook 无效？"],
    "底层抓包是兜底方案：先明确要解决的是“绕代理检测”“解密 native TLS”还是“看 UDP/QUIC”，再选择 tcpdump、uprobe 还是 eBPF。")

add("np04-protocol.html", "NP04", "HTTP/2、protobuf 与自定义 TCP 协议", "流量拿到手之后，怎么把字节流读成结构化的请求",
    "抓到包只是拿到字节。真正的协议分析要识别分层：HTTP/1.1、HTTP/2、WebSocket、gRPC、protobuf、msgpack 或自定义二进制。每一种都有自己的边界与结构特征。",
    "<p>很多人抓包卡在“二进制看不懂”。其实协议分析是有套路的：先分帧（边界在哪）、再看头（字段类型）、再看体（序列化格式）、最后找加密与压缩。按层次拆，复杂流量也能一点点读出来。</p>",
    [
      ("先做协议识别", [
        TBL(["特征", "可能协议", "判断方法"], [
          ["明文 GET/POST 文本", "HTTP/1.1", "直接读"],
          ["PRI * HTTP/2.0 + 二进制帧", "HTTP/2", "看 9 字节帧头"],
          ["HTTP/2 + application/grpc", "gRPC", "看 content-type 与长度前缀"],
          ["Opcode 0x81/0x88 等", "WebSocket 帧", "看 FIN/opcode/mask"],
          ["长度前缀 + 高熵", "加密或压缩后的自定义协议", "看是否有 magic/版本头"],
          ["UDP 且双端对称小包", "游戏/实时协议", "看包头序号与时间戳"],
        ]),
      ]),
      ("HTTP/2 帧结构", [
        P("HTTP/2 的每个帧由 9 字节帧头和负载组成：24 位长度、8 位类型、8 位标志、31 位流 ID。常见帧类型：DATA(0)、HEADERS(1)、SETTINGS(4)、PUSH_PROMISE(5)、PING(6)、GOAWAY(7)、WINDOW_UPDATE(8)。"),
        TBL(["字段", "长度", "说明"], [
          ["Length", "3 字节", "负载长度，不含 9 字节头"],
          ["Type", "1 字节", "帧类型"],
          ["Flags", "1 字节", "END_STREAM、END_HEADERS、PADDED 等"],
          ["Stream Identifier", "4 字节（最高位保留）", "流 ID"],
        ]),
        P("HTTP/2 头部使用 HPACK 压缩（静态表 + 动态表 + Huffman 编码）。Wireshark 可以自动解，但自研客户端未必标准，必要时需要自己实现 HPACK 解码或 hook 库函数看解压后的头部。"),
      ]),
      ("protobuf 逆向", [
        P("Protobuf 是二进制 TLV：每个字段由 <code>(field_number << 3) | wire_type</code> 的 varint 开头，后面跟值。wire type 有 0(varint)、1(64 位)、2(长度分隔)、5(32 位)。"),
        CODE("手写 protobuf 解析的核心逻辑（Python 伪代码）", '''def read_varint(buf, i):
    shift = 0; val = 0
    while True:
        b = buf[i]; i += 1
        val |= (b & 0x7f) << shift
        if not (b & 0x80): return val, i
        shift += 7

def parse(buf):
    i = 0; out = []
    while i < len(buf):
        key, i = read_varint(buf, i)
        field, wt = key >> 3, key & 7
        if wt == 0:
            v, i = read_varint(buf, i); out.append((field, v))
        elif wt == 2:
            ln, i = read_varint(buf, i); out.append((field, buf[i:i+ln])); i += ln
        elif wt == 1:
            out.append((field, buf[i:i+8])); i += 8
        elif wt == 5:
            out.append((field, buf[i:i+4])); i += 4
        else:
            raise ValueError("bad wire type")
    return out'''),
        P("解析出字段后，可以通过字段号 + 数据类型 + 样例值反推 <code>.proto</code> 结构；如果字段里有嵌套消息，会表现为一段“可继续按 TLV 解析”的字节串。工具如 blackboxprotobuf 能自动做这种猜测，但复杂嵌套仍要人工对照。"),
      ]),
      ("其他序列化：JSON、msgpack、自定义二进制", [
        P("JSON 最直观，但要注意字段可能被加密/签名；msgpack 与 CBOR 都是自描述二进制格式，有成熟解码库；自定义二进制常见“magic + 版本 + 长度 + 类型 + 负载 + 校验”的结构。"),
        P("读自定义协议的第一步永远是<strong>找边界</strong>：TCP 是字节流，没有消息边界。抓多个包看长度字段，通常能在包头找到 2/4 字节长度、或固定分隔符、或 opcode + 长度组合。"),
      ]),
      ("加密与压缩层", [
        P("如果负载高熵且长度规整，考虑：<strong>压缩</strong>（gzip/deflate/zstd，先尝试解压）、<strong>对称加密</strong>（AES-CBC/CTR/GCM、XXTEA、RC4）、<strong>自定义流加密</strong>（异或、滚动密钥）、<strong>编码</strong>（Base64、hex）。"),
        P("判断加密类型的方法：看头尾有没有 gzip 魔数 <code>1f 8b</code>，看包长度是否 16 字节对齐（AES 块），看同一明文重复请求的密文是否相同（ECB 或固定 IV），看是否有随机前缀（IV/nonce）。"),
        NOTE("不要对着密文硬猜算法。先定位客户端加密函数（见 NP05 与第九部 unidbg），从代码里拿算法、密钥与 IV，比黑盒分析可靠得多。"),
      ]),
      ("WebSocket 与 gRPC：长连接怎么读", [
        P("长连接和普通请求不同：一条 TCP 连接上持续传输多条消息，必须先看握手与帧格式。WebSocket 握手是 HTTP Upgrade，之后是二进制帧；gRPC 则建立在 HTTP/2 上，每个消息前有压缩标志与 4 字节长度。"),
        TBL(["协议", "识别特征", "解析要点"], [
          ["WebSocket", "Upgrade: websocket，后续帧首字节含 FIN/opcode", "opcode 区分文本/二进制/控制帧，客户端帧带掩码"],
          ["gRPC", "HTTP/2 + content-type: application/grpc", "路径即方法名，负载是长度前缀的 protobuf"],
          ["SSE", "content-type: text/event-stream", "按事件流切分，注意心跳与重连"],
          ["自定义长连接", "握手后有固定 magic/心跳包", "先找心跳与长度字段，再按 opcode 分发"],
        ]),
        P("WebSocket 帧在 Wireshark 中能自动解码；如果用了 permessage-deflate 压缩，先解压再读负载。gRPC 建议直接用 grpcurl 或 protobuf 解码工具配合 .proto 文件。"),
      ]),
      ("协议文档的输出格式", [
        P("协议分析的交付物应该是一份结构化文档：传输方式、连接建立、消息格式、字段表、加密方式、示例包。最好把每一层都标上“已验证/推测”。"),
        CODE("协议记录的推荐结构（YAML 片段）", '''transport: tcp
framing: "4-byte big-endian length"
header:
  magic: "0x4150"
  version: uint8
  opcode: uint16
payload: protobuf
  fields:
    1: {name: uid, type: uint64}
    2: {name: ts, type: uint64}
    3: {name: sign, type: bytes}
encryption: "AES-128-CBC, key from native libsign.so"
'''),
        FLOW("np04_proto", "从字节流到协议文档的分析顺序", "分层 → 分帧 → 解头 → 解体 → 找加密 → 写文档", [
          "确定传输层与是否加密",
          "根据抓包推断消息边界与长度字段",
          "解析包头字段与类型",
          "识别负载序列化格式并还原字段",
          "定位加密/签名/压缩层",
          "整理协议文档与示例包",
        ]),
      ]),
    ],
    ["HTTP/2 帧头的 9 个字节分别是什么？", "protobuf 的 wire type 0/1/2/5 分别表示什么？", "TCP 自定义协议怎么找消息边界？", "怎么判断密文可能用了块加密还是流加密？", "一份完整的协议文档应包含哪些层？"],
    "协议分析就是分层拆：先确定边界，再读头部，再解负载，最后处理加密。把每层都写成可验证的字段表，才算真正读懂。")

add("np05-replay.html", "NP05", "请求重放与伪造", "拿到结构只是第一步，能稳定构造请求才是闭环",
    "协议分析的最终验收，是能用自己的程序构造出被服务端接受的请求。这需要同时处理请求结构、签名参数、会话状态与时间戳，并用真实响应验证。",
    "<p>抓包重放看起来简单，实际一定会遇到：签名不对、时间戳过期、nonce 重复、Cookie 失效、风控拦截。把这些问题一个个拆开，才是完整的协议工程能力。</p>",
    [
      ("请求重放的三个要素", [
        TBL(["要素", "内容", "处理难点"], [
          ["请求结构", "URL、方法、头、体、编码", "Content-Type、字段顺序、压缩"],
          ["签名认证", "sign、token、HMAC、设备信息", "需要复现生成算法"],
          ["会话状态", "Cookie、token、设备指纹", "过期与刷新、绑定设备"],
        ]),
        P("先分别验证三件事：服务端是否正确解析你的请求、签名是否校验通过、会话是否有效。不要一次性改所有东西，否则报错无法归因。"),
      ]),
      ("从抓包到代码化请求", [
        P("最省事的第一步是导出请求：用抓包工具导出 HAR 或生成 curl，然后用代码（Python requests/httpx）复刻。确认这条请求在不改任何参数的情况下能成功。"),
        CODE("把 curl 转成 Python 的最小结构（示意）", '''import requests
headers = {
    "User-Agent": "...",
    "Content-Type": "application/json",
    "sign": "<先保持原值>",
}
r = requests.post("https://api.example.com/login", headers=headers, data=body, timeout=10)
print(r.status_code, r.text[:200])'''),
        P("重放原请求成功，说明网络、cookie 与签名时间窗都还可接受，接下来再做单变量修改：改一个普通字段看是否通过，改签名字段看是否报签名错误。"),
      ]),
      ("签名复现与时间/随机数", [
        P("复现签名时，最容易出错的不是算法而是参数：参数字典序、空值是否参与、时间戳是秒还是毫秒、随机串长度与字符集。把签名函数的中间串打印出来，与抓包参数逐个对照。"),
        UL([
          "时间戳：确认单位、时区、服务端允许偏差（如 ±5 分钟）。",
          "nonce/随机数：有些服务端会缓存并拒绝重复 nonce，需要每请求生成新的并参与签名。",
          "参数编码：URL encode 的字符集与大小写（%2F vs %2f），JSON 是否带空格。",
          "会话 token：可能也参与签名或放在固定 header。",
        ]),
        NOTE("如果服务端返回“签名错误”但参数都对，检查<strong>参与签名的字段集合</strong>：有些字段在请求里出现但签名时被排除，或者签名时包含隐藏字段（版本号、渠道、设备 ID）。"),
      ]),
      ("会话管理与令牌刷新", [
        P("登录接口一般返回 token/refreshToken，后续请求带 <code>Authorization</code> 或 Cookie。写脚本时把会话状态独立管理：cookie jar、token 过期时间、刷新逻辑。"),
        P("遇到 401/403 时，先判断是令牌失效、签名不对还是风控拦截：看响应体里的错误码、看是否带出验证码或风控挑战。不要把风控拦截当成登录失败反复重试，容易触发更强的限制。"),
      ]),
      ("并发、限速与稳定性", [
        P("工程化调用需要遵守合理频率：控制 QPS、指数退避、失败重试上限、连接复用。高并发更容易触发风控，也更可能把测试账号封掉。"),
        TBL(["问题", "现象", "处理"], [
          ["限流", "429 或自定义错误码", "降低频率，读取 Retry-After"],
          ["风控挑战", "返回验证码/滑块页面", "暂停并评估是否需要人工"],
          ["连接复用异常", "偶发超时/H2 流错误", "重连退避，检查客户端配置"],
          ["签名过期", "时间戳误差累积", "每次请求重新取时间"],
        ]),
      ]),
      ("把流程封装成可测试的脚本", [
        P("把请求构造、签名、会话管理、重试策略拆成模块，每个模块有单元测试。签名函数要准备至少 20 组真机/抓包样本做回归，改任何字符拼接规则都能立刻发现。"),
        FLOW("np05_replay", "从抓包到可接受请求的闭环", "导出请求 → 原样重放 → 单变量验证 → 复现签名 → 会话与限速 → 回归", [
          "导出原始请求并在代码里原样重放成功",
          "逐字段修改，确认签名与必填规则",
          "复现签名算法并用样本集验证",
          "加入会话管理、时间戳与随机数",
          "加入限速、重试与日志",
          "对拍服务端响应，整理接口文档",
        ]),
      ]),
      ("验证与合规边界", [
        P("请求伪造的验证应该只在自己的账号、自有服务或明确授权的靶场上进行。不要对第三方生产服务做批量请求、绕过风控或绕过付费；这类行为可能违反服务条款甚至法律。"),
        P("研究性的协议分析报告应描述结构与算法，不提供可直接滥用的批量工具；把域名、账号、密钥做脱敏。"),
      ]),
    ],
    ["请求重放需要同时处理哪三个要素？", "为什么第一步要先原样重放原请求？", "签名“参数都对但报错”还可能是什么原因？", "401/403 时怎么区分令牌失效与风控拦截？", "工程化请求需要哪些限速与重试策略？"],
    "重放不是复制请求，而是把请求结构、签名、会话三件事都工程化。先用原请求建立基线，再逐项替换成自己算的值，最后用样本回归保证稳定。")

add("np06-captcha-fp.html", "NP06", "验证码、滑块与设备指纹", "风控的第二道门：你不仅要算对签名，还要证明“你是正常设备”",
    "当请求越来越像真人，风控就会转向验证码、滑块轨迹和设备指纹。它们检查的不只是参数，还有设备环境的一致性、行为序列与风险评分。",
    "<p>风控的世界观是：别只看他说了什么，还要看他怎么做的、从什么环境来的。签名可以算出来，但设备指纹、滑动轨迹、点击节奏很难伪装得完美。</p>",
    [
      ("验证码的类型与技术栈", [
        TBL(["类型", "交互", "分析关注点"], [
          ["图形验证码", "输入字符/算数/点选", "图片生成与校验接口，是否可复用 token"],
          ["短信/邮箱验证码", "收码填入", "发送频率限制、绑定会话"],
          ["滑块验证", "拖动拼图/轨迹校验", "加密的轨迹参数、设备信息、时间序列"],
          ["行为验证码", "点按/旋转/无感", "前端 JS 或 native 生成的风险参数"],
          ["无感风控", "无交互", "设备指纹 + 网络 + 行为评分"],
        ]),
      ]),
      ("滑块：参数与轨迹", [
        P("滑块验证通常包含两步：先请求验证码图片与 token，再提交滑动距离、耗时、轨迹（有时加密）与设备参数。服务端或风控 SDK 会校验轨迹是否像人、耗时是否合理、token 是否匹配。"),
        P("分析滑块的重点不是“拖到正确位置”，而是理解它提交了哪些参数：在客户端定位参数组装函数（Java/native/JS），打印轨迹数组、时间戳、陀螺仪/触摸采样（如果有），再判断哪些是风控参数。"),
        CODE("观察滑块提交参数的日志字段（示意）", '''{
  "captcha_id": "...",
  "distance": 128,
  "duration_ms": 842,
  "track": [[0,0],[1,2],[3,9],...],
  "env": {"ua": "...", "fingerprint": "..."},
  "sign": "..."
}'''),
      ]),
      ("设备指纹的构成", [
        P("设备指纹是风控 SDK 综合一堆信号算出的稳定标识或风险分。常见信号："),
        UL([
          "**硬件/系统**：品牌、型号、指纹、Android 版本、ABI、屏幕分辨率、语言与时区。",
          "**标识符**：Android ID、OAID、IMEI（受限）、序列号、MAC、广告 ID。",
          "**应用信息**：包名、版本、签名证书哈希、安装来源、安装时间。",
          "**运行环境**：root/越狱、模拟器、多开、Hook 框架、代理/VPN、调试器。",
          "**传感器/存储/电池**：传感器列表、可用存储、电池状态、网络类型。",
          "**行为特征**：操作节奏、触摸采样、页面停留、接口调用序列。",
        ]),
        P("指纹通常会经过 SDK 的 native 算法或加密后随请求上报，看到的是 <code>fp</code>、<code>deviceId</code>、<code>token</code> 一类字段。"),
      ]),
      ("指纹一致性与“像真机”", [
        P("风控最敏感的是<strong>不一致</strong>：比如 Android 版本 14 却报了旧型号、ABI 是 arm64 但 CPU 信息是 x86、时区中国但语言只有 en-US、传感器列表为空、屏幕分辨率异常。"),
        TBL(["不一致点", "风险信号"], [
          ["设备型号与系统版本不匹配", "改机/模拟器"],
          ["OAID/Android ID 格式非法或为空", "伪造设备"],
          ["Root/多开/代理同时出现", "高风险环境"],
          ["时间戳与网络时间偏差大", "重放/脚本请求"],
          ["滑动轨迹过于平滑、耗时过短或恒定", "自动化"],
        ]),
        NOTE("分析设备指纹时，先在真机上把一个正常用户会产生的字段全集记录下来，再看风控 SDK 到底取了哪些；不要一上来就靠猜字段补值。"),
      ]),
      ("风控 SDK 的交互", [
        P("很多风控不是 App 自己做的，而是 SDK 在后台采集与上报：初始化时收集环境、运行中监测 Hook/代理/传感器，最后把加密数据交给业务接口。分析时先找出 SDK 的入口与上报接口，再决定是模拟它的输出还是理解它的采集逻辑。"),
        P("更深入的内容见第九部 U05 的 unidbg 模拟与真机对拍，以及第十六部关于检测与隐藏的章节。"),
      ]),
      ("验证与测试方法", [
        P("验证风控参数是否正确，最终看服务端是否接受请求，而不是看客户端有没有报错。建议准备一张测试矩阵：设备指纹固定、时间固定、轨迹固定，每次只改一个变量，观察服务端响应与风控挑战是否出现。"),
        FLOW("np06_verify", "验证码与设备指纹的测试矩阵", "固定基线 → 单变量改动 → 观察服务端 → 记录触发条件", [
          "在真机记录一份完整的正常请求基线",
          "固定设备指纹与会话，重放请求",
          "分别改变时间、轨迹、环境字段",
          "记录哪些改动触发验证码或拒绝",
          "整理风控字段依赖与阈值线索",
          "只在自己的测试账号上验证",
        ]),
      ]),
      ("合规边界", [
        P("验证码与设备指纹的绕过在真实场景中常被用于批量注册、刷单、抢购等灰产。技术研究应限定在自有系统、授权渗透测试或反欺诈评估：目标应是理解风控、改进检测与保护用户，而不是生成绕过工具。"),
        P("若在企业从事风控岗位，建议将本章的方法转化为内部测试用例与规则加固清单，并保留测试授权与脱敏数据。"),
      ]),
    ],
    ["验证码与滑块通常包含哪些风控参数？", "设备指纹由哪几类信号组成？", "为什么风控最看重“不一致”？", "怎么设计设备指纹的测试矩阵？", "研究风控绕过时应遵守哪些合规边界？"],
    "风控校验的是“环境 + 行为 + 一致性”。分析它不是为了伪造得更像，而是理解它如何识别异常，从而在授权范围内做测试与加固。")

# ───────────────────────── 第十五部 游戏与跨平台逆向 ─────────────────────────

add("gc01-il2cpp.html", "GC01", "Unity 与 IL2CPP 的结构", "C# 变成 C++ 再变成 so，游戏逻辑到底去了哪里",
    "Unity 有 Mono 与 IL2CPP 两种脚本后端。IL2CPP 把 C# 代码转成 C++ 再编译为 native 代码，这让反编译 dex 完全看不到游戏逻辑，但元数据与函数名仍然保留在特定文件里。",
    "<p>用 jadx 打开 Unity 游戏，看到的只是启动壳，真正的类和方法都在 <code>libil2cpp.so</code> 与 <code>global-metadata.dat</code> 里。理解这套转换链，才知道该拿哪个文件、用什么工具。</p>",
    [
      ("Unity 的两种脚本后端", [
        TBL(["后端", "编译路径", "逆向入口"], [
          ["Mono", "C# → .NET 程序集 → JIT/AOT", "Assembly-CSharp.dll、libmono"],
          ["IL2CPP", "C# → IL → C++ → native so", "libil2cpp.so + global-metadata.dat"],
        ]),
        P("Mono 后端能看到 DLL，用 dnSpy/ILSpy 很轻松；IL2CPP 把逻辑都变成机器码，因此游戏厂商更偏爱它，也让逆向需要专门的 dump 工具。"),
      ]),
      ("IL2CPP 的转换链", [
        FLOW("gc01_chain", "C# 到 IL2CPP so 的转换流程", "C# → IL → C++ → native 编译 → 运行时 + 元数据", [
          "开发者编写 C# 脚本并打包为 Assembly-CSharp 等程序集",
          "Unity 后端把 IL 转成 C++ 源码（il2cpp 转换器）",
          "NDK 把 C++ 编译成 libil2cpp.so",
          "元数据被序列化为 global-metadata.dat",
          "运行时 libil2cpp.so 通过元数据解析类、方法、字段",
          "游戏启动时加载两文件并初始化运行时",
        ]),
        P("关键点是：<strong>函数名以字符串形式保存在 metadata 里</strong>，但机器码在 so 里。Il2CppDumper 把两者对上，就恢复了符号。"),
      ]),
      ("文件布局与版本", [
        P("一份 IL2CPP 的 Android 包通常包含：<code>lib/arm64-v8a/libil2cpp.so</code>、<code>assets/bin/Data/Managed/Resources/global-metadata.dat</code>（路径随 Unity 版本变化）、<code>libunity.so</code>、若干资源包与配置。"),
        P("<code>global-metadata.dat</code> 开头的 4 字节魔数是 <code>AF 1B B1 FA</code>，接下来的 4 字节是版本号。不同 Unity 版本对应不同 metadata 版本，解析器必须匹配，否则会读出乱码或报错。"),
        CODE("确认 metadata 版本（Python 示例）", '''with open("global-metadata.dat", "rb") as f:
    magic = f.read(4)
    version = int.from_bytes(f.read(4), "little")
print("magic=" + magic.hex(), "version=" + str(version))'''),
      ]),
      ("元数据里有什么", [
        P("metadata 包含 IL2CPP 运行时需要的全部描述信息：字符串表、类型定义、方法定义、字段定义、参数、泛型实例、元数据用法等。工具会把它解析成类图与函数地址表。"),
        TBL(["结构", "内容", "逆向价值"], [
          ["String Table", "类名、方法名、字段名、字符串字面量", "定位业务逻辑的入口线索"],
          ["Type Definitions", "类/结构/枚举的继承与字段", "还原对象布局"],
          ["Method Definitions", "方法名、参数、RVA 偏移", "在 so 中定位函数"],
          ["Field Definitions", "字段类型与偏移", "内存读写对象属性"],
          ["Images", "程序集清单", "区分 Assembly-CSharp 与系统库"],
        ]),
      ]),
      ("运行时对象模型", [
        P("IL2CPP 的所有对象继承自 <code>Il2CppObject</code>：头部有 <code>klass</code> 指针和 <code>monitor</code>，后面是字段数据。每个类的元数据由 <code>Il2CppClass</code> 描述，包含父类、字段、方法、接口、静态字段等。"),
        CODE("IL2CPP 对象的典型布局（版本相关，示意）", '''struct Il2CppObject {
    Il2CppClass *klass;
    void *monitor;
    // 后面跟着对象字段
};

struct Il2CppClass {
    const Il2CppImage *image;
    void *gc_desc;
    const char *name;
    const char *namespaze;
    Il2CppClass *parent;
    void *fields;      // FieldInfo 数组
    void *methods;     // MethodInfo 数组
    // ...
};'''),
        P("知道对象布局后，就可以从对象指针读字段、从 <code>klass->name</code> 确认类型，这在 Frida 动态分析里非常有用。"),
      ]),
      ("方法地址与调用约定", [
        P("IL2CPP 方法在 dump 中以 RVA（相对虚拟地址）给出，运行时地址 = <code>libil2cpp.so</code> 基址 + RVA。实例方法的第一个参数是 <code>this</code> 指针，静态方法没有；结构体按值传参时会走额外指针（C++ ABI）。"),
        P("当方法被内联或泛型实例化时，dump 的 RVA 可能指向共享桩或找不到独立函数，遇到这种情况需要在调用点或相邻函数附近确认。"),
      ]),
      ("怎么识别一个 Unity IL2CPP 应用", [
        P("快速识别信号：APK 里有 <code>libunity.so</code>、<code>libil2cpp.so</code>、<code>assets/bin/Data</code>；jadx 里业务类很少，MainActivity 继承自 UnityPlayerActivity；<code>global-metadata.dat</code> 开头是 <code>af 1b b1 fa</code>。"),
        P("确认后先查是否加固（如果 libil2cpp.so 或 metadata 被隐藏/加密，需要先脱壳），再确认 metadata 版本，最后才开始 dump。顺序错了会浪费时间。"),
      ]),
    ],
    ["Unity 的 Mono 与 IL2CPP 后端有什么区别？", "global-metadata.dat 的魔数与版本号有什么作用？", "IL2CPP 元数据里包含哪几类定义？", "Il2CppObject 的前两个字段是什么？", "怎样快速识别一个 Unity IL2CPP 应用？"],
    "IL2CPP 逆向的两个核心文件是 so 和 metadata：so 提供机器码，metadata 提供符号与结构。先确认版本、再确认是否加固，然后用工具把两者对上。")

add("gc02-dump.html", "GC02", "Il2CppDumper 与 Frida 动态 dump", "把元数据与 so 对上号，拿到类、方法和字段",
    "拿到 libil2cpp.so 与 global-metadata.dat 后，第一步是解析元数据并匹配函数地址；新版或有保护的游戏还可能需要在运行时动态 dump。Frida 的 il2cpp 桥接 API 让挂钩方法变得简单。",
    "<p>静态 dump 是基础，但游戏常做加固或版本魔改，静态工具可能报错。动态 dump 在运行时读取内存里的 metadata 与类结构，再配合 Frida 的 il2cpp API 直接找方法、挂钩子。</p>",
    [
      ("Il2CppDumper 怎么工作", [
        P("Il2CppDumper 解析 metadata 得到所有类型定义和方法名，再解析 ELF 的符号与代码段，通过方法名或初始化函数把每个方法地址对应到 RVA，最终输出 <code>dump.cs</code> 与符号脚本。"),
        TBL(["输出", "内容", "用途"], [
          ["dump.cs", "类、字段、方法（带 RVA 注释）", "搜索目标逻辑"],
          ["il2cpp-functions.h", "函数名到地址的映射", "IDA/脚本使用"],
          ["script.json", "IDA/Ghidra 符号导入脚本", "给反编译器命名"],
          ["stringliteral.json", "字符串字面量与地址", "定位接口/提示语"],
        ]),
      ]),
      ("常见版本与报错", [
        P("不同 Unity 版本的 metadata 版本不同。Il2CppDumper 支持到较新版本，但遇到未知版本或魔改 metadata 会报解析失败。此时可以尝试更新工具、使用社区分支，或转动态 dump。"),
        P("常见错误还有：so 被 strip 无法匹配符号、metadata 被加密（开头不是 <code>af 1b b1 fa</code>）、split APK 缺文件。逐项确认文件完整性与来源。"),
      ]),
      ("静态 dump 的目标定位", [
        P("在 <code>dump.cs</code> 里直接搜业务关键词：<code>HP</code>、<code>Coin</code>、<code>Gold</code>、<code>Damage</code>、<code>Attack</code>、<code>Level</code>、<code>Player</code>、<code>Enemy</code>、<code>Login</code>、<code>Encrypt</code>。也可以按命名空间过滤 Assembly-CSharp 下的业务类。"),
        P("找到方法后记下 RVA、参数列表与所在类；找到字段后记下字段偏移与类型。对象字段布局可以在 <code>Il2CppClass</code> 里动态读，不必完全依赖静态计算。"),
      ]),
      ("动态 dump 与运行时 API", [
        P("Frida 可以加载社区的 il2cpp 辅助脚本或自己调 <code>il2cpp_*</code> 导出函数：<code>il2cpp_domain_get</code>、<code>il2cpp_domain_get_assemblies</code>、<code>il2cpp_class_from_name</code>、<code>il2cpp_class_get_method_from_name</code>、<code>il2cpp_resolve_icall</code>。这些函数能在运行时拿到类与方法的真实指针，绕过 RVA 偏移计算。"),
        CODE("用 Frida 调 il2cpp 导出函数查找方法指针的骨架", '''function findMethod(moduleName, namespace, className, methodName, argc) {
  var exp = Module.findExportByName("libil2cpp.so", "il2cpp_class_from_name");
  var domainGet = new NativeFunction(Module.findExportByName("libil2cpp.so", "il2cpp_domain_get"), "pointer", []);
  var assemblyGet = new NativeFunction(Module.findExportByName("libil2cpp.so", "il2cpp_domain_get_assemblies"), "pointer", ["pointer", "pointer"]);
  // 需要结合 il2cpp_image_get_class_count / il2cpp_image_get_class 遍历
  // 简化示例：直接按 dump.cs 的 RVA 挂钩往往更省事
  return null;
}'''),
        NOTE("不同 Unity 版本的 il2cpp 导出函数名与签名略有差异，先 <code>Module.enumerateExports</code> 看实际符号再调用。"),
      ]),
      ("按 RVA 挂钩与 NativeFunction 调用", [
        P("最通用的方式是按 RVA 挂钩；需要主动调用方法时用 <code>NativeFunction(address, returnType, argTypes)</code>，按 IL2CPP 的 C++ ABI 传参。"),
        CODE("挂钩与主动调用两个方法", '''var base = Module.findBaseAddress("libil2cpp.so");
Interceptor.attach(base.add(0x123456), {
  onEnter(args) { console.log("this=" + args[0]); },
  onLeave(ret) { console.log("ret=" + ret); }
});

var fn = new NativeFunction(base.add(0x234567), "int", ["pointer", "int"]);
console.log("call result=" + fn(objPtr, 100));'''),
        P("结构体返回值与浮点参数要特别小心：ARM64 下 float/double 在 <code>v0–v7</code>，大结构体可能通过 x8 返回。遇到结果不对时先打印 <code>this.context.v0</code> 与 <code>x8</code> 验证。"),
      ]),
      ("找对象与读字段", [
        P("想在游戏里改一个数值，通常要先拿到对象实例。可以 hook 构造函数或 getter，打印 <code>this</code> 指针；拿到指针后，再按 dump.cs 中的字段偏移读内存。"),
        P("字段偏移在 dump 中通常是相对对象数据区（跳过 <code>Il2CppObject</code> 头）的偏移，实际地址为 <code>this + header + offset</code>。更稳妥的方法是用 il2cpp API 的 <code>il2cpp_field_get_offset</code> 动态获取偏移。"),
      ]),
      ("版本适配与排错", [
        P("IL2CPP 逆向最常见的坑："),
        TBL(["现象", "原因", "处理"], [
          ["dump 出来的函数地址为 0", "方法被内联或泛型共享", "找调用点或运行时 API"],
          ["Frida hook 不生效", "模块还没加载或基址不对", "等 libil2cpp 加载后再 hook"],
          ["改字段后 UI 不变", "UI 读的是另一份缓存/服务器值", "找 setter 或更新逻辑"],
          ["字符串搜不到", "字符串在 metadata 里，不在 so 里", "用 stringliteral.json"],
        ]),
      ]),
    ],
    ["Il2CppDumper 输出的文件各有什么用？", "metadata 被加密时有什么表现？", "Frida 调 il2cpp 导出函数有哪些常用 API？", "按 RVA 挂钩后如何主动调用方法？", "改字段后 UI 不变可能是什么原因？"],
    "静态 dump 给地图，动态 API 给指针。先用 dump.cs 找到目标，再用 RVA 或 il2cpp API 挂钩与读字段，最后在游戏逻辑里验证效果。")

add("gc03-lua.html", "GC03", "Lua 引擎与脚本 dump / hook", "游戏逻辑藏在 Lua 里时，从哪找到脚本、怎么改逻辑",
    "大量手游采用“C#/C++ 框架 + Lua 业务”的组合（xLua、tolua、slua）。业务逻辑在 Lua 字节码或加密脚本中，分析需要定位 Lua 版本、找到脚本加载入口、dump 脚本并 hook Lua 函数。",
    "<p>如果 dump 出来的 C# 或 native 代码只有框架、看不到具体玩法，八成逻辑在 Lua 里。Lua 脚本可能明文、可能是字节码、也可能加密后放在资源包或远端下载。</p>",
    [
      ("Lua 在手游里的位置", [
        P("常见组合：Unity（C#）或 Cocos/自研引擎 + Lua 脚本。Lua 负责 UI、战斗、任务、配置等业务；框架提供 Lua 虚拟机与 C#/C++ 绑定。"),
        TBL(["引擎/框架", "特点", "入口线索"], [
          ["xLua", "Unity 最常用，C# 调 Lua", "LuaEnv、LuaTable、LuaFunction、xlua 命名"],
          ["tolua / tolua#", "较早方案，wrap 生成 C# 绑定", "tolua 命名、LuaState"],
          ["slua", "C# 与 Lua 双向绑定", "Slua 命名"],
          ["Cocos2d-x Lua", "原生 C++ 引擎 + Lua", "libluajit/libcocos2dlua 等 so"],
          ["自研 Lua 引擎", "魔改字节码或接口", "导出符号可能被 strip"],
        ]),
      ]),
      ("Lua 虚拟机基础", [
        P("Lua 是栈式虚拟机：核心对象 <code>lua_State</code> 保存调用栈与上下文，函数原型 <code>Proto</code> 保存字节码、常量、调试信息，值类型用 <code>TValue</code> 表示（数字、字符串、表、函数等）。不同版本（5.1/5.3/5.4/LuaJIT）的字节码与结构不同。"),
        P("分析 Lua 脚本时，先确定版本：搜 <code>LUA_VERSION</code>、<code>lua 5.1</code> 字符串，或看 Lua 文件头（编译字节码通常是 <code>\\x1bLua</code> 或 <code>\\x1bLJ</code>）。"),
      ]),
      ("找到脚本：明文、加密与加载点", [
        P("脚本来源常见三类："),
        OL([
          "**明文 .lua**：放在 assets、StreamingAssets、资源包内，解包后可直接读。",
          "**Lua 字节码 .luac/.bytes**：需先识别版本再用对应 luac 反编译（如 unluac、luadec）。",
          "**加密脚本**：头部被异或/XXTEA/AES 加密，运行时解密后交给 Lua 引擎加载。",
        ]),
        P("定位加载点的通用办法是 hook Lua C API：<code>luaL_loadbuffer</code>、<code>luaL_loadbufferx</code>、<code>luaL_loadstring</code>、<code>lua_load</code>。在参数里拿到脚本缓冲区与长度，打印或 dump 出来。"),
        CODE("Frida hook luaL_loadbuffer 抓脚本（示意）", '''var addr = Module.findExportByName(null, "luaL_loadbuffer");
if (addr) {
  Interceptor.attach(addr, {
    onEnter(args) {
      this.buf = args[1];
      this.len = args[2].toInt32();
      this.name = args[3].isNull() ? "" : args[3].readUtf8String();
    },
    onLeave(ret) {
      console.log("loadbuffer name=" + this.name + " len=" + this.len + " ret=" + ret);
      // 可选：把 this.buf 的 this.len 字节 dump 到文件
    }
  });
}'''),
        P("注意：<code>luaL_loadbuffer</code> 可能被静态链接或改名，若找不到符号，可以先 hook JNI/<code>fopen</code> 找脚本读取路径，或在 so 里搜 <code>luaL_loadbuffer</code> 字符串与引用定位函数。"),
      ]),
      ("dump 与反编译 Lua 字节码", [
        P("抓到脚本后先判断是不是标准字节码（看头 <code>\\x1bLua</code> 与版本字节）。标准 Lua 5.1–5.4 字节码可以用 unluac/luadec/Chunkspy 等工具反编译；LuaJIT 字节码需要 LuaJITDecomp 一类工具，且还原度有限。"),
        P("如果是魔改字节码（厂商改 opcode 顺序或插入保护），需要定位解释器，把 opcode 映射还原出来；这相当于小型 VMP 分析。"),
      ]),
      ("hook Lua 函数", [
        P("在运行时改 Lua 逻辑有多种方式："),
        UL([
          "<strong>hook C API</strong>：如 <code>lua_pcall</code>、<code>lua_call</code>，在调用前后打印函数与参数。",
          "<strong>在 Lua 状态里找全局函数</strong>：通过 <code>lua_getglobal</code> 拿到函数对象，替换 C 闭包或重写函数体。",
          "<strong>注入脚本</strong>：让程序执行一段自己的 Lua 代码，打印表或覆盖函数。",
          "<strong>字符串与常量</strong>：在 <code>TValue</code> 或常量表里搜索敏感字符串（接口、密钥、活动），定位脚本位置。",
        ]),
      ]),
      ("配置与业务数据", [
        P("脚本之外，Lua 游戏还有大量配置表（JSON、CSV、自定义二进制、加密包），通常放在 <code>StreamingAssets</code> 或资源包中。配置表能帮你理解数值、物品 ID 与业务流程，分析脚本时配合对照效率更高。"),
      ]),
      ("排错与兼容", [
        P("Lua 分析的常见坑：脚本被拆成多个包、运行时合并；Lua 版本与反编译工具不匹配；脚本经过混淆（变量名短、控制流奇怪）；LuaJIT 与标准 Lua 混淆。"),
        FLOW("gc03_lua", "Lua 脚本从定位到 hook 的流程", "识别引擎 → 找加载点 → dump 脚本 → 判断格式 → 反编译/hook", [
          "确认引擎与 Lua 版本、框架类型",
          "hook luaL_loadbuffer / lua_load 抓脚本",
          "判断明文、标准字节码还是加密/魔改",
          "标准字节码用对应工具反编译",
          "关键函数在运行时 hook 或替换",
          "结合配置表验证业务逻辑",
        ]),
        NOTE("优先 hook 加载入口而不是在磁盘里找脚本：磁盘里可能是加密体，内存里交给引擎的通常已经是可执行字节码。"),
      ]),
    ],
    ["xLua、tolua、slua 分别是什么？", "Lua 脚本常见的三种存在形式是什么？", "hook luaL_loadbuffer 能拿到哪两个关键参数？", "如何判断脚本是标准字节码还是魔改字节码？", "为什么优先在加载入口 dump 而不是在磁盘找脚本？"],
    "Lua 游戏逆向的顺序是：先认引擎与版本，再钩加载函数抓脚本，标准字节码直接反编译，魔改或加密再回到解释器分析。")

add("gc04-unity-protect.html", "GC04", "Unity 加固、热更 DLL 与反作弊", "游戏厂商给 Unity 加的保护，以及怎么一层层拆",
    "Unity 游戏的保护通常叠三层：安装包加固（壳）、IL2CPP/metadata 保护、运行时反作弊。热更 DLL 与脚本还带来额外的攻击面。分析前先分层，别把壳的问题和 IL2CPP 的问题混在一起。",
    "<p>一个加固的 Unity 游戏启动闪退，原因可能在壳、在 metadata 解密、在反调试，也可能在热更校验。正确的方法是先确认壳是否解开，再确认 metadata 是否明文，最后才做 IL2CPP 分析。</p>",
    [
      ("Unity 游戏常见的保护层", [
        TBL(["层次", "保护方式", "表现"], [
          ["安装包层", "整体加固（如商业壳）、SO 加固", "dex 被加密、libil2cpp 被藏或被加壳"],
          ["元数据层", "global-metadata.dat 加密/混淆", "文件头不是 af 1b b1 fa，dump 工具失败"],
          ["代码层", "IL2CPP 符号裁剪、方法内联、VMP 化", "函数找不到或反编译困难"],
          ["热更新层", "DLL/脚本加密、签名校验", "Assembly-CSharp.dll 被加密，Lua 加密"],
          ["运行时层", "反调试、反注入、完整性校验、服务器校验", "挂 Frida 即退出，改数值无效"],
        ]),
      ]),
      ("第一步：先处理安装包壳", [
        P("先看 APK 是否加固：Manifest 的 Application 是否被替换、<code>libil2cpp.so</code> 是否直接可见、<code>classes.dex</code> 是否被抽取。如果是加固包，先用第六部的壳脱壳方法拿到内存中的 libil2cpp.so 与 metadata。"),
        P("注意：有些 Unity 加固只在启动时解密 libil2cpp，运行期文件被重映射为匿名可执行段，需要从内存 dump 并按 ELF 执行视图重建（见 D06）。"),
      ]),
      ("Metadata 保护与还原", [
        P("有些方案只加密 <code>global-metadata.dat</code>，运行时解密到内存再传给 IL2CPP。可以从两个地方拿明文："),
        OL([
          "hook 文件读取函数（<code>open/read/mmap</code>）找到 metadata 的读取路径，确认它什么时候被解密、写到哪块内存。",
          "在 IL2CPP 初始化之前，搜索内存中的 <code>af 1b b1 fa</code> 魔数，dump 出完整 metadata。",
          "如果 metadata 被分块或头部被改，找到解密函数并直接调用它。",
          "拿到明文后重新确认版本号，再走 Il2CppDumper。",
        ]),
      ]),
      ("热更 DLL 与脚本", [
        P("Mono 后端的游戏常把 <code>Assembly-CSharp.dll</code> 作为热更资源下发；IL2CPP 后端不能直接热更 C# 逻辑，于是大量游戏转向 HybridCLR、xLua 等方案。"),
        TBL(["方案", "文件/入口", "分析手段"], [
          ["Mono 热更 DLL", "Assembly-CSharp.dll 或自定义 dll", "dnSpy/ILSpy 反编译，找加载路径"],
          ["HybridCLR", "补充元数据 + 热更 dll", "看 HybridCLR 加载入口与元数据注册"],
          ["xLua / Lua", "lua 脚本或字节码", "hook luaL_loadbuffer 抓脚本（见 GC03）"],
          ["资源包", "AssetBundle / 配置表", "用 AssetStudio 解包，看脚本与配置"],
        ]),
        P("热更 DLL 即使加密，也通常在加载前被解密成内存中的 PE 镜像，可以在加载函数处 dump 出来。"),
      ]),
      ("运行时反作弊与检测", [
        P("竞技类手游的反作弊通常比普通 App 更重："),
        UL([
          "**完整性校验**：启动与运行期校验 so/metadata/资源哈希，篡改即闪退或上报。",
          "**反调试/反注入**：ptrace、/proc/self/status、扫描 Frida/Xposed、检测内存断点与 Hook 跳转。",
          "**内存保护**：关键数值加密存储或双份校验（例如血量真实值在别处），改一个地址 UI 变但逻辑不变。",
          "**异常检测**：对关键函数做返回地址校验、调用栈检查，必要时触发异常进入保护逻辑。",
          "**服务器校验**：伤害、金币、冷却等核心数值由服务器计算，客户端修改无效。",
        ]),
        P("看到“改了数值但没用”时先判断是客户端内存保护，还是服务器权威。后者在客户端做任何修改都不会生效。"),
      ]),
      ("对抗顺序与边界", [
        P("推荐顺序：壳 → metadata → 静态 dump 定位 → 动态验证。先验证最薄弱的链路：找只读数值（如面板攻击力）用 Frida 读 getter，如果能读出来说明符号与挂钩都没问题，再往服务端方向看。"),
        FLOW("gc04_order", "Unity 加固游戏的分析顺序", "脱壳 → 还原 metadata → dump 定位 → 动态验证 → 判断服务端校验", [
          "检查 Manifest、libil2cpp.so 与 metadata 是否被保护",
          "按壳方案脱壳或在内存 dump so/metadata",
          "确认 metadata 版本并运行 Il2CppDumper",
          "在 dump.cs 定位角色/战斗/网络类",
          "Frida 验证 getter 与字段读取",
          "分析是否服务器权威与反作弊触发点",
        ]),
        P("所有分析限定在自有或授权样本，重点用于了解保护机制、加固方案与反作弊评估；不要用于线上游戏的作弊与破坏公平性。"),
      ]),
      ("给加固方的建议", [
        P("从防守角度看，单靠客户端隐藏或静态加密价值有限，真正有效的是：服务器权威、关键路径完整性校验、多检测点组合与版本快速适配，以及异常行为上报。"),
        P("不要把安全性寄托在“函数名藏起来”上；IL2CPP 符号本质上会在 metadata 暴露。把核心逻辑放服务端，或对关键数值做多份校验与加密存储，才是性价比更高的方案。"),
      ]),
    ],
    ["Unity 游戏的保护通常分哪几层？", "Metadata 被加密时可以从哪两个地方拿明文？", "Mono 热更与 IL2CPP 热更分别有哪些方案？", "改了数值但 UI/战斗没变化，可能是哪些原因？", "为什么说客户端隐藏不能替代服务器权威？"],
    "分析加固 Unity 游戏要按层拆：先脱壳，再看 metadata，再 dump 与动态验证，最后确认是不是服务器说了算。别把不同层的问题混在一起排查。")

add("gc05-crossplat.html", "GC05", "Flutter、React Native 与 WebView 跨平台逆向", "当业务不在 Java 也不在 native 常规位置",
    "跨平台框架把业务代码放进了各自的运行时：Flutter 用 Dart AOT 的 libapp.so，React Native 用 JS bundle（可能 Hermes 字节码），WebView 用 H5 与 JS Bridge。分析方法与原生 App 完全不同。",
    "<p>jadx 看到一个很薄的 MainActivity，但 App 明明很复杂——大概率是跨平台框架。识别框架比盲目反编译重要：Flutter 看 Libapp、RN 看 bundle、WebView 看前端资源与 bridge 接口。</p>",
    [
      ("跨平台框架速查", [
        TBL(["框架", "核心文件", "逻辑所在", "入口线索"], [
          ["Flutter", "libflutter.so、libapp.so", "Dart AOT 快照", "flutter_assets、Dart 字符串"],
          ["React Native", "libhermes.so、index.android.bundle", "JS / Hermes 字节码", "assets/index.android.bundle"],
          ["WebView/H5", "assets 里的 html/js", "JavaScript + bridge", "WebView.loadUrl、addJavascriptInterface"],
          ["小程序容器", "自定义格式包", "JS/自研 DSL", "容器 sdk 与资源包"],
        ]),
      ]),
      ("Flutter 结构补充", [
        P("Flutter Release 包核心是 <code>libflutter.so</code>（引擎）与 <code>libapp.so</code>（Dart 业务 AOT 代码），资源在 <code>assets/flutter_assets</code>。Debug 包还会有 <code>kernel_blob.bin</code>，可以直接解析 Dart 内核快照，难度比 Release 低很多。"),
        P("工具：blutter（静态分析 libapp.so 输出类/函数/字符串）、reFlutter（通过 patch 引擎辅助分析）、uprobe 或 Frida 按偏移挂钩 Dart 函数。详细流程见 T06。"),
        P("抓包注意：Flutter 网络栈不走 Java OkHttp，Java 层证书 hook 可能无效；需要处理 Dart 层证书校验或在网卡层抓包。"),
      ]),
      ("React Native 与 Hermes", [
        P("RN 把 JS 代码打进 <code>assets/index.android.bundle</code>。新版默认使用 Hermes 引擎，bundle 编译成 Hermes 字节码（文件头有 magic，常见 <code>c6 1f bc 03 c1 03 19 1f</code> 一类）。"),
        OL([
          "解压 APK，确认 bundle 是明文 JS 还是 Hermes 字节码。",
          "明文 JS 可直接读，搜索接口、加密、Storage 逻辑，必要时用 prettier 格式化。",
          "Hermes 字节码用 hbctool 等工具反汇编/反编译，或运行时 hook Hermes 解释器与 JS 函数。",
          "React Native 的 bridge 调用可以通过 hook <code>JavaModule</code> 或 JS 侧 `NativeModules` 观察。",
        ]),
      ]),
      ("WebView 与 JS Bridge", [
        P("WebView 页面加载 <code>file:///android_asset/</code> 或远端 URL。逆向关注点："),
        UL([
          "<strong>前端资源</strong>：assets 里的 html/js/css，看接口与加密逻辑。",
          "<strong>JS Bridge</strong>：<code>addJavascriptInterface</code> 注入的对象与方法，是网页调用 native 能力的入口；hook 这些方法可观察参数与返回。",
          "<strong>WebView 配置</strong>：<code>setJavaScriptEnabled</code>、<code>setAllowFileAccess</code>、<code>addJavascriptInterface</code>、<code>setWebContentsDebuggingEnabled</code>（如果开了可以 chrome://inspect 直接调试）。",
          "<strong>JS 加密与混淆</strong>：常见 webpack 打包、字符串数组混淆、eval；可以格式化后用浏览器 DevTools 断点或 hook 关键函数。",
        ]),
        CODE("hook WebView addJavascriptInterface 看桥接对象（示意）", '''Java.perform(function () {
  var WebView = Java.use("android.webkit.WebView");
  WebView.addJavascriptInterface.implementation = function (obj, name) {
    console.log("[JSBridge] name=" + name + " class=" + obj.getClass().getName());
    return this.addJavascriptInterface(obj, name);
  };
});'''),
      ]),
      ("小程序与快应用", [
        P("国内还有小程序容器（微信/支付宝小程序、快应用、自研小程序）。它们通常是自定义包格式 + JS 引擎 + 组件渲染框架。逆向重点是容器 SDK 的包加载、运行时 JS 与 API 桥接。"),
        P("常见入口：容器 SDK 的类名前缀、<code>.wxapkg</code> 类似的小程序包格式、JS 引擎（V8/JSC）的加载与调试开关。"),
      ]),
      ("选择分析路径", [
        FLOW("gc05_choose", "遇到跨平台 App 时的判断路径", "看文件特征 → 确定框架 → 找逻辑入口 → 抓包/hook", [
          "解包看 lib 与 assets：libapp.so、bundle、flutter_assets、html/js",
          "确认框架与版本（Flutter/RN/Hermes/WebView/小程序）",
          "找业务逻辑载体：Dart 快照、JS bundle 或前端资源",
          "用对应工具恢复符号/字符串/函数",
          "抓包确认接口，hook 关键函数验证",
          "整理分析记录与协议文档",
        ]),
        NOTE("跨平台框架不是绝对安全，也不是不可分析：它的难度在于工具链更新快、版本敏感。固定样本版本，记录所用工具版本，避免“工具对了但版本不对”的假失败。"),
      ]),
      ("通用建议", [
        P("把跨平台逆向拆成两步：先恢复“结构”（类、函数、字符串、资源），再做“逻辑”（hook、协议、算法）。不要在第一步没做完时就去猜网络字段，否则会浪费大量时间。"),
        P("如果框架被加固（如 Flutter 的 libapp.so 被壳或加密），先处理安装包壳，再回到框架分析；两层分开排查。"),
      ]),
    ],
    ["Flutter、React Native、WebView 的逻辑分别放在哪里？", "React Native 的 Hermes 字节码怎么判断与处理？", "WebView 逆向关注哪些配置与 bridge？", "跨平台 App 的抓包为什么可能看不到请求？", "遇到跨平台 App，如何快速决定分析路径？"],
    "跨平台逆向的第一步是识别框架与载体文件。工具选对、版本对齐，再谈恢复符号与协议；不要把框架差异误认为加固。")