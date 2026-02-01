#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_template_cli.py
Claude Codeプロジェクトテンプレートをコピーする（CLI版）

使い方:
    python copy_template_cli.py
"""
import sys
import json
import shutil
import subprocess
import glob as glob_module
from pathlib import Path

# タブ補完の設定（Windows では pyreadline3 が必要）
try:
    import readline
    READLINE_AVAILABLE = True
except ImportError:
    try:
        import pyreadline3 as readline
        READLINE_AVAILABLE = True
    except ImportError:
        READLINE_AVAILABLE = False


def setup_path_completer():
    """パス補完を設定"""
    if not READLINE_AVAILABLE:
        return

    def path_completer(text, state):
        # ~ をホームディレクトリに展開
        if text.startswith("~"):
            text = str(Path(text).expanduser())

        # / を \ に変換（Windows対応）
        text = text.replace("/", "\\")

        # 補完候補を取得
        if text:
            pattern = text + "*"
        else:
            pattern = "*"

        matches = glob_module.glob(pattern)
        # ディレクトリには / を付ける
        matches = [m + "/" if Path(m).is_dir() else m for m in matches]

        if state < len(matches):
            return matches[state]
        return None

    readline.set_completer(path_completer)
    readline.set_completer_delims(" \t\n;")
    readline.parse_and_bind("tab: complete")


def main():
    """メイン処理"""
    print("=== Claude Code テンプレートコピー（CLI版） ===\n")

    # パス補完を設定
    setup_path_completer()

    # テンプレートディレクトリのパス
    template_dir = Path(__file__).parent / "template"

    if not template_dir.exists():
        print(f"Error: テンプレートディレクトリが見つかりません: {template_dir}")
        sys.exit(1)

    # ユーザー入力
    print("コピー先のディレクトリパスを入力してください（絶対パス、~も使用可）:")
    target_dir = input("> ").strip()

    if not target_dir:
        print("Error: ディレクトリパスが入力されていません")
        sys.exit(1)

    # / を \ に変換し、~ をホームディレクトリに展開
    target_dir = target_dir.replace("/", "\\")
    target_dir = str(Path(target_dir).expanduser())

    print("\nObsidian vaultのディレクトリ名を入力してください:")
    vault_name = input("> ").strip()

    if not vault_name:
        print("Error: vault名が入力されていません")
        sys.exit(1)

    target_path = Path(target_dir)

    # コピー先が既に存在する場合の確認
    if target_path.exists():
        print(f"\n警告: {target_path} は既に存在します")
        confirm = input("上書きしますか？ (y/N): ").strip().lower()
        if confirm != 'y':
            print("キャンセルしました")
            sys.exit(0)

    # テンプレートをコピー
    print(f"\nテンプレートをコピー中: {template_dir} → {target_path}")
    try:
        shutil.copytree(template_dir, target_path, dirs_exist_ok=True)
        print("✓ テンプレートのコピー完了")
    except Exception as e:
        print(f"Error: テンプレートのコピーに失敗しました: {e}")
        sys.exit(1)

    # obsidian_template/ をリネーム
    obsidian_template = target_path / "obsidian_template"
    if obsidian_template.exists():
        new_vault_path = target_path / vault_name
        try:
            obsidian_template.rename(new_vault_path)
            print(f"✓ Vault名を設定: obsidian_template → {vault_name}")
        except Exception as e:
            print(f"Error: obsidian_template/ のリネームに失敗しました: {e}")
            sys.exit(1)
    else:
        print(f"警告: obsidian_template/ が見つかりませんでした")

    # hook_path_config.json5 の vault_path を更新
    hook_config_path = target_path / ".claude" / "hooks" / "jsons" / "hook_path_config.json5"
    try:
        with open(hook_config_path, 'r', encoding='utf-8') as f:
            hook_config = json.load(f)

        hook_config['obsidian']['vault_path'] = vault_name

        with open(hook_config_path, 'w', encoding='utf-8') as f:
            json.dump(hook_config, f, indent=2, ensure_ascii=False)

        print(f"✓ hook_path_config.json5 を更新: vault_path = {vault_name}")
    except Exception as e:
        print(f"Error: hook_path_config.json5 の更新に失敗しました: {e}")
        sys.exit(1)

    # uv環境のセットアップ（uv sync で .venv を作成）
    print(f"\nuv環境をセットアップ中...")
    try:
        subprocess.run(
            ["uv", "sync"],
            cwd=target_path,
            check=True,
            capture_output=True,
            text=True
        )
        print("✓ uv sync 完了（.venv 作成済み）")
    except subprocess.CalledProcessError as e:
        print(f"警告: uv sync に失敗しました: {e.stderr}")
    except FileNotFoundError:
        print("警告: uv コマンドが見つかりません。手動で uv sync を実行してください。")

    print(f"\n{'='*50}")
    print(f"✓ 完了！")
    print(f"{'='*50}")
    print(f"\n次の手順:")
    print(f"1. Claude Codeで以下のディレクトリを開いてください:")
    print(f"   {target_path}")
    print(f"\n2. 初回起動時に自動的にパスが設定されます")
    print(f"   （session_start hookが apply_paths.py を実行します）")
    print(f"\n3. 開発を開始できます！")


if __name__ == "__main__":
    main()
