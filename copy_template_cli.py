#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_template_cli.py
Claude Codeプロジェクトテンプレートをコピーする（CLI版）

使い方:
    python copy_template_cli.py
"""
import sys
import re
import json
import shutil
import subprocess
import glob as glob_module
from pathlib import Path


def load_json5(file_path: Path) -> dict:
    """JSON5ファイルを読み込む（コメントとtrailing commaを除去）"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # // コメントを除去
    content = re.sub(r'//.*$', '', content, flags=re.MULTILINE)
    # trailing comma を除去（}, や ], の前のカンマ）
    content = re.sub(r',(\s*[}\]])', r'\1', content)

    return json.loads(content)


def save_json5(file_path: Path, data: dict, original_content: str):
    """JSON5ファイルを保存（コメントを維持しつつ値を更新）"""
    # vault_path の値だけを更新
    # 元のファイル構造を維持するため、正規表現で置換
    new_content = re.sub(
        r'("vault_path"\s*:\s*)"[^"]*"',
        rf'\1"{data["obsidian"]["vault_path"]}"',
        original_content
    )
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

# タブ補完の設定（Windows では pyreadline3 が必要）
readline = None
try:
    import readline as _readline
    # 必要なメソッドが存在するか確認
    if hasattr(_readline, 'set_completer') and hasattr(_readline, 'parse_and_bind'):
        readline = _readline
except ImportError:
    pass

if readline is None:
    try:
        import pyreadline3 as _pyreadline
        if hasattr(_pyreadline, 'set_completer') and hasattr(_pyreadline, 'parse_and_bind'):
            readline = _pyreadline
    except ImportError:
        pass


def setup_path_completer():
    """パス補完を設定"""
    if readline is None:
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

    try:
        readline.set_completer(path_completer)
        readline.set_completer_delims(" \t\n;")
        readline.parse_and_bind("tab: complete")
    except (AttributeError, Exception):
        # メソッドが使えない場合は補完を無効化
        pass


def obsidian_ignore(directory, contents):
    """copytree用: obsidian関連のディレクトリを除外"""
    dir_path = Path(directory)
    ignored = set()
    if dir_path.name == "scripts" and "obsidian" in contents:
        ignored.add("obsidian")
    if "obsidian_template" in contents:
        ignored.add("obsidian_template")
    return ignored


