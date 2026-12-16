# -*- coding: utf-8 -*-
"""四节章节扩写第二批：R04 / R05 / R07。"""
import io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def apply(fn, old_test, new_test, block):
    p = os.path.join(ROOT, "ch", fn)
    s = io.open(p, encoding="utf-8").read()
    if new_test in s:
        print("skip (already)", fn); return
    if old_test not in s:
        raise SystemExit("missing old_test in " + fn)
    i_test = s.index(old_test)
    i_deep = s.find('<h2 id="deep-1">')
    pos = i_deep if (i_deep != -1 and i_deep < i_test) else i_test
    s = s[:pos] + block.strip() + "\n\n" + s[pos:]
    s = s.replace(old_test, new_test)
    io.open(p, "w", encoding="utf-8").write(s)
    print("updated", fn, len(s))


R04 = r"""
<h2 id="sec-5">R04.5 模块符号与 KMI：怎么确认内核和 vendor 模块对得上</h2>
<p>GKI 时代，内核和 vendor 模块是分开编译、分开发布的，靠一份<b>导出的符号列表</b>对接。凡是模块里用到的函数，内核必须导出；符号对不上，模块就加载不了。</p>
<div class="code">
<div class="code-title">查符号与模块信息</div>
<pre><code># 1) 看模块自己的版本信息与依赖
modinfo vendor/lib/modules/foo.ko | grep -E "vermagic|depends"
# 2) 看内核导出里有没有某个符号
adb shell "grep -E ' commit_creds$| vfs_open$' /proc/kallsyms"
# 3) GKI 符号列表在源码里的位置（名称随版本略有变化）
ls kernel/common/android/abi_gki_aarch64*</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>检查项</th><th>在哪看</th><th>对不上时的现象</th></tr></thead><tbody>
<tr><td><code>vermagic</code></td><td><code>modinfo</code></td><td><code>version magic ... should be ...</code></td></tr>
<tr><td>导出符号（ksym）</td><td><code>/proc/kallsyms</code>、<code>Module.symvers</code></td><td><code>Unknown symbol in module</code></td></tr>
<tr><td>ABI 定义</td><td><code>abi_gki_aarch64.xml</code></td><td>内核与模块 ABI 校验失败</td></tr>
<tr><td>模块加载清单</td><td><code>vendor/lib/modules/modules.load</code></td><td>某个模块开机时根本没被加载</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>自己编内核时，<code>defconfig</code> 里关掉的选项可能让某些导出符号消失。判断“是不是符号问题”最快的方法：在 dmesg 里搜 <code>Unknown symbol</code>，后面会列出缺的符号名，再回源码里查它是被哪个 <code>EXPORT_SYMBOL</code> 导出的、依赖哪个配置项。</div></aside>

<h2 id="sec-6">R04.6 内核和 ramdisk 分家了：boot / vendor_boot / init_boot / dtbo</h2>
<p>新架构下 boot.img 不再是一个大包：通用内核在 <code>boot</code>，厂商 ramdisk 和 dtb 在 <code>vendor_boot</code>，Android 13 之后通用 ramdisk 又单独放进了 <code>init_boot</code>，设备树叠加层放在 <code>dtbo</code>。刷之前先搞清楚自己设备有哪些分区。</p>
<div class="tbl"><table>
<thead><tr><th>分区</th><th>装什么</th><th>什么时候要动它</th></tr></thead><tbody>
<tr><td><code>boot</code></td><td>内核（部分设备还带通用 ramdisk）</td><td>换内核</td></tr>
<tr><td><code>vendor_boot</code></td><td>vendor ramdisk + dtb</td><td>改 dtb、fstab、vendor 侧 init 脚本</td></tr>
<tr><td><code>init_boot</code></td><td>通用 ramdisk（Android 13+）</td><td>改 init、改挂载逻辑</td></tr>
<tr><td><code>dtbo</code></td><td>设备树叠加层</td><td>改硬件描述、外设节点</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">先看设备有什么，再决定刷哪个</div>
<pre><code>fastboot getvar all 2&gt;&amp;1 | grep -E "partition-size|slot"
unpack_bootimg --boot_img boot.img --out boot_out
ls boot_out/         # kernel ramdisk dtb bootconfig ...
# 刷入（按设备实际存在的分区来）
fastboot flash boot boot.img
fastboot flash vendor_boot vendor_boot.img
fastboot reboot</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>改了 dtb 却只刷了 <code>boot</code>，设备当然不会用你的新设备树——它可能在 <code>vendor_boot</code> 或 <code>dtbo</code> 里。反过来也一样：刷了不属于自己机型的分区镜像，轻则不开机，重则变砖。刷之前 <code>fastboot getvar all</code> 把分区清单看一遍。</div></aside>

<h2 id="sec-7">R04.7 内核排错现场：dmesg 关键字对照表</h2>
<div class="tbl"><table>
<thead><tr><th>dmesg / 串口关键字</th><th>含义</th><th>处理方向</th></tr></thead><tbody>
<tr><td><code>Unknown symbol</code></td><td>模块引用了内核没导出的符号</td><td>换对应 GKI 版本、检查 defconfig、核对符号列表</td></tr>
<tr><td><code>version magic ... should be</code></td><td>模块与运行内核版本不一致</td><td>用同一份内核源码重新编译模块</td></tr>
<tr><td><code>No matching DTB</code> / <code>Failed to locate DT</code></td><td>设备树不匹配</td><td>换 dtb、检查 vendor_boot / dtbo 是否刷对</td></tr>
<tr><td><code>avb_slot_verify</code> / <code>vbmeta</code></td><td>AVB 校验失败</td><td>重签 vbmeta 或按解锁流程处理</td></tr>
<tr><td><code>Kernel panic - not syncing</code></td><td>内核崩溃</td><td>看栈回溯与最后一条打印，比对配置</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">在能进 adb 的情况下快速定位</div>
<pre><code>adb shell "dmesg | grep -iE 'unknown symbol|version magic|avb|dtb|panic'"
# 进不了系统：优先用 pstore（/sys/fs/pstore）或串口看上次启动日志</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">踩坑</span><div>改内核之前，把能正常开机的 <code>boot.img</code>（以及 <code>vendor_boot.img</code>）都备份一份。内核一崩就是黑屏或重启循环，没有“进程内退回上一版”这种机制——手上有原厂能启动的镜像，才有底气折腾。</div></aside>
"""

