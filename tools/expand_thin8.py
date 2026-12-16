# -*- coding: utf-8 -*-
"""R03-soong 补到 7 节：新增 R03.5 / R03.6。"""
import io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "ch", "r03-soong.html")
s = io.open(p, encoding="utf-8").read()
old_test = '<h2 id="sec-5">R03.5 本章自测</h2>'
new_test = '<h2 id="sec-7">R03.7 本章自测</h2>'
if new_test in s:
    print("skip"); raise SystemExit
BLOCK = r"""
<h2 id="sec-5">R03.5 常用属性速查：defaults、visibility、required、enabled</h2>
<p>写 <code>Android.bp</code> 最容易卡住的不是源文件和依赖，而是“为什么这个模块没编”“为什么别的模块引用我被拒绝”。答案通常藏在 <code>visibility</code>、<code>enabled</code>、<code>required</code> 这几个属性里。</p>
<div class="code">
<div class="code-title">用 cc_defaults 抽公共配置</div>
<pre><code>cc_defaults {
    name: "my_defaults",
    cflags: ["-Wall", "-Werror"],
    shared_libs: ["liblog"],
}
cc_binary {
    name: "my_daemon",
    defaults: ["my_defaults"],
    srcs: ["main.cpp"],
    vendor: true,
}</code></pre>
<button class="copy" type="button">复制</button>
</div>
<div class="tbl"><table>
<thead><tr><th>属性</th><th>作用</th><th>常见用途</th></tr></thead><tbody>
<tr><td><code>defaults</code></td><td>继承一组预设属性</td><td>多个模块共用编译选项</td></tr>
<tr><td><code>visibility</code></td><td>谁能依赖这个模块</td><td>跨目录引用被拒时加白名单</td></tr>
<tr><td><code>enabled</code></td><td>是否参与构建（默认 true）</td><td>临时关掉某个模块</td></tr>
<tr><td><code>required</code></td><td>强制随镜像安装，但不需要链接</td><td>配套的 rc、配置、数据文件</td></tr>
<tr><td><code>vendorspecific</code> 相关</td><td>只允许 vendor 侧引用</td><td>VNDK / vendor 隔离</td></tr>
</tbody></table></div>
<aside class="note"><span class="note-tag">踩坑</span><div>报 “module ... is not visible to ...” 不是模块写错了，是 <code>visibility</code> 白名单没放行。给自己的模块加上对方可见的 <code>visibility: ["//...</code> 即可；但别随手写 <code>"//..."</code> 全放开，那等于取消隔离。</div></aside>

<h2 id="sec-6">R03.6 从 Android.mk 迁到 Android.bp：对照表与迁移顺序</h2>
<p>老代码和很多厂商代码还在用 <code>Android.mk</code>。看懂两边的对应关系，迁移或混读都很快：Make 的变量在 Blueprint 里基本都有一个一对一的新名字。</p>
<div class="tbl"><table>
<thead><tr><th>Android.mk</th><th>Android.bp</th><th>说明</th></tr></thead><tbody>
<tr><td><code>LOCAL_MODULE</code></td><td><code>name</code></td><td>模块名</td></tr>
<tr><td><code>LOCAL_SRC_FILES</code></td><td><code>srcs</code></td><td>源文件列表</td></tr>
<tr><td><code>LOCAL_SHARED_LIBRARIES</code></td><td><code>shared_libs</code></td><td>动态库依赖</td></tr>
<tr><td><code>LOCAL_STATIC_LIBRARIES</code></td><td><code>static_libs</code></td><td>静态库依赖</td></tr>
<tr><td><code>LOCAL_CFLAGS</code></td><td><code>cflags</code></td><td>编译选项</td></tr>
<tr><td><code>LOCAL_VENDOR_MODULE</code></td><td><code>vendor: true</code></td><td>装到 vendor 分区</td></tr>
<tr><td><code>include $(BUILD_EXECUTABLE)</code></td><td><code>cc_binary { ... }</code></td><td>可执行文件</td></tr>
<tr><td><code>include $(BUILD_SHARED_LIBRARY)</code></td><td><code>cc_library_shared { ... }</code></td><td>动态库</td></tr>
</tbody></table></div>
<div class="code">
<div class="code-title">一个 Make 模块与它的 bp 等价写法</div>
<pre><code># Android.mk
LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE := my_daemon
LOCAL_SRC_FILES := main.cpp
LOCAL_SHARED_LIBRARIES := liblog
LOCAL_VENDOR_MODULE := true
include $(BUILD_EXECUTABLE)

// 等价的 Android.bp
cc_binary {
    name: "my_daemon",
    srcs: ["main.cpp"],
    shared_libs: ["liblog"],
    vendor: true,
}</code></pre>
<button class="copy" type="button">复制</button>
</div>
<aside class="note"><span class="note-tag">要点</span><div>迁移时注意两点：一是<b>同名模块冲突</b>——整个构建里不能有两个同名模块，替换前先全局搜一下模块名；二是 Make 里的条件分支和变量在 bp 里不直接可用，复杂逻辑要拆成多个模块或用 <code>soong_config</code>。</div></aside>
"""
i_test = s.index(old_test)
i_deep = s.find('<h2 id="deep-1">')
pos = i_deep if (i_deep != -1 and i_deep < i_test) else i_test
s = s[:pos] + BLOCK.strip() + "\n\n" + s[pos:]
s = s.replace(old_test, new_test)
io.open(p, "w", encoding="utf-8").write(s)
print("updated r03-soong.html", len(s))
