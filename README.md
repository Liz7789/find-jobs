# Find Jobs

一个用于求职冲刺的自动化工具集，首个模块是 **Feishu 投递岗位同步 Skill**：把每日投递岗位 CSV 一键同步到飞书多维表格，便于追踪投递进度、状态和面试安排。

## 目录

```
find-jobs/
├── README.md
└── feishu-job-sync/
    ├── SKILL.md
    └── scripts/
        ├── feishu_sync_csv_to_bitable.py
        └── config.example.json
```

## 功能

- **自动刷新 `user_access_token`**：使用 `refresh_token` 续期，无需每次手动 OAuth。
- **自动建表**：如果目标表不存在，按标准字段创建新表。
- **CSV 导入**：把岗位 CSV 的每一行写入飞书表，`投递进度` 默认设为「待投递」。
- ** Kimi Skill 化**：放在 `~/.kimi/skills/` 下即可被 Kimi Code CLI 自动调用。

## 前置条件

1. 一个已启用的飞书自建应用，并配置 OAuth Redirect URI（例如 `http://localhost:3000/callback`）。
2. 已获取一次 `refresh_token`。
3. Python 3.7+，并安装 `requests`：
   ```bash
   pip install requests
   ```

## 快速开始

### 1. 配置凭证

复制示例配置文件：

```bash
cp feishu-job-sync/scripts/config.example.json ~/.config/feishu-job-sync/config.json
```

编辑 `~/.config/feishu-job-sync/config.json`，填入你的真实值：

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

> ⚠️ **不要把这个文件提交到 GitHub。** 它包含你的应用密钥和 token。

### 2. 安装 Skill（可选）

如果你想让 Kimi 自动触发：

```bash
mkdir -p ~/.kimi/skills
ln -s "$(pwd)/feishu-job-sync" ~/.kimi/skills/feishu-job-sync
```

### 3. 运行同步

```bash
python3 feishu-job-sync/scripts/feishu_sync_csv_to_bitable.py \
  --csv 620投递岗位名单.csv \
  --table-name 621投递岗位名单
```

也可以直接指定配置文件：

```bash
python3 feishu-job-sync/scripts/feishu_sync_csv_to_bitable.py \
  --csv 620投递岗位名单.csv \
  --table-name 621投递岗位名单 \
  --config ./my-config.json
```

## CSV 字段要求

CSV 必须包含以下列：

| 列名 | 说明 |
|------|------|
| `序号` | 数字 |
| `公司` | 公司名 |
| `岗位` | 岗位名称 |
| `类型` | 如大厂、AI硬件出海、跨境SaaS 等 |
| `优先级` | P0 / P1 / P2 |
| `城市` | 工作地点 |
| `内推码/入口` | 内推码或投递入口说明 |
| `投递链接` | 官网/BOSS/猎聘等链接 |
| `平台渠道` | 官网、BOSS直聘、LinkedIn 等 |
| `简历版本` | 使用的简历版本 |
| `定制投递话术` | 打招呼/邮件话术 |

导入后，`投递进度` 默认设为「待投递」。

## 安全提示

- `config.json` / 任何包含 `app_secret`、`refresh_token`、`user_access_token` 的文件 **必须加入 `.gitignore`**。
- 本仓库只提交 `config.example.json` 作为模板。
- 如果 `refresh_token` 泄露，请立刻在飞书开放平台重置。

## 后续计划

- [ ] 添加投递状态自动更新
- [ ] 支持从 BOSS 直聘 / 猎聘导出 CSV
- [ ] 添加面试进度提醒
- [ ] 多城市 / 多岗位类型筛选脚本

## License

MIT
