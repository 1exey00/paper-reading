---
title: "Self-Harness：让 Agent 用自己的失败轨迹改写自己的 harness"
short: Self-Harness
paper: "Self-Harness: Harnesses That Improve Themselves"
authors: Hangfan Zhang, Shao Zhang, Kangcong Li, Chen Zhang, Yang Chen, Yiqun Zhang, Lei Bai, Shuyue Hu
affiliations: Shanghai Artificial Intelligence Laboratory
venue: arXiv
published: 2026-06-08
arxiv: "2606.09498"
code: https://github.com/qzzqzzb/Self-Harness
date: 2026-12-01
tags:
  - Harness 优化
  - 自我改进
  - LLM Agent
  - 失败归因
  - 回归测试
tldr: 同一模型从自己的失败轨迹里提 harness 修改，过回归门控才保留；9 个组合整体通过率都上升，最高 22.5%→52.2%。
---

## 一、研究背景

同一个模型，换一套 harness，表现可以差很多。

harness 指模型外面那层脚手架：系统提示、工具、记忆、验证规则、出错后的恢复流程、运行时的控制策略。模型权重不变，这些东西决定了它在终端、代码仓库、App 环境里怎么一步步做事。

现在的 harness 大多是人写的。工程师看失败案例、猜原因、改提示或加机制，再跑一遍看效果。这有两个问题：一是不好规模化，换一个模型、换一个环境就要重来；二是不同模型的毛病不一样，一套 harness 很难同时适合所有模型。

也有自动化的做法，比如 Meta-Harness：让一个外部 agent 读以往候选 harness 的代码、分数和轨迹，去搜索更好的 harness。这篇论文认为依赖外部强 agent 有三个问题：贵；对最前沿的模型可能根本找不到“更强”的那个；外部 agent 看到的失败模式未必是目标模型自己的。

> Self-Harness 想做的是：不靠人，也不靠更强的模型，让目标模型自己改自己的 harness。

模型权重全程不动，被改的只有 harness 定义文件。

## 二、研究问题

> 一个固定的模型，能不能只靠自己的执行轨迹和 verifier 的判定，持续找出 harness 的缺陷、提出修改，并且保证改了之后不变差？

难点在三处。第一，失败轨迹又长又杂，直接扔给模型，它未必抓得住共性的原因。第二，模型提的修改可能只对眼前几道题有效，甚至伤到原本能做对的题。第三，没有更强的外部评审，“这个修改好不好”只能交给 benchmark 自带的 verifier 来判。

论文的关键思路是：先把失败归因、聚类成结构化证据，让模型针对证据提小而具体的修改，再用 held-in 和 held-out 两个划分做回归测试，只保留“不伤任何一边、至少帮到一边”的修改。

## 三、论文贡献

一句话概括：

> 把“看失败 → 改 harness → 回归测试”这个原本由工程师做的循环，交给目标模型自己来跑。

### 提出 Self-Harness 范式

目标 agent 自己设计和修改自己的 harness，不需要人工，也不需要更强的外部 agent 指导。这是它和 Meta-Harness 一类方法最主要的区别。

### 三阶段的改进循环

弱点挖掘（Weakness Mining）、harness 提案（Harness Proposal）、提案验证（Proposal Validation）。每一轮从当前 harness 的执行结果出发，产出若干候选修改，只把通过回归门控的合并进下一版。

### 三个 benchmark、三个模型上的实验

在 Terminal-Bench-2.0、SWE-bench Verified、AppWorld 上，用 MiniMax M2.5、Qwen3.5-35B-A3B、GLM-5 三个模型，从同一个极简初始 harness 出发。9 个组合里，最终 harness 在 held-in 和 held-out 上都没有下降，整体通过率都上升；整体通过率的相对提升最高 132%，绝对提升最高 40.6 个百分点。

### 不同模型改出了不同的 harness

同一个 benchmark 上，三个模型最后保留的修改各不相同。比如在 Terminal-Bench 上，MiniMax 主要改“尽早产出结果文件”和“限制工具调用总量”，Qwen 主要改“依赖预检”和“不要原样重试同一条命令”。

## 四、研究方法

可以把 Self-Harness 理解为一个由目标模型自己当工程师的 harness 版本管理流程：每一轮跑评测、归因失败、提修改、做回归测试、合并。

下图按论文的 Algorithm 1 重画了一轮循环：

