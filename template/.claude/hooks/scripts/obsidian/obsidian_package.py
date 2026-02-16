#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
obsidian_package.py
UserPromptSubmit hookで実行される全Obsidianスクリプトを統合実行

使用方法:
    プロンプトに "\\obsidian" を含めることでこのhookが有効化されます
    例: "\\obsidian 次のタスクを教えて"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import log_hook_execution, debug_log, get_hook_toggle, get_obsidian_config

def main():
    """Obsidianの全処理を順次実行"""
    debug_log("=== obsidian_package.py started ===")

    # vault_pathが未設定の場合はスキップ
    obs_config = get_obsidian_config()
    vault_path = obs_config.get("vault_path", "").strip() if obs_config else ""
    if not vault_path:
        debug_log("Obsidian hook skipped: vault_path is not configured")
        return

    # "obsidian" トグルがOFFの場合はスキップ
    # プロンプトに "\obsidian" があれば自動的にONになる
    if not get_hook_toggle("obsidian"):
        debug_log("Obsidian hook skipped: toggle is OFF")
        return

    log_hook_execution()
    debug_log("Obsidian hook triggered: executing all scripts")

    # 1. check_new_sessions_decisionsを実行
    debug_log("Executing obsidian_ups_check_new_ses_dec...")
    sys.path.insert(0, str(Path(__file__).parent))
    import obsidian_ups_check_new_ses_dec
    obsidian_ups_check_new_ses_dec.main()
    debug_log("obsidian_ups_check_new_ses_dec completed")

    # 2. modify_reportを実行
    debug_log("Executing obsidian_ups_modify_report...")
    import obsidian_ups_modify_report
    obsidian_ups_modify_report.main()
    debug_log("obsidian_ups_modify_report completed")

    # 3. develop_preparationを実行
    debug_log("Executing obsidian_ups_develop_preparation...")
    import obsidian_ups_develop_preparation
    obsidian_ups_develop_preparation.main()
    debug_log("obsidian_ups_develop_preparation completed")

    debug_log("=== obsidian_package.py finished ===")

if __name__ == "__main__":
    main()
