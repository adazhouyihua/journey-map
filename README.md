# journey-map

> 从访谈纪要到可视化现状旅程地图——一个通用 skill，任何 AI agent 都能用。

把客户的"现状怎么做"拆解为**阶段 → 环节 → 行为/想法/情绪/需求**的四轨旅程图，输出结构化的 YAML + 可双击打开的交互式 HTML。

## 这是什么

一个**可移植 skill**——核心就是 [`skills/journey-map/SKILL.md`](./skills/journey-map/SKILL.md) 这一个文件。把它丢给任何 AI agent（Claude Code、Codex、Cursor、Copilot……），agent 就会按照里面定义的步骤引导你完成旅程梳理。

```
阶段1：接任务 → 阶段2：查资料 → 阶段3：分析 → 阶段4：写报告 → 阶段5：提交
  ├─ 做什么（Doing，≤10字）
  ├─ 想什么（Thinking，客户口吻）
  ├─ 感觉如何（Feeling，1-5评分+情绪曲线）
  └─ 需要什么（Needs，不写方案）
```

最终输出：
- **YAML 数据文件**：结构化的旅程数据
- **HTML 旅程地图**：可视化泳道图，支持浏览器内编辑保存

## 为什么要做用户旅程

1. **以 JOB 为完整视角，防止碎片化**：以客户要完成的任务（JOB）为核心目标，看清客户在完成整个 JOB 过程里遇到了哪些问题。不会因为只盯着某一个痛点去解决，到头来发现客户的完整 JOB 还是没跑通。
2. **需求优先级排序有据可依**：通过旅程中的情绪曲线和痛点分布，一眼看出哪些问题让客户崩溃（高频、高耗时、情绪极低），哪些只是微痛。崩溃点天然优先级更高。
3. **团队间可视化对齐认知**：一张旅程地图胜过千言万语。让产研、设计、销售等不同角色对"客户真实痛点"达成统一认知，而不是各自脑补。

## 与 design-thinking-validation 的关系

本 skill 是从 [design-thinking-validation](https://github.com/adazhouyihua/design-thinking-validation) 中抽取出来的**独立子集**。

| | design-thinking-validation | journey-map |
|---|---|---|
| 范围 | 完整闭环：假设→洞察→方案→验证 | 只做旅程梳理 |
| Skills | 4 个 | 1 个 |
| 依赖 | 互相衔接 | 完全独立 |
| 适用场景 | 系统性客户验证项目 | 任何需要梳理用户旅程的场景 |

## 5 分钟上手

1. **看一眼示例**：[`examples/点外卖/`](./examples/点外卖/) — 双击 `现状旅程.html` 看效果，对照 `现状旅程.yaml` 看数据结构
2. **把 skill 给 agent**：复制 [`skills/journey-map/SKILL.md`](./skills/journey-map/SKILL.md) 到你项目的 skills 目录，或者直接对话中说「请按这个 skill 的步骤帮我梳理用户旅程」并附上文件
3. **描述你要梳理的任务**：agent 会按 SKILL.md 定义的步骤引导你
4. **得到 YAML**：对话完成后生成结构化 YAML 文件
5. **渲染 HTML**：运行 `python scripts/journey.py <数据.yaml>` 生成可视化旅程地图
6. **打开查看**：双击 HTML 即可，点击「编辑模式」还能在浏览器里直接改

## 使用方式

### 方式 A：安装为项目 skill（推荐）

把 `skills/journey-map/SKILL.md` 复制到你项目的 skills 目录：

- **Claude Code**：`.claude/skills/journey-map/SKILL.md`
- **Codex**：在项目 agents 配置中引用该文件
- **其他 agent**：直接在 prompt 中引用，告诉 agent 按文件中的步骤执行

### 方式 B：直接引用

把本仓库 clone 到本地，在任何 agent 对话中：

```
请阅读 D:\journey\skills\journey-map\SKILL.md，然后按其中的步骤帮我梳理用户旅程。
```

### 方式 C：直接用 journey.py 脚本

如果已经手动填好了 YAML：

```bash
pip install pyyaml
python scripts/journey.py my-journey.yaml
python scripts/journey.py my-journey.yaml -o output/现状旅程.html
```

### HTML 编辑功能

生成的 HTML 自带编辑工具栏：

- **编辑模式**：点击后所有文本可编辑、可增删环节/行为/想法/需求
- **同步 YAML**：编辑后一键导出回 YAML 文件
- **保存**：支持 File System Access API 直接写回原文件

## 输入要求

| 输入质量 | 内容 | 旅程质量 |
|---|---|---|
| 🟢 最佳 | 录音原文（逐字记录，标注角色+时间戳）+ 整理纪要 | 最高，每条想法有原话锚点 |
| 🟡 次佳 | 整理好的访谈纪要（按主题归纳） | 较好，想法来自团队归纳 |
| 🟠 最低 | 团队口述（刚拜访完，凭记忆讨论） | 可用，但建议后续补纪要重跑 |

## 输出产物

```
<你的工作目录>/
└── <任务名>/
    ├── 现状旅程.yaml    # 结构化数据
    └── 现状旅程.html    # 可视化旅程地图
```

## 旅程结构说明

### 四轨模型

| 轨道 | 回答的问题 | 示例 |
|---|---|---|
| **行为** Doing | 他在做什么？ | "切系统取证""填写报告" |
| **想法** Thinking | 他心里在想什么？ | "又要切这么多系统""这次能扛过去吗" |
| **情绪** Feeling | 他感觉如何？ | 2分/烦躁、4分/满意、1分/焦虑 |
| **需求** Needs | 他需要什么？ | "需要一种方法来减少登录耗时然后专注于分析" |

### 情绪曲线

`journey.py` 在渲染时自动绘制情绪曲线（SVG），1-5 分对应底部到顶部，曲线下方有绿-黄-红渐变填充。

feeling_value ≤ 2 的环节自动标红，让团队一眼识别痛点。

### 关键约束

- **行为 ≤ 10 字**：超出就是细节太多了
- **想法用客户口吻**：不是"用户对多系统切换不满"，而是"又要切这么多"
- **Needs 不写方案**：写"减少登录耗时"而非"统一登录入口"——留出发散空间
- **不照抄纪要**：提炼关键信息，过滤具体语境
- **业务语言**：不用技术概念命名行为

详见 [`reference/旅程梳理规范.md`](./reference/旅程梳理规范.md)

## 目录结构

```
journey-map/
├── skills/
│   └── journey-map/
│       └── SKILL.md               # 🔑 唯一核心——任何 agent 读它就够
├── reference/
│   └── 旅程梳理规范.md             # 完整方法论 + 自检清单
├── templates/
│   ├── 现状旅程.yaml               # YAML 数据模板（输入）
│   └── 现状旅程.html               # HTML 渲染示例
├── scripts/
│   └── journey.py                 # YAML → HTML 渲染脚本
├── examples/
│   └── 点外卖/                     # 2C 完整示例（YAML + HTML）
├── README.md
└── LICENSE                        # MIT
```

## 灵感来源

- IBM 设计思维（Hill 体验目标）
- 《与运气竞争》（JOB To Be Done）
- 客户旅程地图（UX 实践通用）
- zhouyihua 在工作中设计思维应用实践经验

## 作者

[@adazhouyihua](https://github.com/adazhouyihua)

## License

[MIT](./LICENSE)
