#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diff_hsa_files.py
.claude/とtemplate/.claude/の差分をチェックして報告するスクリプト

対象: hooks/, skills/, agents/
"""
import sys
from pathlib import Path

# hook_utils.pyのインポート
sys.path.insert(0, str(Path(__file__).parent.parent / "hooks" / "scripts"))
from hook_utils import (
    get_project_root,
    log_hook_execution,
    debug_log,
    load_json5
)

def load_diff_config():
    """
    diff_config.json5を読み込む

    Returns:
        設定の辞書（読み込み失敗時はデフォルト設定）
    """
    config_path = Path(__file__).parent / "diff_config.json5"

    if config_path.exists():
        return load_json5(config_path)
    else:
        # デフォルト設定
        return {
            "ignore_only_in_template": True,
            "ignore_only_in_source": False,
            "always_ignore": {
                "jsons": ["bash_statistics.json5"],
                "logs": ["*"],
                "directories": ["test", "for_this_project"],
                "fundamental": ["hook_executions.log", "__pycache__", "*.pyc"]
            }
        }

def should_ignore_file(filename, ignore_list):
    """
    ファイル名が無視リストに含まれているかチェック

    Args:
        filename: ファイル名
        ignore_list: 無視するファイル名/パターンのリスト

    Returns:
        bool: 無視する場合True
    """
    # "*" ワイルドカードのチェック
    if "*" in ignore_list:
        return True
    return filename in ignore_list

def should_ignore_dir(dirname, ignore_list):
    """
    ディレクトリ名が無視リストに含まれているかチェック

    Args:
        dirname: ディレクトリ名
        ignore_list: 無視するディレクトリ名のリスト

    Returns:
        bool: 無視する場合True
    """
    return dirname in ignore_list


def check_key_diff(source_file, template_file):
    """
    JSONファイルのキーの差分のみをチェック（値の変化は無視）

    Args:
        source_file: ソースファイルのパス
        template_file: テンプレートファイルのパス

    Returns:
        tuple: (has_diff, diff_message)
            has_diff: キーに差分がある場合True
            diff_message: 差分のメッセージ（差分がない場合は空文字列）
    """
    try:
        source_data = load_json5(source_file)
        template_data = load_json5(template_file)

        source_keys = set(source_data.keys())
        template_keys = set(template_data.keys())

        only_in_source = source_keys - template_keys
        only_in_template = template_keys - source_keys

        if only_in_source or only_in_template:
            messages = []
            if only_in_source:
                messages.append(f"Keys only in .claude/: {sorted(only_in_source)}")
            if only_in_template:
                messages.append(f"Keys only in template/: {sorted(only_in_template)}")
            return (True, "; ".join(messages))
        else:
            return (False, "")
    except Exception as e:
        debug_log(f"check_key_diff error: {e}")
        return (False, "")

def run_diff_check():
    """
    .claude/とtemplate/.claude/の差分をチェック

    チェック対象:
    - hooks/jsons/の中身（ファイル内容の差分）
    - hooks/logs/の存在するファイル（ファイル名のみ）
    - fundamental/の中身（ファイル内容の差分、__pycache__除く）
    - hooks/scripts/配下のディレクトリ構造（ディレクトリ名のみ）
    """
    import subprocess

    # 設定を読み込む
    config = load_diff_config()
    ignore_only_in_template = config.get("ignore_only_in_template", True)
    ignore_only_in_source = config.get("ignore_only_in_source", False)
    always_ignore = config.get("always_ignore", {})
    ignore_value_changes = config.get("ignore_value_changes", [])

    project_root = get_project_root()
    source_dir = project_root / ".claude"
    template_dir = project_root / "template" / ".claude"

    # ディレクトリの存在確認
    if not source_dir.exists():
        print("ERROR: .claude/ directory not found")
        debug_log("diff_hook_files: .claude/ directory not found")
        return

    if not template_dir.exists():
        print("ERROR: template/.claude/ directory not found")
        debug_log("diff_hook_files: template/.claude/ directory not found")
        return

    print("Checking differences between .claude/ and template/.claude/")

    has_diff = False

    # (i) hooks/jsons/ の中身をチェック（内容の差分）
    jsons_source = source_dir / "hooks" / "jsons"
    jsons_template = template_dir / "hooks" / "jsons"

    if jsons_source.exists() and jsons_template.exists():
        print("\n[1] Checking hooks/jsons/ content...")

        # ファイル一覧を取得
        source_files = {f.name for f in jsons_source.iterdir() if f.is_file()}
        template_files = {f.name for f in jsons_template.iterdir() if f.is_file()}

        # 片方にのみ存在するファイルを取得
        only_source = source_files - template_files
        only_template = template_files - source_files

        # 無視リストに基づいてフィルタリング
        always_ignore_jsons = always_ignore.get("jsons", [])
        only_source_filtered = {f for f in only_source if not should_ignore_file(f, always_ignore_jsons)}
        only_template_filtered = {f for f in only_template if not should_ignore_file(f, always_ignore_jsons)}

        # 設定に基づいてフィルタリング
        if ignore_only_in_source:
            only_source_filtered = set()
        if ignore_only_in_template:
            only_template_filtered = set()

        # 両方に存在するファイルの内容差分をチェック
        common_files = source_files & template_files
        content_diffs = []
        key_diffs = []

        for filename in sorted(common_files):
            # 無視リストにあるファイルはスキップ
            if should_ignore_file(filename, always_ignore_jsons):
                continue

            # ignore_value_changesリストにあるファイルはキーの差分のみチェック
            if filename in ignore_value_changes:
                has_key_diff, diff_msg = check_key_diff(
                    jsons_source / filename,
                    jsons_template / filename
                )
                if has_key_diff:
                    key_diffs.append((filename, diff_msg))
            else:
                # 通常の内容差分チェック
                result = subprocess.run(
                    ["diff", str(jsons_source / filename), str(jsons_template / filename)],
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    errors='replace'
                )
                if result.returncode != 0:
                    content_diffs.append((filename, result.stdout))

        # 結果表示
        if only_source_filtered or only_template_filtered or content_diffs or key_diffs:
            print("  DIFFERENCES FOUND in hooks/jsons/:")
            if only_source_filtered:
                print(f"    FILES ONLY in .claude/:")
                for f in sorted(only_source_filtered):
                    print(f"      - {f}")
            if only_template_filtered:
                print(f"    FILES ONLY in template/.claude/:")
                for f in sorted(only_template_filtered):
                    print(f"      - {f}")
            if content_diffs:
                print(f"    CONTENT DIFFERENCES:")
                for filename, diff_output in content_diffs:
                    print(f"      - {filename}")
                    # 差分の最初の数行のみ表示
                    lines = diff_output.split('\n')[:10]
                    for line in lines:
                        print(f"        {line}")
            if key_diffs:
                print(f"    KEY DIFFERENCES (values ignored):")
                for filename, diff_msg in key_diffs:
                    print(f"      - {filename}: {diff_msg}")
            has_diff = True
            debug_log(f"diff_hook_files: differences in hooks/jsons/")
        else:
            print("  ✓ No differences in hooks/jsons/")

    # (ii) hooks/logs/ の存在するファイルをチェック（ファイル名のみ）
    logs_source = source_dir / "hooks" / "logs"
    logs_template = template_dir / "hooks" / "logs"

    print("\n[2] Checking hooks/logs/ files...")
    source_logs = set()
    template_logs = set()

    if logs_source.exists():
        source_logs = {f.name for f in logs_source.iterdir() if f.is_file()}
    if logs_template.exists():
        template_logs = {f.name for f in logs_template.iterdir() if f.is_file()}

    only_source = source_logs - template_logs
    only_template = template_logs - source_logs

    # 無視リストに基づいてフィルタリング
    always_ignore_logs = always_ignore.get("logs", [])
    only_source_filtered = {f for f in only_source if not should_ignore_file(f, always_ignore_logs)}
    only_template_filtered = {f for f in only_template if not should_ignore_file(f, always_ignore_logs)}

    # 設定に基づいてフィルタリング
    if ignore_only_in_source:
        only_source_filtered = set()
    if ignore_only_in_template:
        only_template_filtered = set()

    if only_source_filtered or only_template_filtered:
        has_diff = True
        if only_source_filtered:
            print(f"  FILES ONLY in .claude/hooks/logs/:")
            for f in sorted(only_source_filtered):
                print(f"    - {f}")
        if only_template_filtered:
            print(f"  FILES ONLY in template/.claude/hooks/logs/:")
            for f in sorted(only_template_filtered):
                print(f"    - {f}")
        debug_log(f"diff_hook_files: differences in hooks/logs/ files")
    else:
        print("  ✓ No differences in hooks/logs/ files")

    # (iii) fundamental/ の中身をチェック（ignore_fundamentalに基づく）
    fundamental_source = source_dir / "hooks" / "scripts" / "fundamental"
    fundamental_template = template_dir / "hooks" / "scripts" / "fundamental"

    if fundamental_source.exists() and fundamental_template.exists():
        print("\n[3] Checking fundamental/ content...")

        # 除外オプションを構築
        exclude_args = []
        always_ignore_fundamental = always_ignore.get("fundamental", [])
        for pattern in always_ignore_fundamental:
            exclude_args.extend(["-x", pattern])

        result = subprocess.run(
            ["diff", "-r"] + exclude_args + [str(fundamental_source), str(fundamental_template)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        if result.returncode != 0:
            print("  DIFFERENCES FOUND in fundamental/:")
            # 差分の最初の30行のみ表示
            lines = result.stdout.split('\n')[:30]
            for line in lines:
                print(f"    {line}")
            if len(result.stdout.split('\n')) > 30:
                print("    ... (output truncated)")
            has_diff = True
            debug_log(f"diff_hook_files: differences in fundamental/")
        else:
            print("  ✓ No differences in fundamental/")

    # (iv) hooks/scripts/ 配下のディレクトリ構造をチェック
    print("\n[4] Checking hooks/scripts/ directory structure...")
    scripts_source = source_dir / "hooks" / "scripts"
    scripts_template = template_dir / "hooks" / "scripts"
    source_dirs = set()
    template_dirs = set()

    always_ignore_dirs = always_ignore.get("directories", [])

    if scripts_source.exists():
        for d in scripts_source.rglob("*"):
            if d.is_dir() and "__pycache__" not in str(d):
                rel_path = str(d.relative_to(scripts_source))
                # 親ディレクトリが無視リストにない場合のみ追加
                if not any(should_ignore_dir(part, always_ignore_dirs) for part in Path(rel_path).parts):
                    source_dirs.add(rel_path)

    if scripts_template.exists():
        for d in scripts_template.rglob("*"):
            if d.is_dir() and "__pycache__" not in str(d):
                rel_path = str(d.relative_to(scripts_template))
                # 親ディレクトリが無視リストにない場合のみ追加
                if not any(should_ignore_dir(part, always_ignore_dirs) for part in Path(rel_path).parts):
                    template_dirs.add(rel_path)

    only_source_dirs = source_dirs - template_dirs
    only_template_dirs = template_dirs - source_dirs

    # 設定に基づいてフィルタリング
    if ignore_only_in_source:
        only_source_dirs = set()
    if ignore_only_in_template:
        only_template_dirs = set()

    if only_source_dirs or only_template_dirs:
        has_diff = True
        if only_source_dirs:
            print(f"  DIRECTORIES ONLY in .claude/hooks/scripts/:")
            for d in sorted(only_source_dirs):
                print(f"    - {d}/")
        if only_template_dirs:
            print(f"  DIRECTORIES ONLY in template/.claude/hooks/scripts/:")
            for d in sorted(only_template_dirs):
                print(f"    - {d}/")
        debug_log(f"diff_hsa_files: differences in hooks/scripts/ structure")
    else:
        print("  ✓ No differences in hooks/scripts/ structure")

    # (v) skills/ のチェック（ディレクトリ構造とファイル内容）
    skills_source = source_dir / "skills"
    skills_template = template_dir / "skills"

    print("\n[5] Checking skills/ content...")

    if skills_source.exists() and skills_template.exists():
        # ディレクトリ構造のチェック
        source_skill_dirs = set()
        template_skill_dirs = set()

        for d in skills_source.rglob("*"):
            if d.is_dir() and "__pycache__" not in str(d):
                rel_path = str(d.relative_to(skills_source))
                source_skill_dirs.add(rel_path)

        for d in skills_template.rglob("*"):
            if d.is_dir() and "__pycache__" not in str(d):
                rel_path = str(d.relative_to(skills_template))
                template_skill_dirs.add(rel_path)

        only_source_skill_dirs = source_skill_dirs - template_skill_dirs
        only_template_skill_dirs = template_skill_dirs - source_skill_dirs

        # 設定に基づいてフィルタリング
        if ignore_only_in_source:
            only_source_skill_dirs = set()
        if ignore_only_in_template:
            only_template_skill_dirs = set()

        # ファイル内容の差分チェック
        exclude_args = ["-x", "__pycache__", "-x", "*.pyc"]
        result = subprocess.run(
            ["diff", "-r"] + exclude_args + [str(skills_source), str(skills_template)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if only_source_skill_dirs or only_template_skill_dirs or result.returncode != 0:
            has_diff = True
            print("  DIFFERENCES FOUND in skills/:")
            if only_source_skill_dirs:
                print(f"    DIRECTORIES ONLY in .claude/skills/:")
                for d in sorted(only_source_skill_dirs):
                    print(f"      - {d}/")
            if only_template_skill_dirs:
                print(f"    DIRECTORIES ONLY in template/.claude/skills/:")
                for d in sorted(only_template_skill_dirs):
                    print(f"      - {d}/")
            if result.returncode != 0:
                print("    CONTENT DIFFERENCES:")
                lines = result.stdout.split('\n')[:30]
                for line in lines:
                    print(f"      {line}")
                if len(result.stdout.split('\n')) > 30:
                    print("      ... (output truncated)")
            debug_log(f"diff_hsa_files: differences in skills/")
        else:
            print("  ✓ No differences in skills/")
    elif skills_source.exists() and not skills_template.exists():
        if not ignore_only_in_source:
            print("  skills/ exists only in .claude/")
            has_diff = True
        else:
            print("  ✓ No differences in skills/ (template not found, ignored)")
    elif not skills_source.exists() and skills_template.exists():
        if not ignore_only_in_template:
            print("  skills/ exists only in template/.claude/")
            has_diff = True
        else:
            print("  ✓ No differences in skills/ (source not found, ignored)")
    else:
        print("  ✓ No skills/ directory in either location")

    # (vi) agents/ のチェック（ディレクトリ構造とファイル内容）
    agents_source = source_dir / "agents"
    agents_template = template_dir / "agents"

    print("\n[6] Checking agents/ content...")

    if agents_source.exists() and agents_template.exists():
        # ファイル一覧を取得
        source_agent_files = set()
        template_agent_files = set()

        for f in agents_source.rglob("*"):
            if f.is_file() and "__pycache__" not in str(f):
                rel_path = str(f.relative_to(agents_source))
                source_agent_files.add(rel_path)

        for f in agents_template.rglob("*"):
            if f.is_file() and "__pycache__" not in str(f):
                rel_path = str(f.relative_to(agents_template))
                template_agent_files.add(rel_path)

        only_source_agent_files = source_agent_files - template_agent_files
        only_template_agent_files = template_agent_files - source_agent_files

        # 設定に基づいてフィルタリング
        if ignore_only_in_source:
            only_source_agent_files = set()
        if ignore_only_in_template:
            only_template_agent_files = set()

        # ファイル内容の差分チェック
        exclude_args = ["-x", "__pycache__", "-x", "*.pyc"]
        result = subprocess.run(
            ["diff", "-r"] + exclude_args + [str(agents_source), str(agents_template)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if only_source_agent_files or only_template_agent_files or result.returncode != 0:
            has_diff = True
            print("  DIFFERENCES FOUND in agents/:")
            if only_source_agent_files:
                print(f"    FILES ONLY in .claude/agents/:")
                for f in sorted(only_source_agent_files):
                    print(f"      - {f}")
            if only_template_agent_files:
                print(f"    FILES ONLY in template/.claude/agents/:")
                for f in sorted(only_template_agent_files):
                    print(f"      - {f}")
            if result.returncode != 0:
                print("    CONTENT DIFFERENCES:")
                lines = result.stdout.split('\n')[:30]
                for line in lines:
                    print(f"      {line}")
                if len(result.stdout.split('\n')) > 30:
                    print("      ... (output truncated)")
            debug_log(f"diff_hsa_files: differences in agents/")
        else:
            print("  ✓ No differences in agents/")
    elif agents_source.exists() and not agents_template.exists():
        if not ignore_only_in_source:
            print("  agents/ exists only in .claude/")
            has_diff = True
        else:
            print("  ✓ No differences in agents/ (template not found, ignored)")
    elif not agents_source.exists() and agents_template.exists():
        if not ignore_only_in_template:
            print("  agents/ exists only in template/.claude/")
            has_diff = True
        else:
            print("  ✓ No differences in agents/ (source not found, ignored)")
    else:
        print("  ✓ No agents/ directory in either location")

    # サマリー
    if has_diff:
        print("SUMMARY: Differences found between .claude/ and template/.claude/")
        print("Consider syncing the changes manually.")
    else:
        print("SUMMARY: No differences found. Directories are in sync.")

if __name__ == '__main__':
    log_hook_execution()
    run_diff_check()
