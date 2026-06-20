#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书多维表格 CSV 同步脚本

功能：
1. 使用 refresh_token 刷新 user_access_token
2. 在指定 Base 中创建/定位目标表
3. 将 CSV 数据导入目标表

用法：
    python3 feishu_sync_csv_to_bitable.py --csv 616投递岗位名单.csv --table-name 621投递岗位名单

环境变量（优先级高于配置文件）：
    FEISHU_APP_ID
    FEISHU_APP_SECRET
    FEISHU_REFRESH_TOKEN

配置文件：
    feishu_bitable_sync_config.json
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import requests

FEISHU_API_BASE = "https://open.feishu.cn/open-apis/"
DEFAULT_CONFIG_PATHS = [
    os.path.expanduser("~/.config/feishu-job-sync/config.json"),
    "feishu_bitable_sync_config.json",
]


def load_config(config_path=None):
    """加载配置文件，并与环境变量合并。"""
    config = {}
    paths = [config_path] if config_path else DEFAULT_CONFIG_PATHS
    for p in paths:
        if p and os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                config = json.load(f)
            break

    # 环境变量优先
    config["app_id"] = os.environ.get("FEISHU_APP_ID", config.get("app_id", ""))
    config["app_secret"] = os.environ.get("FEISHU_APP_SECRET", config.get("app_secret", ""))
    config["refresh_token"] = os.environ.get("FEISHU_REFRESH_TOKEN", config.get("refresh_token", ""))
    config["base_app_token"] = config.get("base_app_token", "")
    config["user_access_token"] = config.get("user_access_token", "")
    config["token_expires_at"] = config.get("token_expires_at", "")

    return config


def save_config(config, config_path=None):
    """保存更新后的配置。"""
    path = config_path or DEFAULT_CONFIG_PATHS[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def get_app_access_token(app_id, app_secret):
    """获取 app_access_token（用于刷新 user_access_token）。"""
    url = urljoin(FEISHU_API_BASE, "/auth/v3/app_access_token/internal")
    r = requests.post(url, json={"app_id": app_id, "app_secret": app_secret})
    r.raise_for_status()
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取 app_access_token 失败: {data}")
    return data["app_access_token"]


def refresh_user_access_token(app_access_token, refresh_token):
    """使用 refresh_token 刷新 user_access_token。"""
    url = urljoin(FEISHU_API_BASE, "/authen/v1/refresh_access_token")
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {app_access_token}", "Content-Type": "application/json"},
        json={"grant_type": "refresh_token", "refresh_token": refresh_token},
    )
    r.raise_for_status()
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"刷新 user_access_token 失败: {data}")
    return data["data"]


def ensure_uat(config):
    """确保有有效的 user_access_token，必要时刷新。"""
    expires_at = config.get("token_expires_at", "")
    uat = config.get("user_access_token", "")
    refresh_token = config.get("refresh_token", "")

    # 如果 token 在未来 5 分钟内过期，则刷新
    need_refresh = True
    if expires_at and uat:
        try:
            expiry = datetime.fromisoformat(expires_at)
            if datetime.now(timezone.utc).astimezone() < expiry.astimezone(timezone.utc).astimezone() - timedelta(minutes=5):
                need_refresh = False
        except Exception:
            pass

    if need_refresh:
        if not refresh_token:
            raise RuntimeError("没有 refresh_token，无法刷新 user_access_token。请重新走 OAuth 授权。")
        print("🔄 正在刷新 user_access_token...")
        app_token = get_app_access_token(config["app_id"], config["app_secret"])
        token_data = refresh_user_access_token(app_token, refresh_token)
        config["user_access_token"] = token_data["access_token"]
        config["refresh_token"] = token_data.get("refresh_token", refresh_token)
        expires_in = token_data.get("expires_in", 6900)
        config["token_expires_at"] = (
            datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        ).isoformat()
        save_config(config, config.get("_config_path"))
        print("✅ user_access_token 刷新成功")

    return config["user_access_token"]


def api_get(uat, path, params=None):
    url = FEISHU_API_BASE.rstrip("/") + path
    r = requests.get(url, headers={"Authorization": f"Bearer {uat}"}, params=params)
    r.raise_for_status()
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"GET {path} 失败: {data}")
    return data["data"]


def api_post(uat, path, payload=None):
    url = FEISHU_API_BASE.rstrip("/") + path
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {uat}", "Content-Type": "application/json"},
        json=payload,
    )
    r.raise_for_status()
    data = r.json()
    if data.get("code") != 0:
        raise RuntimeError(f"POST {path} 失败: {data}")
    return data["data"]


def list_tables(uat, app_token):
    data = api_get(uat, f"/bitable/v1/apps/{app_token}/tables")
    return {t["name"]: t["table_id"] for t in data.get("items", [])}


