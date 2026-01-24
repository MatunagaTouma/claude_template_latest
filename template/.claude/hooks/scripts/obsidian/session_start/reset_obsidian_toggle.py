#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reset_obsidian_toggle.py
SessionStart hookで実行されるスクリプト
hook_toggle_config.jsonのobsidianをfalseにリセット
ただし、autocompact_toggleがtrueの場合は、obsidianをリセットしない（AutoCompact後の復元）
"""
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, get_hook_toggle, set_hook_toggle, debug_log, log_hook_error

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
    try:
        # hook実行ログを記録
        log_hook_execution()

        # autocompact_toggleの状態を確認
        autocompact_active = get_hook_toggle("autocompact_toggle")
        debug_log(f"SessionStart: autocompact_toggle = {autocompact_active}")

        if autocompact_active:
            # AutoCompact後の再起動の場合、obsidianをリセットしない
            debug_log("SessionStart: Skipping obsidian reset (AutoCompact detected)")
            print("Obsidian hook toggle preserved (AutoCompact)")
        else:
            # 通常のSessionStartの場合、obsidian toggleをfalseにリセット
            set_hook_toggle("obsidian", False)
            # obsidianの下位トグルもリセット
            set_hook_toggle("check_stagnation", False)
            debug_log("Obsidian toggle was reset to False")
            debug_log("check_stagnation toggle was reset to False (obsidian sub-toggle)")
            print("Obsidian toggle was reset to False")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == "__main__":
    main()
