#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_skills_agents.py
skills/またはagents/配下のサブディレクトリをtemplate/.claude/配下にコピーするスクリプト

使用例:
    python copy_skills_agents.py skills/hook-review
    python copy_skills_agents.py agents
"""
import sys
import shutil
from pathlib import Path

# hook_utils.pyのインポート
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "hooks" / "scripts"))
from hook_utils import (
    get_project_root,
    log_hook_execution,
    debug_log
)


def copy_dir(target_type: str, subdir: str = None) -> bool:
    """
    .claude/skills/ または .claude/agents/ 配下のディレクトリをtemplate/.claude/配下にコピー

    Args:
        target_type: "skills" または "agents"
        subdir: コピーするサブディレクトリ名（例: "hook-review"）。Noneの場合は全体をコピー

    Returns:
        bool: コピー成功時True
    """
    project_root = get_project_root()

    if subdir:
        source_dir = project_root / ".claude" / target_type / subdir
        target_dir = project_root / "template" / ".claude" / target_type / subdir
    else:
        source_dir = project_root / ".claude" / target_type
        target_dir = project_root / "template" / ".claude" / target_type

    # ソースディレクトリの存在確認
    if not source_dir.exists():
        print(f"ERROR: Source directory not found: {source_dir}")
        debug_log(f"copy_skills_agents: source not found: {source_dir}")
        return False

    # ソースがディレクトリであることを確認
    if not source_dir.is_dir():
        print(f"ERROR: {source_dir} is not a directory")
        debug_log(f"copy_skills_agents: not a directory: {source_dir}")
        return False

    # ターゲットの親ディレクトリが存在することを確認、なければ作成
    target_parent = target_dir.parent
    if not target_parent.exists():
        print(f"Creating parent directory: {target_parent}")
        target_parent.mkdir(parents=True, exist_ok=True)

    # 既存のターゲットディレクトリがあれば削除
    if target_dir.exists():
        print(f"Removing existing directory: {target_dir}")
        shutil.rmtree(target_dir)

    # コピー実行
    print(f"Copying: {source_dir}")
    print(f"     -> {target_dir}")

    try:
        shutil.copytree(source_dir, target_dir)
        if subdir:
            print(f"SUCCESS: Copied {target_type}/{subdir} to template/.claude/{target_type}/")
        else:
            print(f"SUCCESS: Copied {target_type}/ to template/.claude/")
        debug_log(f"copy_skills_agents: successfully copied {target_type}/{subdir if subdir else ''}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to copy: {e}")
        debug_log(f"copy_skills_agents: copy failed: {e}")
        return False


def main():
    """メイン関数"""
    if len(sys.argv) < 2:
        print("Usage: python copy_skills_agents.py <path>")
        print("")
        print("Examples:")
        print("  python copy_skills_agents.py skills/hook-review  # Copy specific skill")
        print("  python copy_skills_agents.py skills              # Copy all skills")
        print("  python copy_skills_agents.py agents              # Copy all agents")
        print("  python copy_skills_agents.py agents/hook-reviewer.md  # Not supported (use agents)")
        sys.exit(1)

    path = sys.argv[1]

    # パスの正規化（バックスラッシュをスラッシュに変換）
    path = path.replace("\\", "/")

    # 先頭のスラッシュを除去
    path = path.lstrip("/")

    # パスを解析
    parts = path.split("/")

    if parts[0] not in ["skills", "agents"]:
        print(f"ERROR: Path must start with 'skills' or 'agents', got: {parts[0]}")
        sys.exit(1)

    target_type = parts[0]

    if len(parts) == 1:
        # skills または agents 全体をコピー
        success = copy_dir(target_type)
    else:
        # サブディレクトリをコピー
        subdir = "/".join(parts[1:])
        success = copy_dir(target_type, subdir)

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    log_hook_execution()
    main()
