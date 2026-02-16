#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
obsidian_session_start_package.py
SessionStart hookで実行されるObsidian関連の処理を統合実行
"""
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, debug_log, log_hook_error, get_obsidian_config

except ImportError as e:
    error_msg = f"Failed to import hook_utils: {e}"
    # stdoutとstderrに出力のみ（ファイル書き込みはしない）
    print(f"[HOOK ERROR] {error_msg}")
    print(f"[HOOK ERROR] Script: {__file__}")
    print(f"[HOOK ERROR] sys.path: {sys.path}")
    sys.stderr.write(f"[HOOK ERROR] {error_msg}\n")
    sys.stderr.write(f"[HOOK ERROR] Script: {__file__}\n")
    sys.exit(1)

def main():
    """Obsidian SessionStartの全処理を順次実行"""
    try:
        # vault_pathが未設定の場合はスキップ
        obs_config = get_obsidian_config()
        vault_path = obs_config.get("vault_path", "").strip() if obs_config else ""
        if not vault_path:
            debug_log("Obsidian session_start skipped: vault_path is not configured")
            return

        log_hook_execution()
        debug_log("started.")

        # 現在は特に処理なし（toggle resetはfundamentalで実行される）

        debug_log("finished.")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == "__main__":
    main()
