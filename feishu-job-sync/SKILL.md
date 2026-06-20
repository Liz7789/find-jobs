---
name: feishu-job-sync
description: |
  将每日投递岗位 CSV 一键同步到飞书多维表格。自动刷新 user_access_token、按需创建目标表、按标准字段导入记录。
  触发场景：用户说「同步投递表」「把 CSV 导入飞书」「创建 621/622 投递岗位名单」或任何涉及飞书岗位池/投递表同步的任务。
---

# Feishu 投递岗位同步 Skill

将本地 CSV 中的岗位列表同步到飞书 Base 的新表，便于每日投递进度追踪。

## 前置条件

1. 飞书自建应用已配置 OAuth Redirect URI（例如 `http://localhost:3000/callback`）。
2. 已获取一次 `refresh_token` 并写入配置文件。
3. 已安装依赖：`requests`（通常 Python 自带或 `pip install requests`）。

## 配置文件

在 `~/.config/feishu-job-sync/config.json` 创建配置：

```json
{
  "app_id": "cli_xxxxxxxxxxxxxxxx",
  "app_secret": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "base_app_token": "xxxxxxxxxxxxxxxxxxxxxxxx",
  "refresh_token": "ur-xxxxxxxxxxxxxxxxxxxxxxxx",
  "user_access_token": "",
  "token_expires_at": ""
}
```

或把 `feishu_bitable_sync_config.json` 放在当前工作目录。

## 用法

```bash
python3 ~/.kimi/skills/feishu-job-sync/scripts/feishu_sync_csv_to_bitable.py \
  --csv 620投递岗位名单.csv \
  --table-name 621投递岗位名单
```

可选参数：
- `--config PATH`：指定配置文件路径
- `--base-app-token TOKEN`：指定 Base app token

## CSV 字段要求

CSV 必须包含以下列：
- `序号`
- `公司`
- `岗位`
- `类型`
- `优先级`
- `城市`
- `内推码/入口`
- `投递链接`
- `平台渠道`
- `简历版本`
- `定制投递话术`

导入后 `投递进度` 默认设为「待投递」。

## 行为

1. 检查 `user_access_token` 是否有效，过期则用 `refresh_token` 自动刷新。
2. 查询 Base 中是否已有同名表：
   - 有 → 直接往该表追加记录；
   - 无 → 创建标准字段的新表。
3. 逐行导入 CSV 记录。
