---
title: "Harness 自进化：站内 9 篇论文横向对比"
tags:
  - Harness 优化
  - 自我改进
---

!!! note "这一页是什么"
    把站内读过的 9 篇 harness 自进化论文放在一起比。内容来自各篇笔记，数字以各篇笔记为准，点论文名可以跳过去看细节。整理于 2026-12-18。

## 一、先说清楚在比什么

harness 是包在大模型外面的那层代码：决定模型每一轮看到什么、能用哪些工具、最多跑几轮、结束前要不要检查。

同一个模型，换一个 harness，表现可以差很多。

harness 自进化，就是让一个循环自动去改 harness，而不是靠工程师手工调。

```mermaid
flowchart LR
    A[当前 harness] --> B[做题模型装着它做任务]
    B --> C[收集证据]
    C --> D[改进者提出改动]
    D --> E{接受规则}
    E -->|通过| F[成为新的当前 harness]
    E -->|不通过| G[丢掉]
```

笔记自绘。9 篇论文的循环都能套进这张图，差别在每个格子里放了什么。

这一页就按循环的顺序来比：从什么 harness 起步，谁来改，看什么证据，怎么判定留不留，最后在哪测、效果如何。

!!! tip "先认识几个词"
    - 基座 harness：进化开始时的那个 harness，也就是起点。
    - 改进者：读证据、提改动的那个模型或流程。
    - 接受规则：改动要留下来必须满足的条件。
    - 噪声带：同一个 harness 一行不改、重复测几次，分数自然波动的范围。
    - 留出题：进化过程中从没用过、只在最后测一次的题。
    - RSI：递归自我改进，要求“负责改进的那部分”自己也会被改进。

## 二、九篇各做了什么

按做法分成四类。

**离线循环：在一批题上反复改、反复测**

- [Self-Harness](../agent-systems/self-harness.md)（2026 年 6 月）：同一个模型看自己的失败轨迹，提小修改，过了回归测试才留下。
- [RRSI](../agent-systems/rrsi.md)（2026 年 9 月）：给自我进化加上“少改、看噪声、算成本、删无用”的约束，换取能带到别的任务上的改动。
- [SoL-Pi](../agent-systems/sol-pi.md)（2026 年 9 月）：研究 Agent 在 535 个练习环境里搜省 token 的机制，再拿到没见过的评测上测。
- [RiseHarness](../agent-systems/riseharness.md)（2026 年 10 月）：对比同一道题成功和失败的运行，查 harness 内部日志，借别家框架的设计来改。
- [Harness 自改进框架](../agent-systems/harnesses-improve-themselves.md)（2026 年 11 月）：把已有系统归纳成四个部件加四步循环，用小实验验证“一次只改一个部件”。

**分析：harness 和训练权重怎么分工**

- [Harness Ceiling](../agent-systems/harness-ceiling.md)（2026 年 10 月）：把失败分成“交不出来”和“交了但写得差”，前者改 harness，后者训练权重。

**平台**

- [PenguinHarness](../agent-systems/penguinharness.md)（2026 年 7 月）：把出题、评测、优化做成可插拔的平台，内置十种算法；没有系统性实验。

**在线：边干活边改**

- [GenericAgent](../agent-systems/genericagent.md)（2026 年 4 月）：把成功做过的事写成 SOP 和脚本，越用越省 token。
- [Exo](../self-improvement/exo.md)（2026 年 10 月）：Agent 运行中直接改自己的 harness 代码，靠一块受保护的内核兜底。

## 三、起点：基座 harness 和做题模型

先看起点，因为起点决定了“提升”能有多大。

