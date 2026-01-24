#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reset_obsidian_toggle.py
SessionStart hookで実行されるスクリプト
hook_toggle_config.jsonのobsidianをfalseにリセット
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from hook_utils import log_hook_execution, set_hook_toggle, debug_log

def main():
    # hook実行ログを記録
    log_hook_execution()

    # obsidian toggleをfalseにリセット
    set_hook_toggle("obsidian", False)
    debug_log("Obsidian toggle reset to False")

    print("Obsidian hook toggle has been reset to False")

if __name__ == "__main__":
    main()
