# journey-map

> 从访谈纪要到可视化现状旅程地图——一个独立的 Claude Code skill。

把客户的"现状怎么做"拆解为**阶段 → 环节 → 行为/想法/情绪/需求**的四轨旅程图，输出结构化的 YAML + 可双击打开的交互式 HTML。

## 这是什么

一个 Claude Code skill，专门做一件事：**用户现状旅程梳理**。

给它访谈纪要（或口述），它会通过对话引导你把客户完成某个任务的流程拆解为：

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

## 与 design-thinking-validation 的关系

本 skill 是从 [design-thinking-validation](https://github.com/ada/design-thinking-validation) plugin 中抽取出来的**独立子集**。

| | design-thinking-validation | journey-map |
|---|---|---|
| 范围 | 完整闭环：假设→洞察→方案→验证 | 只做旅程梳理 |
| Skills | 4 个（visit-prep / customer-insight / solution-design / validation-conclude） | 1 个（journey-map） |
| 依赖 | 互相衔接 | 完全独立 |
| 适用场景 | 系统性客户验证项目 | 任何需要梳理用户旅程的场景 |

如果你只需要旅程梳理这一环，用本 skill 更轻量。如果需要完整设计思维工作流，用 design-thinking-validation。

## 5 分钟上手

1. **看一眼示例**：[`examples/点外卖/`](./examples/点外卖/) 是一个用 2C 场景（点外卖）做的完整旅程梳理示例——打开 `现状旅程.html` 直接看效果，对照 `现状旅程.yaml` 看数据结构
2. **安装**：将本仓库克隆到本地，加载为 Claude Code plugin
2. **准备输入**：手上有访谈纪要最好，没有的话口述也可以
3. **触发 skill**：在 Claude Code 中输入 `/journey-map`
4. **对话引导**：skill 会问你「要梳理哪个任务的旅程？」，然后逐步引导你拆解阶段、环节、行为、想法、情绪、需求
5. **生成 YAML**：对话完成后生成结构化 YAML 文件
6. **渲染 HTML**：运行 `python scripts/journey.py <数据.yaml>` 生成可视化旅程地图
7. **打开查看**：双击 HTML 文件即可查看；点击「编辑模式」可在浏览器中直接修改

## 使用方法

### 1. 作为 Claude Code skill 使用

```bash
# 在 Claude Code 中输入
/journey-map
```

然后跟随对话引导，描述你要梳理的客户任务。

### 2. 直接使用 journey.py 脚本

如果你已经手动填好了 YAML 数据文件：

```bash
# 安装依赖
pip install pyyaml

# 渲染为 HTML
python scripts/journey.py my-journey.yaml

# 指定输出路径
python scripts/journey.py my-journey.yaml -o output/现状旅程.html
```

### 3. HTML 编辑功能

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
└── <JOB名>/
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
├── .claude-plugin/
│   └── plugin.json              # Claude Code plugin 声明
├── skills/
│   └── journey-map/
│       └── SKILL.md             # Skill 定义（核心）
├── reference/
│   └── 旅程梳理规范.md           # 完整方法论 + 自检清单
├── templates/
│   ├── 现状旅程.yaml             # YAML 数据模板（输入）
│   └── 现状旅程.html             # HTML 示例（由 journey.py 从 YAML 生成，含编辑工具栏）
├── scripts/
│   └── journey.py               # YAML → HTML 渲染脚本
├── examples/
│   └── 点外卖/                   # 2C 完整示例（YAML + 渲染 HTML）
├── README.md
└── LICENSE                      # MIT
```

## 灵感来源

- IBM 设计思维（Hill 体验目标）
- 《与运气竞争》（JOB To Be Done）
- 客户旅程地图（UX 实践通用）
- 深信服客户验证实践

## License

[MIT](./LICENSE)