| 论文 | 基座 harness | 做题模型 | 在哪进化 |
|---|---|---|---|
| Self-Harness | 故意做得很小：一段短提示加读、写、改文件和执行命令，没有子 agent 和 skill，运行时控制关闭 | MiniMax M2.5、Qwen3.5-35B-A3B、GLM-5 | Terminal-Bench-2.0、SWE-bench Verified、AppWorld |
| RRSI | 编码用 Terminus-2（Terminal-Bench 官方 harness）；办公和工程设计用一个带工具网关的 ReAct 循环 | Claude Opus 4.8，另有一组用 Gemini 3.5 Flash | Terminal-Bench 2.1、Harvey LAB（法律文档）、EngDesign |
| SoL-Pi | Pi（开源的轻量编码 Agent 框架） | 搜索时用 GPT-5.6 Sol，迁移测 Opus 5 | 535 个搜索环境 |
| PenguinHarness | 平台自带的被测 Agent；示例里行为指引文件起始为空 | 示例用 qwen3.6:35b | 出题者自造的题 |
| GenericAgent | GA 自己：9 个工具、92 行主循环；只有记忆文件会变 | Claude Sonnet 4.6、Opus 4.6、GPT-5.4、MiniMax M2.7 | 日常任务，同类任务重复做 |
| Exo | Exo 自己的运行时，起始策略约 1000 行，具体内容论文没给 | gpt-5.6-sol | AppWorld 等三个 benchmark，边做边改 |
| Harness 自改进框架 | 自写的 142 行、4 个文件：输出原样拼进上下文，最多 12 轮，结束前不检查 | Gemini 3.8 Flash，迁移测更强的 Gemini 4 Argon | SWE-bench Lite 的 sympy 题 |
| Harness Ceiling | 起始就带状态台账、退出关卡、中途检查点和四条硬拦截 | Qwen3.5-4B 和 9B，另有七个模型或配置 | DeepPlanning（旅行规划）的 48 道开发题 |
| RiseHarness | Terminus-2 | GPT-6-sol、DeepSeek-V4-Flash | TBH（Terminal-Bench Hard，100 道难题） |

从这张表能看出三点。

### 起点强弱差很多

故意从很弱的起点出发的，是 Self-Harness 和 Harness 自改进框架。两个起点都缺分段看文件、结束前检查这类常见做法。

从成熟 harness 出发的，是 RRSI 的编码实验和 RiseHarness，都用 Terminal-Bench 官方的 Terminus-2；SoL-Pi 用的 Pi 也是现成的开源框架。

Harness Ceiling 的起点反而带了不少约束部件。它后来的消融发现，台账这种帮模型记账的部件有用，检查点、硬拦截这类拦着模型的部件大多影响不大。例外是 4B 的退出关卡：拿掉后，留出题掉了 0.077，交付率从 88% 降到 73%。

### 起点越弱，涨得越多

Self-Harness 里，Qwen 在 AppWorld 上从 22.5% 涨到 52.2%。框架论文里，Flash 在 40 道留出题上从 2 道涨到 16 道。

从 Terminus-2 出发的两篇，涨幅小得多：RRSI 在 Terminal-Bench 2.1 上从 74.2 到 80.2，RiseHarness 在 TBH 上平均通过率涨 5 到 7 个百分点。

这说明各篇的涨幅不能直接横比。Self-Harness 那篇笔记也指出，它后来加上的不少机制，成熟的 harness 本来就有。

### 最接近可比的是 RRSI 和 RiseHarness

两篇都从 Terminus-2 出发，都报了 Terminal-Bench 2.1 的成绩。

区别在于，RRSI 就是在这 89 道题上进化的，涨了 6.0 分；RiseHarness 是在 TBH 上进化，这 89 道题只用来测，GPT-6-sol 和 DeepSeek 的平均通过率都涨了 3.1 个百分点。

两边模型不同，数字不能严格比。但方向和各篇的结论一致：在哪进化，就在哪涨得多。这是笔记的推断。

## 四、谁来改

| 论文 | 改进者 | 和做题的是同一个模型吗 |
|---|---|---|
| Self-Harness | 目标模型自己 | 是 |
| RRSI | Claude Opus 4.8，分成分析、提案、审查几个角色 | 是 |
| GenericAgent | Agent 自己 | 是 |
| Exo | Agent 自己 | 是 |
| PenguinHarness | 优化者 Agent | 示例里是同一个 |
| SoL-Pi | 外部的研究 Agent，型号没写 | 否 |
| Harness 自改进框架 | 更强的 Gemini 4 Carbon | 否，做题的是 Gemini 3.8 Flash |
| Harness Ceiling | Kimi K3 | 否，做题的是 Qwen3.5 |
| RiseHarness | 一条分析流程，模型没写 | 论文没说 |

主张自己改的理由，Self-Harness 说得最清楚：外部强模型贵；对最前沿的模型，可能找不到更强的老师；外部模型看到的毛病，未必是目标模型自己的毛病。