```mermaid
flowchart TD
  H["当前 harness h_t"] --> E["在 held-in 和 held-out 上跑全部任务<br/>每题 2 次"]
  E --> F["held-in 的失败轨迹"]
  F --> D["失败归因 φ = (c, q, m)<br/>按签名精确聚类、排序"]
  D --> P["同一个模型当 proposer<br/>产出 K 个互不相同的修改 + 审计记录"]
  P --> C["候选 harness h_t^(j)<br/>各自在两个划分上重跑"]
  C --> G{"回归门控<br/>Δin ≥ 0 且 Δho ≥ 0<br/>且至少一边 > 0"}
  G -- "通过" --> M["合并通过的修改"]
  G -- "不通过" --> R["丢弃，记入日志"]
  M --> H
  E -. "held-out 结果只给门控，不给 proposer" .-> G
```

| 术语 | 通俗解释 |
| --- | --- |
| Harness | 模型外面的脚手架：系统提示、工具、记忆、验证与恢复指令、运行时控制策略、subagent、middleware 等。改 harness 不改权重。 |
| 可编辑面（editable surface） | harness 定义文件里允许改的声明式配置点。论文的实现基于 LangChain 的 DeepAgent SDK，Self-Harness 只能改“怎么实例化和控制 DeepAgent”的那个定义文件。 |
| Verifier | benchmark 自带的判题程序，比如 Terminal-Bench 检查容器的最终状态，SWE-bench 跑官方测试。论文的成功信号全部来自它，没有 LLM 评委。 |
| held-in / held-out | 任务集事先分成两份。held-in 的失败轨迹给 proposer 看；held-out 的轨迹不给 proposer，只给回归门控用。 |
| 失败签名 φ = (c, q, m) | 对一条失败轨迹的三元归因：c 是 verifier 层面的直接原因，q 是 agent 行为在这次失败里的因果地位，m 是抽象出来的 agent 机制。 |
| Proposer | 提修改的角色。在这篇论文里就是同一个目标模型，换了一个“提案”的角色和提示。 |
| 审计记录（audit record） | 每个修改附带的说明：针对哪类失败、改了哪个面、预期效果、可能的回归风险。 |
| 回归门控（promotion gate） | 决定候选修改能不能保留的规则：两个划分的通过数都不下降，且至少一个上升。 |

### 初始 harness：故意做得很小

所有实验都从同一个极简的 DeepAgent harness 出发：一段很短的、面向 benchmark 的系统提示；默认的读文件、写文件、改文件、执行 shell 四类工具；记忆源只有 `/AGENTS.md`；没有 subagent，没有 skill；运行时控制策略关闭（`enabled=False`，工具报错次数上限、工具消息总数上限都是空）。启动、执行、验证、出错恢复各只有一行指令，比如出错恢复只有一句：工具调用失败就看报错再调整，不要盲目重试同一个动作。

这一点对理解结果很重要：起点很弱，后面加上的不少机制，在成熟的人写 harness 里本来就有。

另外，论文一处把工具列为可编辑面，另一处又说工具集固定，没有说清工具到底能不能改。

### 弱点挖掘：把失败轨迹变成结构化证据

每一轮先用当前 harness $h_t$ 跑 held-in 任务，每个任务得到一条记录 $r_i = (x_i, \tau_i, y_i, z_i)$，依次是任务、轨迹、输出和 verifier 判定（通过或失败）。

只取失败的记录，给每条打一个失败签名 $\phi(r_i) = (c_i, q_i, m_i)$，再按签名精确相等聚类。每个簇整理成一个失败模式：簇的大小、代表任务、轨迹里的症状、verifier 证据、推断出的机制。簇按支持度和“估计的可处理程度”排序。属于任务本身太难、结果不稳定、模型能力上限的簇会被排除，因为改 harness 解决不了这些问题。

这一步只产出证据，不规定该怎么改，而且证据只来自 held-in 的失败。

谁来做归因，论文前后说法不一致：方法一节说是“评测系统”分析轨迹，引言里又说是 agent 自己把失败轨迹聚类。官方代码里，c、q、m 三个字段由 LLM 生成，聚类由规则代码完成；但做归因的是哪个模型，由外部命令指定，代码里看不出来。

### Harness 提案：同一个模型提 K 个不同的修改

同一个固定模型换成 proposer 角色，输入四样东西：当前 harness 的可编辑面、失败模式、应当保留的成功行为、以往尝试过的修改摘要。原始日志不给。

