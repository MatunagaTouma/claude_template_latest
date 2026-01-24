"""
obsidian_ups_modify_report.py
UserPromptSubmit hook - 前回セッションの記録と整理
obsidian_check_new_sessions_decisions.pyの機能を統合
"""
import sys
from pathlib import Path

# hook_utilsをインポート
sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import (
    log_hook_execution,
    get_last_n_timestamps,
    check_new_files,
    get_obsidian_path,
    get_path_from_config
)

def check_sessions_and_decisions():
    """セッションログと設計決定の新規ファイルをチェック"""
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

def main():
    # hook実行ログを記録
    log_hook_execution()

    print()
    print("=" * 20)
    print("Obsidian Integration - Modify & Report")
    print("=" * 20)
    print()

    # 自動チェック実行
    print("[自動チェック実行中...]")
    check_sessions_and_decisions()

    # Claude Codeへの指示を出力
    print("以下のタスクを実行してください:")
    print()
    print("1. 前回のセッションログ作成")
    print("   ※上記の自動チェック結果を確認してください")
    print("   - WARNING が出ている場合: セッションログを作成")
    print("   - OK の場合: スキップ")
    print("   - テンプレート: obsidian_templates\\session-log-template.md")
    print()
    print("2. progress.md更新")
    print("   - 前回完了したタスクを「完了したタスク」セクションに追加")
    print("   - 直近5件のみ保持し、古いものはimplementation_history.mdへ移動")
    print("   - パス: obsidian\\02_context\\progress.md")
    print()
    print("3. implementation_history.mdへの追記")
    print("   - progress.mdから移動した完了タスクを追記")
    print("   - パス: obsidian\\02_context\\implementation_history.md")
    print()
    print("4. decisions/新規ファイルへの対応")
    print("   ※上記の自動チェック結果を確認してください")
    print("   - INFO で新規ファイルが表示されている場合: 設計書への反映を提案")
    print("   - OK の場合: スキップ")
    print()
    print("5. Memory MCPの更新")
    print("   - 上記で作成・更新した情報をMemory MCPに反映")
    print("   - セッションログ、設計決定、完了タスクの索引を更新")
    print()
    print("=" * 20)
    print()

if __name__ == '__main__':
    main()
