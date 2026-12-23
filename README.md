# AI PPT Monkey

让 AI Agent 把资料做成好看、讲得清楚、可以继续编辑的 PowerPoint。

AI PPT Monkey 是一套可独立安装的 PPT Skills。每种风格有自己的叙事方法、页面版式和可运行的生成工具。输出为 `.pptx`，标题、表格和图表尽量使用 PowerPoint 原生对象，数据图表附带可编辑的工作簿，照片和背景图可替换。

## 风格目录

| 风格 | 适合场景 | 状态 |
|---|---|---|
| [麦肯锡风格咨询演示](skills/strategy-deck/) | 战略汇报、业务分析、管理层决策。结论式标题、证据图表、矩阵、脚注与引线 | 已发布 v2.0 |
| 年度复盘总结 | 年度回顾、团队复盘、经营总结。梳理成果、目标差距、经验和下一年度重点 | 计划中 |
| 大图少字 Marketing | 产品发布、品牌故事、市场提案。突出画面、核心卖点和行动号召 | 计划中 |

咨询 Skill 是独立制作的风格实现，与麦肯锡无隶属关系。

## 3 步开始

1. [下载 `strategy-deck-v2.zip`](dist/strategy-deck-v2.zip?raw=true)，把完整安装包交给 AI 助手，说「安装这个 Skill」。亦可直接从仓库获取 `skills/strategy-deck/`。查看[安装说明](docs/install.md)。
2. 发给 AI 文章链接、Word、PDF、表格或提纲，说「用 `strategy-deck` 做一份可编辑的咨询汇报」。
3. 先确认故事线和两页样张，再生成完整的可编辑 PPT。

适用于支持自定义 Skills 的 Agent。具体安装入口受产品版本和账户权限影响。宿主能读取项目文件时，也可以直接读取该 Skill 的 `SKILL.md` 及其相对路径资源。当前咨询 Skill 的 PPTX 生成器使用 Python 3.9+ 标准库，无需模型 API 密钥。网页、PDF 与 Excel 等输入的读取能力取决于宿主和可用工具，原生 `.xlsx` 由宿主读取或先转换成 CSV。

## 咨询风格示例

![示例页：三张图表说明东区门店的订单量、配送成本和准时率](examples/strategy-deck/preview.png)

[18 页可编辑样册](examples/strategy-deck/showcase.pptx?raw=true) · [PDF 预览](examples/strategy-deck/showcase.pdf?raw=true) · [页型与图表说明](skills/strategy-deck/references/v2.md)

样册使用模拟数据。咨询 Skill 提供 15 种页型，支持双轴组合、瀑布、哑铃、甘特、散点、二维气泡、条件着色表，以及可编辑的标注和脚注。

## 如何增加风格

每种风格占用一个 `skills/<skill-name>/` 目录，以 `SKILL.md` 为入口。它自己的引用文档、脚本和资产随包分发。样册放在 `examples/<skill-name>/`，版本化安装包放在 `dist/`。添加风格时更新首页目录，并用样张说明该风格适合解决什么问题、哪些对象可在 PowerPoint 中编辑。

---

AI PPT Monkey is a growing collection of installable presentation skills for AI agents. The first release is a consulting deck skill with editable PowerPoint charts, tables, text and annotations. Annual reviews and image-led marketing decks are planned.