R05 = r"""
<h2 id="sec-5">R05.5 看懂 vbmeta：avbtool info_image 与描述符</h2>
<p>vbmeta 里不是“一个哈希”，而是一张<b>描述符清单</b>：每个被保护的分区各有一条记录，外加签名与算法信息。用 <code>avbtool info_image</code> 能把它整张读出来。</p>
<div class="code">
<div class="code-title">读 vbmeta 与带 footer 的镜像</div>
<pre><code># 看 vbmeta 里有什么
avbtool info_image --image vbmeta.img
#   Algorithm: SHA256_RSA4096
#   Descriptor: Hash descriptor (partition_name='boot', image_size=..., salt=..., digest=...)
#   Descriptor: Chain partition descriptor (vbmeta_system)
#   Descriptor: Hash descriptor (partition_name='system', ... )
# 看某个镜像尾部的 footer 信息
avbtool info_image --image boot.img | head -30</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>字段 / 描述符</th><th>说明</th></tr></thead><tbody>
<tr><td>Hash descriptor</td><td>单个分区的整段哈希、大小、盐值</td></tr>
<tr><td>Hashtree descriptor</td><td>dm-verity 哈希树的参数（块大小、盐、根哈希）</td></tr>
<tr><td>Chain partition descriptor</td><td>指向另一个 vbmeta 分区，例如 <code>vbmeta_system</code></td></tr>
<tr><td>Algorithm / Public key</td><td>签名算法与签发者</td></tr>
<tr><td>Flags</td><td>例如关闭校验的 <code>disable-verity</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>“改了 boot 之后 vbmeta 要不要重签”不用猜：用 <code>avbtool info_image --image vbmeta.img</code> 看里面有没有 <code>partition_name='boot'</code> 的 Hash descriptor。有，就必须把新 boot 的哈希更新进 vbmeta 并重新签名。</div></aside>

<h2 id="sec-6">R05.6 两种签名方式：hash footer 与 hashtree footer</h2>
<p>不同大小的分区用不同的保护方式：<code>boot</code> 这类小分区整段算哈希（hash footer）；<code>system</code> 这类大分区用一棵哈希树支持运行时按块校验（hashtree footer）。</p>
<div class="code">
<div class="code-title">给两类分区加 footer，再汇总签 vbmeta</div>
<pre><code># 小分区：整段哈希
avbtool add_hash_footer --image boot.img --partition_size 67108864 \
  --partition_name boot --key testkey.pem --algorithm SHA256_RSA4096
# 大分区：dm-verity 哈希树
avbtool add_hashtree_footer --image system.img --partition_size 2147483648 \
  --partition_name system --key testkey.pem --algorithm SHA256_RSA4096
# 汇总生成 vbmeta
avbtool make_vbmeta_image --output vbmeta.img --key testkey.pem \
  --algorithm SHA256_RSA4096 \
  --include_descriptors_from_image boot.img \
  --include_descriptors_from_image system.img</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>类型</th><th>常用在</th><th>校验时机</th></tr></thead><tbody>
<tr><td><code>add_hash_footer</code></td><td>boot、vendor_boot、dtbo 等小分区</td><td>启动时整段算一次哈希</td></tr>
<tr><td><code>add_hashtree_footer</code></td><td>system、vendor 等大分区</td><td>启动时验根哈希，运行时按块校验</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>footer 会占用分区尾部空间：<code>--partition_size</code> 必须 ≤ 分区实际大小，镜像加 footer 后也不能超过它。报 “image size exceeds partition size” 时，先看是不是 <code>partition_size</code> 填大了，或者镜像本身已经接近分区上限。</div></aside>

<h2 id="sec-7">R05.7 解锁与设备状态：green / yellow / orange 分别意味着什么</h2>
<p>设备到底认不认你的系统，先看它的 verified boot 状态。不同状态决定了你能刷什么、能关什么校验。</p>
<div class="code">
<div class="code-title">查状态与解锁流程（会清数据）</div>
<pre><code>adb reboot bootloader
fastboot getvar unlocked
fastboot flashing unlock        # 注意：解锁通常会清空 userdata
fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img
fastboot flash boot boot.img
fastboot reboot
adb shell "getprop ro.boot.verifiedbootstate"   # green / yellow / orange</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>状态</th><th>什么条件</th><th>能跑什么系统</th></tr></thead><tbody>
<tr><td><code>green</code></td><td>未解锁，官方密钥签名</td><td>官方签名镜像</td></tr>
<tr><td><code>yellow</code></td><td>已解锁，装入了用户自定义公钥签名的系统</td><td>自签但验证通过的系统</td></tr>
<tr><td><code>orange</code></td><td>已解锁，校验被关闭</td><td>调试用系统，任何镜像都能跑</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>解锁后有些设备会限制支付、银行类 App 或触发完整性检测——这是设备状态带来的副作用，和 ROM 本身无关。调试阶段常用 <code>orange</code> 状态；要发布给别人用，就得把 vbmeta 用自己密钥签好，并告诉对方需要解锁到 <code>yellow</code> 或 <code>orange</code>。</div></aside>
"""

