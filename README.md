# AndroidBook

安卓系统 逆向 · 内核 · 运行时 —— 从 boot.img patch 到 KPM 内核工程的一本条理化教程。

**在线阅读：https://darklinex.github.io/AndroidBook/**

## 这一版有什么

- **讲得更细**：每一讲都补了现场引子、逐拍拆解、可复现实验、对照表与反直觉要点，把"是什么"讲成"怎么一步步发生"。
- **看得见的过程**：100 幅流程图，启动链、COW 缺页、Inline Hook、Stalker、Text Shadow、SELinux 判定、Binder、DEX 回填、VMP 解释循环，以及 PLT/GOT 懒绑定、ptrace 注入时序、Zygisk specialize 窗口、ArtMethod 入口、KASLR 重定位、BTF 类型信息、ARM64 异常向量表、KPM 生命周期、硬件断点 Hook、ClassLoader 加载、scrcpy 推流链路、TEE 证书链、VFS 路径查找、kprobe 探针、trampoline、单步追踪、Chrome 多开、GumJS 事件循环、deopt 去优化、root 检测线索、注入检测痕迹、Java.perform 等待时机、frida-server IPC 通道、SELinux avc denied 解读、Interceptor 改指令、fork 写时复制、Binder 一次拷贝、Promon 三层检测、线程名隐藏、linker 重定位、bionic 线程结构体、maps 隐藏、标识泛化、JVMTI 根因定位、侧信道差分、hook 脚本骨架、混淆与 IR 化简、内核 VMA 观察面、分层适配、验证矩阵、训练营流程、Unicorn 执行循环、unidbg 调用链路、补环境与排错，以及 ARM64 的函数调用、寄存器接力、svc 往返等过程都能顺着箭头一步步看清。

全书围绕三条主线展开：**可信链**（怎么验证）、**运行链**（怎么执行）、**检测链**（怎么发现）。所有技术，都是在这三条线上的某个点做文章。

## 目录

| 部分 | 内容 | 讲数 |
| --- | --- | --- |
| 第一部 · 系统与检测基础 | boot.img / 启动链 / TEE 与三绿 / zygote / linker / ptrace / hook / dex | 16 |
| 第二部 · 内核基础 | 进程调度 / 内存 / 异常 / VFS / 追踪 / BTF / KASLR / SELinux | 8 |
| 第三部 · Frida 详解 | 启动注入 / 脚本时机 / IPC / SELinux / Stalker / 自定义 linker | 11 |
| 第四部 · KPM 内核工程 | 模块生命周期 / 观测面 / Text Shadow / 单步 / 硬件断点 | 7 |
| 第五部 · LSPosed | LSPlant / 回调链 / DEX 生命周期 / 版本适配 / 侧信道 | 10 |
| 企业壳实战 | DexProtect / Promon 导览 | 3 |
| 二期 · 混淆与 VMP | 编译原理 → VMP 分析 | 2 |
| 实战训练营 | 造检测 → 破 → 加固 → 再破 | 3 |
| 第九部 · 模拟执行 | Unicorn / unidbg / 补环境 / 排错 | 1 |
| 第十部 · 内核逆向与漏洞利用 | 内核镜像 / 符号与 KASLR / 内核堆 / 漏洞类型 / msg_msg 与 pipe_buffer / 提权 / 加固 / 调试 / 模块 | 10 |
| 第十一部 · ROM 编译与定制 | AOSP 构建 / 设备树 / Soong / 内核与 GKI / AVB / 分区 / 镜像定制 / SELinux / OTA / 移植 | 10 |
| 第十二部 · ARM64 汇编 | 寄存器 / 寻址 / 运算与条件码 / 分支栈帧 / svc / NEON / 读汇编 / 动态验证 | 8 |
| 附录 | 速查表 / 术语 / 学习路线 / 自测答案 / 排错 | 5 |

## 怎么读

1. **先建模型，再记细节**。模型对了，细节可以查；模型错了，细节全是散的。
2. **每个结论配一个可证伪实验**。不做实验的"理解"，多半是错觉。
3. **改完必须回归**。任何"应该没问题"的改动，都要用同一套用例重跑。

## 技术说明

- 纯静态站点，无构建依赖，无 JavaScript 框架
- 104 幅原理图（1080px 宽，扁平风格）+ 100 幅流程图 + 123 组可播放动图演示
- 流程图以步骤卡片 + 箭头呈现，每张流程图后面都跟着一组可播放动图：支持播放/暂停、上一帧/下一帧、点击步骤跳转
- 支持移动端、代码一键复制、目录搜索
- `.nojekyll` 已启用，绕过 Jekyll 处理（文件名含下划线/特殊字符也能正常访问）

## 本地预览

```bash
git clone https://github.com/DarkLineX/AndroidBook.git
cd AndroidBook
python -m http.server 8000
# 打开 http://localhost:8000
```

## 许可

本书内容仅供学习与研究使用。