主张外部来改的一方，框架论文引用的实验说：从中等模型到前沿模型，提改动的质量差别不大，因为看着运行记录诊断，比从头解题容易。

两种做法没有在同一个实验里直接比过。

## 五、看什么证据

改进者拿到的证据，从少到多大致是这样：

- 只看分数或汇总：PenguinHarness 的优化者看不到评分细则；Harness Ceiling 的 Kimi K3 只拿到一份汇总，里面没有评分程序的扣分统计。
- 看运行中的信号：Exo 看每条消息的费用和缓存命中，GenericAgent 看哪些任务成功做完了。
- 看 Agent 的轨迹：Self-Harness 先给失败归因再聚类；RRSI 看失败轨迹和历史记录；SoL-Pi 看搜索环境里的运行轨迹；框架论文看开发题的轨迹摘要。
- 再加 harness 内部日志和外部设计：只有 RiseHarness。它会查命令有没有真发出去、输出有没有完整传回模型，还会去别家框架找做法。

Harness Ceiling 和 RiseHarness 从两头说明了同一件事。

Ceiling 里，9B 有约 25% 的回答一次交了好几版草稿，评分程序看得到，汇总里没有，进化前后这个比例没动。RiseHarness 一个更早的实验里，命令中的制表符被终端当成了按键。这种问题只看 Agent 轨迹几乎发现不了，修好这一处，4 次全过的题就多了 7 道。

这说明改进者能看到什么，决定了它能改什么。

## 六、一次改多少，怎么判定留不留

| 论文 | 一次改多少 | 接受规则 | 量过噪声吗 |
|---|---|---|---|
| GenericAgent | 追加或改写 SOP | 没有，只要求没执行过的不写入 | 否 |
| Exo | 不限 | 能编译就行 | 否 |
| PenguinHarness | 一处，先写可证伪的假设 | 分数严格更高 | 否 |
| Self-Harness | 小而具体的修改 | 两份题都不降、至少一份上升 | 否 |
| SoL-Pi | 每个方向单独迭代 | 能力掉分在容许范围内，且至少一个效率指标变好 | 否，容许范围不是按噪声定的 |
| Harness 自改进框架 | 一个部件 | 验证题不比起始版差、新代码真的被执行到、token 不超预算 | 否 |
| RiseHarness | 针对一组问题，加一个机制 | 每题跑 4 次，总通过率高于基线 | 跑了多次，但没给噪声范围 |
| RRSI | 条数有上限，逐代收紧 | 超出噪声带才算涨，token 增长有预算，没用的部件要删 | 是，开局量一次 |
| Harness Ceiling | 每轮两个候选 | 固定阈值判定；每个配置跑 4 次，接受后重测 | 是 |

表格大致从松到严排列。

最松的两篇是在线改的：GenericAgent 写进去就生效，Exo 能编译就上线，都挡不住“能用但更差”的版本。

中间几篇是“分数高了就留”，各自加了一些条件。框架论文和 SoL-Pi 把成本写进了规则，这是一个进步。

真正量过噪声的只有 RRSI 和 Harness Ceiling。Ceiling 测到，一条线的单次读数是 0.535，四天后跑 4 次重测只有 0.44 到 0.46。

这说明没有噪声余量的规则，很容易把碰巧测高的改动留下来。

## 七、在哪测，效果如何

| 论文 | 进化用的题 → 最后在哪测 | 主要结果 |
|---|---|---|
| Self-Harness | 每个 benchmark 内分成两份题，两份都参与筛选 | 9 个模型和 benchmark 的组合，通过率全部上升 |
| RRSI | 每个领域在一个 benchmark 上进化，再换别的 benchmark 测 | 办公类进化集只涨 1.1 分，三个没见过的 benchmark 平均涨 3.9 分；token 比不加约束少 36% |
| SoL-Pi | 535 个搜索环境 → EdgeBench（没参与搜索的编码评测） | token 少 49%，费用少三分之一，分数从 44.8 降到 42.0 |
| PenguinHarness | 选择和报告用同一套自造题 | 没有系统性实验 |
| GenericAgent | 同类任务重复做 | token 降到十分之一，只用 token 衡量 |
| Exo | 先在一部分场景上边做边学，再在同场景的新变体上测 | AppWorld 留出题成本降 61%，通过率不变（都是 96.9%） |
| Harness 自改进框架 | sympy 开发题和验证题 → 40 道留出题，含 20 道 django | 解出 16 道，整套重写 17 道，token 是对方的十分之一；换到 Argon 后 15 对 12 |
| Harness Ceiling | 48 道开发题 → 72 道留出题 | 4B 从 0.16 到 0.30，再训 LoRA 又加 0.08 |
| RiseHarness | TBH → TB2.1（89 道没参与进化的题） | DeepSeek 4 次全过的题从 37 道增加到 51 道；换到 TB2.1，收益约减半 |

