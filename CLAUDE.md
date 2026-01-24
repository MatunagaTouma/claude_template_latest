# Claude Template Project

このプロジェクトは Claude Code の hooks テンプレートを管理するリポジトリです。

## ルール
- ツールの使用時にパスを使う場合は相対パスを使う。
- リモートリポジトリと接続するときは `github.com-hirose_suguru` で接続する。

## ディレクトリ構造

```
.claude/
├── hooks/           # 実際に使用するhooks（開発・編集用）
├── skills/          # 実際に使用するskills（開発・編集用）
├── agents/          # 実際に使用するagents（開発・編集用）
├── python_scripts/
│   ├── for_this_project/  # このプロジェクト専用のスクリプト
│   └── diff_hsa_files.py  # .claude/とtemplate/.claude/の差分チェック（hooks/skills/agents）
template/
└── .claude/
    ├── hooks/       # テンプレートとして配布するhooks
    ├── skills/      # テンプレートとして配布するskills
    └── agents/      # テンプレートとして配布するagents
```

## 同期スクリプト

### copy_hook_dir.py

`.claude/hooks/`配下のサブディレクトリを`template/.claude/hooks/`にコピーします。

```bash
# 使用例
uv run python .claude/python_scripts/for_this_project/copy_hook_dir.py scripts/fundamental
uv run python .claude/python_scripts/for_this_project/copy_hook_dir.py jsons
uv run python .claude/python_scripts/for_this_project/copy_hook_dir.py scripts/obsidian
```

- hooks/本体は不可、サブディレクトリのみ指定可能
- 既存のディレクトリは上書きされる

### copy_hook_utils.py

`.claude/hooks/scripts/hook_utils.py`を`template/.claude/hooks/scripts/`配下の全てのhook_utils.pyにコピーします。

```bash
python .claude/python_scripts/for_this_project/copy_hook_utils.py
```

コピー先:
- `template/.claude/hooks/scripts/hook_utils.py`
- `template/.claude/hooks/scripts/fundamental/hook_utils.py`
- `template/.claude/hooks/scripts/obsidian/hook_utils.py`

### copy_skills_agents.py

`.claude/skills/`または`.claude/agents/`配下を`template/.claude/`にコピーします。

```bash
# 使用例
uv run python .claude/python_scripts/for_this_project/copy_skills_agents.py skills/hook-review
uv run python .claude/python_scripts/for_this_project/copy_skills_agents.py skills
uv run python .claude/python_scripts/for_this_project/copy_skills_agents.py agents
```

- サブディレクトリ指定、または全体コピーが可能
- 既存のディレクトリは上書きされる

### diff_hsa_files.py

`.claude/`と`template/.claude/`の差分をチェックします（hooks/skills/agents）。

```bash
python .claude/python_scripts/diff_hsa_files.py
```
