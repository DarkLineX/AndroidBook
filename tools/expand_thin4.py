# -*- coding: utf-8 -*-
"""四节章节扩写第一批：R08 / R09 / R10 / R02。"""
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


R08 = r"""
<h2 id="sec-5">R08.5 域转换：服务怎么跑进自己的域</h2>
<p>光有文件标签还不够。新服务启动时要“换身份”——从 init 的域切换到它自己的域，这一步叫<b>域转换</b>（domain transition）。没配转换时，服务进程会继承 init 的域，行为完全不是你想要的样子。</p>
<div class="code">
<div class="code-title">一个最小服务的策略三件套</div>
<pre><code># my_daemon.te：声明域、可执行文件类型，并声明从 init 转换过来
type my_daemon, domain;
type my_daemon_exec, exec_type, vendor_file_type, file_type;
init_daemon_domain(my_daemon)

# file_contexts：给可执行文件打上 exec 类型（名字必须对上）
/(vendor|system/vendor)/bin/my_daemon u:object_r:my_daemon_exec:s0

# init.rc：常规 service 定义即可，seclabel 可由宏自动推导
service my_daemon /vendor/bin/my_daemon
    class main
    user system
    group system</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>要素</th><th>写在哪</th><th>作用</th></tr></thead><tbody>
<tr><td>域类型 <code>my_daemon</code></td><td><code>my_daemon.te</code></td><td>进程的身份标签</td></tr>
<tr><td><code>my_daemon_exec</code></td><td><code>file_contexts</code></td><td>标记“这个可执行文件可以触发转换”</td></tr>
<tr><td><code>init_daemon_domain(my_daemon)</code></td><td><code>my_daemon.te</code></td><td>展开成转换规则与允许 init 拉起它的规则</td></tr>
<tr><td>服务里的 <code>seclabel</code></td><td><code>init.rc</code></td><td>手工指定域（一般由宏推导，不用手写）</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>服务起不来、<code>ps -Z</code> 里看到的域却是 <code>u:r:init:s0</code>，说明域转换没配成功——可执行文件的标签不是 <code>xxx_exec</code>，或者没写 <code>init_daemon_domain</code>。这时的 <code>avc denied</code> 里 <code>scontext</code> 会是 init，别照着它去给 init 加权限。</div></aside>

<h2 id="sec-6">R08.6 给新服务补规则：从拒绝日志到最小 allow</h2>
<p>补规则的顺序是固定的：<b>复现 → 抓日志 → 生成草稿 → 收紧权限 → 编过 neverallow → 验证</b>。跳过“收紧”这一步，最后会得到一个能跑但谁都能进的门。</p>
<div class="code">
<div class="code-title">从 avc 日志到一条最小规则</div>
<pre><code># 1) 复现问题后抓日志
adb shell "dmesg | grep avc: denied"
# 2) 生成草稿（仅作参考）
adb shell "dmesg | grep avc" | audit2allow
#    allow my_daemon my_data_file:file { getattr open read };
# 3) 用权限宏收紧，写进 my_daemon.te
allow my_daemon my_data_file:file r_file_perms;
# 4) 重编 sepolicy（或整包），刷入再验证</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>需求</th><th>推荐写法</th><th>说明</th></tr></thead><tbody>
<tr><td>只读文件</td><td><code>r_file_perms</code></td><td>只包含读、打开、查属性等</td></tr>
<tr><td>读写文件</td><td><code>rw_file_perms</code></td><td>再加写与截断</td></tr>
<tr><td>创建并读写自己的文件</td><td><code>create_file_perms</code></td><td>还包含创建、删除、改名等</td></tr>
<tr><td>目录遍历</td><td><code>r_dir_perms</code></td><td>单独给 <code>dir</code> 类</td></tr>
<tr><td>套接字通信</td><td><code>unix_socket_connect(...)</code> 等宏</td><td>别手写原始权限集合</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>不要写 <code>allow my_daemon domain:file *;</code> 这种通配，也不要往 <code>unconfined</code> 靠。<code>neverallow</code> 规则会在编译期拦住越界授权——被它拦下是好事，说明你的规则开得太宽了。</div></aside>

<h2 id="sec-7">R08.7 排查清单：标签、域、规则、挂载</h2>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>先查什么</th><th>命令</th></tr></thead><tbody>
<tr><td>服务反复重启</td><td>进程实际在哪个域、有没有 avc</td><td><code>ps -Z | grep my_daemon</code>、<code>dmesg | grep avc</code></td></tr>
<tr><td>报 Permission denied 但没有 avc</td><td>是不是普通 DAC 权限或挂载问题</td><td><code>ls -lZ</code>、<code>mount | grep vendor</code></td></tr>
<tr><td>文件放进去了却找不到</td><td>是不是放错分区、没进镜像</td><td><code>adb shell ls -Z /vendor/etc/</code></td></tr>
<tr><td>Permissive 下正常，Enforcing 下失败</td><td>就是缺规则</td><td>看 permissive 期间的 avc 日志</td></tr>
<tr><td>改了策略却不生效</td><td>目录没被 <code>BOARD_SEPOLICY_DIRS</code> 引入，或改的是另一份</td><td>全局 grep 该 <code>.te</code> 文件名</td></tr>
</tbody></table></div>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>SELinux 像写字楼的<b>门禁卡系统</b>：uid 是你的“员工级别”，而 SELinux 是“你这张卡能进哪些房间、能开哪个柜子”。就算你是总经理（root），没在系统里登记“可以进机房”，闸机照样不放行。遇到刷卡失败，先看闸机记录（avc 日志）里<b>哪张卡、刷哪扇门、要做什么动作</b>，再去补登记或换卡。</p>
</div></aside>
"""

