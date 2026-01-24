#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
codex_execute.py
Codexに処理を委託するスクリプト

使用方法:
    uv run python codex_execute.py read "ファイルパス" "プロンプト"
    uv run python codex_execute.py web "検索プロンプト"
    uv run python codex_execute.py context7 "ライブラリ名" "検索プロンプト"
"""

import sys
import json
import subprocess
import argparse
from pathlib import Path
from typing import Optional

# スクリプトのディレクトリを取得
SCRIPT_DIR = Path(__file__).resolve().parent

# 設定ファイルのパス
CONFIG_PATH = SCRIPT_DIR.parent.parent / "hooks" / "jsons" / "codex_config.json5"


def parse_json5(json5_text: str) -> str:
    """JSON5形式のテキストを標準JSONに変換"""
    import re
    result = re.sub(r'/\*[\s\S]*?\*/', '', json5_text)
    lines = result.split('\n')
    cleaned_lines = []
    for line in lines:
        quote_count = 0
        comment_pos = -1
        for i, char in enumerate(line):
            if char == '"':
                quote_count += 1
            elif char == '/' and i + 1 < len(line):
                if line[i + 1] == '/' and quote_count % 2 == 0:
                    comment_pos = i
                    break
        cleaned_lines.append(line[:comment_pos] if comment_pos >= 0 else line)
    result = '\n'.join(cleaned_lines)
    result = re.sub(r',\s*}', '}', result)
    result = re.sub(r',\s*]', ']', result)
    return result


def load_config() -> dict:
    """設定ファイルを読み込む"""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            json5_text = f.read()
        return json.loads(parse_json5(json5_text))
    return {
        "large_file_threshold": 1000,
        "codex_timeout": 300,
        "enabled": True,
        "sandbox_mode": "read-only"
    }


def load_output_format(format_name: str) -> str:
    """出力フォーマットファイルを読み込む"""
    format_path = SCRIPT_DIR / f"{format_name}_output.json5"
    if format_path.exists():
        with open(format_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""


def build_common_instructions() -> str:
    """共通の出力指示を生成"""
    return """
## 重要な出力ルール

1. 出力は必ず指定されたJSON5フォーマットに従ってください
2. 出力前に以下を確認してください：
   - summaryは200文字以内
   - descriptionは100文字以内
   - 必須フィールドがすべて含まれている
3. 不正なフォーマットの場合は修正してから出力してください
4. JSON5コードブロック（```json5 ... ```）で囲んで出力してください
"""


def build_file_read_prompt(file_path: str, user_prompt: str) -> str:
    """ファイル読み込み用のプロンプトを生成"""
    output_format = load_output_format("file_read")

    return f"""# タスク: ファイル分析

## 対象ファイル
{file_path}

## ユーザーの質問/要求
{user_prompt}

## 出力フォーマット
以下のJSON5フォーマットに従って出力してください：

```json5
{output_format}
```

{build_common_instructions()}

## 作業手順
1. ファイルを読み込む
2. ユーザーの質問/要求に関連する部分を特定
3. 構造を分析（クラス、関数、インポートなど）
4. 指定フォーマットで出力
"""


def build_web_search_prompt(user_prompt: str) -> str:
    """Web検索用のプロンプトを生成"""
    output_format = load_output_format("web_search")

    return f"""# タスク: Web検索と情報収集

## 検索要求
{user_prompt}

## 出力フォーマット
以下のJSON5フォーマットに従って出力してください：

```json5
{output_format}
```

{build_common_instructions()}

## 作業手順
1. 適切な検索クエリを作成
2. Web検索を実行
3. 結果を関連度順に整理
4. 重要な発見を抽出
5. 指定フォーマットで出力
"""


def build_context7_prompt(library: str, user_prompt: str) -> str:
    """context7 MCP用のプロンプトを生成"""
    output_format = load_output_format("context7")

    return f"""# タスク: ライブラリドキュメント検索

## 対象ライブラリ
{library}

## 検索要求
{user_prompt}

## 出力フォーマット
以下のJSON5フォーマットに従って出力してください：

```json5
{output_format}
```

{build_common_instructions()}

## 作業手順
1. context7 MCPを使用してライブラリIDを解決
2. ドキュメントを検索
3. 関連するセクションを抽出
4. API情報があれば含める
5. 指定フォーマットで出力