它一次产出 K 个“彼此明显不同”的提案，每个提案是一对 $(\Delta_j, a_j)$：$\Delta_j$ 把 $h_t$ 变成候选 $h_t^{(j)}$，$a_j$ 是审计记录。约束是：每个提案只针对一个有证据支持、可处理的失败机制；只改需要改的那个面；不做大范围重写。

论文没有给 K 的值。官方代码里提案路数（`route-count`）默认是 4，每路一次独立的 LLM 调用。输出是 JSON，要声明机制类别（提示指令、subagent、skill、工具配置、middleware、运行时控制、权限中断之一）和要改的具体 hook。提示里写明只能用训练侧（held-in）的证据。

### 提案验证：两个划分都不准掉

每个候选 harness 在 held-in 和 held-out 上完整重跑，每个任务 2 次，用通过次数（不是百分比）和当前 harness 比较：

$$
\Delta_{in}^{(j)} = P_{in}(h_t^{(j)}) - P_{in}(h_t),\qquad
\Delta_{ho}^{(j)} = P_{ho}(h_t^{(j)}) - P_{ho}(h_t)
$$

接受条件是 $\Delta_{in} \ge 0$、$\Delta_{ho} \ge 0$，且 $\max(\Delta_{in}, \Delta_{ho}) > 0$。只要有一边掉了就拒绝，哪怕总通过数上升。没改到任何可编辑面、或者还没拿到有效评测结果就崩了的提案也直接拒绝。所有候选都记日志。

同一轮里有多个候选通过时，把“相容的”修改合并成下一版 harness；没有候选通过就保持不变。论文没说“相容”怎么判断，也没说合并后的 harness 有没有重新过门控。

官方代码在这里比论文具体：多个通过的修改按顶层 Python 函数拼接，冲突直接报错；合并后的 harness 会重新评测、重新过门控，不通过就不合并。代码里同一时间只有一条活跃分支，接受一个修改就把父版本标为“被取代”，本质上是贪心爬山。

论文没有给轮数 T，也没有停止规则。Algorithm 1 返回的是最后一版 $h_T$，不是分数最高的那一版。

### 走一遍例子

用论文里 Qwen3.5 在 Terminal-Bench 任务 extract-elf 上的案例。论文只给了修改前后的轨迹对比；下面第 2 步的签名写法和第 4 步的通过数是我按方法补的，数字是示意。

1. 初始 harness 下，agent 写了一个解析脚本 `/app/extract.js`，之后覆盖和编辑文件时反复报错，它一直在改同一个文件，最后把 `/app/extract.js` 删掉才停下。verifier 找不到产物，判失败。
2. 弱点挖掘把这类轨迹归进一个簇，签名大致是：c = 要求的产物不存在；q = 失败由 agent 的行为直接导致；m = 工具报错后的恢复策略不当。
3. Qwen 作为 proposer 提出一个修改：加一个由工具报错触发的提示（论文称 tool-error-triggered middleware），报错后把 agent 引回“重建提取器、修解析、写输出、校验 JSON、保留文件”。审计记录写明它针对这个簇，风险是可能干扰本来能正常重试的任务。
4. 门控：held-in 共 86 次尝试，通过数从 13 变成 16；held-out 共 42 次尝试，通过数从 10 变成 10。$\Delta_{in} = +3$，$\Delta_{ho} = 0$，接受。
5. 修改后的 harness 下，agent 在同一任务里报错后重建了提取器，写出结果并做了校验，verifier 通过。

## 五、实验结果

实验设置：

- 模型：MiniMax M2.5（官方托管 API）、Qwen3.5-35B-A3B（本地 4 张 H200，SGLang 部署）、GLM-5（OpenRouter），2026 年 5 月访问。同一个模型既执行任务又当 proposer；权重、解码设置、预算、工具集、环境全程固定。解码参数的具体值没有给。
- Terminal-Bench-2.0：89 个任务里去掉依赖不稳定外网资源的和需要多模态输入的，剩 64 个。论文没写 held-in 和 held-out 各多少，官方代码 README 里是 43 和 21。网络出口限速 2 MB/s，部分下载慢的资源做了镜像。
- SWE-bench Verified：按仓库比例抽 100 个，67 个 held-in、33 个 held-out；单个任务超时 3600 秒，单次工具调用超时 120 秒。
- AppWorld：180 个。官方 train 划分的 90 个全部做 held-in，从 test_normal 和 test_challenge 按比例抽 90 个做 held-out；每题最多 50 轮。
- 指标：每个任务跑 2 次，Pass(%) 是通过的尝试占比。没有多个随机种子，没有方差和置信区间。
- 对照：只有初始 harness。没有人写的成熟 harness，没有 Meta-Harness 这类外部强模型优化，也没有任何消融。

