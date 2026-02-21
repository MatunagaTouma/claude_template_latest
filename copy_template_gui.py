#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_template_gui.py
Claude Codeプロジェクトテンプレートをコピーする（GUI版）

使い方:
    python copy_template_gui.py
"""
import sys
import re
import json
import shutil
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox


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


class TemplateCopyApp:
    """テンプレートコピーGUIアプリケーション"""

    def __init__(self, root):
        self.root = root
        self.root.title("Claude Code テンプレートコピー")
        self.root.geometry("600x300")

        # テンプレートディレクトリのパス
        self.template_dir = Path(__file__).parent / "template"

        if not self.template_dir.exists():
            messagebox.showerror(
                "エラー",
                f"テンプレートディレクトリが見つかりません:\n{self.template_dir}"
            )
            sys.exit(1)

        self.create_widgets()

    def create_widgets(self):
        """ウィジェットを作成"""
        # パディング
        padx = 20
        pady = 10

        # コピー先ディレクトリ選択
        target_frame = tk.Frame(self.root)
        target_frame.pack(fill=tk.X, padx=padx, pady=pady)

        tk.Label(target_frame, text="コピー先ディレクトリ:", width=20, anchor=tk.W).pack(side=tk.LEFT)
        self.target_entry = tk.Entry(target_frame)
        self.target_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))

        tk.Button(target_frame, text="参照...", command=self.browse_directory).pack(side=tk.LEFT)

        # Vault名入力
        vault_frame = tk.Frame(self.root)
        vault_frame.pack(fill=tk.X, padx=padx, pady=pady)

        tk.Label(vault_frame, text="Obsidian vault名（任意）:", width=20, anchor=tk.W).pack(side=tk.LEFT)
        self.vault_entry = tk.Entry(vault_frame)
        self.vault_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # 説明ラベル
        info_frame = tk.Frame(self.root)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=padx, pady=pady)

        info_text = (
            "使い方:\n"
            "1. コピー先のディレクトリを選択してください\n"
            "2. Obsidian vaultのディレクトリ名を入力してください\n"
            "   （空欄でObsidian無し）\n"
            "3. 「コピー実行」ボタンをクリックしてください\n"
            "4. 完了後、Claude Codeでそのディレクトリを開いてください"
        )

        tk.Label(info_frame, text=info_text, justify=tk.LEFT, anchor=tk.W).pack(fill=tk.BOTH, expand=True)

        # コピー実行ボタン
        button_frame = tk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=padx, pady=pady)

        tk.Button(
            button_frame,
            text="コピー実行",
            command=self.copy_template,
            bg="#4CAF50",
            fg="white",
            font=("", 12, "bold"),
            height=2
        ).pack(fill=tk.X)

    def browse_directory(self):
        """ディレクトリ選択ダイアログを表示"""
        directory = filedialog.askdirectory(title="コピー先のディレクトリを選択")
        if directory:
            self.target_entry.delete(0, tk.END)
            self.target_entry.insert(0, directory)

    def copy_template(self):
        """テンプレートをコピー"""
        target_dir = self.target_entry.get().strip()
        vault_name = self.vault_entry.get().strip()

        # 入力チェック
        if not target_dir:
            messagebox.showerror("エラー", "コピー先ディレクトリを選択してください")
            return

        use_obsidian = bool(vault_name)

        target_path = Path(target_dir)

        # コピー先が既に存在する場合の確認
        if target_path.exists():
            confirm = messagebox.askyesno(
                "確認",
                f"{target_path} は既に存在します\n上書きしますか？",
                icon=messagebox.WARNING
            )
            if not confirm:
                return

        # テンプレートをコピー
        try:
            ignore_func = obsidian_ignore if not use_obsidian else None
            shutil.copytree(self.template_dir, target_path, dirs_exist_ok=True, ignore=ignore_func)
        except Exception as e:
            messagebox.showerror("エラー", f"テンプレートのコピーに失敗しました:\n{e}")
            return

        if use_obsidian:
            # obsidian_template/ をリネーム
            obsidian_template = target_path / "obsidian_template"
            if obsidian_template.exists():
                new_vault_path = target_path / vault_name
                try:
                    obsidian_template.rename(new_vault_path)
                except Exception as e:
                    messagebox.showerror("エラー", f"obsidian_template/ のリネームに失敗しました:\n{e}")
                    return
            else:
                messagebox.showwarning("警告", "obsidian_template/ が見つかりませんでした")

            # hook_path_config.json5 の vault_path を更新
            hook_config_path = target_path / ".claude" / "hooks" / "jsons" / "hook_path_config.json5"
            try:
                with open(hook_config_path, 'r', encoding='utf-8') as f:
                    original_content = f.read()

                hook_config = load_json5(hook_config_path)
                hook_config['obsidian']['vault_path'] = vault_name
                save_json5(hook_config_path, hook_config, original_content)
            except Exception as e:
                messagebox.showerror("エラー", f"hook_path_config.json5 の更新に失敗しました:\n{e}")
                return
        else:
            # Obsidian不使用: 設定ファイルからobsidianエントリを除去
            try:
                clean_obsidian_config(target_path)
            except Exception as e:
                messagebox.showerror("エラー", f"Obsidian設定の除去に失敗しました:\n{e}")
                return

        # gitリポジトリの初期化
        git_message = ""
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
                git_message = "\n✓ git init 完了"
            except subprocess.CalledProcessError as e:
                git_message = f"\n警告: git init に失敗しました: {e.stderr}"
            except FileNotFoundError:
                git_message = "\n警告: git コマンドが見つかりません。手動で git init を実行してください。"

        # uv環境のセットアップ（uv sync で .venv を作成）
        uv_message = ""
        try:
            subprocess.run(
                ["uv", "sync"],
                cwd=target_path,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8"
            )
            uv_message = "\n✓ uv sync 完了（.venv 作成済み）"
        except subprocess.CalledProcessError as e:
            uv_message = f"\n警告: uv sync に失敗しました: {e.stderr}"
        except FileNotFoundError:
            uv_message = "\n警告: uv コマンドが見つかりません。手動で uv sync を実行してください。"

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

        # 成功メッセージ
        messagebox.showinfo(
            "完了",
            f"✓ テンプレートのコピーが完了しました！{git_message}{uv_message}\n\n"
            f"次の手順:\n"
            f"1. Claude Codeで以下のディレクトリを開いてください:\n"
            f"   {target_path}\n\n"
            f"2. 初回起動時に自動的にパスが設定されます\n"
            f"   （session_start hookが apply_paths.py を実行します）\n\n"
            f"3. 開発を開始できます！"
        )

        # アプリケーションを終了
        self.root.quit()


def main():
    """メイン処理"""
    root = tk.Tk()
    app = TemplateCopyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
