#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
obsidian_post_tool_use_package.py
PostToolUse hookで実行されるObsidian関連スクリプトを統合実行
"""
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, debug_log, get_hook_toggle, get_tool_data_from_stdin, log_hook_error

except ImportError as e:
    error_msg = f"Failed to import hook_utils: {e}"
    # stdoutとstderrに出力のみ（ファイル書き込みはしない）
    print(f"[HOOK ERROR] {error_msg}")
    print(f"[HOOK ERROR] Script: {__file__}")
    print(f"[HOOK ERROR] sys.path: {sys.path}")
    sys.stderr.write(f"[HOOK ERROR] {error_msg}\n")
    sys.stderr.write(f"[HOOK ERROR] Script: {__file__}\n")
    sys.exit(1)

def process_hook(hook_data):
    """Obsidian PostToolUseの全処理を順次実行"""
    tool_name = hook_data.get("tool_name", "")
    tool_input = hook_data.get("tool_input", {})

    # edit_progress_mdを実行（Edit/Writeツールでprogress.md編集時）
    if tool_name in ["Edit", "Write"]:
        file_path = tool_input.get("file_path", "")
        if "progress.md" in file_path:
            try:
                sys.path.insert(0, str(Path(__file__).parent / "post_tool_use"))
                import edit_progress_md
                edit_progress_md.main(hook_data)
            except Exception as e:
                debug_log(f"Error in edit_progress_md: {e}")

def main():
    try:
        # トグルがOFFの場合は静かに終了
        if not get_hook_toggle("obsidian"):
            return

        hook_data = get_tool_data_from_stdin()

        if hook_data:
            # トグルがONの場合のみログ出力
            log_hook_execution()
            debug_log("Obsidian PostToolUse hook triggered")
            process_hook(hook_data)
            debug_log("finished.")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == "__main__":
    main()
