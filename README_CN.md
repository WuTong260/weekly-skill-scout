# Weekly Skill Scout（每周高赞 Skill 推荐官）

[English](./README.md) | 简体中文

面向 **Google Antigravity**（跨 macOS / Windows / Linux，纯 Python 3.9+ 标准库零依赖）的本地插件：每周自动复盘你最近 7 天的真实作业场景，结合 `skills.sh` 安装量、GitHub 星标/活跃度与官方 Marketplace，输出一份高信噪比、去重且防踩坑的 Skill / 插件推荐清单。

## 核心能力

1. **本地脱敏扫描近 7 天作业场景（`skills/weekly-skill-scout/scripts/scan_weekly_context.py`）**
   - 通过本机回环接口调用 `ConversationService/ListConversations` 与 `GetAllPlugins`（兼容 Windows / POSIX 路径，不因置顶旧对话提前截断）。
   - 仅提取对话标题与脱敏后的用户提问片段（自动剔除 URL、POSIX 与 Windows 单/双反斜杠及非 C 盘用户路径、邮箱、以及 `sk-`/`ghp_`/`github_pat_`/`AKIA`/`glpat-`/`AIza`/`xoxb-` 等常见密钥前缀），并对照已装插件清单自动去重。
2. **社区热度检索与供应链过滤（`skills/weekly-skill-scout/scripts/search_recommendations.py`）**
   - 仅用提炼出的通用领域关键词检索 `skills.sh` 真实安装量；以 GitHub `commits.atom` HTTP 404 作为强失效判定，搭配 `shields.io` + GitHub API 兜底，避免因徽章服务波动误判死链；正确匹配带点号 `.` 的仓库名（如 `owner/next.js`）。
3. **只推荐，不擅自安装**
   - 结合你当前已启用技能数给出“建议常开”还是“按需开启”的策略，并将周报归档到 `~/.gemini/antigravity/scratch/weekly-skill-scout/reports/weekly-YYYY-MM-DD.md`。

## 安装方式

### 方式一：安装为 Antigravity 本地插件（推荐）

```bash
git clone https://github.com/WuTong260/weekly-skill-scout.git ~/.gemini/config/plugins/weekly-skill-scout
chmod +x ~/.gemini/config/plugins/weekly-skill-scout/skills/weekly-skill-scout/scripts/*.py
```

### 方式二：通过 `skills.sh` 一键安装

所有辅助脚本均随 Skill 打包在 `skills/weekly-skill-scout/scripts/` 内，通过 `skills.sh` 安装同样完整可用：

```bash
npx skills add WuTong260/weekly-skill-scout
```

## 可选：配置为每周定时自动运行

参考 `examples/sidecar.example.json`，复制到 `~/.gemini/config/sidecars/weekly-skill-scout/sidecar.json`，将其中的 `/ABSOLUTE/PATH/TO/HOME` 替换为你本机的 `$HOME` 路径、按需调整 `CRON_TZ` 和 cron 时间，然后在 Antigravity 的 **Automations** 面板中手动启用即可。

> **关于复用同一条对话**：示例配置已直接在 cron 后加上 Antigravity 原生支持的 `"--reuse-conversation"` 参数，无需手填对话 ID 即可自动将每周周报续写在同一条对话里；若想每周新开对话则删掉该参数，若想固定发到某条已有对话也可改用 `send-message --as-user --model=flash <对话ID>`。

## 姊妹插件

推荐搭配 **[plugin-auto-updater](https://github.com/WuTong260/plugin-auto-updater)**：在 Antigravity 更新后自动巡检本机已装插件、评估更新价值、执行分层安全扫描与原子备份后自主更新。

## 协议

[MIT](./LICENSE)