R07 = r"""
<h2 id="sec-5">R07.5 RRO overlay：不改 APK，改资源与默认配置</h2>
<p>改默认开关、换字符串、改某个配置值，最省事的做法不是反编译 APK，而是用 <b>overlay</b> 在编译或运行时把资源盖上去。层次越浅，越好验证、好迁移。</p>
<div class="code">
<div class="code-title">两种 overlay 的写法</div>
<pre><code># 方式一：编译期资源覆盖（PRODUCT_PACKAGE_OVERLAYS）
# 在 device.mk 里：
PRODUCT_PACKAGE_OVERLAYS += device/&lt;vendor&gt;/&lt;codename&gt;/overlay
# 目录结构要和目标包对应：
# overlay/frameworks/base/core/res/res/values/config.xml

# 方式二：运行时 RRO 模块（Android.bp）
runtime_resource_overlay {
    name: "MyOverlay",
    theme: "MyOverlay",
    certificate: "platform",
    product_specific: true,
    source: ["res"],
}
# 再在 device.mk 里 PRODUCT_PACKAGES += MyOverlay</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>方式</th><th>生效时机</th><th>适合改什么</th></tr></thead><tbody>
<tr><td><code>PRODUCT_PACKAGE_OVERLAYS</code></td><td>编译期合并进目标 APK</td><td>框架默认值、字符串、开关</td></tr>
<tr><td><code>runtime_resource_overlay</code></td><td>运行时动态叠加</td><td>独立模块、可开关的定制</td></tr>
<tr><td><code>PRODUCT_PROPERTY_OVERRIDES</code></td><td>属性默认值</td><td>默认 prop，如 <code>persist.xxx</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>加自定义属性时，别忘了 <code>property_contexts</code> 里的 SELinux 标签，否则服务读不到或读到的不是你以为的属性。改资源也只对“同名资源”有效——名字写错了不会报错，只是不生效，改完一定检查实际界面或 <code>dumpsys</code> 输出。</div></aside>

<h2 id="sec-6">R07.6 去掉预装应用：先查依赖，再删包</h2>
<p>删预装应用不是删一行那么简单：别的模块可能依赖它、默认角色可能指向它、权限白名单里可能还留着它。先查清楚是谁把它加进来的，再动手。</p>
<div class="code">
<div class="code-title">查来源与移除</div>
<pre><code># 1) 看某个模块是被谁加进 PRODUCT_PACKAGES 的
grep -rn "Music" device/ vendor/ build/ 2&gt;/dev/null | grep -i packages
# 2) 在自己的 device.mk 里（inherit 之后）过滤掉
PRODUCT_PACKAGES := $(filter-out Music,$(PRODUCT_PACKAGES))
# 3) 编译后确认产物里没有它
find out/target/product/&lt;codename&gt;/system -name "*Music*"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>风险</th><th>怎么查</th><th>症状</th></tr></thead><tbody>
<tr><td>被别的模块 <code>required</code></td><td>全局 grep 模块名</td><td>编译报缺依赖</td></tr>
<tr><td>默认角色 / 默认应用配置引用</td><td>看 <code>roles</code>、<code>default-permissions</code> 配置</td><td>开机报错或功能异常</td></tr>
<tr><td>privapp 权限白名单还留着</td><td><code>etc/permissions/</code></td><td>一般无害，可一并清掉</td></tr>
<tr><td>系统服务依赖</td><td>logcat</td><td><code>Failed to start</code> / <code>not found</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>删完先清一遍 logcat 再开机，搜 <code>Package</code> 与 <code>not found</code> 相关的错误。删得干净不干净，日志说了算。</div></aside>

<h2 id="sec-7">R07.7 改完怎么验收：一页检查清单</h2>
<div class="tbl"><table>
<thead><tr><th>检查项</th><th>命令</th><th>期望结果</th></tr></thead><tbody>
<tr><td>系统正常启动</td><td><code>adb shell getprop sys.boot_completed</code></td><td><code>1</code></td></tr>
<tr><td>目标包已安装</td><td><code>adb shell pm list packages | grep xxx</code></td><td>能看到包名</td></tr>
<tr><td>特权权限已授予</td><td><code>adb shell dumpsys package xxx | grep -i permission</code></td><td>无 denied</td></tr>
<tr><td>新服务在跑</td><td><code>adb shell getprop | grep init.svc.my_daemon</code></td><td><code>running</code></td></tr>
<tr><td>没有新的 SELinux 拒绝</td><td><code>adb shell "dmesg | grep avc"</code></td><td>无新增 avc denied</td></tr>
<tr><td>属性生效</td><td><code>adb shell getprop persist.xxx</code></td><td>你的值</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">刷机前清日志、刷机后按项核对</div>
<pre><code>adb logcat -c
# 刷入并重启后
adb shell getprop sys.boot_completed
adb shell "dmesg | grep avc: denied | tail -20"
adb logcat -d | grep -iE "FATAL|died|avc|not found" | tail -30</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>验收不用多，把上面这几项做成一条命令或一个脚本，每次刷完先跑它。出问题时第一时间就知道是“没起来、包没装、权限被拒、还是服务没跑”，能省掉大量翻日志的时间。</div></aside>
"""

apply("r04-kernel.html", '<h2 id="sec-5">R04.5 本章自测</h2>', '<h2 id="sec-8">R04.8 本章自测</h2>', R04)
apply("r05-avb.html", '<h2 id="sec-5">R05.5 本章自测</h2>', '<h2 id="sec-8">R05.8 本章自测</h2>', R05)
apply("r07-custom.html", '<h2 id="sec-5">R07.5 本章自测</h2>', '<h2 id="sec-8">R07.8 本章自测</h2>', R07)
