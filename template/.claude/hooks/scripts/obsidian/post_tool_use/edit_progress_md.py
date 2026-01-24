#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
edit_progress_md.py
PostToolUse hook - progress.md編集時のTask番号変更を検知して自動化実行

機能:
1. progress.mdの「現在のタスク」番号変更を検知
2. 完了したTaskを(i)に追加、既存の(i)→(ii)、(ii)→(iii)へローテーション（直近3件を維持）
3. implementation_plan.mdから次のTask情報を抽出して自動挿入
4. セッションログ作成指示を表示
5. 次のステップ指示を表示
"""
import sys
from pathlib import Path
import re
from datetime import datetime

try:
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from hook_utils import log_hook_execution, debug_log, get_path_from_config, get_obsidian_path, log_hook_error, load_json5, save_json5

except ImportError as e:
    error_msg = f"Failed to import hook_utils: {e}"
    # stdoutとstderrに出力のみ（ファイル書き込みはしない）
    print(f"[HOOK ERROR] {error_msg}")
    print(f"[HOOK ERROR] Script: {__file__}")
    print(f"[HOOK ERROR] sys.path: {sys.path}")
    sys.stderr.write(f"[HOOK ERROR] {error_msg}\n")
    sys.stderr.write(f"[HOOK ERROR] Script: {__file__}\n")
    sys.exit(1)

def extract_current_task_number(progress_content):
    """progress.mdから「現在のタスク」番号を抽出"""
    match = re.search(r'-\s*\*\*現在のタスク\*\*:\s*Task\s+([\d.]+)', progress_content)
    if match:
        return match.group(1)
    return None

def check_review_approval(progress_content):
    """progress.mdから「人間によるレビュー」のチェック状態を確認"""
    match = re.search(r'-\s*\*\*人間によるレビュー\*\*:\s*\[([x ])\]', progress_content)
    if match:
        checkbox_state = match.group(1)
        is_approved = checkbox_state.lower() == 'x'
        debug_log(f"Review checkbox found: [{checkbox_state}] (approved: {is_approved})")
        return is_approved
    debug_log("Review checkbox not found in progress.md")
    return False

def reset_review_checkbox(progress_path):
    """progress.mdの「人間によるレビュー」チェックボックスを [ ] にリセット"""
    try:
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # [x] または [X] を [ ] にリセット
        updated_content = re.sub(
            r'(-\s*\*\*人間によるレビュー\*\*:\s*)\[[xX]\]',
            r'\1[ ]',
            content
        )

        with open(progress_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)

        debug_log("Review checkbox reset to [ ]")
        return True
    except Exception as e:
        debug_log(f"Error resetting review checkbox: {e}")
        return False

def extract_task_info_from_plan(plan_content, task_number):
    """implementation_plan.mdから指定Task番号の情報を抽出"""
    debug_log(f"extract_task_info_from_plan: Searching for Task {task_number}")

    # まず、Task番号のセクション自体が存在するか確認
    task_header = f"## Task {task_number}:"
    if task_header not in plan_content:
        debug_log(f"  Task header '{task_header}' not found in plan_content")
        return None
    else:
        debug_log(f"  Task header '{task_header}' found")
        # 該当セクションの最初の200文字を確認
        start_idx = plan_content.find(task_header)
        section_preview = plan_content[start_idx:start_idx+200]
        debug_log(f"  Section preview: {repr(section_preview)}")

    # Task番号でセクションを探す（インデントされたサブ項目も含める）
    # re.DOTALLを使う場合、(.*?)で改行を含む任意の文字列にマッチする
    # 参考セクションは "---" または次のセクションまでにマッチ
    pattern = rf'## Task {re.escape(task_number)}:\s*(.+?)\n\*\*カテゴリ\*\*:\s*(.+?)\n\*\*前提となるTask\*\*:\s*(.+?)\n\n### 実装要件\n(.*?)\n### 参考\n(.*?)(?=\n\n---|$)'
    debug_log(f"  Regex pattern (first 150 chars): {pattern[:150]}")

    match = re.search(pattern, plan_content, re.DOTALL)
    debug_log(f"  Match result: {match is not None}")

    if match:
        debug_log(f"extract_task_info_from_plan: Match found for Task {task_number}")
        task_name = match.group(1).strip()
        category = match.group(2).strip()
        prerequisite = match.group(3).strip()
        requirements = match.group(4).strip()
        references = match.group(5).strip()

        debug_log(f"  - task_name: {task_name}")
        debug_log(f"  - category: {category}")
        debug_log(f"  - prerequisite: {prerequisite}")
        debug_log(f"  - requirements length: {len(requirements)} chars")
        debug_log(f"  - references: {references}")

        return {
            "task_number": task_number,
            "task_name": task_name,
            "category": category,
            "prerequisite": prerequisite,
            "requirements": requirements,
            "references": references
        }

    debug_log(f"extract_task_info_from_plan: No match found for Task {task_number}")

    # デバッグ：各パートが個別にマッチするか確認
    debug_log("  Checking individual pattern parts:")

    # カテゴリのチェック
    if re.search(rf'## Task {re.escape(task_number)}:.*?\n\*\*カテゴリ\*\*:', plan_content, re.DOTALL):
        debug_log("    ✓ Task header + カテゴリ found")
    else:
        debug_log("    ✗ Task header + カテゴリ NOT found")

    # 前提となるTaskのチェック
    if re.search(rf'\*\*前提となるTask\*\*:', plan_content):
        debug_log("    ✓ 前提となるTask found")
    else:
        debug_log("    ✗ 前提となるTask NOT found")

    # 実装要件のチェック
    if re.search(rf'### 実装要件', plan_content):
        debug_log("    ✓ 実装要件 found")
    else:
        debug_log("    ✗ 実装要件 NOT found")

    # 参考のチェック
    if re.search(rf'### 参考', plan_content):
        debug_log("    ✓ 参考 found")
    else:
        debug_log("    ✗ 参考 NOT found")

    return None

def format_references(references_text):
    """参考フィールドを箇条書きフォーマットに整形"""
    # "- [[link1]]\n- [[link2]]" という形式を想定
    lines = references_text.strip().split('\n')
    formatted_lines = []

    for line in lines:
        line = line.strip()
        if line.startswith('- '):
            # "- [[link]]" → "  - [[link]]" (2スペースインデント)
            formatted_lines.append('  ' + line)
        elif line:
            # プレフィックスがない場合は追加
            formatted_lines.append('  - ' + line)

    if formatted_lines:
        return '\n' + '\n'.join(formatted_lines)
    else:
        return ''

def get_next_task_number(current_task):
    """現在のTask番号から次のTask番号を推測（簡易実装）"""
    # 例: "1.2" → "1.3", "2.5" → "2.6"
    parts = current_task.split('.')
    if len(parts) == 2:
        major, minor = parts
        next_minor = int(minor) + 1
        return f"{major}.{next_minor}"
    elif len(parts) == 1:
        return str(int(parts[0]) + 1)
    else:
        # 複雑なケース（例: "2.3.1"）
        *prefix, last = parts
        next_last = int(last) + 1
        return '.'.join(prefix + [str(next_last)])

def update_progress_md(progress_path, next_task_info):
    """progress.mdの「次のTask」セクションを更新"""
    try:
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 「## 次のTask」セクションを置換
        formatted_references = format_references(next_task_info['references'])
        next_task_section = f"""## 次のTask
