# [プロジェクト名] 設計書

> **注意事項**
> - **Phaseという概念を使用しない**: このドキュメントでは「Phase 1」「Phase 2」のような段階分けは行いません
> - **実装順序の管理**: タスクのグループ化や順序付けが必要な場合は、[implementation_plan.md](../implementation_plan.md) でサブナンバリング（例: Task 1.1, Task 1.2）を使用してください
> - **優先度や状態の判断**: 「実装対象」「検討中」「低優先度」といった判断はこのドキュメントに含めず、進捗管理は [progress.md](../progress.md) で行ってください

## 全体設計
### プロジェクト概要
[プロジェクトの目的と背景を簡潔に記載]

### アーキテクチャ方針
**モジュール構成**:
- [モジュール1]: [説明]
- [モジュール2]: [説明]
- [モジュール3]: [説明]

### 実装順序
詳細は [../implementation_plan.md](../implementation_plan.md) を参照。

### ディレクトリ構造
```
[プロジェクトルート]/
├── [ファイル1]              # [説明]
├── [ファイル2]              # [説明]
├── [ディレクトリ1]/
│   ├── [ファイル3]          # [説明]
│   └── [ファイル4]          # [説明]
└── [ディレクトリ2]/
    ├── [ファイル5]          # [説明]
    └── [ファイル6]          # [説明]
```

## ナビゲーション
### 機能設計書
1. **[機能1](features/01_feature_name.md)**
   - [機能の概要を1行で]
   - [主要な機能要素]

2. **[機能2](features/02_feature_name.md)**
   - [機能の概要を1行で]
   - [主要な機能要素]

3. **[機能3](features/03_feature_name.md)**
   - [機能の概要を1行で]
   - [主要な機能要素]

### 関連ドキュメント
#### プロジェクト管理
- **進捗管理**: [../progress.md](../progress.md) - 現在の作業状況
- **実装計画**: [../implementation_plan.md](../implementation_plan.md) - 全体の実装フェーズ
- **実装履歴**: [../implementation_history.md](../implementation_history.md) - 完了したタスク

#### 知識ベース
- **[ドキュメント1]**: [../../01_knowledge/path/to/doc.md](../../01_knowledge/path/to/doc.md) - [説明]
- **[ドキュメント2]**: [../../01_knowledge/path/to/doc.md](../../01_knowledge/path/to/doc.md) - [説明]

#### 検証・テスト
- **検証ケースチェックリスト**: [../../03_output/verification/verification_cases.md](../../03_output/verification/verification_cases.md) - Phase別の検証項目

#### 参考
- **[参考ドキュメント1]**: [パス] - [説明]
- **[参考ドキュメント2]**: [パス] - [説明]

### テンプレート
- [実装計画テンプレート](../../_templates/implementation_plan_template.md)
- [進捗管理テンプレート](../../_templates/progress-template.md)
- [機能設計書テンプレート](../../_templates/feature-template.md)
