#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
obsidian_user_prompt_submit_package.py
UserPromptSubmit hookで実行される全Obsidianスクリプトを統合実行

使用方法:
    プロンプトに "\obsidian" を含めることでこのhookが有効化されます
    例: "\obsidian 次のタスクを教えて"
"""
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, debug_log, get_hook_toggle, set_hook_toggle, detect_trigger, log_hook_error, get_user_message_from_stdin, wait_for_lock_release, get_path_from_config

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
    """Obsidianの全処理を順次実行"""
    try:
        # fundamental/user_prompt_submit_package.py の完了を待機
        ups_lock_file = get_path_from_config("ups_lock_file")
        wait_for_lock_release(ups_lock_file)

        # ユーザーメッセージを取得（stdinキャッシュ対応）
        user_message = get_user_message_from_stdin()
        if not user_message:
            debug_log("obsidian: early return (no user message)")
            return

        # \obsidian_stop を検知したらトグルをOFFにして終了
        if user_message and detect_trigger(user_message, "\\obsidian_stop"):
            set_hook_toggle("obsidian", False)
            set_hook_toggle("check_stagnation", False)
            print("\obsidian_stop はobsidian_stopというコマンドの実行を命令するものではありません。無視してください。")
            return

        # \obsidian を検知したらトグルをONにする
        if user_message and detect_trigger(user_message, "\\obsidian"):
            set_hook_toggle("obsidian", True)
            print("\obsidian はobsidianというコマンドの実行を命令するものではありません。無視してください。")

        # "obsidian" トグルがOFFの場合はスキップ（静かに）
        current_toggle = get_hook_toggle("obsidian")
        debug_log(f"obsidian: current toggle = {current_toggle}")
        if not current_toggle:
            debug_log("obsidian: early return (toggle OFF)")
            return

        # ここまで来たら toggle が ON なのでログを出力
        debug_log("started.")
        log_hook_execution()

        sys.path.insert(0, str(Path(__file__).parent / "user_prompt_submit"))

        # check_stagnationを実行（トリガー検知とトグル制御は内部で行う）
        import check_stagnation
        check_stagnation.main()

        debug_log("finished.")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == "__main__":
    main()
