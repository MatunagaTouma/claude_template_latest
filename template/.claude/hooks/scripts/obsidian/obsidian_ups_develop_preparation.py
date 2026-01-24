"""
obsidian_ups_develop_preparation.py
UserPromptSubmit hook - 今回セッションの準備
"""
import sys
from pathlib import Path

# hook_utilsをインポート
sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import log_hook_execution, get_obsidian_path, get_obsidian_config

def main():
    # hook実行ログを記録
    log_hook_execution()

    print()
    print("=" * 20)
    print("Obsidian Integration - Develop Preparation")
    print("=" * 20)
    print()

    # 設定からパスを取得
    try:
        progress_path = get_obsidian_path("progress")
        index_path = get_obsidian_path("index")
        config = get_obsidian_config()
        project_type = config.get("project_type", "unknown")
    except KeyError as e:
        print(f"ERROR: {e}")
        return

    # Claude Codeへの指示を出力
    print("以下のタスクを実行してください:")
    print()
    print("1. progress.md読み込み")
    print(f"   - パス: {progress_path}")
    print("   - 「現在の状態」, 「次のタスク」, 「参照先」を確認")
    print()
    print("2. 次のタスクを提案")
    print("   - progress.mdの「次のタスク」セクションを基に、具体的な実装内容を提案")
    print(f"   - 設計書（{index_path}経由でfeatures/配下）を参照")
    print("   - 不明点があれば質問を含めて提案")
    print()
    print(f"3. プロジェクトタイプ: {project_type}")
    print("   - 必要に応じてContext7 MCPで最新ドキュメントを参照")
    print()
    print("=" * 20)
    print()

if __name__ == '__main__':
    main()