### 防过拟合的三种办法

- 换 benchmark 测：RRSI、RiseHarness，以及框架论文里的 django 题。
- 搜索环境和最终评测完全不重合：SoL-Pi。
- 换模型测：框架论文换 Argon，SoL-Pi 换 Opus 5，RRSI 换更小的 Gemini 3.1 Flash Lite。

各篇的结论很一致：进化用的题上涨得越多，越可能是在背题；换了题或换了模型，收益普遍缩水。RRSI 是最明显的例子，它在进化集上涨得最少，在没见过的 benchmark 上涨得最多。

### 目标：提分还是省钱

- 以省钱为主：SoL-Pi、GenericAgent、Exo。
- 以提分为主：Self-Harness、RiseHarness、Harness Ceiling。
- 两样都写进规则：RRSI、Harness 自改进框架。

## 八、每篇最大的短板

| 论文 | 最大的短板 |
|---|---|
| Self-Harness | 主要结果报在参与筛选的题上；多通过 1 次就算提升；只和自己的极简起点比 |
| RRSI | 噪声带只在开局量一次，没考虑“从几个候选里挑最高”带来的偏差；harness 比起点贵约一半 |
| SoL-Pi | 没量噪声；主要结果里混进了参与筛选的 11 道题 |
| PenguinHarness | “严格更高就留”，没有噪声余量，基线还是挑出来的低分 |
| GenericAgent | 只用 token 衡量，样本小，写进去就生效 |
| Exo | 能编译但变差的版本挡不住 |
| Harness 自改进框架 | 只跑一次，题少；和整套重写之间不止差一个变量 |
| Harness Ceiling | “天花板”其实是这个循环自己的；缺“直接用原始 harness 的轨迹训练”的对照 |
| RiseHarness | TB2.1 主表成绩用的是看过 TB2.1 分数才挑的版本；成本没报 |

## 九、和 RSI 的关系：都不是

9 篇被改的都是 harness，Harness Ceiling 另外还训练了权重。负责改的模型和流程都是固定的，改进的方法本身没有被改进。

离 RSI 最近的是 Exo。它在架构上允许改“什么时候、怎么改自己”的规则，但实验里没有出现这种修改。

站内的 [HGM](../self-improvement/hgm.md) 和 [STOP](../self-improvement/stop.md) 更近一步：那两篇里，被改的代码就是下一次动手改代码的代码。它们属于相邻方向，不算 harness 自进化。

## 十、还没解决的问题

> harness 自进化最薄弱的不是“怎么改”，而是“怎么测才可信、改进者能看到什么、怎么区分 harness 的错和能力的错”。

- 起点不统一：每篇从不同强弱的 harness 出发，跨论文的涨幅没法横比。在同一个起点上比过几种进化方法的，只有 RRSI（对 Meta-Harness 等四种方法）和 Harness 自改进框架（对只改提示词、整套重写）。
- 没有同等算力的简单对照：比如把进化花的算力，拿去对起始 harness 多跑几次再挑最好的。
- 多数只跑一次：只有 RRSI 和 Harness Ceiling 认真量过噪声。
- 归因靠经验判据：分清 harness 的错和能力的错，现在靠“推理找对了方向”“重试成功过”这类经验规则。
- 改进者固定：没有一篇让“负责改的那部分”也变好。

## 阅读说明与来源

- 依据站内 9 篇笔记整理，没有重读各篇原文。Harness Ceiling 的基座 harness 是这次回原文补查的（第 4.2 节和 WebArena 一节）。
- 各篇的数字以对应笔记为准；第三节“最接近可比”的比较和第十节是笔记的推断。
- 建站前读过的 Meta-Harness 站内还没有笔记，没有放进来。