<!-- このセクションはimplementation_plan.mdから自動挿入されます -->
- **Task {next_task_info['task_number']}**: {next_task_info['task_name']}
- **カテゴリ**: {next_task_info['category']}
- **前提となるTask**: {next_task_info['prerequisite']}
- **実装要件**:
{next_task_info['requirements']}
- **参考**:{formatted_references}"""

        # 正規表現で「## 次のTask」セクション全体を置換
        pattern = r'## 次のTask\n(?:<!--.*?-->\n)*(?:- \*\*Task.*?\n(?:.*?\n)*?(?=## |\Z))'
        content = re.sub(pattern, next_task_section + '\n\n', content, flags=re.MULTILINE)

        # 保存
        with open(progress_path, 'w', encoding='utf-8') as f:
            f.write(content)

        debug_log(f"progress.md updated: next task is Task {next_task_info['task_number']}")
        return True
    except Exception as e:
        debug_log(f"Error updating progress.md: {e}")
        return False

def update_current_task_section(progress_path, task_info):
    """progress.mdの「現在のタスクの状態」セクションを更新"""
    try:
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 実装要件をチェックボックス形式に変換
        requirements_lines = task_info['requirements'].strip().split('\n')
        checkbox_requirements = '\n'.join([
            f"  - [ ] {line.lstrip('- ').strip()}" for line in requirements_lines if line.strip()
        ])

        # 参考フィールドを箇条書きフォーマットに整形
        formatted_references = format_references(task_info['references'])

        # 「## 現在のタスクの状態」セクションを置換
        current_task_section = f"""## 現在のタスクの状態
