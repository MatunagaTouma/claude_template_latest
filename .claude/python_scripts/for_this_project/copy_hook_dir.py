#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_hook_dir.py
hooks/配下のサブディレクトリをtemplate/.claude/hooks/配下にコピーするスクリプト

使用例:
    python copy_hook_dir.py scripts/fundamental
    python copy_hook_dir.py jsons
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


def copy_hook_dir(subdir: str) -> bool:
    """
    .claude/hooks/配下のサブディレクトリをtemplate/.claude/hooks/配下にコピー

    Args:
        subdir: コピーするサブディレクトリのパス（例: "scripts/fundamental", "jsons"）

    Returns:
        bool: コピー成功時True
    """
    project_root = get_project_root()

    source_dir = project_root / ".claude" / "hooks" / subdir
    target_dir = project_root / "template" / ".claude" / "hooks" / subdir

    # ソースディレクトリの存在確認
    if not source_dir.exists():
        print(f"ERROR: Source directory not found: {source_dir}")
        debug_log(f"copy_hook_dir: source not found: {source_dir}")
        return False

    # hooks/本体は不可
    if source_dir == project_root / ".claude" / "hooks":
        print("ERROR: Cannot copy hooks/ directory itself. Only subdirectories are allowed.")
        debug_log("copy_hook_dir: attempted to copy hooks/ itself")
        return False

    # ソースがディレクトリであることを確認
    if not source_dir.is_dir():
        print(f"ERROR: {subdir} is not a directory")
        debug_log(f"copy_hook_dir: not a directory: {subdir}")
        return False

    # ターゲットの親ディレクトリが存在することを確認
    target_parent = target_dir.parent
    if not target_parent.exists():
        print(f"ERROR: Target parent directory not found: {target_parent}")
        debug_log(f"copy_hook_dir: target parent not found: {target_parent}")
        return False

    # 既存のターゲットディレクトリがあれば削除
    if target_dir.exists():
        print(f"Removing existing directory: {target_dir}")
        shutil.rmtree(target_dir)

    # コピー実行
    print(f"Copying: {source_dir}")
    print(f"     -> {target_dir}")

    try:
        shutil.copytree(source_dir, target_dir)
        print(f"SUCCESS: Copied {subdir} to template/.claude/hooks/")
        debug_log(f"copy_hook_dir: successfully copied {subdir}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to copy: {e}")
        debug_log(f"copy_hook_dir: copy failed: {e}")
        return False


def main():
    """メイン関数"""
    if len(sys.argv) < 2:
        print("Usage: python copy_hook_dir.py <subdir>")
        print("Example: python copy_hook_dir.py scripts/fundamental")
        print("         python copy_hook_dir.py jsons")
        print("")
        print("Note: Only subdirectories of hooks/ are allowed (not hooks/ itself)")
        sys.exit(1)

    subdir = sys.argv[1]

    # パスの正規化（バックスラッシュをスラッシュに変換）
    subdir = subdir.replace("\\", "/")

    # 先頭のスラッシュを除去
    subdir = subdir.lstrip("/")

    # hooks/ プレフィックスがあれば除去
    if subdir.startswith("hooks/"):
        subdir = subdir[6:]

    success = copy_hook_dir(subdir)
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    log_hook_execution()
    main()
