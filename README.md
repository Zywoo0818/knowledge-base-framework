# 知识库框架

用 Markdown 和 Obsidian 管理证据、知识与过程记录的轻量框架，也可以用普通文本编辑器使用。

本版本只包含通用规则、六类页面模板、检查工具与新写的虚构示例。示例主题为“文件命名”，可以从 `wiki/L1-index.md` 开始阅读。

## 快速开始

1. 将整个目录作为 Obsidian 仓库打开，或直接用编辑器打开。无需安装 Obsidian 插件。
2. 依次阅读 `AGENTS.md`、`wiki/L1-index.md` 和 `wiki/示例/L2-示例-index.md`。
3. 从 `_templates/` 复制合适的模板，填写来源、状态、日期和正文。
4. 新主题放在 `wiki/<主题>/`，同时维护 L1 和 L2 入口。

## 目录

```text
AGENTS.md                 通用协作与资料处理规则
Gaps and plans.md         计划入口
ledger.md                 例外登记
_templates/               概念、经验、判断、来源摘要、记录、交付物
raw/资料/                 本地原始资料，默认不进入 Git
raw/复盘/                 本地原始作答，默认不进入 Git
wiki/L1-index.md           全库入口
wiki/<主题>/              知识页、L2 入口与来源摘要
output/reuse/<主题>/      记录、计划与提炼去向
output/one-off/            一次性交付物
archive/                  本地归档，默认不进入 Git
tools/哈希校对/            原件登记与 SHA-256 复验
tools/知识库检查/          结构检查与隔离测试
docs/                     使用说明与虚构示例材料
```

## 使用检查工具

结构检查需要 Python 3.10 或更高版本与 PyYAML。在仓库根目录运行：

```powershell
python -m pip install -r requirements.txt
python tools/知识库检查/structure-check.py
```

原件登记与复验需要 Windows PowerShell 5.1 或更高版本。脚本默认使用所在的框架目录，也可用 `-Vault` 指向其他库。登记会生成本地 CSV 清单，并将原件设为只读：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/哈希校对/raw-register.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File tools/哈希校对/raw-verify.ps1
python tools/知识库检查/hash-check-tests.py
```

空目录可正常初始化；`.gitkeep` 不会当成原件。最后一个命令只在临时目录验证成功、篡改、缺失、未登记及只读状态等行为。登记日期沿用 UTC+8 口径，可按自己的约定调整。哈希能帮助发现变化，不能替代备份。

## 日常工作

- **Ingest**：复制原件到 raw，登记并复验，写来源摘要，再更新知识页与索引。
- **Query**：按 L1 → L2 → 页面阅读；回答附来源，区分证据与推断。
- **Lint**：检查元数据、链接、主题清单与提炼去向；事实准确性仍需人工复核。

示例材料位于 `docs/示例材料.md`，由本框架示例编写，不代表真实个人记录。完整使用方式见 [使用说明](docs/使用说明.md)。

## 个人库与公开模板

建议用独立个人副本保存真实资料。这里的 `.gitignore` 默认忽略全部 raw 原件、归档、哈希清单、Obsidian 配置，以及非“示例”主题的知识页和记录。新增可公开内容需要明确调整规则并逐文件检查。

`.gitignore` 不会清除已经跟踪的文件或旧提交；发布前应审阅完整文件清单与历史。不要直接将个人库设置为公开，也不要将本地审阅报告放入公开仓库。

## 许可证

本框架采用 [MIT 许可证](LICENSE)。Copyright (c) 2026 Zywoo0818。