def create_table(uat, app_token, table_name):
    """创建新表，字段结构与 620 投递岗位名单一致。"""
    fields = [
        {"field_name": "序号", "type": 2, "ui_type": "Number", "property": {"formatter": "0"}},
        {"field_name": "公司", "type": 1, "ui_type": "Text"},
        {"field_name": "岗位", "type": 1, "ui_type": "Text"},
        {
            "field_name": "类型",
            "type": 3,
            "ui_type": "SingleSelect",
            "property": {
                "options": [
                    {"name": "大厂", "color": 0},
                    {"name": "AI硬件出海", "color": 1},
                    {"name": "AI机器人独角兽", "color": 2},
                    {"name": "AI机器人", "color": 3},
                    {"name": "跨境SaaS/数据", "color": 4},
                    {"name": "跨境SaaS/ERP", "color": 5},
                    {"name": "跨境SaaS/建站", "color": 6},
                    {"name": "AI硬件", "color": 7},
                ]
            },
        },
        {"field_name": "优先级", "type": 1, "ui_type": "Text"},
        {"field_name": "城市", "type": 1, "ui_type": "Text"},
        {"field_name": "内推码/入口", "type": 1, "ui_type": "Text"},
        {"field_name": "投递链接", "type": 15, "ui_type": "Url"},
        {"field_name": "平台渠道", "type": 1, "ui_type": "Text"},
        {"field_name": "简历版本", "type": 1, "ui_type": "Text"},
        {"field_name": "定制投递话术", "type": 1, "ui_type": "Text"},
        {
            "field_name": "投递进度",
            "type": 3,
            "ui_type": "SingleSelect",
            "property": {
                "options": [
                    {"name": "待投递", "color": 0},
                    {"name": "已投递", "color": 1},
                    {"name": "待跟进", "color": 2},
                    {"name": "已约面", "color": 3},
                    {"name": "已挂", "color": 4},
                    {"name": "offer", "color": 5},
                ]
            },
        },
        {"field_name": "下一步", "type": 1, "ui_type": "Text"},
    ]
    payload = {
        "table": {
            "name": table_name,
            "default_view_name": "Grid View",
            "fields": fields,
        }
    }
    data = api_post(uat, f"/bitable/v1/apps/{app_token}/tables", payload)
    return data["table_id"]


def read_csv(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    print(f"📄 从 {csv_path} 读取到 {len(rows)} 行")
    return rows


def build_record(row):
    """将 CSV 行转换为 Feishu 记录字段。"""
    link = row.get("投递链接", "").strip()
    return {
        "序号": int(row["序号"]),
        "公司": row["公司"],
        "岗位": row["岗位"],
        "类型": row["类型"],
        "优先级": row["优先级"],
        "城市": row["城市"],
        "内推码/入口": row["内推码/入口"],
        "投递链接": {"text": link[:50] + ("..." if len(link) > 50 else ""), "link": link},
        "平台渠道": row["平台渠道"],
        "简历版本": row["简历版本"],
        "定制投递话术": row["定制投递话术"],
        "投递进度": "待投递",
    }


def import_records(uat, app_token, table_id, rows):
    success = 0
    failed = 0
    for row in rows:
        try:
            api_post(
                uat,
                f"/bitable/v1/apps/{app_token}/tables/{table_id}/records",
                {"fields": build_record(row)},
            )
            success += 1
        except Exception as e:
            failed += 1
            print(f"❌ 第 {row.get('序号')} 行导入失败: {e}")
    print(f"\n✅ 成功: {success} 条")
    if failed:
        print(f"❌ 失败: {failed} 条")


def main():
    parser = argparse.ArgumentParser(description="同步 CSV 到飞书多维表格")
    parser.add_argument("--csv", required=True, help="CSV 文件路径")
    parser.add_argument("--table-name", required=True, help="目标表名，如 621投递岗位名单")
    parser.add_argument("--base-app-token", help="Base app token（默认读取配置文件）")
    parser.add_argument("--config", help="配置文件路径（默认 ~/.config/feishu-job-sync/config.json 或 ./feishu_bitable_sync_config.json）")
    args = parser.parse_args()

    config = load_config(args.config)
    config["_config_path"] = args.config or next((p for p in DEFAULT_CONFIG_PATHS if os.path.exists(p)), DEFAULT_CONFIG_PATHS[0])
    app_token = args.base_app_token or config.get("base_app_token", "")
    if not app_token:
        print("❌ 缺少 base_app_token，请通过 --base-app-token 传入或在配置文件中设置")
        sys.exit(1)

    uat = ensure_uat(config)

    tables = list_tables(uat, app_token)
    if args.table_name in tables:
        table_id = tables[args.table_name]
        print(f"📋 找到已有表「{args.table_name}」，table_id={table_id}")
    else:
        print(f"🆕 创建新表「{args.table_name}」...")
        table_id = create_table(uat, app_token, args.table_name)
        print(f"✅ 新表创建成功，table_id={table_id}")

    rows = read_csv(args.csv)
    import_records(uat, app_token, table_id, rows)


if __name__ == "__main__":
    main()