def clean_obsidian_config(target_path: Path):
    """コピー後のjson設定ファイルからobsidianエントリを除去"""
    # 1. settings.json から obsidian 関連の hook エントリを除外
    settings_path = target_path / ".claude" / "settings.json"
    if settings_path.exists():
        with open(settings_path, 'r', encoding='utf-8') as f:
            settings = json.load(f)

        for event_name in ["SessionStart", "UserPromptSubmit"]:
            hooks_list = settings.get("hooks", {}).get(event_name, [])
            for entry in hooks_list:
                entry["hooks"] = [
                    h for h in entry.get("hooks", [])
                    if "obsidian" not in h.get("command", "")
                ]

        with open(settings_path, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
            f.write("\n")

    # 2. hook_path_config.json5 から obsidian セクションを除外
    hook_config_path = target_path / ".claude" / "hooks" / "jsons" / "hook_path_config.json5"
    if hook_config_path.exists():
        with open(hook_config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = re.sub(
            r'\n\s*// === Obsidian設定 ===\n\s*"obsidian"\s*:\s*\{[^}]*\{[^}]*\}[^}]*\},?\n',
            '\n',
            content,
            flags=re.DOTALL
        )
        with open(hook_config_path, 'w', encoding='utf-8') as f:
            f.write(content)

    # 3. hook_toggle_config.json5 から obsidian エントリを除外
    toggle_config_path = target_path / ".claude" / "hooks" / "jsons" / "hook_toggle_config.json5"
    if toggle_config_path.exists():
        with open(toggle_config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = re.sub(r'\s*"obsidian"\s*:\s*false,?', '', content)
        with open(toggle_config_path, 'w', encoding='utf-8') as f:
            f.write(content)

    # 4. config_ss_reset_hook_toggle.json5 から obsidian エントリを除外
    ss_reset_path = target_path / ".claude" / "hooks" / "jsons" / "config_ss_reset_hook_toggle.json5"
    if ss_reset_path.exists():
        with open(ss_reset_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = re.sub(
            r'\s*"obsidian"\s*:\s*\{[^}]*\},?',
            '',
            content
        )
        with open(ss_reset_path, 'w', encoding='utf-8') as f:
            f.write(content)


def main():
    """メイン処理"""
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

    print("\nObsidian vaultのディレクトリ名を入力してください（使わない場合は空Enter）:")
    vault_name = input("> ").strip()
    use_obsidian = bool(vault_name)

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
        ignore_func = obsidian_ignore if not use_obsidian else None
        shutil.copytree(template_dir, target_path, dirs_exist_ok=True, ignore=ignore_func)
        print("✓ テンプレートのコピー完了")
    except Exception as e:
        print(f"Error: テンプレートのコピーに失敗しました: {e}")
        sys.exit(1)

    if use_obsidian:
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
            print("警告: obsidian_template/ が見つかりませんでした")

        # hook_path_config.json5 の vault_path を更新
        hook_config_path = target_path / ".claude" / "hooks" / "jsons" / "hook_path_config.json5"
        try:
            with open(hook_config_path, 'r', encoding='utf-8') as f:
                original_content = f.read()

            hook_config = load_json5(hook_config_path)
            hook_config['obsidian']['vault_path'] = vault_name
            save_json5(hook_config_path, hook_config, original_content)

            print(f"✓ hook_path_config.json5 を更新: vault_path = {vault_name}")
        except Exception as e:
            print(f"Error: hook_path_config.json5 の更新に失敗しました: {e}")
            sys.exit(1)
    else:
        # Obsidian不使用: 設定ファイルからobsidianエントリを除去
        clean_obsidian_config(target_path)
        print("✓ Obsidian関連設定を除去")

    # gitリポジトリの初期化
    git_dir = target_path / ".git"
    if not git_dir.exists():
        try:
            subprocess.run(
                ["git", "init"],
                cwd=target_path,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8"
            )
            print("✓ git init 完了")
        except subprocess.CalledProcessError as e:
            print(f"警告: git init に失敗しました: {e.stderr}")
        except FileNotFoundError:
            print("警告: git コマンドが見つかりません。手動で git init を実行してください。")

    # uv環境のセットアップ（uv sync で .venv を作成）
    print("\nuv環境をセットアップ中...")
    try:
        subprocess.run(
            ["uv", "sync"],
            cwd=target_path,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8"
        )
        print("✓ uv sync 完了（.venv 作成済み）")
    except subprocess.CalledProcessError as e:
        print(f"警告: uv sync に失敗しました: {e.stderr}")
    except FileNotFoundError:
        print("警告: uv コマンドが見つかりません。手動で uv sync を実行してください。")

    # .gitignoreにローカル環境依存ファイルのignoreルールを追記
    gitignore_path = target_path / ".gitignore"
    append_lines = (
        "\n# hook設定（ローカル環境依存）\n"
        ".claude/hooks/jsons/hook_counters.json5\n"
        ".claude/hooks/jsons/hook_toggle_config.json5\n"
        ".claude/hooks/jsons/bash_statistics.json5\n"
        "\n# uv\n"
        "pyproject.toml\n"
    )
    if gitignore_path.exists():
        with open(gitignore_path, "a", encoding="utf-8") as f:
            f.write(append_lines)
        print("✓ .gitignore にローカル環境依存ファイルのignoreルールを追記")

    print("✓ 完了！")
    print("\n次の手順:")
    print("1. Claude Codeで以下のディレクトリを開いてください:")
    print("   {target_path}")
    print("\n2. 初回起動時に自動的にパスが設定されます")
    print("   （session_start hookが apply_paths.py を実行します）")
    print("\n3. 開発を開始できます！")


if __name__ == "__main__":
    main()