R09 = r"""
<h2 id="sec-5">R09.5 payload.bin 里面长什么样</h2>
<p>A/B OTA 的核心是一个 <code>payload.bin</code>：它由一段清单（manifest）加一串操作组成，每个操作告诉设备“把这块数据写到哪个分区的哪个位置”。用 <code>payload_dumper</code> 可以把它拆回一个个分区镜像。</p>
<div class="code">
<div class="code-title">拆包与看清单</div>
<pre><code># 解出各分区镜像
python payload_dumper.py payload.bin --out images/
ls images/            # boot.img system.img vendor.img ...
# 看包属性（大小、哈希、版本）
cat payload_properties.txt</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>操作类型</th><th>含义</th><th>出现在</th></tr></thead><tbody>
<tr><td><code>REPLACE</code> / <code>REPLACE_BZ</code> / <code>REPLACE_XZ</code></td><td>整段写入（未压缩 / bzip2 / xz）</td><td>全量包为主</td></tr>
<tr><td><code>ZERO</code></td><td>把一段区域填零</td><td>全量、增量都有</td></tr>
<tr><td><code>SOURCE_COPY</code></td><td>从旧分区的某个偏移拷数据到新位置</td><td>增量包</td></tr>
<tr><td><code>SOURCE_BSDIFF</code></td><td>用旧数据做 bsdiff 补丁</td><td>增量包</td></tr>
<tr><td><code>BROTLI_BSDIFF</code></td><td>Brotli 压缩的 bsdiff 补丁</td><td>增量包</td></tr>
<tr><td><code>DISCARD</code></td><td>丢弃一段（对应 TRIM）</td><td>视情况</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>增量包里的 <code>SOURCE_*</code> 操作强依赖旧分区内容的哈希。旧镜像哪怕只差一个字节，apply 也会失败——这也解释了为什么“改过系统之后再刷增量 OTA”经常报错。</div></aside>

<h2 id="sec-6">R09.6 签名与信任链：密钥在哪、谁在验</h2>
<p>设备只认“自己信任的钥匙”。OTA 包里带着签名，设备侧用内置的公钥去验；自己编 ROM 时换了自己的密钥，就必须让设备里的公钥也跟着换，否则官方包刷不进、你的包也过不了验签。</p>
<div class="code">
<div class="code-title">调试用的自签流程</div>
<pre><code># 1) 生成一对测试密钥（正式发布不要用 testkey）
openssl genrsa -out ota_key.pem 2048
openssl rsa -in ota_key.pem -pubout -out ota_key.pub.pem
# 2) 用私钥签 OTA 包
ota_from_target_files -k ota_key.pem target_files.zip ota_update.zip
# 3) 看设备信任的公钥来源（AOSP 常见路径）
adb shell "ls -l /system/etc/security/otacerts.zip"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>密钥</th><th>管什么</th><th>放在哪</th></tr></thead><tbody>
<tr><td>OTA 包签名密钥</td><td>payload / 整包签名</td><td>私钥在构建机；公钥在设备 <code>otacerts</code></td></tr>
<tr><td>AVB vbmeta 密钥</td><td>分区哈希与 vbmeta 签名</td><td>公钥签进 vbmeta / 由 bootloader 校验</td></tr>
<tr><td>platform / releasekey</td><td>系统 APK、镜像签名</td><td>构建目录 <code>certs/</code> 或 <code>build/target/product/security/</code></td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>换了 OTA 公钥的自制系统，官方 OTA 会因为“公钥不匹配”被拒绝——这不是包坏了，是信任链换了。留一份原厂签名密钥对应的完整镜像，方便回滚。</div></aside>

<h2 id="sec-7">R09.7 OTA 失败怎么查：update_engine 日志与槽位状态</h2>
<div class="code">
<div class="code-title">常用排查命令</div>
<pre><code># 1) 看 update_engine 的完整日志
adb logcat -b all | grep -iE "update_engine|payload_consumer"
# 2) 看当前槽位与更新状态
adb shell "update_engine_client --status"
adb shell "getprop ro.boot.slot_suffix"
# 3) 看启动计数与槽位相关属性
adb shell "getprop | grep -iE 'slot|ota'"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>现象</th><th>可能原因</th><th>怎么查</th></tr></thead><tbody>
<tr><td>装到一半报错退出</td><td>增量包与当前系统内容对不上</td><td>换全量包对比；核对版本与指纹</td></tr>
<tr><td><code>signature verification failed</code></td><td>公钥不匹配或包未签名</td><td>核对 <code>otacerts</code> 与签名私钥</td></tr>
<tr><td><code>not enough space</code></td><td>分区比 payload 清单里的尺寸小</td><td>检查分区大小、动态分区 super 配置</td></tr>
<tr><td>重启后还是老系统</td><td>槽位没切过去，或启动失败自动回滚</td><td>看 <code>slot_suffix</code> 与 update_engine 日志</td></tr>
<tr><td>“什么都没发生”</td><td>增量失败后停在旧槽位</td><td><code>logcat -b all</code> 里搜 update_engine</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>排查时先分清是“包的问题”还是“设备状态的问题”：包的问题看签名、清单、版本；设备状态的问题看槽位、剩余空间、<code>ro.boot.slot_suffix</code>。用全量包把变量减少一半，是最快的分诊法。</div></aside>
"""

