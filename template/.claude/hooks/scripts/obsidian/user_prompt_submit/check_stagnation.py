#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_stagnation.py
progress.mdの「現在のタスク」番号をチェックして停滞を検知
"""
import sys
from pathlib import Path
import re

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, debug_log, log_hook_error

except ImportError as e:
    error_msg = f"Failed to import hook_utils: {e}"
    # stdoutとstderrに出力のみ（ファイル書き込みはしない）
    print(f"[HOOK ERROR] {error_msg}")
    print(f"[HOOK ERROR] Script: {__file__}")
    print(f"[HOOK ERROR] sys.path: {sys.path}")
    sys.stderr.write(f"[HOOK ERROR] {error_msg}\n")
    sys.stderr.write(f"[HOOK ERROR] Script: {__file__}\n")
    sys.exit(1)

sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import log_hook_execution, debug_log, get_obsidian_path, get_path_from_config, get_user_message_from_stdin, detect_trigger, set_hook_toggle, get_hook_toggle, load_json5, save_json5

def get_current_task_info():
    """progress.mdから「現在のタスク」番号と完了要件数を取得"""
    try:
        # progress.mdのパスを取得
        progress_md_path = get_obsidian_path("progress")

        # progress.mdを読み込み
        if not progress_md_path.exists():
            debug_log(f"progress.md not found: {progress_md_path}")
            return None, 0

        with open(progress_md_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 正規表現で「- **現在のタスク**: Task X.Y」を抽出
        match = re.search(r'-\s*\*\*現在のタスク\*\*:\s*Task\s+([\d.]+)', content)
        if not match:
            debug_log("Current task number not found in progress.md")
            return None, 0

        task_number = match.group(1)
        debug_log(f"Current task number found: {task_number}")

        # 「## 現在のタスクの状態」セクションから実装要件のチェックボックスをカウント
        current_section_match = re.search(
            r'## 現在のタスクの状態\n.*?(?=## |\Z)',
            content,
            re.DOTALL
        )

        completed_count = 0
        if current_section_match:
            section_text = current_section_match.group(0)
            # [x] でチェック済みをカウント
            completed_count = len(re.findall(r'- \[x\]', section_text))
            debug_log(f"Completed requirements: {completed_count}")

        return task_number, completed_count

    except Exception as e:
        debug_log(f"Error reading progress.md: {e}")
        return None, 0

def get_stagnation_data():
    """hook_counters.jsonから停滞データを取得"""
    try:
        counters_path = get_path_from_config("hook_counters_file")
        data = load_json5(counters_path)

        return {
            "last_task": data.get("last_task_number", ""),
            "last_completed": data.get("last_completed_requirements", 0),
            "stagnation_count": data.get("stagnation_counter", 0)
        }
    except Exception as e:
        debug_log(f"Error reading stagnation data: {e}")
        return {"last_task": "", "last_completed": 0, "stagnation_count": 0}

def save_stagnation_data(task_number, completed_count, count):
    """hook_counters.jsonに停滞データを保存"""
    try:
        counters_path = get_path_from_config("hook_counters_file")

        # 既存データを読み込み
        data = load_json5(counters_path)

        # 更新
        data["last_task_number"] = task_number
        data["last_completed_requirements"] = completed_count
        data["stagnation_counter"] = count

        # 保存
        save_json5(counters_path, data)

        debug_log(f"Stagnation data saved: task={task_number}, completed={completed_count}, count={count}")
    except Exception as e:
        debug_log(f"Error saving stagnation data: {e}")

def get_stagnation_message(count, task_number):
    """カウントに応じた段階的なアクションメッセージを生成"""
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")

    if count == 0:
        return ""
    elif count == 1:
        return """Context7を確認してそこの知見が活かせるならば修正してください。活かせないならばそのことを伝えてください。"""
    elif count == 2:
        return """問題の原因を特定することができるデバッグを追加してください。"""
    elif count == 3:
        return """ネットで検索してください。まず、検索ワードを提示してください。"""
    elif count == 4:
        # 検索を実行するだけなので何も言わない
        return ""
    elif count == 5:
        return """障壁となっている問題に直接関わるような単純化したコードをデバッグとともに、for_test/に書いてみてください。"""
    elif count >= 6:
        session_log_name = f"{today}_Task-{task_number}-troubleshooting.md"
        return f"""行ってきたアプローチと結果をセッションにまとめて下さい。
   - セッションログ: sessions/{session_log_name}"""
    else:
        return ""

def main():
    """停滞チェックのメイン処理"""
    try:

        # トリガー検知とトグル制御
        user_message = get_user_message_from_stdin()
        if user_message:
            if detect_trigger(user_message, "\\checkstag_stop"):
                set_hook_toggle("check_stagnation", False)
            elif detect_trigger(user_message, "\\checkstag"):
                set_hook_toggle("check_stagnation", True)

        # トグルが false なら停滞検知をスキップ
        if not get_hook_toggle("check_stagnation"):
            debug_log("check_stagnation skipped: toggle is OFF")
            debug_log("finished.")
            return
        
        log_hook_execution()
        debug_log("started.")

        # 現在のTask番号と完了要件数を取得
        current_task, current_completed = get_current_task_info()
        if not current_task:
            debug_log("Current task not found, skipping stagnation check")
            return

        # 前回のデータを取得
        stagnation_data = get_stagnation_data()
        last_task = stagnation_data["last_task"]
        last_completed = stagnation_data["last_completed"]
        count = stagnation_data["stagnation_count"]

        # 進捗判定：Task番号変更 OR 完了要件数増加
        if current_task != last_task:
            # Task番号が変わった → 進捗あり
            count = 0
            debug_log(f"Progress detected: Task changed ({last_task} → {current_task})")
            print(f"\n✅ 進捗検知: Task {last_task} → Task {current_task}\n")
        elif current_completed > last_completed:
            # 同じTaskでも要件が進んだ → 進捗あり
            count = 0
            debug_log(f"Progress detected: Requirements completed ({last_completed} → {current_completed})")
            print(f"\n✅ 進捗検知: Task {current_task} - 実装要件進行 ({last_completed}/{current_completed}完了)\n")
        else:
            # Task番号も完了数も変わらない → 停滞
            count += 1
            debug_log(f"Stagnation detected: Task {current_task} (completed: {current_completed}, count: {count})")

            # メッセージを表示
            message = get_stagnation_message(count, current_task)
            if message:
                print(f"\n⚠️ 停滞検知: Task {current_task} ({count}セッション継続)")
                print(f"   実装要件: {current_completed}個完了")
                print(f"   {message}\n")

        # データを保存
        save_stagnation_data(current_task, current_completed, count)

        debug_log("finished.")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == "__main__":
    main()
