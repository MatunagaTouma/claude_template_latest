#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
postu_file_not_found_suggest.py
PostToolUseでRead/EditのFileNotFoundErrorを検知してファジー検索サジェスト
"""

import sys
import os
from pathlib import Path
from typing import List, Tuple, Optional

# rapidfuzzの導入
from rapidfuzz import fuzz, process

# hook_utils をインポート
try:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from hook_utils import log_hook_execution, log_hook_error, debug_log, get_project_root, get_path_from_config, load_json5

except ImportError as e:
    error_msg = f"Failed to import hook_utils: {e}"
    print(f"[HOOK ERROR] {error_msg}")
    print(f"[HOOK ERROR] Script: {__file__}")
    print(f"[HOOK ERROR] sys.path: {sys.path}")
    sys.stderr.write(f"[HOOK ERROR] {error_msg}\n")
    sys.stderr.write(f"[HOOK ERROR] Script: {__file__}\n")
    sys.exit(1)


def calculate_similarity(target: str, candidate: str) -> float:
    """類似度計算（rapidfuzz使用）"""
    target_lower = target.lower()
    candidate_lower = candidate.lower()

    # 完全一致（大小文字のみ違い）
    if candidate_lower == target_lower:
        return 1.0

    # rapidfuzz使用（100点満点 → 0-1スケールに正規化）
    base_score = fuzz.WRatio(target_lower, candidate_lower) / 100.0

    # ボーナス（0-1スケールで調整）
    if len(target_lower) >= 3 and candidate_lower.startswith(target_lower[:3]):
        base_score += 0.05  # 前方一致

    if target_lower in candidate_lower:
        base_score += 0.10  # 部分一致

    # 拡張子が一致
    if Path(target).suffix == Path(candidate).suffix:
        base_score += 0.03

    return min(base_score, 1.0)


def fuzzy_search_in_directory(
    directory: Path,
    target_filename: str,
    recursive: bool = True,
    max_depth: Optional[int] = None,
    respect_gitignore: bool = True
) -> List[Tuple[Path, float]]:
    """ディレクトリ内でファジー検索（rapidfuzz使用で高速化）"""

    if not directory.exists():
        return []

    # ステップ1: 全ファイルパスを収集
    file_paths = []
    file_names = []

    if not recursive:
        # 直下のみ
        try:
            for item in directory.iterdir():
                if item.is_file():
                    file_paths.append(item)
                    file_names.append(item.name)
        except PermissionError:
            pass
    else:
        # 再帰的検索
        try:
            for root, dirs, files in os.walk(directory):
                # 深さ制限
                if max_depth:
                    try:
                        depth = len(Path(root).relative_to(directory).parts)
                        if depth > max_depth:
                            continue
                    except ValueError:
                        continue

                # .gitignore考慮
                if respect_gitignore:
                    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', 'node_modules', 'venv', '.venv']]

                for file in files:
                    file_path = Path(root) / file
                    file_paths.append(file_path)
                    file_names.append(file)
        except PermissionError:
            pass

    if not file_names:
        return []

    # ステップ2: rapidfuzzで一括スコアリング（超高速）
    candidates = []

    # process.extract()で一括スコアリング
    matches = process.extract(
        target_filename.lower(),
        file_names,
        scorer=fuzz.WRatio,
        score_cutoff=50.0,  # 50点未満は無視（0-100スケール）
        limit=None  # 全候補を取得
    )

    # 結果をフォーマット & ボーナス適用
    for match_text, score, index in matches:
        file_path = file_paths[index]

        # ボーナス適用（100点満点で計算）
        adjusted_score = score
        target_lower = target_filename.lower()
        candidate_lower = match_text.lower()

        if len(target_lower) >= 3 and candidate_lower.startswith(target_lower[:3]):
            adjusted_score += 5  # 前方一致
        if target_lower in candidate_lower:
            adjusted_score += 10  # 部分一致
        if Path(target_filename).suffix == Path(match_text).suffix:
            adjusted_score += 3  # 拡張子一致

        adjusted_score = min(adjusted_score, 100.0)

        # 0-1スケールに正規化
        normalized_score = adjusted_score / 100.0

        candidates.append((file_path, normalized_score))

    return sorted(candidates, key=lambda x: x[1], reverse=True)


def load_config() -> dict:
    """scripts_options.json5から設定を読み込み（PostToolUse用）"""
    # デフォルト設定
    default = {
        "enabled": True,
        "exclude_exact": [],
        "exclude_patterns": [],
        "search": {
            "max_suggestions": 5,
            "min_similarity": 0.5,
            "search_scope": "smart",
            "respect_gitignore": True,
            "max_search_depth": 5
        }
    }

    try:
        config_path = get_path_from_config("scripts_options_file")
        all_config = load_json5(config_path)
        return all_config.get("postu_file_not_found_suggest", default)
    except Exception as e:
        debug_log(f"Failed to load config: {e}, using default")
        return default


def extract_file_path_from_error(error_message: str, tool_input: dict) -> Optional[str]:
    """エラーメッセージとツール入力からファイルパスを抽出"""
    # tool_input から直接取得
    file_path = tool_input.get("file_path")
    if file_path:
        return file_path

    # エラーメッセージからパスを抽出（フォールバック）
    import re
    # Windowsパス: C:\foo\bar.txt
    match = re.search(r"[A-Za-z]:\\[^\s'\"]+", error_message)
    if match:
        return match.group(0)

    # Unixパス: /foo/bar.txt
    match = re.search(r"/[^\s'\"]+", error_message)
    if match:
        return match.group(0)

    return None


def search_similar_files(
    target_path: str,
    project_root: Path,
    config: dict
) -> List[Tuple[Path, float]]:
    """ファイルパスに類似したファイルを検索"""
    target_path_obj = Path(target_path)
    filename = target_path_obj.name
    specified_dir = target_path_obj.parent

    min_similarity = config.get("search", {}).get("min_similarity", 0.5)
    max_suggestions = config.get("search", {}).get("max_suggestions", 5)
    max_depth = config.get("search", {}).get("max_search_depth", 5)
    respect_gitignore = config.get("search", {}).get("respect_gitignore", True)

    candidates = []

    # Phase 1: 指定ディレクトリ内を検索（存在する場合）
    if specified_dir and specified_dir != Path('.'):
        search_dir = project_root / specified_dir
        if search_dir.exists() and search_dir.is_dir():
            results = fuzzy_search_in_directory(
                search_dir,
                filename,
                recursive=False,  # まず直下のみ
                respect_gitignore=respect_gitignore
            )
            # project_root配下のみフィルタリング
            for path, score in results:
                try:
                    path.relative_to(project_root)
                    candidates.append((path, score))
                except ValueError:
                    continue

            # 直下で見つからなければ再帰的に
            if not candidates:
                results = fuzzy_search_in_directory(
                    search_dir,
                    filename,
                    recursive=True,
                    max_depth=2,
                    respect_gitignore=respect_gitignore
                )
                # project_root配下のみフィルタリング
                for path, score in results:
                    try:
                        path.relative_to(project_root)
                        candidates.append((path, score))
                    except ValueError:
                        continue

    # Phase 2: 指定ディレクトリの親階層を検索
    if specified_dir and specified_dir != Path('.'):
        parent_dir = project_root / specified_dir.parent
        if parent_dir.exists() and parent_dir.is_dir():
            results = fuzzy_search_in_directory(
                parent_dir,
                filename,
                recursive=True,
                max_depth=2,
                respect_gitignore=respect_gitignore
            )
            # project_root配下のみフィルタリング
            for path, score in results:
                try:
                    path.relative_to(project_root)
                    candidates.append((path, score))
                except ValueError:
                    continue

    # Phase 3: プロジェクトルート全体を検索（他で見つからなかった場合）
    # ただし、project_root配下のみに限定（親ディレクトリには行かない）
    if not candidates:
        results = fuzzy_search_in_directory(
            project_root,
            filename,
            recursive=True,
            max_depth=max_depth,
            respect_gitignore=respect_gitignore
        )
        # project_root配下のファイルのみフィルタリング
        for path, score in results:
            try:
                # project_root 配下かチェック
                path.relative_to(project_root)
                candidates.append((path, score))
            except ValueError:
                # project_root 外のファイルは無視
                continue

    # 重複排除 & フィルタリング
    unique_candidates = {}
    for path, score in candidates:
        if score >= min_similarity:
            path_str = str(path)
            if path_str not in unique_candidates or unique_candidates[path_str] < score:
                unique_candidates[path_str] = score

    # ソート
    sorted_candidates = sorted(
        [(Path(p), s) for p, s in unique_candidates.items()],
        key=lambda x: x[1],
        reverse=True
    )

    return sorted_candidates[:max_suggestions]


def format_suggestion_message(
    original_path: str,
    suggestions: List[Tuple[Path, float]],
    project_root: Path
) -> str:
    """サジェストメッセージのフォーマット"""
    lines = [
        "<system-reminder>",
        f"File not found: {original_path}",
        ""
    ]

    if suggestions:
        lines.append("Did you mean:")
        for i, (path, score) in enumerate(suggestions, 1):
            try:
                rel_path = path.relative_to(project_root)
                lines.append(f"  {i}. {rel_path} (similarity: {score:.2f})")
            except ValueError:
                lines.append(f"  {i}. {path} (similarity: {score:.2f})")
        lines.append("")
        lines.append("Please verify the correct path with the user before proceeding.")
    else:
        lines.append("No similar files found in the project.")
        lines.append("Please ask the user to verify the file path.")

    lines.append("</system-reminder>")

    return "\n".join(lines)


def main(hook_data: dict):
    """PostToolUse エントリーポイント"""
    try:
        log_hook_execution()
        #debug_log("started.")

        config = load_config()

        if not config.get("enabled", True):
            debug_log("Hook disabled by config")
            debug_log("finished.")
            return

        # Read/Edit のみ対象
        tool_name = hook_data.get("tool_name")
        if tool_name not in ["Read", "Edit"]:
            debug_log(f"Skipped (tool: {tool_name})")
            debug_log("finished.")
            return

        # エラーチェック
        tool_result = hook_data.get("tool_result", {})
        error = tool_result.get("error", "")

        if not error:
            #debug_log("No error detected")
            #debug_log("finished.")
            return

        # FileNotFoundError チェック
        if "FileNotFoundError" not in error and "No such file" not in error and "cannot find the path" not in error:
            debug_log("Not a FileNotFoundError")
            debug_log("finished.")
            return

        # ファイルパス抽出
        tool_input = hook_data.get("tool_input", {})
        file_path = extract_file_path_from_error(error, tool_input)

        if not file_path:
            debug_log("Could not extract file path from error")
            debug_log("finished.")
            return

        debug_log(f"File not found: {file_path}")

        # ファジー検索
        project_root = get_project_root()
        suggestions = search_similar_files(file_path, project_root, config)

        if suggestions:
            message = format_suggestion_message(file_path, suggestions, project_root)
            print(message)
            debug_log(f"Suggested {len(suggestions)} similar files")
        else:
            debug_log("No similar files found")

        debug_log("finished.")

    except Exception as e:
        error_msg = f"Unexpected error in main(): {e}"
        log_hook_error(error_msg)
        debug_log(error_msg)
        raise


if __name__ == "__main__":
    import json

    # stdinからデータを読み取り
    try:
        input_data = sys.stdin.read()
        if input_data.strip():
            hook_data = json.loads(input_data)
        else:
            hook_data = {}
    except json.JSONDecodeError:
        hook_data = {}
    except Exception:
        hook_data = {}

    main(hook_data)