R10 = r"""
<h2 id="sec-5">R10.5 找一台“模板机”：参考设备怎么选、配置怎么抄</h2>
<p>没人从空白写设备树。移植的第一步是找一台同 SoC、同代机型的参考设备，把它的 device / vendor 配置当模板，再对着自己设备的原件一项项核对。</p>
<div class="tbl"><table>
<thead><tr><th>来源</th><th>能拿到什么</th><th>要注意</th></tr></thead><tbody>
<tr><td>LineageOS 等社区项目的 GitHub</td><td>device / vendor / kernel 完整树</td><td>分支要和你用的 AOSP 版本对得上</td></tr>
<tr><td>厂商开源包（GPL 要求）</td><td>内核源码、部分 HAL 源码</td><td>常只放内核，不提供 device 树</td></tr>
<tr><td>原厂固件包</td><td>boot / vendor / system / dtbo 镜像</td><td>用来提取 blobs 和 dtb，不能直接当源码用</td></tr>
<tr><td>社区机型树（相近机型）</td><td>BoardConfig、init、sepolicy 参考</td><td>分区大小、外设、HAL 可能有差异</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">先摆好目录，再逐个 clone</div>
<pre><code>mkdir -p device/&lt;vendor&gt;/&lt;codename&gt;
mkdir -p vendor/&lt;vendor&gt;/&lt;codename&gt;
mkdir -p kernel/&lt;vendor&gt;/&lt;codename&gt;
# 然后放入（或 clone）对应仓库，确认 BoardConfig 里的内核路径指向它
grep -rn "TARGET_KERNEL_SOURCE\|BOARD_KERNEL_BINARIES" device/&lt;vendor&gt;/&lt;codename&gt;/BoardConfig.mk</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>抄配置不是抄一行就完事：<code>BoardConfig.mk</code> 里的分区大小、内核路径、dtb 列表、<code>PRODUCT_DEVICE</code> 都要能和你设备上的原件对上。建议把“参考设备配置”和“我的设备实际值”并排记一页差异表，后面每次卡住都回来对一遍。</div></aside>

<h2 id="sec-6">R10.6 首启调试：串口、pstore 与“连 adb 都进不去”的最后一公里</h2>
<p>移植时最常见的卡关是“刷完不开机、adb 也连不上”。这时能救你的只有两样：串口控制台，和上一次启动留下的内核日志（pstore / ramoops）。</p>
<div class="code">
<div class="code-title">拿到上次崩溃的内核日志</div>
<pre><code># 1) pstore：内核 panic 后会把日志留在 /sys/fs/pstore
adb shell "ls /sys/fs/pstore/"
adb shell "cat /sys/fs/pstore/console-ramoops-0 | tail -100"
# 2) 有串口的设备：直接看从 bootloader 到内核的打印
minicom -D /dev/ttyUSB0 -b 115200
# 3) 能看到 adb 之后，确认 init 跑到哪
adb shell "getprop | grep -E 'init.svc|sys.boot_completed'"</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>手段</th><th>能看到什么</th><th>前提</th></tr></thead><tbody>
<tr><td>串口 UART</td><td>bootloader、内核、init 的全部打印</td><td>设备引出串口或测试点</td></tr>
<tr><td>pstore / ramoops</td><td>上次 panic / oops 的内核日志</td><td>内核开了 pstore，且能拿到 root 或 userdebug</td></tr>
<tr><td><code>adb logcat</code> / <code>dmesg</code></td><td>init 之后的服务与框架日志</td><td>系统能起 adbd</td></tr>
<tr><td>旧内核的 <code>last_kmsg</code></td><td>上次启动的内核日志</td><td>老设备、老内核</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>无限重启时，先看 pstore 里 panic 的<b>最后一行</b>：是空指针解引用、是 AVB 校验失败、还是挂载根文件系统失败——这三种对应的修法完全不同。没有日志的情况下乱改配置，只会把问题越改越多。</div></aside>

<h2 id="sec-7">R10.7 从“能开机”到“能日常用”：功能验收的顺序</h2>
<p>能开机之后，按依赖关系逐个点亮功能：先屏幕和触控（不然没法操作），再网络（不然没法抓日志、装工具），然后音频、相机、传感器，最后才是电源和温控这类长期稳定性。</p>
<div class="tbl"><table>
<thead><tr><th>功能</th><th>先看什么</th><th>常见卡点</th></tr></thead><tbody>
<tr><td>显示与触控</td><td><code>/proc/bus/input/devices</code>、surfaceflinger 日志</td><td>设备树里触控节点没使能、中断脚或 GPIO 写错</td></tr>
<tr><td>WiFi</td><td><code>wpa_supplicant</code> 日志、<code>/vendor/firmware</code></td><td>缺固件文件、MAC 地址没写、HAL 不匹配</td></tr>
<tr><td>移动网络</td><td>RIL 服务日志</td><td>基带固件缺失、RIL 库版本不对</td></tr>
<tr><td>音频</td><td>audio HAL 日志、<code>mixer_paths.xml</code></td><td>缺配置文件或权限</td></tr>
<tr><td>相机</td><td>camera provider 日志</td><td>HAL 与 vendor 库版本不匹配</td></tr>
<tr><td>传感器</td><td>sensors HAL 日志</td><td>校准文件缺失、权限不对</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div>每修好一个功能，就把它提交成一个 commit 并打一个能开机的基线包。后面某个改动把系统弄崩时，<code>git bisect</code> 或直接回退到上一个基线，比从零再调一遍省得多。</div></aside>
"""

