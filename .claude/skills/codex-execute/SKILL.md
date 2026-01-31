---
name: codex-execute
description: 大きなファイル読み込み、Web検索、context7 MCPをするときにこのスキルを実行する。
allowed-tools: Bash
---

# Codex Execute Skill

## 使い方

### 1. ファイル読み込み

大きなファイルを読み込んで分析する場合:

```bash
uv run python .claude/skills/codex-execute/codex_execute.py read "ファイルパス" "Codexへの指示のプロンプト"
```

**例:**
```bash
uv run python .claude/skills/codex-execute/codex_execute.py read ".claude/hooks/scripts/" "debug_log()が何行目から何行目にあるかを教えて。"
```

### 2. Web検索

最新の情報やドキュメントを検索する場合:

```bash
uv run python .claude/skills/codex-execute/codex_execute.py web "検索プロンプト"
```

**例:**
```bash
uv run python .claude/skills/codex-execute/codex_execute.py web "Python 3.12 new features"
```

### 3. context7 MCP検索

ライブラリのドキュメントを検索する場合:

```bash
uv run python .claude/skills/codex-execute/codex_execute.py context7 "ライブラリ名" "検索プロンプト"
```

**例:**
```bash
uv run python .claude/skills/codex-execute/codex_execute.py context7 "react" "useEffect cleanup function"
```

## 出力フォーマット

各コマンドは構造化されたJSON5形式で結果を返します。フォーマットの詳細は以下のファイルを参照:

- `file_read_output.json5` - ファイル読み込み結果
- `web_search_output.json5` - Web検索結果
- `context7_output.json5` - context7検索結果

## 注意事項
1. 出力はCodex側でバリデーション済みですが、フォーマットが不正な場合はエラーとなります