实验要回答的问题是：同一个模型自己改 harness，能不能在两个划分上都变好？

### 主结果：9 个组合全部上升

Pass(%)，箭头左边是初始 harness，右边是最终 harness：

| Benchmark | 模型 | held-in | held-out | 整体 |
| --- | --- | --- | --- | --- |
| Terminal-Bench-2.0 | MiniMax M2.5 | 43.0 → 50.0 | 40.5 → 61.9 | 42.2 → 53.9 |
| Terminal-Bench-2.0 | Qwen3.5-35B-A3B | 15.1 → 36.0 | 23.8 → 38.1 | 18.0 → 36.7 |
| Terminal-Bench-2.0 | GLM-5 | 47.7 → 57.0 | 42.9 → 57.1 | 46.1 → 57.0 |
| SWE-bench Verified | MiniMax M2.5 | 51.5 → 58.2 | 34.8 → 40.9 | 46.0 → 52.5 |
| SWE-bench Verified | Qwen3.5-35B-A3B | 20.1 → 42.5 | 18.2 → 39.4 | 19.5 → 41.5 |
| SWE-bench Verified | GLM-5 | 53.7 → 58.2 | 48.5 → 50.0 | 52.0 → 55.5 |
| AppWorld | MiniMax M2.5 | 51.7 → 62.8 | 45.6 → 55.0 | 48.6 → 58.9 |
| AppWorld | Qwen3.5-35B-A3B | 25.0 → 60.0 | 20.0 → 44.4 | 22.5 → 52.2 |
| AppWorld | GLM-5 | 47.8 → 92.2 | 41.1 → 77.8 | 44.4 → 85.0 |

摘要里“相对提升最高 132%”指的是 AppWorld 上 Qwen 的整体通过率（22.5 → 52.2）；绝对提升最大的是 AppWorld 上 GLM-5 的整体通过率，+40.6 个百分点。论文还指出有 4 个组合 held-out 的相对提升超过 held-in（Terminal-Bench 的 MiniMax 和 GLM-5，SWE-bench 的 MiniMax 和 Qwen），用来说明修改不只是贴着 held-in 的失败在改。

我把这 9 行都按“任务数 × 2 次尝试”换算成整数通过次数核对了一遍（自算），全部对得上。比如 Terminal-Bench 上 MiniMax 的 held-out 从 17/42 变成 26/42，整体从 54/128 变成 69/128；SWE-bench 上 GLM-5 的 held-out 从 32/66 变成 33/66。

### 起点越弱，提升越大

Qwen3.5-35B-A3B 在三个 benchmark 上都是起点最低、相对提升最大的：Terminal-Bench 整体 18.0 → 36.7，SWE-bench 19.5 → 41.5，AppWorld 22.5 → 52.2。起点较高的 GLM-5 在 SWE-bench 上只从 52.0 到 55.5。

### 三个环境改出了三类东西

- Terminal-Bench：集中在产物和运行时控制。MiniMax 把启动指令从“找出最小的修改面”改成“先确定要交付的产物文件，尽早写一个初版”，并打开运行时策略、限制工具消息总数（具体上限论文没给）。Qwen 加了依赖预检、不要原样重试同一条命令、由工具报错触发的恢复提示。GLM-5 加了“装好的工具和改过的 PATH 要在不同 shell 会话之间保持”，以及“还没有产物就从探索转到实现和测试”。
- SWE-bench：集中在补丁验证。MiniMax 加了一个检查 diff 是否为空的 subagent 和一个跑最相关失败测试的 subagent；Qwen 加了一个补丁校验 subagent 和提交前检查；GLM-5 加了“解析导入错误、装缺失依赖、重跑同一个测试”的验证循环。
- AppWorld：集中在把状态取全、搞清“完成”是什么意思。三个模型都学会了把分页记录翻完；Qwen 和 GLM-5 还加了区分“要执行动作的任务”和“要回答信息的任务”的完成规则；MiniMax 加了一个核对状态的 subagent 和时间边界的处理。

