# -*- coding: utf-8 -*-
"""新增 03B 章：Google 认证 TEE 证书（keybox）与免解 BL 三绿，并接入导航与分页。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import booklib as B

BODY = r'''
<p class="lead">上一章讲的是“硬件证明为什么可信”。这一章讲现实里最常被问到的一件事：手机解了 BL、甚至 root 了，怎么还能拿到 Play Integrity 的 STRONG（俗称三绿）？答案通常落在一份叫 <code>keybox.xml</code> 的文件上。</p>

<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>先记住一句话：<b>三绿不是“证明你这台手机没问题”，而是“证明你交上来的这张证书没问题”。</b>证书是芯片在工厂里用硬件密钥签的，它天生自洽；至于这张证书是不是你这台手机现签的、你的手机现在是什么状态，服务端其实看不到。</p>
<p>所以“免解 BL 三绿”的整条技术路线可以浓缩成一句：<b>不去骗 TEE，而是把 TEE 吐出来的那份证书，在交给 App 之前换掉。</b></p>
</div></aside>

<h2 id="sec-1">03B.1 先把“免解 BL 三绿”这句话拆开</h2>
<p>“免解 BL”这三个字其实有点误导。准确说，它不是“不用解锁就能过”，而是<b>“解锁了也能过”</b>——手机已经解了 BL、甚至 root 了，但 Play Integrity 仍然返回 STRONG。要做到这一点，得同时满足两件事：</p>
<ul>
<li><b>证书链能验通</b>：App 拿到的 attestation 证书链，必须能一路验到 Google 的硬件证明根证书。</li>
<li><b>证书里的状态是“好”的</b>：<code>verifiedBootState = GREEN</code>、<code>deviceLocked = true</code>，补丁级别也要看着正常。</li>
</ul>
<p>解锁 BL 之后，真实 TEE 签出来的证书会写 <code>ORANGE</code>、<code>deviceLocked = false</code>，这一条就卡死了。于是只剩两条路：要么让 TEE 说假话（极难），要么把证书换掉（现实得多）。</p>

<figure class="flow" data-key="kb_what">
  <figcaption class="flow-head">
    <span class="flow-badge">流程图</span>
    <b class="flow-title">一次 attestation 请求，从 App 到 TEE 再回来</b>
    <span class="flow-sub">证书在 TEE 里现签；拦截点就在“回来”的路上</span>
  </figcaption>
  <div class="flow-body">
    <div class="flow-node"><span class="flow-num">1</span><span class="flow-text">App 调 Keystore，请求生成密钥并签发 attestation 证书，带上一个随机 challenge</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">2</span><span class="flow-text">请求经 Binder 进入 Keystore2，再下到 TEE（QSEE / Trusty）</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">3</span><span class="flow-text">TEE 生成密钥对，用厂商 Attestation Key 签出叶子证书，扩展里写入当前启动状态</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">4</span><span class="flow-text">证书链（叶子 + 中间 + 根）沿原路返回，交给 App</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">5</span><span class="flow-text">App 把证书链发给 Google 的 Play Integrity 服务端验签、验字段、出结论</span></div>
  </div>
</figure>
<figure class="anim" data-delay="880" data-n="5" data-key="a_kb_chain">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">keybox 证书链：从叶子一路验到 Google 根</span>
  </div>
  <p class="anim-sub">看签名 → 查有效期 → 验扩展 → 对根指纹</p>
  <div class="anim-stage">
    <img class="anim-frame" src="../assets/anim/a_kb_chain/f00.png" alt="keybox 证书链 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / 5</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>App 收到 attestation 证书链，第一张是绑定当前公钥的叶子证书</span></div>
  <div class="anim-steps">
    <button type="button" data-i="0">1. App 收到 attestation 证书链，第一张是绑定当前公钥的叶子证书</button>
    <button type="button" data-i="1">2. 用中间证书的公钥验证叶子证书的签名，确认叶子确实由它签发</button>
    <button type="button" data-i="2">3. 再用 Google 硬件证明根证书的公钥验证中间证书的签名</button>
    <button type="button" data-i="3">4. 把链尾的根证书与本地内置的根做逐字节比对，防止换根</button>
    <button type="button" data-i="4">5. 验签通过后读出叶子里的 KeyDescription 扩展：GREEN、locked、补丁级别</button>
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="../assets/anim/a_kb_chain.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">["App 收到 attestation 证书链，第一张是绑定当前公钥的叶子证书", "用中间证书的公钥验证叶子证书的签名，确认叶子确实由它签发", "再用 Google 硬件证明根证书的公钥验证中间证书的签名", "把链尾的根证书与本地内置的根做逐字节比对，防止换根", "验签通过后读出叶子里的 KeyDescription 扩展：GREEN、locked、补丁级别"]</script>

<h2 id="sec-2">03B.2 keybox 是什么：一份从真机工厂里流出的证书</h2>
<p>先纠正一个常见误解：<b>keybox 不是“破解工具”，它是一份证书材料。</b>它的结构大致长这样：</p>
<pre><code>&lt;?xml version="1.0"?&gt;
&lt;AndroidAttestation&gt;
  &lt;NumberOfKeyboxes&gt;1&lt;/NumberOfKeyboxes&gt;
  &lt;Keybox DeviceID="..."&gt;
    &lt;Key algorithm="ecdsa"&gt;
      &lt;PrivateKey format="pem"&gt;-----BEGIN PRIVATE KEY----- ... &lt;/PrivateKey&gt;
      &lt;CertificateChain format="pem"&gt;
        &lt;Certificate&gt;叶子证书：绑定 AK 公钥 + attestation 扩展&lt;/Certificate&gt;
        &lt;Certificate&gt;中间证书：厂商签发&lt;/Certificate&gt;
        &lt;Certificate&gt;根证书：Google 硬件证明根&lt;/Certificate&gt;
      &lt;/CertificateChain&gt;
    &lt;/Key&gt;
  &lt;/Keybox&gt;
&lt;/AndroidAttestation&gt;</code></pre>
<p>里面最关键的是三样东西：</p>
<div class="tbl"><table>
<thead><tr><th>字段</th><th>是什么</th><th>为什么关键</th></tr></thead>
<tbody>
<tr><td><code>PrivateKey</code></td><td>Attestation Key（AK）私钥</td><td>用来给后续的“密钥认证”签名，必须和证书里的公钥配对</td></tr>
<tr><td><code>CertificateChain</code></td><td>三张证书组成的链</td><td>服务端靠它验到 Google 根，链断一张就全废</td></tr>
<tr><td>扩展字段</td><td>boot 状态、锁定状态、补丁级别、challenge 等</td><td>这些字段是服务端判断“设备可信”的直接依据</td></tr>
</tbody></table></div>
<p>那这些证书从哪来？正常情况下，是每一台真机在出厂产线上，由 TEE 生成一对 AK，再让厂商的中间证书签出一张叶子证书。这份材料如果被从某些工程机、售后工具或泄露的产线数据里导出，就成了一份“通用的 keybox”。</p>

<figure>
<img src="../assets/f_kb01_chain.png" alt="keybox 证书链与信任根" width="1080">
<figcaption><b>图 3B-1</b><span>一份 keybox 里的三张证书，以及它们如何一路验到 Google 根</span></figcaption>
</figure>

<aside class="note"><span class="note-tag">要点</span><div>
keybox 的证书里记录的是<b>签发那一刻那台机器</b>的状态，不是你现在这台机器。所以拿它来用，本质上是“借用别人的身份”。这也决定了它的两个天然破绽：<b>会被吊销</b>、<b>会和人重复</b>。
</div></aside>

<h2 id="sec-3">03B.3 证书链是怎么验的：一条不能断的信任线</h2>
<p>服务端拿到证书链之后，验签顺序是从下往上：</p>
<figure class="flow" data-key="kb_verify_chain">
  <figcaption class="flow-head">
    <span class="flow-badge">流程图</span>
    <b class="flow-title">验签五步：叶子 → 中间 → 根 → 扩展 → challenge</b>
    <span class="flow-sub">每一级都用上一级的公钥验证下一级的签名</span>
  </figcaption>
  <div class="flow-body">
    <div class="flow-node"><span class="flow-num">1</span><span class="flow-text">取叶子证书，确认它绑定的公钥与本次请求的密钥一致</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">2</span><span class="flow-text">用中间证书的公钥验证叶子证书的签名</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">3</span><span class="flow-text">用 Google 硬件证明根证书的公钥验证中间证书的签名</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">4</span><span class="flow-text">把链尾根证书与本地内置的根做逐字节比对，防止“换根”</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">5</span><span class="flow-text">解析叶子里的 KeyDescription 扩展，读出启动状态与 challenge</span></div>
  </div>
</figure>
<p>在本地用 OpenSSL 看一份 keybox 里的证书，命令很简单：</p>
<pre><code># 把三张证书拆出来
csplit -z keybox.pem '/-----BEGIN CERTIFICATE-----/' '{*}' 2&gt;/dev/null

# 看叶子证书的扩展字段
openssl x509 -in xx01 -noout -text | sed -n '/Android Key Attestation/,/Signature Algorithm/p'

# 手动验一遍链
openssl verify -CAfile root.pem -untrusted intermediate.pem leaf.pem</code></pre>
<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>验签这件事，本质上就是“盖章验章”：叶子证书上盖着中间证书的章，中间证书上盖着根的章，根证书的章是它自己盖的。服务端只要信根，就能顺着章一路信到叶子。</p>
<p>所以伪造者的难点不在“造一张假证书”，而在“造一张能盖出同样章、还能对上根指纹的证书”——那需要根私钥，而根私钥在 Google 手里。</p>
</div></aside>

<h2 id="sec-4">03B.4 Tricky Store 的拦截点：证书链与 boot 状态</h2>
<p>既然造不出真证书，那就换。Tricky Store 这类方案干的事情，可以用一句话概括：<b>不碰 TEE，只在“结果返回上层”的路上把它换掉。</b></p>
<figure>
<img src="../assets/f_kb02_inject.png" alt="免解 BL 三绿的注入路径" width="1080">
<figcaption><b>图 3B-2</b><span>请求照常进 TEE，返回时被拦截层替换成 keybox 的证书链，同时伪造 boot 状态读取</span></figcaption>
</figure>
<p>具体有两个拦截点，缺一不可：</p>
<div class="tbl"><table>
<thead><tr><th>拦截点</th><th>拦什么</th><th>换成什么</th></tr></thead>
<tbody>
<tr><td>证书链返回处</td><td>Keystore 返回给 App 的 attestation 证书链</td><td>keybox 里的叶子证书 + 完整链</td></tr>
<tr><td>boot 状态读取处</td><td><code>verifiedBootState</code>、<code>deviceLocked</code>、补丁级别等系统属性</td><td>GREEN / true / 指定的补丁级别</td></tr>
</tbody></table></div>
<p>为什么要同时拦？因为 Play Integrity 不只是看证书，它还会综合设备上报的状态。如果证书说 GREEN，但系统属性说 ORANGE，两边对不上，照样掉档。</p>
<figure class="anim" data-delay="900" data-n="5" data-key="a_kb_inject">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">拦截替换：不碰 TEE，只换回来的那份证书</span>
  </div>
  <p class="anim-sub">请求照发 → 返回被换 → 上层以为 TEE 说了 GREEN</p>
  <div class="anim-stage">
    <img class="anim-frame" src="../assets/anim/a_kb_inject/f00.png" alt="拦截替换 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / 5</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>App 通过 Keystore 发起 attestation 请求，带上 challenge 与密钥参数</span></div>
  <div class="anim-steps">
    <button type="button" data-i="0">1. App 通过 Keystore 发起 attestation 请求，带上 challenge 与密钥参数</button>
    <button type="button" data-i="1">2. 请求照常进入 Keystore2，TEE 也会真的生成一份证明</button>
    <button type="button" data-i="2">3. 在结果返回给上层的路上，拦截层把叶子证书换成 keybox 里的那一张</button>
    <button type="button" data-i="3">4. 替换时把 keybox 的中间证书与根证书一起附上，保证链能走通</button>
    <button type="button" data-i="4">5. 上层验签成功，读到的 boot 状态是 GREEN、deviceLocked 为 true，于是 STRONG 通过</button>
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="../assets/anim/a_kb_inject.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">["App 通过 Keystore 发起 attestation 请求，带上 challenge 与密钥参数", "请求照常进入 Keystore2，TEE 也会真的生成一份证明", "在结果返回给上层的路上，拦截层把叶子证书换成 keybox 里的那一张", "替换时把 keybox 的中间证书与根证书一起附上，保证链能走通", "上层验签成功，读到的 boot 状态是 GREEN、deviceLocked 为 true，于是 STRONG 通过"]</script>

<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>把这一节想成快递：App 下单要一份“设备健康证明”，TEE 真的做了并寄出，拦截层在半路把包裹里的文件换成另一份已经盖好章的。收件人（服务端）只看文件，看不出寄件人中途被调包。</p>
<p>但调包有个前提：换进去的那份文件，得和“这次订单的编号（challenge）”对得上。这就是下一节要讲的东西。</p>
</div></aside>

<h2 id="sec-5">03B.5 服务器那一侧：Play Integrity 到底验了什么</h2>
<p>很多人以为服务端只验“链通不通”，其实它验的东西要多得多：</p>
<figure class="flow" data-key="kb_server">
  <figcaption class="flow-head">
    <span class="flow-badge">流程图</span>
    <b class="flow-title">服务端的五道检查</b>
    <span class="flow-sub">链、challenge、启动状态、锁定状态、设备指纹</span>
  </figcaption>
  <div class="flow-body">
    <div class="flow-node"><span class="flow-num">1</span><span class="flow-text">验证书链：叶子 → 中间 → Google 硬件证明根</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">2</span><span class="flow-text">验 challenge：证书里的 attestationChallenge 必须等于本次下发的随机数</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">3</span><span class="flow-text">验启动状态：verifiedBootState 必须是 GREEN</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">4</span><span class="flow-text">验锁定状态：deviceLocked 必须是 true</span></div>
    <div class="flow-arrow" aria-hidden="true"><span>↓</span></div>
    <div class="flow-node"><span class="flow-num">5</span><span class="flow-text">验设备指纹：型号、补丁级别等与 Google 认证记录相符</span></div>
  </div>
</figure>
<figure class="anim" data-delay="900" data-n="5" data-key="a_kb_verify">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">服务器那一侧：Play Integrity 到底验了什么</span>
  </div>
  <p class="anim-sub">验链 → 验 challenge → 验字段 → 看设备指纹</p>
  <div class="anim-stage">
    <img class="anim-frame" src="../assets/anim/a_kb_verify/f00.png" alt="服务器验签 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / 5</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>第一步验链：叶子 → 中间 → Google 硬件证明根，任何一级签名不对直接拒</span></div>
  <div class="anim-steps">
    <button type="button" data-i="0">1. 第一步验链：叶子 → 中间 → Google 硬件证明根，任何一级签名不对直接拒</button>
    <button type="button" data-i="1">2. 第二步验 challenge：证书里的 attestationChallenge 必须等于本次下发的随机数，防重放</button>
    <button type="button" data-i="2">3. 第三步验启动状态：verifiedBootState 必须是 GREEN</button>
    <button type="button" data-i="3">4. 第四步验锁定：deviceLocked 必须是 true，解锁过的设备拿不到 STRONG</button>
    <button type="button" data-i="4">5. 第五步看设备指纹：型号、补丁级别等要与 Google 的认证记录对得上，否则降档</button>
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="../assets/anim/a_kb_verify.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">["第一步验链：叶子 → 中间 → Google 硬件证明根，任何一级签名不对直接拒", "第二步验 challenge：证书里的 attestationChallenge 必须等于本次下发的随机数，防重放", "第三步验启动状态：verifiedBootState 必须是 GREEN", "第四步验锁定：deviceLocked 必须是 true，解锁过的设备拿不到 STRONG", "第五步看设备指纹：型号、补丁级别等要与 Google 的认证记录对得上，否则降档"]</script>

<h2 id="sec-6">03B.6 四个破绽：为什么“能过”不等于“没问题”</h2>
<p>keybox 方案之所以能骗过 Play Integrity，是因为它交上去的东西<b>确实自洽</b>。但它有三处“自洽不了”的地方，检测方就从这里翻盘：</p>
<div class="tbl"><table>
<thead><tr><th>破绽</th><th>表现</th><th>检测方怎么查</th></tr></thead>
<tbody>
<tr><td>challenge 对不上</td><td>换进去的证书里没有本次随机数，或随机数是旧的</td><td>每次请求下发新随机数，核对证书里的 attestationChallenge</td></tr>
<tr><td>多设备共用</td><td>一堆机器返回同一张叶子证书、同一个序列号</td><td>统计证书指纹与序列号，跨设备去重</td></tr>
<tr><td>字段与系统矛盾</td><td>证书写 Pixel 8 / 补丁 2024-01，系统 Build 却是别的</td><td>对比 <code>Build.MODEL</code>、补丁级别等运行时信息</td></tr>
<tr><td>时延异常</td><td>拦截替换比真实 TEE 快一个数量级</td><td>统计 attestation 调用耗时分布</td></tr>
</tbody></table></div>
<figure class="anim" data-delay="900" data-n="5" data-key="a_kb_detect">
  <div class="anim-head">
    <span class="anim-badge">动图演示</span>
    <span class="anim-title">检测方的翻盘：不看结果，看一致性</span>
  </div>
  <p class="anim-sub">证书 vs 运行时 → 多次请求 → 多设备 → 时延分布</p>
  <div class="anim-stage">
    <img class="anim-frame" src="../assets/anim/a_kb_detect/f00.png" alt="一致性检测 第 1 帧" width="1000">
    <button class="anim-big" type="button" aria-label="播放">▶</button>
  </div>
  <div class="anim-bar">
    <button class="anim-play" type="button">▶ 播放</button>
    <button class="anim-prev" type="button" title="上一帧">‹</button>
    <div class="anim-track"><div class="anim-fill"></div></div>
    <button class="anim-next" type="button" title="下一帧">›</button>
    <span class="anim-count">1 / 5</span>
  </div>
  <div class="anim-caption"><b>第 1 步</b><span>把证书里的机型、补丁级别与运行时能读到的 Build 信息逐项比对，矛盾即露馅</span></div>
  <div class="anim-steps">
    <button type="button" data-i="0">1. 把证书里的机型、补丁级别与运行时能读到的 Build 信息逐项比对，矛盾即露馅</button>
    <button type="button" data-i="1">2. 连续发起多次请求：challenge 必须每次不同，uniqueId 必须稳定但不与他人重复</button>
    <button type="button" data-i="2">3. 在多台设备上收集证书链，若出现完全相同的序列号或公钥，说明共用了同一份 keybox</button>
    <button type="button" data-i="3">4. 统计 attestation 调用耗时：真实 TEE 有固定开销，拦截替换往往快一个数量级</button>
    <button type="button" data-i="4">5. 断开网络再请求：能立刻成功说明是本地替换，需要联网才成功则可能是转发</button>
  </div>
  <noscript><p>动图需要 JavaScript；也可查看 <a href="../assets/anim/a_kb_detect.gif">GIF 自动播放版</a>。</p></noscript>
</figure>
<script type="application/json" class="anim-data">["把证书里的机型、补丁级别与运行时能读到的 Build 信息逐项比对，矛盾即露馅", "连续发起多次请求：challenge 必须每次不同，uniqueId 必须稳定但不与他人重复", "在多台设备上收集证书链，若出现完全相同的序列号或公钥，说明共用了同一份 keybox", "统计 attestation 调用耗时：真实 TEE 有固定开销，拦截替换往往快一个数量级", "断开网络再请求：能立刻成功说明是本地替换，需要联网才成功则可能是转发"]</script>

<h2 id="sec-7">03B.7 动手：把 keybox 拆开看</h2>
<p>拿到一份 keybox.xml，第一件事是把它拆开，确认链是否完整、字段是否对得上。下面是一段最小的 Python 检查脚本：</p>
<pre><code>import xml.etree.ElementTree as ET
from cryptography import x509
from cryptography.hazmat.primitives import serialization

tree = ET.parse("keybox.xml")
key = tree.find(".//Key")
priv_pem = key.find("PrivateKey").text.encode()
priv = serialization.load_pem_private_key(priv_pem, password=None)

certs = [x509.load_pem_x509_certificate(c.text.encode())
         for c in key.findall(".//Certificate")]

print("链长度:", len(certs))
print("叶子序列号:", hex(certs[0].serial_number))
print("叶子公钥 == 私钥对应公钥:",
      certs[0].public_key().public_numbers() == priv.public_key().public_numbers())
print("叶子有效期:", certs[0].not_valid_before, "→", certs[0].not_valid_after)

# 逐级验签
for i in range(len(certs) - 1):
    certs[i].verify_directly_issued_by(certs[i + 1])
    print("第", i + 1, "级签名验证通过")</code></pre>
<aside class="note"><span class="note-tag">要点</span><div>
检查顺序建议：<b>先看链长度是否为 3 → 再看叶子和私钥是否配对 → 再逐级验签 → 最后看扩展字段</b>。很多“能用但过不了”的 keybox，问题出在叶子证书的公钥和私钥不配对，或者中间证书缺失。
</div></aside>

<h2 id="sec-8">03B.8 四条路线对比：代价各在哪</h2>
<p>把前面所有方案摆在一起看，会发现没有“最强”，只有“你愿意接受哪种约束”：</p>
<figure>
<img src="../assets/f_kb03_routes.png" alt="拿到 STRONG 的四条路线对比" width="1080">
<figcaption><b>图 3B-3</b><span>真机 TEE、keybox 注入、三绿转发、改 ROM 伪造状态，四条路线的代价对比</span></figcaption>
</figure>
<div class="tbl"><table>
<thead><tr><th>路线</th><th>原理</th><th>优点</th><th>代价</th></tr></thead>
<tbody>
<tr><td>真机 TEE（未解锁）</td><td>硬件现签，链天然自洽</td><td>最稳，无法被一致性检测挑刺</td><td>必须锁 BL、不能 root</td></tr>
<tr><td>keybox + 拦截替换</td><td>用泄露的真机证书替换返回结果</td><td>离线可用、时延低、实现简单</td><td>证书是借来的，会被吊销，多设备共用易被抓</td></tr>
<tr><td>三绿转发</td><td>把请求发给一台干净真机代签</td><td>不用改本机证书</td><td>必须联网、时延可测、离线即失败</td></tr>
<tr><td>改 ROM 伪造状态</td><td>改系统让 TEE 认为状态是 GREEN</td><td>不依赖外部证书</td><td>要过 AVB / vbmeta 校验，改动大、易被完整性检测发现</td></tr>
</tbody></table></div>

<aside class="plain"><span class="plain-tag">说人话</span><div>
<p>这四条路可以类比成四种“证明身份”的方式：</p>
<p>真机 TEE 是本人带着身份证去办；keybox 是捡到别人的身份证去办；转发是让本人替你跑一趟；改 ROM 是把身份证上的字改掉。</p>
<p>哪一种最不容易被发现？本人去。哪一种最省事？捡身份证。这就是现实里 keybox 方案流行的原因——它省事，但风险全在“这张身份证不是你的”。</p>
</div></aside>

<h2 id="sec-9">03B.9 本章自测</h2>
<ul>
<li>keybox.xml 里最关键的三样东西是什么？为什么三者缺一不可？</li>
<li>证书链验签的顺序是什么？为什么最后要“对根指纹”而不是只看签名？</li>
<li>Tricky Store 为什么要同时拦截“证书链返回”和“boot 状态读取”？只拦一个会怎样？</li>
<li>如果让你设计检测，除了证书内容，你还会查哪四项？</li>
<li>为什么说“keybox 方案能过三绿，但不代表设备真的可信”？</li>
</ul>
'''

def main():
    html = B.chapter_shell(
        "03B",
        "Google 认证 TEE 证书：免解 BL 拿三绿",
        "keybox、证书链拦截与 Play Integrity 的攻防",
        BODY,
        ("03-tee.html", "03 Android 硬件证明"),
        ("04.html", "04 Android root 检测"),
    )
    B.write_chapter("03b-keybox.html", html)

    # 导航：在 03 之后插入 03B
    parts = B.read_nav_parts()
    for p in parts:
        items = p["items"]
        for i, it in enumerate(items):
            if it[0].endswith("03-tee.html"):
                if not any(x[0].endswith("03b-keybox.html") for x in items):
                    items.insert(i + 1, ("./ch/03b-keybox.html", "03B", "Google 认证 TEE 证书"))
                break
    B.rebuild_nav(parts)

    # 分页：03 的下一讲指向 03B，04 的上一讲指向 03B
    p3 = os.path.join(B.ROOT, "ch", "03-tee.html")
    s = open(p3, encoding="utf-8").read()
    s = s.replace('<a href="04.html" style="text-align:right"><span class="dir">下一讲</span>04 Android root 检测</a>',
                  '<a href="03b-keybox.html" style="text-align:right"><span class="dir">下一讲</span>03B Google 认证 TEE 证书</a>')
    open(p3, "w", encoding="utf-8").write(s)

    p4 = os.path.join(B.ROOT, "ch", "04.html")
    s = open(p4, encoding="utf-8").read()
    s = s.replace('<a href="03-tee.html"><span class="dir">上一讲</span>03 Android 硬件证明</a>',
                  '<a href="03b-keybox.html"><span class="dir">上一讲</span>03B Google 认证 TEE 证书</a>')
    open(p4, "w", encoding="utf-8").write(s)

    # part 页：更新讲数与卡片
    pp = os.path.join(B.ROOT, "part", "01-foundation.html")
    s = open(pp, encoding="utf-8").read()
    s = s.replace("共 16 讲", "共 17 讲")
    card = ('<a class="card" href="../ch/03b-keybox.html"><span class="k" style="background:#2563eb">03B</span>'
            '<h3>Google 认证 TEE 证书</h3><p>keybox、证书链拦截与免解 BL 三绿</p></a>')
    if "03b-keybox.html" not in s:
        i = s.find("../ch/03-tee.html")
        j = s.find("</a>", i) + 4
        s = s[:j] + card + s[j:]
    open(pp, "w", encoding="utf-8").write(s)
    print("part/01 updated")


if __name__ == "__main__":
    main()
