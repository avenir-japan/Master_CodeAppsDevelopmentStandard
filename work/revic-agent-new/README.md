# Teams・会議 回答案アシスタント（新規検証版）

既存Botとは別のソリューションに作成する、最小構成の定義です。検索結果の引き継ぎに影響する旧Bot固有の設定やInstructionsは持ち込みません。

## 新しいソリューション

| 項目 | 値 |
|---|---|
| ソリューション表示名 | REVIC Teams回答案 新規検証 |
| ソリューション一意名 | REVICTeamsAnswerNew |
| Publisher表示名 | REVIC新規検証 |
| Publisher一意名 / 接頭辞 | revicnew |

既存のソリューション名・Publisher接頭辞・Botを選択しないでください。Copilot Studioの作成画面で新しいソリューションを先に作成し、そのソリューションを新規エージェントの保存先に指定します。

## 構成

- Standardハーネス / v1 / 生成オーケストレーション
- K-1：社内資料（SharePoint）
- K-2：問い合わせ台帳（Excel、暫定）
- K-3：未登録
- 一般知識：オフ
- Web検索：オフ
- カスタムトピック：追加しない
- Power Automate：使用しない

## 作成手順

1. Copilot Studio UIで新しいソリューションを作成する。表示名・一意名・Publisherは上表を使用する。
2. そのソリューションを選択して、新しい日本語（日本）のエージェントを作成する。
3. 既存Botとは異なるエージェント名を指定する。
4. 生成オーケストレーションを有効にする。
5. K-1とK-2だけを登録する。古いBotのKnowledge定義をコピーしない。
6. 一般知識とWeb検索をオフにする。
7. `instructions.md` の本文だけをInstructionsへ設定する。
8. 保存・公開後、`acceptance-tests.md` の質問を新しい会話で実行する。

新規Botの作成、SharePoint接続、Knowledge登録、公開、実会話の確認はCopilot Studio UIで行います。このリポジトリには環境固有のURL、GUID、接続情報を保存しません。

## ローカル検証

```powershell
node work/revic-agent-new/validate.mjs
```