R02 = r"""
<h2 id="sec-5">R02.5 产品定义怎么被 lunch 选中：AndroidProducts.mk 到 product.mk</h2>
<p>构建系统找到一台设备靠一条固定的路：<code>AndroidProducts.mk</code> 列出产品 makefile，产品 makefile 用 <code>inherit-product</code> 把 device.mk 和 vendor.mk 串起来，最后 <code>lunch</code> 用“产品名-变体”把你选中。</p>
<div class="code">
<div class="code-title">三份文件的写法</div>
<pre><code># AndroidProducts.mk
PRODUCT_MAKEFILES := $(LOCAL_DIR)/codename.mk

# codename.mk（产品定义）
$(call inherit-product, device/&lt;vendor&gt;/&lt;codename&gt;/device.mk)
$(call inherit-product, vendor/&lt;vendor&gt;/&lt;codename&gt;/codename-vendor.mk)
PRODUCT_NAME := aosp_codename
PRODUCT_DEVICE := codename
PRODUCT_BRAND := &lt;vendor&gt;
PRODUCT_MODEL := Codename

# 之后 lunch 时用的名字
# lunch aosp_codename-userdebug</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>变量</th><th>作用</th><th>示例</th></tr></thead><tbody>
<tr><td><code>PRODUCT_NAME</code></td><td>lunch 菜单里的产品名（变体由后缀指定）</td><td><code>aosp_codename</code></td></tr>
<tr><td><code>PRODUCT_DEVICE</code></td><td>机型代号，决定输出目录 <code>out/target/product/&lt;device&gt;</code></td><td><code>codename</code></td></tr>
<tr><td><code>PRODUCT_BRAND</code> / <code>MODEL</code> / <code>MANUFACTURER</code></td><td>写进系统属性的 ro.product.*</td><td>品牌 / 型号名</td></tr>
<tr><td><code>PRODUCT_PACKAGES</code></td><td>装进镜像的模块列表</td><td>APK、服务、库</td></tr>
<tr><td><code>PRODUCT_COPY_FILES</code></td><td>直接拷贝到镜像的文件</td><td>配置文件、权限文件</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">要点</span><div><code>lunch aosp_codename-userdebug</code> 里的 <code>userdebug</code> 是构建变体，不是 PRODUCT_NAME 的一部分。同一个产品名可以配 <code>user</code> / <code>userdebug</code> / <code>eng</code> 三种变体，选哪种取决于你要调试还是发布。</div></aside>

<h2 id="sec-6">R02.6 分区表与 fstab：大小、槽位、挂载</h2>
<p>分区相关的配置有两处：<code>BoardConfig.mk</code> 决定“镜像打多大、动态分区怎么分”，<code>fstab</code> 决定“开机时这些分区怎么挂”。两边写的分区名必须完全一致。</p>
<div class="code">
<div class="code-title">BoardConfig.mk 里的动态分区配置（示意）</div>
<pre><code>BOARD_SUPER_PARTITION_SIZE := 9126805504
BOARD_SUPER_PARTITION_GROUPS := main
BOARD_MAIN_SIZE := 9122611200
BOARD_MAIN_PARTITION_LIST := system system_ext product vendor odm
BOARD_USES_METADATA_PARTITION := true</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="code">
<div class="code-title">fstab 里的挂载项（示意）</div>
<pre><code>system   /system   ext4  ro,barrier=1,discard   wait,slotselect,avb=vbmeta
vendor   /vendor   ext4  ro,barrier=1,discard   wait,slotselect,avb
product  /product  ext4  ro,barrier=1,discard   wait,slotselect,avb=vbmeta_system</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>配置</th><th>写在哪</th><th>作用</th></tr></thead><tbody>
<tr><td>分区大小 <code>BOARD_&lt;group&gt;_SIZE</code></td><td>BoardConfig.mk</td><td>打包时检查镜像是否超限</td></tr>
<tr><td>分区列表 <code>BOARD_&lt;group&gt;_PARTITION_LIST</code></td><td>BoardConfig.mk</td><td>哪些分区放进 super</td></tr>
<tr><td><code>slotselect</code></td><td>fstab</td><td>A/B 设备自动加 <code>_a</code> / <code>_b</code> 后缀</td></tr>
<tr><td><code>avb</code> / <code>avb=vbmeta_system</code></td><td>fstab</td><td>挂载时触发 AVB 校验，并指定用哪份 vbmeta</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>分区的 GPT 名、fstab 里的名、fastboot 命令里的名必须完全一致。写了 <code>slotselect</code> 就别在 fstab 里写死 <code>vendor_a</code>，否则非活动槽的挂载会出错。</div></aside>

<h2 id="sec-7">R02.7 一次完整构建：从 lunch 到 out/ 里都有什么</h2>
<div class="code">
<div class="code-title">从选中设备到产物</div>
<pre><code>source build/envsetup.sh
lunch aosp_codename-userdebug
m -j$(nproc) systemimage vendorimage bootimage vbmeta_image
ls out/target/product/codename/
# system.img vendor.img boot.img vbmeta.img super.img android-info.txt</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>产物</th><th>对应分区</th><th>内容从哪来</th></tr></thead><tbody>
<tr><td><code>boot.img</code></td><td>boot</td><td>内核 + ramdisk</td></tr>
<tr><td><code>vendor.img</code></td><td>vendor</td><td>vendor blobs + HAL</td></tr>
<tr><td><code>system.img</code></td><td>system</td><td>AOSP + product 配置</td></tr>
<tr><td><code>vbmeta.img</code></td><td>vbmeta</td><td>AVB 对分区哈希的签名</td></tr>
<tr><td><code>super.img</code></td><td>super</td><td>动态分区打包结果</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>报 <code>partition size exceeded</code> 时，要么回头调大 BoardConfig 的分区大小，要么从 <code>PRODUCT_PACKAGES</code> 里精简几个不需要的模块。先看构建日志里是哪个分区超了，再决定动哪边。</div></aside>
"""

apply("r08-selinux.html", '<h2 id="sec-5">R08.5 本章自测</h2>', '<h2 id="sec-8">R08.8 本章自测</h2>', R08)
apply("r09-ota.html", '<h2 id="sec-5">R09.5 本章自测</h2>', '<h2 id="sec-8">R09.8 本章自测</h2>', R09)
apply("r10-porting.html", '<h2 id="sec-5">R10.5 本章自测</h2>', '<h2 id="sec-8">R10.8 本章自测</h2>', R10)
apply("r02-device.html", '<h2 id="sec-5">R02.5 本章自测</h2>', '<h2 id="sec-8">R02.8 本章自测</h2>', R02)
