#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
show_project_structure.py
SessionStart hookで実行されるスクリプト
.claude/ 配下とobsidian/ 配下の構造を表示
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import log_hook_execution, get_project_root, get_obsidian_config, debug_log, print_tree

def main():
    # hook実行ログを記録
    log_hook_execution()
    debug_log("=== show_project_structure.py started ===")

    project_root = get_project_root()
    debug_log(f"Project root: {project_root}")

    # .claude/hooks/ の構造を表示
    claude_hooks_dir = project_root / ".claude" / "hooks"
    debug_log(f"Checking .claude/hooks/ at: {claude_hooks_dir}")

    if claude_hooks_dir.exists():
        debug_log(f".claude/hooks/ exists, displaying structure")
        print()
        print(".claude/hooks/ ディレクトリ構造:")
        print(".claude/hooks/")
        print_tree(claude_hooks_dir, max_depth=3)
        print()
    else:
        debug_log(f".claude/hooks/ does not exist!")

    # obsidian/ の構造を表示
    try:
        obs_config = get_obsidian_config()
        debug_log(f"Obsidian config: {obs_config}")

        vault_path = obs_config.get("vault_path", "")
        debug_log(f"Vault path from config: {vault_path}")

        if vault_path:
            obsidian_dir = project_root / vault_path
            debug_log(f"Checking obsidian vault at: {obsidian_dir}")

            if obsidian_dir.exists():
                debug_log(f"Obsidian vault exists, displaying structure")
                print(f"obsidian/ ディレクトリ構造 ({vault_path}):")
                print(f"{vault_path}/")
                print_tree(obsidian_dir, max_depth=4, exclude_dirs=["__pycache__", ".git", ".obsidian"])
                print()
            else:
                debug_log(f"Obsidian vault does not exist!")
                print(f"obsidian/ ディレクトリ構造 ({vault_path}):")
                print(f"{vault_path}/ ディレクトリは存在しません")
                print()
        else:
            debug_log("vault_path is empty in config")
            print("obsidian/ ディレクトリ構造:")
            print("vault_pathが設定されていません")
            print()
    except KeyError as e:
        debug_log(f"KeyError when getting obsidian config: {e}")
        print("obsidian/ ディレクトリ構造:")
        print("Obsidian設定が存在しません")
        print()

    debug_log("=== show_project_structure.py finished ===")

if __name__ == "__main__":
    main()
