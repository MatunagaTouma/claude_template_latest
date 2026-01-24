#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copy_hook_utils.py
.claude/hooks/scripts/hook_utils.pyをtemplate/.claude/hooks/scripts/配下の
全てのhook_utils.pyにコピーするスクリプト

コピー先:
- template/.claude/hooks/scripts/hook_utils.py
- template/.claude/hooks/scripts/fundamental/hook_utils.py
- template/.claude/hooks/scripts/obsidian/hook_utils.py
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

# コピー先のパス（template/.claude/hooks/scripts/からの相対パス）
TARGET_PATHS = [
    "hook_utils.py",
    "fundamental/hook_utils.py",
    "obsidian/hook_utils.py",
]


def copy_hook_utils() -> bool:
    """
    .claude/hooks/scripts/hook_utils.pyを全てのターゲットにコピー

    Returns:
        bool: 全てのコピーが成功した場合True
    """
    project_root = get_project_root()

    source_file = project_root / ".claude" / "hooks" / "scripts" / "hook_utils.py"
    target_base = project_root / "template" / ".claude" / "hooks" / "scripts"

    # ソースファイルの存在確認
    if not source_file.exists():
        print(f"ERROR: Source file not found: {source_file}")
        debug_log(f"copy_hook_utils: source not found: {source_file}")
        return False

    # ターゲットベースディレクトリの存在確認
    if not target_base.exists():
        print(f"ERROR: Target base directory not found: {target_base}")
        debug_log(f"copy_hook_utils: target base not found: {target_base}")
        return False

    print(f"Source: {source_file}")
    print("")

    all_success = True
    copied_count = 0
    skipped_count = 0

    for rel_path in TARGET_PATHS:
        target_file = target_base / rel_path

        # ターゲットの親ディレクトリが存在するか確認
        if not target_file.parent.exists():
            print(f"SKIP: Parent directory not found: {target_file.parent}")
            debug_log(f"copy_hook_utils: skip {rel_path} - parent not found")
            skipped_count += 1
            continue

        try:
            shutil.copy2(source_file, target_file)
            print(f"COPIED: {target_file}")
            copied_count += 1
        except Exception as e:
            print(f"ERROR: Failed to copy to {target_file}: {e}")
            debug_log(f"copy_hook_utils: failed to copy to {rel_path}: {e}")
            all_success = False

    print("")
    print(f"Summary: {copied_count} copied, {skipped_count} skipped")

    if all_success and copied_count > 0:
        print("SUCCESS: All hook_utils.py files synchronized")
        debug_log(f"copy_hook_utils: successfully copied to {copied_count} locations")
    elif copied_count == 0:
        print("WARNING: No files were copied")
        debug_log("copy_hook_utils: no files copied")
        all_success = False

    return all_success


def main():
    """メイン関数"""
    success = copy_hook_utils()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    log_hook_execution()
    main()
