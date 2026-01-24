"""
obsidian_check_new_sessions_decisions.py
セッションログと設計決定の新規ファイルをチェックするスクリプト
"""
import sys
from pathlib import Path

# hook_utilsをインポート
sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import (
    log_hook_execution,
    get_last_n_timestamps,
    check_new_files,
    get_path_from_config,
    get_obsidian_path
)

def main():
    # hook実行ログを記録
    log_hook_execution()

    try:
        timestamps_log = get_path_from_config("timestamps_file")
        sessions_dir = get_obsidian_path("sessions")
        decisions_dir = get_obsidian_path("decisions")
    except KeyError as e:
        print(f"ERROR: {e}")
        return

    timestamps = get_last_n_timestamps(timestamps_log, n=2)
    start, end = timestamps[0], timestamps[1]

    if not start or not end:
        print("ERROR: タイムスタンプログが不足しています（最低2件必要）")
        return

    print(f"チェック期間: {start.strftime('%Y-%m-%d %H:%M:%S')} ～ {end.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # セッションログチェック
    new_sessions = check_new_files(sessions_dir, start, end)
    if not new_sessions:
        print("⚠ WARNING: セッションログが作成されていません")
        print(f"   期待されるディレクトリ: obsidian\\02_context\\sessions\\")
    else:
        print(f"✓ OK: セッションログ作成済み ({len(new_sessions)}件)")
        for file in new_sessions:
            print(f"   - {file}")
    print()

    # 設計決定チェック
    new_decisions = check_new_files(decisions_dir, start, end)
    if new_decisions:
        print(f"ℹ INFO: 新規設計決定あり ({len(new_decisions)}件)")
        for file in new_decisions:
            print(f"   - {file}")
    else:
        print("✓ OK: 新規設計決定なし")
    print()

if __name__ == '__main__':
    main()