## context7 MCPの使い方
- まず resolve-library-id でライブラリIDを取得
- 次に query-docs でドキュメントを検索
"""


def find_codex_command() -> list:
    """Codexコマンドのパスを探す"""
    import shutil
    import os

    # 1. まずPATHから探す
    codex_path = shutil.which("codex")
    if codex_path:
        return ["codex"]

    # 2. Windows npm global install path
    npm_path = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
    if npm_path.exists():
        return ["node", str(npm_path)]

    # 3. Unix npm global install path
    unix_npm_path = Path.home() / ".npm-global" / "lib" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
    if unix_npm_path.exists():
        return ["node", str(unix_npm_path)]

    return ["codex"]  # fallback


def execute_codex(prompt: str, sandbox_mode: str = "read-only", timeout: int = 300) -> tuple[bool, str]:
    """Codexコマンドを実行"""
    import tempfile
    import os

    try:
        print(f"[Codex] 実行中... (タイムアウト: {timeout}秒)", file=sys.stderr)

        # プロンプトを一時ファイルに書き出し
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(prompt)
            prompt_file = f.name

        try:
            # Windows環境ではPowerShell経由で実行（MSYS2/BashではTTYがないため）
            if sys.platform == 'win32':
                # プロンプトファイルをstdinとして渡す
                ps_command = f"Get-Content -Raw '{prompt_file}' | codex exec --full-auto -s {sandbox_mode} -"
                cmd = ["powershell.exe", "-Command", ps_command]
                print(f"[Codex] PowerShell経由で実行", file=sys.stderr)

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    encoding='utf-8'
                )
            else:
                base_cmd = find_codex_command()
                cmd = base_cmd + [
                    "exec",
                    "--full-auto",
                    "-s", sandbox_mode,
                    "-"  # stdinからプロンプトを読む
                ]

                with open(prompt_file, 'r', encoding='utf-8') as pf:
                    result = subprocess.run(
                        cmd,
                        stdin=pf,
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                        encoding='utf-8'
                    )
        finally:
            # 一時ファイルを削除
            os.unlink(prompt_file)

        if result.returncode == 0:
            return True, result.stdout
        else:
            return False, f"Codex error (code {result.returncode}): {result.stderr}"

    except subprocess.TimeoutExpired:
        return False, f"Codex timeout after {timeout} seconds"
    except FileNotFoundError:
        return False, "Codex command not found. Please install @openai/codex"
    except Exception as e:
        return False, f"Execution error: {str(e)}"


def extract_json5_block(output: str) -> Optional[str]:
    """出力からJSON5ブロックを抽出"""
    import re

    # ```json5 ... ``` ブロックを探す
    pattern = r'```json5?\s*([\s\S]*?)```'
    match = re.search(pattern, output)

    if match:
        return match.group(1).strip()

    # ブロックがない場合は全体を返す
    return output.strip()


def main():
    parser = argparse.ArgumentParser(
        description="Codexに処理を委託するスクリプト",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  uv run python codex_execute.py read "./src/main.py" "このファイルの主要な関数を教えて"
  uv run python codex_execute.py web "Python asyncio best practices 2024"
  uv run python codex_execute.py context7 "react" "useEffect の使い方"
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="実行するコマンド")

    # readサブコマンド
    read_parser = subparsers.add_parser("read", help="ファイルを読み込んで分析")
    read_parser.add_argument("file_path", help="読み込むファイルのパス")
    read_parser.add_argument("prompt", help="分析のプロンプト")

    # webサブコマンド
    web_parser = subparsers.add_parser("web", help="Web検索を実行")
    web_parser.add_argument("prompt", help="検索プロンプト")

    # context7サブコマンド
    ctx7_parser = subparsers.add_parser("context7", help="context7 MCPでドキュメント検索")
    ctx7_parser.add_argument("library", help="検索するライブラリ名")
    ctx7_parser.add_argument("prompt", help="検索プロンプト")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 設定を読み込む
    config = load_config()

    if not config.get("enabled", True):
        print("Error: Codex delegation is disabled in config", file=sys.stderr)
        sys.exit(1)

    sandbox_mode = config.get("sandbox_mode", "read-only")
    timeout = config.get("codex_timeout", 300)

    # コマンドに応じてプロンプトを生成
    if args.command == "read":
        prompt = build_file_read_prompt(args.file_path, args.prompt)
    elif args.command == "web":
        prompt = build_web_search_prompt(args.prompt)
        # Web検索にはネットワークアクセスが必要
        sandbox_mode = "network-only"
    elif args.command == "context7":
        prompt = build_context7_prompt(args.library, args.prompt)
        # context7もネットワークアクセスが必要
        sandbox_mode = "network-only"
    else:
        print(f"Unknown command: {args.command}", file=sys.stderr)
        sys.exit(1)

    # Codexを実行
    success, output = execute_codex(prompt, sandbox_mode, timeout)

    if success:
        # JSON5ブロックを抽出
        json5_output = extract_json5_block(output)
        print(json5_output)
    else:
        print(f"Error: {output}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