AppWorld 的一个 Venmo 案例很能说明问题：初始 harness 下，MiniMax 没有考虑之前的交易，直接向全部 7 个参与者发起收款；改过的 harness 先翻完全部交易记录、按时间边界筛选，发现 4 个人已经付过，只向剩下 3 个人收款。GLM-5 在类似任务上的初始问题是只读了第一页交易。

### 修改不多，也不是每次都成功

Terminal-Bench 上，MiniMax 最终保留 3 个修改；Qwen 保留 4 个，尝试加 subagent 和 skill 的两个分支因为没有进一步提升被丢弃；GLM-5 保留 4 个，两个早期分支被丢弃。论文的说法是，最终 harness 是少数几次通过门控的修改叠出来的，中间有不少被拒绝的候选。每轮提了多少、拒了多少只画在图里，正文没有给数字。

## 六、总结与启示

Self-Harness 用系统的实验说明了一件事：给一个极简的 harness，同一个模型看着自己的失败、按证据提小修改、过一个保守的回归门控，能把多个 benchmark 上的通过率拉上去不少，而且不需要更强的模型帮忙。

代价没有报告。每个候选都要在两个划分上各跑 2 遍：Terminal-Bench 一个候选是 128 次完整求解，SWE-bench 是 200 次，AppWorld 是 360 次，再乘上候选数和轮数。总共花了多少 token 和时间，论文没给。

值得借鉴的有三点。第一，先归因、聚类，再提修改，而不是把原始日志直接丢给模型，这样每个修改都有明确的目标簇，也方便审计。第二，“不伤任何一边、至少帮到一边”的门控比“总分上升”保守，能挡住拿 held-out 换 held-in 的修改。第三，修改是可记录、可回滚的配置变更，适合放进版本管理。

至于最终 harness 好到什么程度，这篇论文回答不了，因为它只和自己的极简起点比。

## 七、批判性评估

**论文的结论**：同一个固定模型可以在没有人工、没有外部强模型的情况下改进自己的 harness；9 个模型 × benchmark 组合上，最终 harness 在 held-in 和 held-out 上都不下降，整体通过率都上升；不同模型会改出不同的 harness。

**笔记的推断**：

1. held-out 不是干净的测试集。held-out 的轨迹虽然不给 proposer 看，但每个候选都要用它过门控，“held-out 不降”本身是被筛选出来的。论文没有第三份完全不碰的测试集，所以表里的 held-out 提升带有选择偏差，不能直接当泛化证据。“能迁移到 proposer 看不到轨迹的任务”这个说法超出了证据。

2. 门控的分辨率太粗，噪声没有量化。每个候选每题只跑 2 次，门控没有任何余量，通过数多 1 次就算提升。Terminal-Bench 的 held-out 共 42 次尝试，一次约 2.4 个百分点；SWE-bench 的 held-out 共 66 次，一次约 1.5 个百分点。SWE-bench 上 GLM-5 的 held-out 从 48.5 到 50.0，只是多通过了 1 次尝试（自算）。每轮有好几个候选一起比（代码默认 4 个），一个没用的修改碰巧“不降且某边 +1”的概率并不低，而论文没有报告同一个 harness 重复评测的波动。一个旁证：v1 正文说 Qwen 在 Terminal-Bench 上的运行“从 20.3% 开始”（= 26/128，自算），v3 改成了 18.0%（= 23/128），和表里的初始值一致。如果这两个数来自对同一个初始 harness 的两次评测（论文没有解释），那就差了 3 次尝试，和一些被接受的提升是同一个量级。

3. 报告的分数可能就是门控那一次的分数。论文没说表里的最终分数是另外重跑的，还是选中时那次评测的结果。如果是后者，会有“赢家诅咒”，两个划分的分数都会偏高。

4. 起点太弱，对照缺失。初始 harness 故意很小，没有翻页、完成条件、补丁验证这些常见做法。论文描述的保留修改主要就是在补这些环境约定，比如 AppWorld 上 GLM-5 从 44.4 到 85.0。模型能从自己的失败里发现这些约定，这一点有意义；但论文没有和人写的成熟 harness、Meta-Harness、随机修改、去掉门控、去掉弱点挖掘做对照，也没有逐个修改的增量，所以既不知道“自己改”比其他办法好多少，也不知道各个环节分别贡献了多少。

