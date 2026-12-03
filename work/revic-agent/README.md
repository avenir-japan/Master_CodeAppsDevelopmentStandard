# REVIC Teams・会議 回答案アシスタント

このディレクトリは、`work/spec/SPEC.md`を正本とする案件固有の定義と、Copilot Studio v1でUI作成済みのBotへ設定を適用する補助スクリプトを保持します。

## 実装範囲

- `agent-config.json`: Bot設定、K-1/K-2/K-3の役割、会話開始候補、手動工程
- `work/spec/指示文案.md`: Instructions全文案の正本。設定適用時にコードブロックを読み取る
- `validate.mjs`: ネットワーク接続なしの契約検証
- `apply_settings.py`: 既存BotのconfigurationとGPTコンポーネントの検証・設定適用

Botの新規作成、Topic削除、Knowledgeの自動登録、Power Automate、独自API、決定論的検索は実装しません。

## オフライン検証

```powershell
node work/revic-agent/validate.mjs
```

正本から抽出したInstructionsの文字数、4つの出力欄、K-1/K-2/K-3、FAQの6列、顧客固有情報の混入、K-2の暫定状態、K-3の4サイトを検査します。

## 既存Botへの設定適用

Botは先にCopilot Studio UIで作成し、プロビジョニング完了後に正確なGUIDを一時的な環境変数へ設定します。GUIDや環境URLはファイルへ記録しません。

```powershell
$env:BOT_ID = "<Copilot Studio UIで作成したBot GUID>"
python work/revic-agent/apply_settings.py
python work/revic-agent/apply_settings.py --apply
python work/revic-agent/apply_settings.py --apply --publish
```

引数なしは読み取り専用です。`--apply`は既存configurationをディープマージし、UIで選択したモデル情報を保持しながらGPTコンポーネントを更新します。`--publish`は別途明示した場合だけ公開します。

認証は`.github/skills/standard/scripts/auth_helper.py`の標準方式と案件の`.env`を使用します。実環境で実行する前に、対象Bot、ソリューション、プロビジョニング完了を確認してください。

## Copilot Studio UIで行う作業

1. 日本語（日本）のv1エージェントを作成し、対象ソリューションを選択する。
2. K-1（SharePoint）、K-2（Excel暫定採用）、K-3（公式ヘルプ4サイト）を登録する。
3. 一般知識とWeb検索をオフにする。
4. テストケースを実行し、下書き・公開後・Microsoft 365 Copilotの結果を分けて記録する。
5. アンマネージドソリューションとしてExportし、移送先でK-1/K-2を再登録する。

K-2の正式方式、K-3の実環境登録結果、表示・リンク・自動引用、定型文の最終確定は仕様上の未決事項です。この実装では推測して固定しません。