---
name: github-daily-recommend
description: 每日自动搜索 GitHub 热门工具，推送到飞书群。自动翻译描述为中文，支持关键词配置。
---

# GitHub 每日推荐

## 快速开始

```bash
python3 ~/SiliconLegion/skills/github-daily-recommend/scripts/daily-recommend.py
```

## 触发条件

- 定时任务：每天 6:00 自动执行
- 手动触发：运行上述命令

## 工作流

1. 从 `config/daily-recommend.json` 加载关键词
2. 搜索 GitHub（按 stars 排序）
3. 调用 LLM 翻译描述为中文
4. 推送到飞书群（Webhook）

## 目录结构

```
github-daily-recommend/
├── SKILL.md              # 本文件
├── scripts/
│   └── daily-recommend.py  # 主脚本（读取配置 → 搜索 → 翻译 → 推送）
├── config/
│   └── daily-recommend.json  # 关键词、API 配置
└── prompts/
    └── daily-recommend.md    # 翻译指令
```

## 配置说明

修改 `config/daily-recommend.json` 调整：

| 字段 | 说明 |
|-----|------|
| `keywords` | 搜索关键词（英文） |
| `search.per_keyword` | 每个关键词返回数量 |
| `search.max_desc_length` | 描述截取长度 |
| `feishu.webhook_url` | 飞书 Webhook URL |

## 自定义提示词

修改 `prompts/daily-recommend.md` 调整翻译风格。

## 依赖

- Python 3.9+
- requests
- LLM 客户端（~/SiliconLegion/core/llm_client.py）

## 维护

- 日志：`~/SiliconLegion/logs/daily-recommend.log`
- 定时配置：crontab
