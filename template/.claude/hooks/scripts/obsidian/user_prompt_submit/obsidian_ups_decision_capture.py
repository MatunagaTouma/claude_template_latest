"""
obsidian_decision_capture.py
Obsidian連携: 設計判断の自動キャプチャ
このhookはuser-prompt-submit時に発火し、設計判断を検出して記録します
"""
import sys
from pathlib import Path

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
from hook_utils import log_hook_execution, get_user_message_from_stdin, detect_keywords, debug_log

def main():
    try:
        # hook実行ログを記録
        log_hook_execution()

        # ユーザーメッセージを取得
        user_message = get_user_message_from_stdin()
        if not user_message:
            return

        # キーワード検出
        found, detected = detect_keywords(
            user_message=user_message,
            keywords=[
                "設計", "判断", "決定", "選択", "方針",
                "アーキテクチャ", "実装方法", "どう実装",
                "なぜ", "why"
            ]
        )

        if not found:
            return

        # メッセージ出力
        debug_log("設計判断検出メッセージ出力開始")
        print()
        print("=" * 20)
        print("Obsidian連携: 設計判断キャプチャ")
        print("=" * 20)
        print()
        print(f"検出されたキーワード: {', '.join(detected)}")
        print()
        print("ユーザーの入力に設計判断に関連するキーワードが含まれています。")
        print("実装後、重要な設計判断があれば自動的に記録します。")
        print()
        print("記録先: 01_knowledge/decisions/")
        print("Memory MCPにも同時記録されます。")
        print("=" * 20)
        print()
        debug_log("設計判断検出メッセージ出力完了")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise

if __name__ == '__main__':
    main()