<!-- 停滞検知対象セクション（最重要）：「現在のタスク」番号が変更されない場合、停滞と判定されます -->
- **現在のタスク**: Task {task_info['task_number']}
- **タスク名**: {task_info['task_name']}
- **実装要件**:
{checkbox_requirements}
- **参考**:{formatted_references}
- **人間によるレビュー**: [ ]
- **現在の問題と行ったアプローチ**: なし
- **関連決定**: なし"""

        # 正規表現で「## 現在のタスクの状態」セクション全体を置換
        pattern = r'## 現在のタスクの状態\n(?:<!--.*?-->\n)*(?:- \*\*現在のタスク.*?\n(?:.*?\n)*?(?=## |\Z))'
        content = re.sub(pattern, current_task_section + '\n\n', content, flags=re.MULTILINE)

        # 保存
        with open(progress_path, 'w', encoding='utf-8') as f:
            f.write(content)

        debug_log(f"Current task section updated: Task {task_info['task_number']}")
        return True
    except Exception as e:
        debug_log(f"Error updating current task section: {e}")
        return False

def save_last_task_number(task_number):
    """hook_counters.jsonに最後のTask番号を保存"""
    try:
        counters_path = get_path_from_config("hook_counters_file")

        data = load_json5(counters_path)
        data["last_progress_task"] = task_number
        save_json5(counters_path, data)

        debug_log(f"Saved last task number: {task_number}")
    except Exception as e:
        debug_log(f"Error saving last task number: {e}")

def get_last_task_number():
    """hook_counters.jsonから最後のTask番号を取得"""
    try:
        counters_path = get_path_from_config("hook_counters_file")
        data = load_json5(counters_path)
        return data.get("last_progress_task", "")
    except Exception as e:
        debug_log(f"Error getting last task number: {e}")
        return ""

def archive_to_history(task_content):
    """(iii)のTask内容をimplementation_history.mdに追記"""
    try:
        history_path = Path(get_obsidian_path("implementation_history"))

        # (iii)マーカーを削除して整形
        archived_task = task_content.replace("- (iii)", "-").strip()

        # ファイルが存在しない場合は作成
        if not history_path.exists():
            initial_content = """---
tags: [history, archive]
---

# 実装履歴

<!-- 古い完了Taskのアーカイブ -->

