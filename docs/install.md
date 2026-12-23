# 安装与使用

把整个 [ZIP 安装包](../dist/strategy-deck-v2.zip?raw=true)交给支持自定义 Skill 的 AI 助手。也可以把仓库中的 [`skills/strategy-deck/`](../skills/strategy-deck/) 作为完整目录安装。保留 `SKILL.md`、脚本、参考资料和视觉资产的相对路径。

> 请安装这个名为 `strategy-deck` 的 Skill。安装后用包内 `references/example.json` 生成两页模型案例样张，并检查其中的三张图表和三个独立工作簿。

- **Codex / Claude Code**：使用宿主支持的用户级或项目级 Skill 目录。安装后在新会话中点名 `strategy-deck`。
- **Claude / WorkBuddy / 豆包工作**：使用当前版本的自定义 Skill 导入入口，按入口要求提供 ZIP 或解压后的 `strategy-deck` 目录。入口、代码执行和文件导出权限因版本与账号而异。
- **其他 Agent**：若支持读取目录但无法注册自定义 Skill，让它先读 `strategy-deck/SKILL.md` 并按相对路径使用资源。这适用于当次任务。若无法执行脚本，需要可生成原生 PowerPoint 文件的宿主工具。

## 本地验证

在仓库根目录运行。示例使用模拟数据，生成 PPTX 无需联网。输出路径应为新文件。

```bash
python3 skills/strategy-deck/scripts/deck.py \
  skills/strategy-deck/references/example.json proof.pptx
python3 skills/strategy-deck/scripts/check.py proof.pptx
```

验证脚本检查源包结构、图表引用和嵌入工作簿。最终交付前仍应打开幻灯片查看字体、断行、脚注、图表标注及数据口径。部分预览器可能只显示哑铃图的端点。PDF 若没有可提取的文字，需要宿主阅读或 OCR。
