# -*- coding: utf-8 -*-
"""第十一部：ROM 编译与定制（R01–R10）+ 分部页。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

PREFIX = "../"

def fig(name, num, cap):
    return B.fig(name, num, cap)

def A(key):
    return B.anim_block(key, PREFIX)

CH = {}

# ── R01 ────────────────────────────────────────────────────────
CH["r01-aosp.html"] = dict(
    no="R01", title="AOSP 源码树与构建系统总览",
    en="从 repo sync 到出镜像，一条流水线的全貌",
    body = '''
<p class="lead">编 ROM 不是“下载源码然后 make”。AOSP 是一棵由几百个 git 仓库拼成的树，构建由 Soong 和 ninja 驱动，产物是若干分区镜像。这一章先看全貌，再拆细节。</p>
''' + B.plain('''
<p>把 AOSP 想成一个大工厂：<code>repo sync</code> 是把所有原料仓库拉齐；<code>lunch</code> 是选今天生产哪个型号、哪个配置；<code>Soong</code> 是看图纸（Android.bp）排产线；<code>ninja</code> 是真正干活的机器；最后打包成一个个镜像。</p>
<p>第一次全编要几小时，之后只改一处，增量编几分钟。理解这条流水线，才能知道“改了为什么没生效”。</p>
''') + '''
<h2 id="sec-1">R01.1 流水线五步</h2>
''' + fig("f_r01_pipeline.png", "R01-1", "AOSP 构建流水线：repo sync → lunch → Soong → ninja → 打包") + '''
''' + B.tbl(["步骤", "命令 / 工具", "做什么"], [
    ["同步", "repo sync -c -j8", "拉齐所有 git 仓库到本地源码树"],
    ["选配置", "source build/envsetup.sh && lunch <product>-<variant>", "确定产品与构建变体"],
    ["生成规则", "Soong（自动）", "把 Android.bp 翻译成 ninja 规则"],
    ["编译", "m / mm / mma", "ninja 并行编译、链接"],
    ["打包", "make dist / 自动", "生成 system.img、vendor.img、boot.img 等"],
]) + '''
<h2 id="sec-2">R01.2 源码树长什么样</h2>
''' + B.tbl(["目录", "内容"], [
    ["build/", "构建系统本身（Soong、Make、envsetup.sh）"],
    ["system/", "system 分区里的东西：init、core、netd、vold"],
    ["frameworks/", "Java 框架：base、av、native、opt"],
    ["packages/", "系统应用（Settings、SystemUI、Launcher 等）"],
    ["device/", "设备树与产品配置"],
    ["vendor/", "厂商闭源部分"],
    ["kernel/", "内核源码（如果有）"],
    ["external/", "第三方开源库"],
    ["prebuilts/", "预编译工具链与二进制"],
    ["out/", "构建输出（不进 git）"],
]) + '''
<h2 id="sec-3">R01.3 第一次构建</h2>
''' + B.code_block("从零开始编一次", '''# 1) 装依赖（Ubuntu 22.04 示例）
sudo apt install git-core gnupg flex bison build-essential zip curl \\
  zlib1g-dev libc6-dev-i386 libncurses5 lib32z1-dev libgl1-mesa-dev \\
  x11proto-core-dev libx11-dev lib32ncurses5-dev libxml2-utils xsltproc unzip

# 2) 装 repo
mkdir -p ~/bin && curl https://storage.googleapis.com/git-repo-downloads/repo > ~/bin/repo
chmod a+x ~/bin/repo && export PATH=~/bin:$PATH

# 3) 同步源码（以 Android 14 为例）
repo init -u https://android.googlesource.com/platform/manifest -b android-14.0.0_r1
repo sync -c -j8

# 4) 选配置并编译
source build/envsetup.sh
lunch aosp_arm64-userdebug
m -j8''') + '''
<p>编译失败时，先看 <code>out/error.log</code> 或终端最后几行。最常见的原因：依赖没装、Java 版本不对、磁盘空间不足、内存不够导致 ninja 被杀。</p>
''' + A("a_aosp_build") + '''
<aside class="note"><span class="note-tag">要点</span><div>构建不是黑盒：<strong>lunch 选错了 product，后面全白编</strong>。先确认 <code>lunch</code> 输出里的设备名与变体，再按 <code>m</code>。</div></aside>

<h2 id="sec-4">R01.4 本章自测</h2>
<ul>
<li><code>lunch</code> 里的 <code>userdebug</code> 和 <code>user</code> 有什么区别？</li>
<li>Soong 和 ninja 各自负责什么？</li>
<li>增量编译为什么比全编快这么多？</li>
<li><code>out/</code> 目录下的产物对应哪些分区？</li>
</ul>
''')

# ── R02 ────────────────────────────────────────────────────────
CH["r02-device.html"] = dict(
    no="R02", title="设备树、产品配置与 Vendor Blobs",
    en="让一台机器能被 lunch 选中、编得过、开得起",
    body = '''
<p class="lead">要编一个具体设备的 ROM，需要三样东西：设备树（device）、厂商配置（vendor）、以及产品定义（AndroidProducts.mk）。这一章讲它们各自管什么、怎么组织。</p>
''' + B.plain('''
<p>设备树是“这台机器的说明书”：屏幕分辨率、分区大小、内核路径、要装哪些应用；vendor 是“厂商给的零件”：闭源的 so、固件、配置文件；产品定义是“把这两样绑在一起”的那一行 <code>lunch</code> 名字。</p>
<p>移植 ROM 的第一步，不是改代码，而是让这三样凑齐、能 lunch、能编过。</p>
''') + '''
<h2 id="sec-1">R02.1 三件套的目录结构</h2>
''' + B.code_block("典型设备树布局", '''device/<vendor>/<codename>/
├── AndroidProducts.mk          # 声明产品名
├── <codename>.mk               # 产品定义（继承 common）
├── BoardConfig.mk              # 分区、内核、AVB 等板级配置
├── device.mk                   # 要装哪些包、拷哪些文件
├── init/                       # init 脚本与 rc 文件
├── sepolicy/                   # SELinux 策略
├── overlay/                    # 资源覆盖
└── rootdir/                    # 拷进 ramdisk 的文件

vendor/<vendor>/<codename>/
├── <codename>-vendor.mk        # 声明 vendor blobs 模块
├── proprietary/                # 闭源 so、固件、配置
└── Android.mk                  # 旧式 make 规则（可选）''') + '''
<h2 id="sec-2">R02.2 关键文件各管什么</h2>
''' + B.tbl(["文件", "作用", "常改的地方"], [
    ["AndroidProducts.mk", "声明 PRODUCT_MAKEFILES", "加新产品名"],
    ["BoardConfig.mk", "分区大小、内核路径、AVB、文件系统", "分区大小、内核、TARGET_ARCH"],
    ["device.mk", "PRODUCT_PACKAGES、PRODUCT_COPY_FILES", "要装的 APK、要拷的配置"],
    ["init/*.rc", "启动时挂载、设属性、起服务", "新增服务、改属性"],
    ["sepolicy/", "SELinux 类型与规则", "给新文件/服务打标签"],
]) + '''
''' + fig("f_r02_device.png", "R02-1", "设备配置四件套，以及编译时谁读谁") + '''
<h2 id="sec-3">R02.3 Vendor Blobs 怎么来</h2>
<p>原厂镜像里有很多闭源 <code>.so</code> 与固件。提取它们通常有两条路：</p>
<ol>
<li>从设备的 <code>/vendor</code> 分区直接 <code>adb pull</code>（需要 root 或 userdebug）；</li>
<li>解包原厂 <code>vendor.img</code> / <code>system.img</code>，按 <code>vendor.mk</code> 的清单挑出来。</li>
</ol>
''' + A("a_vendor_blobs") + '''
''' + B.code_block("vendor.mk 片段", '''# 声明一个模块，把文件装到 vendor 分区
PRODUCT_COPY_FILES += \\
    vendor/<vendor>/<codename>/proprietary/lib64/libfoo.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libfoo.so

# 或者用 Soong 的 cc_prebuilt_library_shared
# Android.bp:
# cc_prebuilt_library_shared {
#     name: "libfoo",
#     srcs: ["proprietary/lib64/libfoo.so"],
#     vendor: true,
# }''') + '''
<h2 id="sec-4">R02.4 常见坑</h2>
<ul>
<li><strong>缺 so</strong>：编过了但开机卡在某个服务，logcat 里能看到 <code>dlopen failed</code>；</li>
<li><strong>SELinux 标签不对</strong>：文件放进去了但服务起不来，dmesg 有 <code>avc: denied</code>；</li>
<li><strong>分区大小超了</strong>：打包时报 <code>partition size exceeded</code>，要改 <code>BOARD_*_PARTITION_SIZE</code>；</li>
<li><strong>ABI 不匹配</strong>：64 位系统里放了个 32 位 so，加载失败。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>移植的第一步目标是<strong>“能编过、能开机”</strong>，不是“功能全好”。先让系统跑起来，再逐个修功能。</div></aside>

<h2 id="sec-5">R02.5 本章自测</h2>
<ul>
<li><code>BoardConfig.mk</code> 和 <code>device.mk</code> 分别管什么？</li>
<li>vendor blobs 从哪来？缺一个 so 会怎样？</li>
<li>为什么文件放进去了服务还是起不来？</li>
<li>怎么把一个新 APK 加进系统镜像？</li>
</ul>
''')

# ── R03 ────────────────────────────────────────────────────────
CH["r03-soong.html"] = dict(
    no="R03", title="Soong 与 Android.bp：模块怎么描述",
    en="想往系统里加东西，先学会写 Android.bp",
    body = '''
<p class="lead">Soong 是 Android 的构建系统，配置文件是 <code>Android.bp</code>。要加一个可执行文件、一个库、或一个预编译 APK，都靠它来描述。</p>
''' + B.plain('''
<p>把 <code>Android.bp</code> 想成“产线工单”：它说清楚要编什么（模块类型）、用哪些原料（srcs）、依赖谁（static_libs / shared_libs）、装到哪（install 路径）。Soong 读完这些，生成 ninja 规则交给 ninja 执行。</p>
''') + '''
<h2 id="sec-1">R03.1 常用模块类型</h2>
''' + B.tbl(["类型", "产物", "典型用途"], [
    ["cc_binary", "可执行文件", "系统服务、命令行工具"],
    ["cc_library", "静态/动态库", "被其他模块链接"],
    ["cc_prebuilt_library_shared", "预编译动态库", "厂商闭源 so"],
    ["android_app", "APK", "系统应用"],
    ["android_app_import", "预编译 APK", "直接引入现成 APK"],
    ["filegroup", "文件集合", "把一组文件打包供其他模块引用"],
]) + '''
<h2 id="sec-2">R03.2 一个最小 Android.bp</h2>
''' + B.code_block("Android.bp 示例", '''cc_binary {
    name: "my_daemon",
    srcs: ["main.cpp", "utils.cpp"],
    shared_libs: ["libcutils", "liblog"],
    static_libs: ["libmyhelper"],
    cflags: ["-Wall", "-O2"],
    init_rc: ["my_daemon.rc"],
    vendor: true,
}''') + '''
<p>关键字段：<code>name</code> 是模块名（ninja 目标名）；<code>srcs</code> 是源文件；<code>shared_libs</code> 是运行时依赖；<code>static_libs</code> 是编译期链接的静态库；<code>vendor: true</code> 表示装到 vendor 分区；<code>init_rc</code> 会自动安装对应的 rc 文件。</p>
''' + A("a_soong") + '''
<h2 id="sec-3">R03.3 装到哪里</h2>
''' + B.code_block("install 路径控制", '''cc_binary {
    name: "my_tool",
    srcs: ["tool.cpp"],
    // 默认装到 /system/bin
    // 装到 vendor：
    vendor: true,
    // 装到特定子目录：
    relative_install_path: "myfolder",
    // 或者直接指定：
    // installable: true,
}''') + '''
<p>产物最终落在 <code>out/target/product/&lt;device&gt;/system/bin/</code> 或 <code>.../vendor/bin/</code>。如果找不到产物，先用 <code>m &lt;模块名&gt;</code> 单独编一次，看报错。</p>
<h2 id="sec-4">R03.4 预编译 APK</h2>
''' + B.code_block("引入一个预编译 APK", '''android_app_import {
    name: "MyApp",
    apk: "prebuilt/MyApp.apk",
    presigned: true,          // 已签名，不再重签
    privileged: true,         // 装到 priv-app
    dex_preopt: {
        enabled: false,
    },
}''') + '''
<p>如果 APK 没有签名，或者用了平台签名，去掉 <code>presigned</code>，让构建系统用平台密钥重签。放 <code>priv-app</code> 需要对应权限配置，否则运行时会因为权限不足崩溃。</p>
<aside class="note"><span class="note-tag">要点</span><div>Android.bp 写错时，Soong 会在 <code>out/soong.log</code> 里给出具体行号。先看日志，别猜。</div></aside>

<h2 id="sec-5">R03.5 本章自测</h2>
<ul>
<li><code>cc_binary</code> 和 <code>cc_library</code> 的区别是什么？</li>
<li><code>vendor: true</code> 改变了什么？</li>
<li>怎么把一个预编译 APK 装进 <code>priv-app</code>？</li>
<li>Soong 报错时去哪看详细日志？</li>
</ul>
''')

# ── R04 ────────────────────────────────────────────────────────
CH["r04-kernel.html"] = dict(
    no="R04", title="内核编译与 GKI",
    en="内核和 ROM 是两套构建，但必须对齐",
    body = '''
<p class="lead">Android 10 之后，内核被拆成 GKI（通用内核镜像）和 vendor 模块两部分。编 ROM 时，内核可以单独编，也可以直接用预编译的。</p>
''' + B.plain('''
<p>以前内核和系统是一起编的；现在为了“一套内核跑多台设备”，Google 把通用部分做成 GKI，厂商的驱动做成 <code>.ko</code> 模块放在 vendor 分区。两者靠符号表和 ABI 对齐。</p>
<p>这意味着：你自己编内核时，必须用对应版本的 GKI 源码，否则 vendor 模块加载不上，设备开不了机。</p>
''') + '''
<h2 id="sec-1">R04.1 GKI 的边界</h2>
''' + fig("f_r03_gki.png", "R04-1", "GKI：通用内核镜像与 vendor 模块，靠符号表与 ABI 对齐") + '''
''' + B.tbl(["部分", "在哪", "谁负责"], [
    ["GKI 内核", "boot.img", "Google 提供通用镜像，厂商可加少量配置"],
    ["vendor 模块", "vendor 分区", "厂商驱动，编译成 .ko"],
    ["设备树", "boot.img / vendor_boot", "厂商提供，描述硬件"],
    ["符号列表", "kernel 源码", "决定哪些符号可被模块调用"],
]) + '''
<h2 id="sec-2">R04.2 编一个内核</h2>
''' + B.code_block("ARM64 内核编译（通用流程）", '''# 1) 准备工具链（AOSP 自带的 clang）
export PATH=$PWD/prebuilts/clang/host/linux-x86/clang-r487747c/bin:$PATH

# 2) 配置
make ARCH=arm64 O=out/kernel <device>_defconfig
# 或 GKI 的：
# make ARCH=arm64 O=out/kernel gki_defconfig

# 3) 编译
make ARCH=arm64 O=out/kernel -j8

# 4) 产物
ls out/kernel/arch/arm64/boot/Image''') + '''
<p>如果用的是 GKI 的 <code>gki_defconfig</code>，产物是通用 <code>Image</code>；如果用的是设备 defconfig，产物可能包含设备特定驱动，但无法与其他设备共用。</p>
<h2 id="sec-3">R04.3 把内核塞回 boot.img</h2>
''' + A("a_bootimg_pack") + '''
''' + B.code_block("用 magiskboot 重打包", '''magiskboot unpack boot.img
cp out/kernel/arch/arm64/boot/Image kernel
magiskboot repack boot.img new_boot.img''') + '''
<p>重打包时要注意：<code>boot header</code> 里的 <code>kernel_size</code>、<code>ramdisk_size</code> 会自动更新，但 <code>cmdline</code>、<code>os_version</code>、<code>header_version</code> 必须与原来一致。用 <code>magiskboot unpack -h</code> 对比前后头部。</p>
<h2 id="sec-4">R04.4 常见失败</h2>
<ul>
<li><strong>Unknown symbol</strong>：模块引用的符号内核没导出——符号列表不匹配；</li>
<li><strong>version magic</strong>：模块编译时的内核版本与运行内核不一致；</li>
<li><strong>设备树不匹配</strong>：dtb 与硬件不符，早期启动挂掉；</li>
<li><strong>AVB 校验失败</strong>：改了 boot.img 但没更新 vbmeta。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>内核与 ROM 的版本必须成对：<strong>内核版本、符号列表、vendor 模块、设备树</strong>四者对齐，缺一个都开不了机。</div></aside>

<h2 id="sec-5">R04.5 本章自测</h2>
<ul>
<li>GKI 和传统内核构建的区别是什么？</li>
<li>vendor 模块加载失败时，<code>dmesg</code> 里会看到什么？</li>
<li>改了 boot.img 之后为什么还要处理 vbmeta？</li>
<li>怎么确认内核与 vendor 模块版本匹配？</li>
</ul>
''')

# ── R05 ────────────────────────────────────────────────────────
CH["r05-avb.html"] = dict(
    no="R05", title="AVB、vbmeta 与签名",
    en="改镜像不难，难的是让设备认",
    body = '''
<p class="lead">AVB（Android Verified Boot）是 Android 的启动完整性校验：boot 时逐级验证分区哈希与签名，不通过就拒绝启动。改镜像后必须处理它。</p>
''' + B.plain('''
<p>AVB 像一封带火漆印的信：vbmeta 里写着每个分区的哈希，并用私钥签名；设备里内置公钥，启动时先验签，再逐分区算哈希比对。你改了分区内容，哈希就对不上，火漆印也就废了。</p>
<p>所以“改完能开机”通常意味着：要么你重新签了 vbmeta 并让设备信任你的公钥（需要解锁），要么你在启动链上让校验失效。</p>
''') + '''
<h2 id="sec-1">R05.1 AVB 的两道校验</h2>
''' + fig("f_r04_avb.png", "R05-1", "AVB 与 dm-verity：启动时校验一次，运行时按块校验") + '''
''' + B.tbl(["阶段", "校验什么", "失败后果"], [
    ["启动时（AVB）", "vbmeta 签名 + 各分区哈希", "拒绝启动，进入 recovery 或报错"],
    ["运行时（dm-verity）", "按块校验数据哈希", "I/O 错误，读取失败"],
]) + '''
<h2 id="sec-2">R05.2 重新签名 vbmeta</h2>
''' + B.code_block("用 avbtool 重新签名", '''# 1) 生成或使用已有密钥
avbtool generate_rsa_key --key_size 4096 --key_name testkey --output testkey.pem

# 2) 计算分区哈希并写进 vbmeta（示意）
avbtool add_hash_footer --image system.img --partition_size 2147483648 \\
    --partition_name system --key testkey.pem --algorithm SHA256_RSA4096

# 3) 或者单独签一个 vbmeta 镜像
avbtool make_vbmeta_image --output vbmeta.img \\
    --key testkey.pem --algorithm SHA256_RSA4096 \\
    --include_descriptors_from_image boot.img''') + '''
<p>注意：重新签名后，设备内置的公钥还是 Google 或厂商的，验证会失败。除非设备已解锁并关闭校验（<code>fastboot flashing unlock</code> + <code>fastboot --disable-verity --disable-verification flash vbmeta</code>），或者你在 userdebug 版本上操作。</p>
<h2 id="sec-3">R05.3 调试时的常用做法</h2>
''' + B.code_block("关闭校验（仅 userdebug / 已解锁设备）", '''adb root
adb disable-verity
adb reboot

# 或者 fastboot 层面
fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img
fastboot flash boot boot.img''') + '''
<p>关闭校验之后，<code>system</code> 分区可以被重新挂载为可写，方便调试。但这是临时状态，正式发布前要恢复。</p>
<h2 id="sec-4">R05.4 dm-verity 的运行时影响</h2>
<p>dm-verity 会把分区挂成只读设备，并维护一棵哈希树。每次读块都会校验，改一块数据就会被发现。想运行时改文件，通常要 <code>adb remount</code>（需要先 disable-verity）或改 fstab 关掉 verity。</p>
''' + A("a_vbmeta") + '''
<aside class="note"><span class="note-tag">要点</span><div>AVB 不是“签名就完事”：<strong>签名、公钥、设备状态</strong>三者要一致。解锁设备是前提，user 版本上不能随意改。</div></aside>

<h2 id="sec-5">R05.5 本章自测</h2>
<ul>
<li>AVB 和 dm-verity 分别在哪两个阶段校验？</li>
<li>重新签名 vbmeta 之后，设备为什么还是拒绝启动？</li>
<li><code>adb disable-verity</code> 做了什么？</li>
<li>改了 system 分区里的文件，为什么运行时读会报错？</li>
</ul>
''')

# ── R06 ────────────────────────────────────────────────────────
CH["r06-partitions.html"] = dict(
    no="R06", title="分区布局：静态分区与动态分区",
    en="东西装在哪，决定了你能改什么",
    body = '''
<p class="lead">Android 的分区布局决定了哪些东西可以单独刷、哪些被包在一起。静态分区是“一个分区一个镜像”，动态分区（super）是“一个大容器里再切”。</p>
''' + B.plain('''
<p>把分区想成硬盘上的隔间：<code>boot</code> 放内核，<code>system</code> 放框架和应用，<code>vendor</code> 放厂商驱动，<code>userdata</code> 放用户数据。静态布局下每个隔间大小固定；动态布局下先划一个大隔间 <code>super</code>，里面再灵活切分。</p>
''') + '''
<h2 id="sec-1">R06.1 两种布局</h2>
''' + fig("f_r05_partitions.png", "R06-1", "静态分区与动态分区（super.img）的布局对比") + '''
''' + B.tbl(["分区", "内容", "能否单独刷"], [
    ["boot", "内核 + ramdisk + dtb", "能（fastboot flash boot）"],
    ["dtbo", "设备树覆盖", "能"],
    ["vbmeta", "AVB 元数据与签名", "能"],
    ["system", "框架、系统应用、库", "能（动态分区里属于 super）"],
    ["vendor", "厂商闭源库、配置", "能（动态分区里属于 super）"],
    ["product", "品牌定制内容", "能"],
    ["userdata", "用户数据", "能（会清数据）"],
]) + '''
<h2 id="sec-2">R06.2 super 动态分区</h2>
''' + B.code_block("查看与调整 super 分区", '''# 查看 super 元数据
lpdump super.img
lpdump -s super.img

# 用 lpmake 重新生成 super.img（示意）
lpmake --metadata-size 65536 --super-name super \\
  --metadata-slots 2 \\
  --device super:9126805504 \\
  --group main:9126805504 \\
  --partition system:readonly:2147483648:main \\
  --partition vendor:readonly:1073741824:main \\
  --image system=system.img \\
  --image vendor=vendor.img \\
  --output super.img''') + '''
<p>动态分区的好处是分区大小可以按产品调整，不必预留固定空间；代价是刷写时要处理整个 <code>super</code>，或者用 <code>fastboot flash system</code> 单独刷逻辑分区。</p>
<h2 id="sec-3">R06.3 A/B 槽位</h2>
<p>支持无缝更新的设备有两套槽位（<code>_a</code> / <code>_b</code>）。OTA 时写入非活动槽，重启切槽。改坏一个槽，还能从另一个槽启动——这是“回滚”的硬件基础。</p>
''' + B.code_block("查看当前槽位", '''adb shell getprop ro.boot.slot_suffix
fastboot getvar current-slot''') + '''
<aside class="note"><span class="note-tag">要点</span><div>刷机前先确认<strong>槽位</strong>与<strong>分区布局</strong>：刷错槽会白忙一场，动态分区下刷错分区名会直接失败。</div></aside>

<h2 id="sec-4">R06.4 本章自测</h2>
<ul>
<li>动态分区和静态分区最大的区别是什么？</li>
<li><code>super</code> 里包含哪些逻辑分区？</li>
<li>A/B 槽位为什么能支持回滚？</li>
<li>怎么查看当前设备的活动槽位？</li>
</ul>
''')

# ── R07 ────────────────────────────────────────────────────────
CH["r07-custom.html"] = dict(
    no="R07", title="系统镜像定制：替换、增删与签名",
    en="改哪些地方、怎么改、改完怎么装回去",
    body = '''
<p class="lead">ROM 定制最常见的工作：替换系统应用、改框架行为、加一个自己的服务、去掉某些预装应用。这一章讲具体怎么改，以及改完怎么重新打包。</p>
''' + B.plain('''
<p>定制不是“乱改”，而是“在正确的层次改”：能通过 overlay 改的，就别直接改 APK；能通过 init.rc 改的，就别改二进制。层次选对了，升级时也容易迁移。</p>
''') + '''
<h2 id="sec-1">R07.1 定制手段一览</h2>
''' + B.tbl(["需求", "推荐做法", "注意"], [
    ["替换系统应用", "Android.bp 里用 android_app_import 或替换 APK", "签名与 priv-app 权限"],
    ["改资源/字符串", "RRO overlay", "不改代码，易维护"],
    ["改属性", "device.mk 里 PRODUCT_PROPERTY_OVERRIDES", "属性权限与 SELinux"],
    ["加服务", "init .rc + 可执行文件", "SELinux 域与权限"],
    ["删预装应用", "从 PRODUCT_PACKAGES 移除", "可能有依赖"],
    ["改 fstab", "device tree 里的 fstab", "影响挂载与 verity"],
]) + '''
<h2 id="sec-2">R07.2 替换一个系统 APK</h2>
''' + B.code_block("用预编译 APK 替换", '''android_app_import {
    name: "Settings",
    apk: "prebuilt/Settings.apk",
    presigned: true,
    privileged: true,
    certificate: "platform",
    required: ["privapp-permissions-platform.xml"],
}''') + '''
<p>如果 APK 用了平台签名，必须保证签名一致，否则安装或运行时会因为签名校验失败而崩溃。替换 <code>framework-res.apk</code> 这类核心应用风险更高，改错了会开不了机。</p>
<h2 id="sec-3">R07.3 加一个自己的服务</h2>
''' + B.code_block("init rc + 二进制", '''# 1) 可执行文件：Android.bp 里 cc_binary，vendor: true

# 2) my_daemon.rc
service my_daemon /vendor/bin/my_daemon
    class main
    user system
    group system
    disabled
    oneshot

on property:sys.boot_completed=1
    start my_daemon''') + '''
<p>服务起不来时，先看 <code>logcat | grep my_daemon</code> 与 <code>dmesg | grep avc</code>。常见原因是 SELinux 域没定义、可执行文件标签不对、或者依赖的库找不到。</p>
<h2 id="sec-4">R07.4 重新打包与刷入</h2>
''' + A("a_system_custom") + '''
''' + B.code_block("打包并刷入（示意）", '''# 重新打包 system.img（用 make_ext4fs 或构建系统自动生成）
make systemimage

# 刷入
fastboot flash system system.img
fastboot reboot''') + '''
<aside class="note"><span class="note-tag">要点</span><div>定制的黄金法则：<strong>能改配置就不改代码，能改 overlay 就不改 APK</strong>。改得越浅，越容易验证和回滚。</div></aside>

<h2 id="sec-5">R07.5 本章自测</h2>
<ul>
<li>为什么优先用 RRO overlay 而不是直接改 APK？</li>
<li>替换系统 APK 时，签名不一致会怎样？</li>
<li>新加的服务起不来，先看哪两处日志？</li>
<li>改完 system 镜像后，为什么还要处理 verity？</li>
</ul>
''')

# ── R08 ────────────────────────────────────────────────────────
CH["r08-selinux.html"] = dict(
    no="R08", title="SELinux 策略与定制适配",
    en="文件放进去了，服务还是起不来？多半是它",
    body = '''
<p class="lead">定制 ROM 时最常遇到的“莫名其妙起不来”，根源往往是 SELinux：新文件没有标签、新服务没有域、新操作没有规则。</p>
''' + B.plain('''
<p>SELinux 是“强制访问控制”：每个进程有自己的域（domain），每个文件有自己的类型（type），能不能访问由策略决定。默认拒绝——没写规则就是不让。</p>
<p>所以加了新服务之后，如果它去读一个没有标签的文件，内核就会记一条 <code>avc: denied</code>，服务随即失败。</p>
''') + '''
<h2 id="sec-1">R08.1 三个基本概念</h2>
''' + B.tbl(["概念", "例子", "作用"], [
    ["域（domain）", "system_server、init、shell", "进程的身份"],
    ["类型（type）", "system_file、vendor_file、my_data_file", "文件的身份"],
    ["规则（allow）", "allow my_daemon my_data_file:file rw_file_perms", "谁可以对谁做什么"],
]) + '''
<h2 id="sec-2">R08.2 看到 avc denied 怎么办</h2>
''' + B.code_block("典型 avc denied 日志", '''avc: denied { read } for pid=1234 comm="my_daemon"
  name="config.xml" dev="dm-3" ino=5678
  scontext=u:r:my_daemon:s0
  tcontext=u:object_r:system_file:s0
  tclass=file permissive=0''') + '''
<p>解读：<code>my_daemon</code> 域对 <code>system_file</code> 类型的文件做了 <code>read</code>，被拒绝。解决方式有两种：</p>
<ol>
<li><strong>给它需要的规则</strong>：在 <code>my_daemon.te</code> 里加 <code>allow my_daemon system_file:file r_file_perms;</code>；</li>
<li><strong>给它更合适的标签</strong>：如果这个文件本来就该属于 <code>my_daemon</code>，用 <code>file_contexts</code> 把它标成 <code>my_data_file</code>，再写对应规则。</li>
</ol>
<h2 id="sec-3">R08.3 给新文件打标签</h2>
''' + B.code_block("file_contexts 示例", '''# 把 /vendor/etc/my_config.xml 标成 my_config_file
/(vendor|system/vendor)/etc/my_config\.xml   u:object_r:my_config_file:s0''') + '''
<p>新加的 <code>file_contexts</code> 要放在 device 树的 <code>sepolicy/</code> 下，并在 <code>BoardConfig.mk</code> 里通过 <code>BOARD_SEPOLICY_DIRS</code> 引入，否则不会生效。</p>
<h2 id="sec-4">R08.4 调试技巧</h2>
<ul>
<li><code>adb shell getenforce</code> 看当前模式（Enforcing / Permissive）；</li>
<li><code>setenforce 0</code> 临时切 Permissive，确认是不是 SELinux 导致的问题（仅调试）；</li>
<li>用 <code>audit2allow</code> 从日志生成规则，但<strong>不要盲信</strong>——它可能给出过宽的权限；</li>
<li>用 <code>ls -Z</code> 看文件标签，<code>ps -Z</code> 看进程域。</li>
</ul>
''' + B.code_block("检查标签", '''adb shell ls -Z /vendor/etc/my_config.xml
adb shell ps -Z | grep my_daemon''') + '''
<aside class="note"><span class="note-tag">要点</span><div>看到 <code>avc: denied</code>，先判断是<strong>“缺规则”还是“标签错了”</strong>：给错标签的文件写规则，越写越乱。</div></aside>

<h2 id="sec-5">R08.5 本章自测</h2>
<ul>
<li>域和类型分别描述什么？</li>
<li>一条 <code>avc: denied</code> 里 <code>scontext</code> 和 <code>tcontext</code> 各是什么？</li>
<li>什么时候应该改标签，而不是加 allow 规则？</li>
<li>为什么不能直接依赖 <code>audit2allow</code> 的输出？</li>
</ul>
''')

# ── R09 ────────────────────────────────────────────────────────
CH["r09-ota.html"] = dict(
    no="R09", title="OTA 与回滚：把改好的系统安全送上去",
    en="改得再好，装不上去也白搭",
    body = '''
<p class="lead">OTA 是把新系统送到设备上的标准方式：生成包、签名、设备端验签、写入、失败回滚。理解它，才能安全地迭代自己的 ROM。</p>
''' + B.plain('''
<p>OTA 不是“发个 zip 让人手动刷”，而是一套带校验、带回滚的机制。核心是三件事：<strong>包要签过名</strong>、<strong>设备要能验签</strong>、<strong>写坏了要能退回去</strong>。</p>
''') + '''
<h2 id="sec-1">R09.1 OTA 包的两种形态</h2>
''' + B.tbl(["类型", "内容", "适用场景"], [
    ["full", "完整镜像", "首次升级、跨大版本"],
    ["incremental", "只含差异", "同版本内小更新，包小"],
    ["A/B OTA", "写入非活动槽", "无缝更新，支持回滚"],
    ["recovery OTA", "在 recovery 里执行", "老设备、手动升级"],
]) + '''
<h2 id="sec-2">R09.2 生成与签名</h2>
''' + B.code_block("生成 OTA 包（示意）", '''# AOSP 里生成 OTA 包
./build/make/tools/releasetools/ota_from_target_files \\
    -k releasekey.pem \\
    target_files.zip ota_update.zip

# 签名（如果上面没签）
./build/make/tools/releasetools/sign_target_files_apks \\
    -o -d certs/ target_files.zip signed_target_files.zip''') + '''
<h2 id="sec-3">R09.3 写入与回滚</h2>
''' + A("a_ota") + '''
''' + B.code_block("A/B 设备的写入流程", '''# 1) 写入非活动槽
adb sideload ota_update.zip
# 或
adb reboot fastboot && fastboot update ota_update.zip

# 2) 重启进入新槽
adb reboot

# 3) 启动失败时，bootloader 会切回旧槽''') + '''
<p>A/B 设备的关键在于：新系统写入的是<strong>非活动槽</strong>，重启后 bootloader 尝试从新槽启动；如果启动失败（连续失败达到阈值），自动切回旧槽。这就是“回滚”的硬件机制。</p>
<h2 id="sec-4">R09.4 常见坑</h2>
<ul>
<li><strong>签名不匹配</strong>：设备拒绝安装，提示验证失败；</li>
<li><strong>版本号没升</strong>：OTA 包里的版本低于当前，被拒绝；</li>
<li><strong>分区大小不够</strong>：增量包写入时空间不足；</li>
<li><strong>回滚后数据不一致</strong>：新旧版本的 userdata 不兼容。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>OTA 的核心是<strong>可回滚</strong>：写之前确认旧镜像在手，或确认设备支持 A/B 回退。没有回退能力的升级，风险极高。</div></aside>

<h2 id="sec-5">R09.5 本章自测</h2>
<ul>
<li>full 包和 incremental 包有什么区别？</li>
<li>A/B 设备启动失败时怎么回滚？</li>
<li>OTA 包签名失败会怎样？</li>
<li>为什么版本号必须递增？</li>
</ul>
''')

# ── R10 ────────────────────────────────────────────────────────
CH["r10-porting.html"] = dict(
    no="R10", title="移植一个 ROM 的完整路线",
    en="从零到能开机，一步一步来",
    body = '''
<p class="lead">把前面几章串起来：拿一台设备，从设备树、vendor blobs、内核，到 AVB 与 SELinux，最后让一个自制 ROM 开机。这一章给一条可执行的路线。</p>
''' + B.plain('''
<p>移植最忌讳“一上来就想全功能”。正确姿势是分阶段：先能编、再能开、再能亮屏、再能联网，每一步都有明确的验收标准。</p>
''') + '''
<h2 id="sec-1">R10.1 阶段路线</h2>
''' + fig("f_r06_loop.png", "R10-1", "定制闭环：改 → 编 → 刷 → 验 → 回滚，每一步都要能退回去") + '''
''' + B.tbl(["阶段", "目标", "验收标准"], [
    ["① 环境", "源码同步完成、工具链就绪", "lunch 能选到设备"],
    ["② 设备树", "device/vendor 配置齐全", "编出完整镜像不报错"],
    ["③ 内核", "内核与 vendor 模块匹配", "boot.img 能被打包"],
    ["④ 首次启动", "内核能起来、init 能跑", "串口或 dmesg 有输出"],
    ["⑤ 系统服务", "zygote、surfaceflinger 起来", "能进系统、能亮屏"],
    ["⑥ 功能", "网络、音频、相机、传感器", "逐个修，逐个验"],
]) + '''
<h2 id="sec-2">R10.2 关键检查点</h2>
''' + B.code_block("开机卡住时的排查顺序", '''# 1) 有没有进到内核？
adb shell dmesg | head -50
# 或者串口日志

# 2) init 跑到哪一步？
adb shell getprop | grep -E "init.svc|sys.boot_completed"

# 3) 哪个服务挂了？
adb logcat | grep -E "FATAL|died|crash"

# 4) 是不是 SELinux 拦的？
adb shell dmesg | grep avc

# 5) 是不是缺库？
adb logcat | grep -i "dlopen failed"''') + '''
<h2 id="sec-3">R10.3 常见卡点与解法</h2>
''' + B.tbl(["现象", "可能原因", "排查"], [
    ["卡在开机动画", "zygote 没起来 / 服务崩溃", "logcat 看 FATAL"],
    ["黑屏但能 adb", "surfaceflinger 或显示驱动问题", "看 surfaceflinger 日志"],
    ["无限重启", "内核 panic 或 AVB 失败", "串口 / pstore 日志"],
    ["能开机但没网", "vendor 网络库缺失或权限", "logcat + avc denied"],
    ["相机不可用", "HAL 或 vendor 库不匹配", "看 camera provider 日志"],
]) + '''
<h2 id="sec-4">R10.4 发布前检查清单</h2>
<ul>
<li>所有分区镜像都重新签过名，vbmeta 与分区匹配；</li>
<li>SELinux 是 Enforcing，没有 permissive 残留；</li>
<li>没有调试用的 <code>adb root</code> 或后门；</li>
<li>版本号与构建指纹正确；</li>
<li>刷机脚本与回滚方案准备好。</li>
</ul>
<aside class="note"><span class="note-tag">要点</span><div>移植的节奏是<strong>“先能开，再能亮，再能用”</strong>。每个阶段只解决一个问题，别把十个问题混在一起调。</div></aside>

<h2 id="sec-5">R10.5 本章自测</h2>
<ul>
<li>移植 ROM 的六个阶段分别验收什么？</li>
<li>卡在开机动画，第一步看什么日志？</li>
<li>为什么要在发布前确认 SELinux 是 Enforcing？</li>
<li>没有回滚能力的升级，风险在哪？</li>
</ul>
''')

ORDER = [
    ("r01-aosp.html", "R01", "AOSP 源码树与构建系统总览"),
    ("r02-device.html", "R02", "设备树、产品配置与 Vendor Blobs"),
    ("r03-soong.html", "R03", "Soong 与 Android.bp：模块怎么描述"),
    ("r04-kernel.html", "R04", "内核编译与 GKI"),
    ("r05-avb.html", "R05", "AVB、vbmeta 与签名"),
    ("r06-partitions.html", "R06", "分区布局：静态分区与动态分区"),
    ("r07-custom.html", "R07", "系统镜像定制：替换、增删与签名"),
    ("r08-selinux.html", "R08", "SELinux 策略与定制适配"),
    ("r09-ota.html", "R09", "OTA 与回滚：把改好的系统安全送上去"),
    ("r10-porting.html", "R10", "移植一个 ROM 的完整路线"),
]

SUB = {
    "r01-aosp.html": "repo sync、lunch、Soong、ninja 与产物目录",
    "r02-device.html": "设备树、BoardConfig、device.mk 与 vendor blobs",
    "r03-soong.html": "Android.bp 模块类型、install 路径、预编译 APK",
    "r04-kernel.html": "GKI 与 vendor 模块、内核编译、重打包 boot.img",
    "r05-avb.html": "AVB 与 dm-verity、vbmeta 重签、调试关闭校验",
    "r06-partitions.html": "静态/动态分区、super.img、A/B 槽位",
    "r07-custom.html": "替换应用、加服务、RRO、重新打包",
    "r08-selinux.html": "域与类型、avc denied 解读、file_contexts",
    "r09-ota.html": "OTA 包生成与签名、A/B 写入与回滚",
    "r10-porting.html": "六阶段路线、卡点排查、发布前检查清单",
}

def build():
    for i, (fn, no, title) in enumerate(ORDER):
        prev = None if i == 0 else (ORDER[i - 1][0], "%s %s" % (ORDER[i - 1][1], ORDER[i - 1][2]))
        nxt = None if i == len(ORDER) - 1 else (ORDER[i + 1][0], "%s %s" % (ORDER[i + 1][1], ORDER[i + 1][2]))
        c = CH[fn]
        html_text = B.chapter_shell(no, c["title"], c["en"], c["body"], prev, nxt)
        B.write_chapter(fn, html_text)
    cards = "\n".join(
        '<a class="card" href="../ch/%s"><span class="k" style="background:#2563eb">%s</span><h3>%s</h3><p>%s</p></a>'
        % (fn, no, title, SUB[fn]) for fn, no, title in ORDER)
    body = ('<article><div class="ch-head"><span class="ch-no">ROM</span><h1>第十一部 · ROM 编译与定制</h1>'
            '<p class="ch-en">共 10 讲</p></div><p class="lead">从 AOSP 构建、设备树、内核与 GKI，到 AVB、分区、SELinux 与 OTA：'
            '把一台设备从头编成能开机的定制系统。</p><div class="cards">%s</div></article>' % cards)
    html_text = B.chapter_shell("ROM", "第十一部 · ROM 编译与定制", "共 10 讲", body, None, None)
    open(os.path.join(B.ROOT, "part", "11-rom.html"), "w", encoding="utf-8").write(html_text)
    print("wrote part/11-rom.html")

if __name__ == "__main__":
    build()