"""
            with open(history_path, 'w', encoding='utf-8') as f:
                f.write(initial_content)

        # 追記（新しいものを上に）
        with open(history_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # "<!-- 古い完了Taskのアーカイブ -->" の後に挿入
        marker = "<!-- 古い完了Taskのアーカイブ -->"
        if marker in content:
            insert_pos = content.find(marker) + len(marker)
            new_content = content[:insert_pos] + "\n\n" + archived_task + content[insert_pos:]
        else:
            # マーカーがない場合はファイル末尾に追加
            new_content = content + "\n" + archived_task + "\n"

        with open(history_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        debug_log(f"Archived task to implementation_history.md")
        return True
    except Exception as e:
        debug_log(f"Error archiving to history: {e}")
        return False

def extract_completed_task_info(progress_content):
    """progress.mdの「現在のタスクの状態」セクションから完了Task情報を抽出"""
    try:
        # 「現在のタスクの状態」セクション全体を取得（実装要件と参考を含む）
        pattern = r'## 現在のタスクの状態\n(?:<!--.*?-->\n)*- \*\*現在のタスク\*\*: Task ([\d.]+)\n- \*\*タスク名\*\*: (.+?)\n- \*\*実装要件\*\*:\n(.*?)- \*\*参考\*\*:\n(.*?)(?=\n- \*\*人間によるレビュー\*\*:)'
        match = re.search(pattern, progress_content, re.DOTALL)

        if match:
            task_number = match.group(1)
            task_name = match.group(2).strip()
            requirements = match.group(3).strip()
            references = match.group(4).strip()

            debug_log(f"Extracted completed task info: Task {task_number} - {task_name}")
            debug_log(f"  Requirements length: {len(requirements)} chars")
            debug_log(f"  References length: {len(references)} chars")

            return {
                "task_number": task_number,
                "task_name": task_name,
                "requirements": requirements,
                "references": references
            }
        else:
            debug_log("Could not extract completed task info from progress.md")
            return None

    except Exception as e:
        debug_log(f"Error extracting completed task info: {e}")
        return None

def rotate_completed_tasks(progress_path, completed_task_info):
    """完了したTaskセクションをローテーション（(i)に新Task追加、既存を下にシフト）"""
    try:
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 1. 見出しを探す
        header_pattern = r'## 完了したTask\(直近3Task\)\n<!-- .*? -->\n'
        header_match = re.search(header_pattern, content)

        if not header_match:
            debug_log("Completed tasks section header not found in progress.md")
            return {"status": "not_found"}

        section_start = header_match.start()
        header = header_match.group(0)

        # 2. セクション範囲を取得（次の ## まで）
        next_section_pattern = r'\n## '
        next_section_match = re.search(next_section_pattern, content[header_match.end():])
        if next_section_match:
            section_end = header_match.end() + next_section_match.start()
        else:
            section_end = len(content)

        section_content = content[header_match.end():section_end]
        debug_log(f"Completed tasks section found, length: {len(section_content)} chars")

        # 3. (i), (ii), (iii)を個別に検索
        task_i_pattern = r'- \(i\) Task .*?(?=\n- \(ii\)|\n- \(iii\)|\n## |$)'
        task_ii_pattern = r'- \(ii\) Task .*?(?=\n- \(iii\)|\n## |$)'
        task_iii_pattern = r'- \(iii\) Task .*?(?=\n## |$)'

        task_i_match = re.search(task_i_pattern, section_content, re.DOTALL)
        task_ii_match = re.search(task_ii_pattern, section_content, re.DOTALL)
        task_iii_match = re.search(task_iii_pattern, section_content, re.DOTALL)

        task_i = task_i_match.group(0).strip() if task_i_match else ""
        task_ii = task_ii_match.group(0).strip() if task_ii_match else ""
        task_iii = task_iii_match.group(0).strip() if task_iii_match else ""

        debug_log(f"  task_i found: {bool(task_i)}")
        debug_log(f"  task_ii found: {bool(task_ii)}")
        debug_log(f"  task_iii found: {bool(task_iii)}")

        # (iii)があればimplementation_history.mdにアーカイブ
        archived = False
        if task_iii:
            archived = archive_to_history(task_iii)

        today = datetime.now().strftime("%Y-%m-%d")
        completed_task_number = completed_task_info["task_number"]
        session_log = f"{today}_Task-{completed_task_number}.md"

        # 新しい(i)を作成（progress.mdから取得した情報を使用）
        task_name = completed_task_info.get("task_name", "[タスク名]")
        requirements = completed_task_info.get("requirements", "")
        references = completed_task_info.get("references", "")

        # 実装要件と参考をフォーマット
        # 見出し自体はトップレベル、内容は2スペースインデント
        if requirements:
            # 各行が2スペースのインデントを持つように調整
            requirements_lines = requirements.split('\n')
            formatted_lines = []
            for line in requirements_lines:
                if line and not line.startswith('  '):
                    # インデントがない行に2スペースを追加
                    formatted_lines.append('  ' + line)
                else:
                    # 既にインデントがある行はそのまま
                    formatted_lines.append(line)
            formatted_requirements = '\n'.join(formatted_lines)
            requirements_section = f"- **実装要件**:\n{formatted_requirements}"
        else:
            requirements_section = ""

        if references:
            # 各行が2スペースのインデントを持つように調整
            references_lines = references.split('\n')
            formatted_lines = []
            for line in references_lines:
                if line and not line.startswith('  '):
                    # インデントがない行に2スペースを追加
                    formatted_lines.append('  ' + line)
                else:
                    # 既にインデントがある行はそのまま
                    formatted_lines.append(line)
            formatted_references = '\n'.join(formatted_lines)
            references_section = f"- **参考**:\n{formatted_references}"
        else:
            references_section = ""

        new_task_i = f"""- (i) Task {completed_task_number}: {task_name} - 完了（{today}）
{requirements_section}
{references_section}
  - [[sessions/{session_log}]]"""

        # ローテーション: (i)→(ii), (ii)→(iii)
        new_task_ii = ""
        new_task_iii = ""

        if task_i:
            new_task_ii = task_i.replace("- (i)", "- (ii)")

        if task_ii:
            new_task_iii = task_ii.replace("- (ii)", "- (iii)")

        # 新しいセクションを組み立て
        new_section = header + new_task_i
        if new_task_ii:
            new_section += "\n\n" + new_task_ii
        if new_task_iii:
            new_section += "\n\n" + new_task_iii
        new_section += "\n"

        # 置換
        new_content = content[:section_start] + new_section + content[section_end:]

        with open(progress_path, 'w', encoding='utf-8') as f:
            f.write(new_content)

        debug_log(f"Completed tasks rotated: Task {completed_task_number} added to (i)")
        return {"status": "success", "task_number": completed_task_number, "archived": archived}

    except Exception as e:
        debug_log(f"Error rotating completed tasks: {e}")
        return {"status": "error", "error": str(e)}

def fetch_and_update_next_task(progress_path, current_task):
    """次のTask情報を取得してprogress.mdを更新（結果を返す）"""
    next_task_number = get_next_task_number(current_task)
    debug_log(f"Next task number: {next_task_number}")

    try:
        plan_path = Path(get_obsidian_path("implementation_plan"))
        with open(plan_path, 'r', encoding='utf-8') as f:
            plan_content = f.read()

        next_task_info = extract_task_info_from_plan(plan_content, next_task_number)

        if next_task_info:
            updated = update_progress_md(progress_path, next_task_info)
            return {"status": "found", "task_number": next_task_number, "updated": updated}
        else:
            return {"status": "not_found", "task_number": next_task_number}

    except Exception as e:
        debug_log(f"Error processing implementation_plan.md: {e}")
        return {"status": "error", "error": str(e)}

def fetch_and_update_current_task(progress_path, current_task):
    """現在のTask情報を取得して「現在のタスクの状態」セクションを更新"""
    try:
        plan_path = Path(get_obsidian_path("implementation_plan"))
        with open(plan_path, 'r', encoding='utf-8') as f:
            plan_content = f.read()

        current_task_info = extract_task_info_from_plan(plan_content, current_task)

        if current_task_info:
            updated = update_current_task_section(progress_path, current_task_info)
            return {"status": "found", "task_number": current_task, "updated": updated}
        else:
            return {"status": "not_found", "task_number": current_task}

    except Exception as e:
        debug_log(f"Error updating current task section: {e}")
        return {"status": "error", "error": str(e)}

def should_check_progress_md(hook_data):
    """ファイル変更の可能性があるツールかどうかを判定"""
    tool_name = hook_data.get("tool_name", "")

    # ファイル変更の可能性があるツールのみチェック
    file_modifying_tools = ["Edit", "Write", "Bash"]

    if tool_name not in file_modifying_tools:
        debug_log(f"Tool {tool_name} does not modify files, skipping")
        return False

    return True

def get_current_task_from_file():
    """progress.mdから現在のTask番号とレビュー状態を取得"""
    try:
        progress_path = Path(get_obsidian_path("progress"))
        with open(progress_path, 'r', encoding='utf-8') as f:
            content = f.read()
        task_number = extract_current_task_number(content)
        is_reviewed = check_review_approval(content)
        return task_number, is_reviewed, progress_path
    except Exception as e:
        debug_log(f"Error reading progress.md: {e}")
        return None, False, None

def main(hook_data):
    """メイン処理"""
    try:
        log_hook_execution()

        if not should_check_progress_md(hook_data):
            return

        debug_log("started.")
        debug_log("Checking progress.md for task number changes...")

        current_task, is_reviewed, progress_path = get_current_task_from_file()
        if not current_task:
            debug_log("Current task number was not found in progress.md")
            return

        debug_log(f"Current task: {current_task}")
        debug_log(f"Review approval: {is_reviewed}")

        last_task = get_last_task_number()
        if current_task == last_task:
            debug_log("Task number is unchanged, skipping automation")
            return

        debug_log(f"Task number was changed: {last_task} → {current_task}")

        # レビュー承認チェック
        if not is_reviewed:
            print(f"⚠️  Task変更検知: {last_task} → {current_task}")
            print("人間によチェックが必要です。progress.mdの「人間によるレビュー」を [x] にしてからTask番号を変更してください。\n")
            debug_log("Review not approved ([x] not found), skipping automation")
            return

        debug_log("Review approved, proceeding with automation")
        debug_log(">>> Starting automation process <<<")

        # Task番号が変わった = 自動化実行
        print(f"📋 Task変更検知: {last_task} → {current_task}")
        print("✅ レビュー承認済み")

        #現在のタスクセクションを上書きする前に、完了Task情報を抽出
        completed_task_info = None
        if last_task:
            debug_log(f"Extracting completed task info for Task {last_task}")
            with open(progress_path, 'r', encoding='utf-8') as f:
                current_progress_content = f.read()
            extracted_info = extract_completed_task_info(current_progress_content)

            if extracted_info:
                # タスク名、実装要件、参考を使用、Task番号はlast_taskを使用
                completed_task_info = {
                    "task_number": last_task,  # 正しいTask番号（完了したTask）
                    "task_name": extracted_info["task_name"],
                    "requirements": extracted_info["requirements"],
                    "references": extracted_info["references"]
                }
                debug_log(f"Completed task info extracted: {completed_task_info['task_name']}")
            else:
                debug_log(f"Could not extract completed task info, using fallback")
                # フォールバック：Task番号だけでも記録
                completed_task_info = {
                    "task_number": last_task,
                    "task_name": "[タスク名]",
                    "requirements": "  - [実装内容を記載してください]",
                    "references": ""
                }

        # ★ 順序1: 完了したTaskのローテーション（前Taskを(i)に追加）
        if completed_task_info:
            debug_log(f"Rotating completed tasks for Task {last_task}")
            rotate_result = rotate_completed_tasks(progress_path, completed_task_info)
            debug_log(f"rotate_result: {rotate_result}")
            if rotate_result["status"] == "success":
                print(f"\n✅ 完了したTask（Task {last_task}）を(i)に追加しました")
                if rotate_result.get("archived"):
                    print(f"✅ 古いTaskをimplementation_history.mdにアーカイブしました")
            elif rotate_result["status"] == "not_found":
                print(f"\n⚠️ 「完了したTask(直近3Task)」セクションが見つかりません")
            else:  # error
                print(f"\n⚠️ 完了したTaskのローテーション中にエラー: {rotate_result['error']}")
        else:
            debug_log("No last_task, skipping rotation")

        # ★ 順序2: 現在のタスクの状態セクションを更新（ここで古い情報が上書きされる）
        debug_log(f"Updating current task section for Task {current_task}")
        current_result = fetch_and_update_current_task(progress_path, current_task)
        debug_log(f"current_result: {current_result}")
        if current_result["status"] == "found":
            if current_result["updated"]:
                print(f"\n✅ 「現在のタスクの状態」セクションを更新しました")
            else:
                print(f"\n⚠️ 「現在のタスクの状態」セクションの更新に失敗しました")
        elif current_result["status"] == "not_found":
            print(f"\n⚠️ Task {current_task} が implementation_plan.md に見つかりません")
            print("   手動で「現在のタスクの状態」セクションを更新してください")
        else:  # error
            print(f"\n⚠️ 「現在のタスクの状態」更新中にエラー: {current_result['error']}")

        # 次のTask情報を取得・更新
        debug_log(f"Fetching and updating next task info")
        result = fetch_and_update_next_task(progress_path, current_task)
        debug_log(f"next_task_result: {result}")
        if result["status"] == "found":
            print(f"\n✅ 次のTask情報を取得: Task {result['task_number']}")
            if result["updated"]:
                print(f"✅ progress.md の「次のTask」セクションを更新しました")
            else:
                print(f"⚠️ progress.md の更新に失敗しました")
        elif result["status"] == "not_found":
            print(f"\n⚠️ 次のTask（Task {result['task_number']}）が implementation_plan.md に見つかりません")
            print("   手動で「次のTask」セクションを更新してください")
        else:  # error
            print(f"\n⚠️ implementation_plan.md の処理中にエラーが発生: {result['error']}")

        # セッションログ作成指示
        if last_task:
            today = datetime.now().strftime("%Y-%m-%d")
            session_log_name = f"{today}_Task-{last_task}.md"
            print(f"\n📝 前タスク（Task {last_task}）のセッションログ作成:")
            print(f"   - セッションログ: sessions/{session_log_name}")
            print(f"   - テンプレート: _templates/session-log-template.md")
            print(f"   - 実装内容、問題、決定事項を記録してください。")

        # 次のステップ
        print("\n📖 次のステップ:")
        print("   1. progress.mdの「現在のタスク」を確認")
        print("   2. 関連する設計書を参照（project_design/features/）")
        print("   3. 不明点があれば質問してください。\n")

        # チェックボックスをリセット
        if reset_review_checkbox(progress_path):
            print("✅ 「人間によるレビュー」チェックボックスをリセットしました\n")
        else:
            print("⚠️ チェックボックスのリセットに失敗しました\n")

        save_last_task_number(current_task)

        debug_log("finished.")


    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise