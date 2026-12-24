# Weekly Skill Scout（每周高赞 Skill 推荐官）

[English](./README.md) | 简体中文

面向 **Google Antigravity**（及支持 Agent Skills 标准的客户端）的本地插件：每周自动复盘你最近 7 天的真实作业场景，结合 `skills.sh` 安装量、GitHub 星标/活跃度与官方 Marketplace，输出一份高信噪比、去重且防踩坑的 Skill / 插件推荐清单。

## 核心能力

1. **本地脱敏扫描近 7 天作业场景（`scripts/scan_weekly_context.py`）**
   - 通过本机回环接口调用 `ConversationService/ListConversations` 与 `GetAllPlugins`。
   - 仅提取对话标题与脱敏后的用户提问片段（自动剔除 URL、本地路径、邮箱、密钥前缀），并对照已装插件清单自动去重。
2. **社区热度检索与供应链过滤（`scripts/search_recommendations.py`）**
   - 仅用提炼出的通用领域关键词检索 `skills.sh` 真实安装量，并交叉核验 GitHub 星标与最近提交日期。
   - 自动过滤已装仓库、长期停更仓库，以及 GitHub 已失效/被下架的可疑仓库（`repo not found`）。
3. **只推荐，不擅自安装**
   - 结合你当前已启用技能数给出“建议常开”还是“按需开启”的策略，并将周报归档到 `~/.gemini/antigravity/scratch/weekly-skill-scout/reports/weekly-YYYY-MM-DD.md`。

## 安装方式

### 方式一：安装为 Antigravity 本地插件（推荐）

```bash
git clone https://github.com/WuTong260/weekly-skill-scout.git ~/.gemini/config/plugins/weekly-skill-scout
chmod +x ~/.gemini/config/plugins/weekly-skill-scout/scripts/*.py
```

### 方式二：通过 `skills.sh` 一键安装

```bash
npx skills add WuTong260/weekly-skill-scout
```

## 可选：配置为每周定时自动运行

参考 `examples/sidecar.example.json`，复制到 `~/.gemini/config/sidecars/weekly-skill-scout/sidecar.json`，将其中的 `/ABSOLUTE/PATH/TO/HOME` 替换为你本机的 `$HOME` 路径、按需调整 `CRON_TZ` 和 cron 时间，然后在 Antigravity 的 **Automations** 面板中手动启用即可。

> **小技巧**：如果希望每周周报固定推送到同一条置顶对话里（而不是每周新开一条对话），把 `args` 中的 `"new-conversation", "--model=flash", "--"` 替换为 `"send-message", "--as-user", "--model=flash", "<你的对话ID>"` 即可。

## 姊妹插件

推荐搭配 **[plugin-auto-updater](https://github.com/WuTong260/plugin-auto-updater)**：在 Antigravity 更新后自动巡检本机已装插件、评估更新价值、执行静态安全扫描与备份后自主更新。

## 协议

[MIT](./LICENSE)