5. “不靠更强的外部模型”没有完全落实。proposer 确实是目标模型本身；但失败归因（c、q、m）由谁生成，论文前后说法不一致，代码里是外部指定的 LLM。如果归因用的是更强的模型，“自己改自己”就要打折扣。论文和代码都没给答案。

6. 成本没报。这恰恰是论文的动机之一（外部强 agent 太贵），但没有任何 token、时间或候选数统计，没法和人工调 harness 或 Meta-Harness 比性价比。

7. 可复现性有限。论文没给 K、T、解码参数、Terminal-Bench 的划分大小和超时、提示模板。官方代码只覆盖 Terminal-Bench（含 43/21 的划分和 K = 4 的默认值），没有 SWE-bench 和 AppWorld 的划分，没有 license，只有一次提交（2026-07-02）。仓库里唯一的 harness 文件放在 `harnesses/qwen_tb2_final/` 下，内容和论文图 3 的初始 harness 不一样，我没法确认它是哪一版。

8. 作者自己写的局限：只研究固定 benchmark 上的有限修改，不是开放式的自我改进；保留下来的修改可能只反映 benchmark 特有的失败模式；整个流程依赖 verifier 结果和轨迹记录的质量；更高风险的修改需要比“通过率不降”更强的门控。

## 八、与自我改进方向的关系

它不是 RSI。被改进的对象是 harness 定义文件（提示、各阶段指令、运行时控制策略、subagent、skill、middleware）。改进者是固定的：模型权重不变，proposer 的提示、失败归因和聚类流程、门控规则、合并逻辑都在 harness 之外，循环本身不会被修改。所以这是“模型改自己的工作环境”，改进的过程本身没有被改进。

和几篇相关论文比（站内还没有这几篇的文章）：

- Meta-Harness：按 Self-Harness 的描述，Meta-Harness 让外部 agent 读以往候选的源码、分数和轨迹，直接搜索 harness 代码。Self-Harness 把 proposer 换成目标模型自己，并加上归因聚类和回归门控，但两者没有放在同一个实验里比过。
- EvoRoute：被改进的是路由用的经验库和统计，改进规则（多维检索、Pareto 过滤、Thompson Sampling）是固定的。和 Self-Harness 一样，都是不改权重、只改外层、改进者固定。
- STOP：改进器程序会被拿来改进它自己，比 Self-Harness 更接近 RSI 的定义。

对课程生成方向，有两点可以借：

- 失败归因加聚类得到的“失败模式簇”，本身就是很好的出题信号。Self-Harness 拿它来改 harness；同样的簇也可以用来生成针对这些机制的新任务，既能扩大门控用的任务集、降低噪声，也能当训练数据。这是推断，论文没有做。
- 门控的设计提醒了一件事：用来筛选的集合不能同时当报告结果的集合。如果出题器也拿 held-out 做筛选，就需要第三份完全不碰的测试集。

## 阅读说明与来源

- 读了 arXiv v1 和 v3 的 HTML 全文（含附录 A、B），以 v3（2026-08-20）为准。v1 只有 Terminal-Bench-2.0，v3 加了 SWE-bench Verified 和 AppWorld。还看了官方代码仓库的 README 和主要脚本（循环、门控、多路 proposer、归因、一个 harness 文件），没有看全部文件。
- 内容是抓取工具分段抽取的，不是逐字原文。论文的图都是图片，没有读到：每轮的候选数、接受和拒绝各多少、学习曲线的中间点，都只在图里。
- 论文没给的：K、T、解码参数、Terminal-Bench 的划分大小和超时、提示模板、成本、方差。Terminal-Bench 的 43/21 划分和 K = 4 来自代码，不确定论文实验用的是否就是这些默认值。
- 主结果表的数字逐行按整数通过次数核对过，一致。v1 和 v3 里 Qwen 在 Terminal-Bench 上的起点（20.3% 和 18.0%）不一致，论文没有解释。
- arXiv 页面没有标注会议或期刊信息，按预印本处理。

来源：

- 论文 v3：<https://arxiv.org/abs/2606.09498v3>，HTML 版：<https://arxiv.org/html/2606.09498v3>
- 论文 v1 HTML 版：<https://arxiv.org/html/2606.09498v1>
- 官方代码：<https://github.com/qzzqzzb/Self-Harness>
