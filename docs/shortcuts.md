# スクショ AI 質問 — iOS 27 ショートカット配布ガイド

対象: iOS 27.2.1 の iPhone。5 本のショートカットは `scripts/build-shortcuts.py` で自動生成し、Shortcuty Sign で公開署名したうえで、配布ページから追加します。

配布ページは [https://masamasamasato.github.io/screenshot-ai-shortcut/](https://masamasamasato.github.io/screenshot-ai-shortcut/) です。メインボタンは、登録済みの iCloud リンクがあればそれを開き、なければ署名済み `.shortcut` ファイルを開きます。

## 確定した使い方

- 普段は **固定した AI 1 本** を背面タップで即起動する。変えたいときだけ、配布ページで別 AI のショートカットを追加し、背面タップの割り当てを切り替える。
- 起動すると今の画面を自動で撮影する。
- 質問はメニューで `要約して` / `翻訳して` / `わかりやすく解説して` / `自由に入力する` から選ぶ。
- 選んだ質問文はクリップボードへコピーされる。通知のあと共有シートが開くので、撮ったスクショを対象 AI へ渡し、質問を貼り付けて送信する。
- API キーは使わない。個人情報や特定アカウント情報も含めない。

未導入エラーを避けるため、AI ごとに専用ショートカットを 5 本用意します。1 本のショートカットの中で AI を毎回選ぶ構成にはしません。

| ショートカット名 | ファイル | 回答の見え方 | アプリの事前導入 |
| :--- | :--- | :--- | :--- |
| スクショでAppleに質問 | `site/shortcuts/screenshot-ai-apple.shortcut` | 共有先で確認 | 不要 |
| スクショでChatGPTに質問 | `site/shortcuts/screenshot-ai-chatgpt.shortcut` | ChatGPT アプリで確認 | 任意 |
| スクショでClaudeに質問 | `site/shortcuts/screenshot-ai-claude.shortcut` | Claude アプリで確認 | 必要 |
| スクショでGeminiに質問 | `site/shortcuts/screenshot-ai-gemini.shortcut` | Gemini アプリで確認 | 必要 |
| スクショでGrokに質問 | `site/shortcuts/screenshot-ai-grok.shortcut` | Grok アプリで確認 | 必要 |

5 本とも、iOS 標準アクションだけで組み立てています。流れは共通で、通知文の AI 名だけが違います。

## 自動生成と署名

リポジトリのルートで次を実行します。

```bash
python3 scripts/build-shortcuts.py
```

スクリプトは次を行います。

1. 5 本の unsigned binary plist を一時ディレクトリへ書き出す。
2. `curl -sS -A "cherri/1.0" -F "shortcut=@<unsigned>" https://sign.shortcuty.app/sign -o <signed>` で公開署名する。
3. 署名後ファイルの先頭 4 バイトが `AEA1` で、サイズが数 KB〜数十 KB であることを確認する。
4. 署名済みファイルだけを `site/shortcuts/` へ保存する。

使う標準アクションは次のとおりです。

1. `is.workflow.actions.takescreenshot` で撮影し、`is.workflow.actions.setvariable` で変数 `Screenshot` に保存する。
2. `is.workflow.actions.choosefrommenu` で質問を選ぶ。`WFControlFlowMode` は開始 `0`、各項目 `1`、終了 `2`。同じ `GroupingIdentifier` でつなぐ。
   - `要約して` → `この画面の内容を3行で要約してください。`
   - `翻訳して` → `この画面の内容を自然な日本語に翻訳してください。`
   - `わかりやすく解説して` → `この画面の内容を初心者にもわかりやすく解説してください。`
   - `自由に入力する` → `is.workflow.actions.ask`（入力タイプ `Text`）
3. 選んだ質問テキストを `is.workflow.actions.setclipboard` でコピーする。
4. `is.workflow.actions.notification` で「質問をコピーしました。次の画面で貼り付けて送信してください（AI名）」と案内する。
5. `is.workflow.actions.getvariable` で `Screenshot` を取り出し、`is.workflow.actions.share` で共有シートへ渡す。

## 配布前の準備

1. iPhone を iOS 27.2.1 にする。
2. Claude / Gemini / Grok 用を使う場合は、それぞれの公式アプリを入れてサインインする。
   - [Claude](https://apps.apple.com/jp/app/claude-by-anthropic/id6473753684)
   - [Gemini](https://apps.apple.com/jp/app/google-gemini/id6477489729)
   - [Grok](https://apps.apple.com/jp/app/grok/id6670324846)
3. ChatGPT を使う場合は、必要なら [ChatGPT](https://apps.apple.com/jp/app/chatgpt/id6448311069) を入れる。
4. 初回実行で「スクリーンショットを撮る」の許可が出たら許可する。

## shortcuts.json

`site/shortcuts.json` では、各 AI に次を持たせます。

```json
{
  "id": "claude",
  "name": "Claude",
  "icloudUrl": "",
  "shortcutFile": "./shortcuts/screenshot-ai-claude.shortcut",
  "appStoreUrl": "https://apps.apple.com/jp/app/claude-by-anthropic/id6473753684",
  "requiresApp": true
}
```

- `icloudUrl` が入っているときは、そのリンクを優先する。
- `icloudUrl` が空で `shortcutFile` があるときは、署名済み `.shortcut` を開く。
- どちらも空のときだけ、「iCloud リンク未登録です（作成ガイドへ）」と案内する。
- `requiresApp` が `true` の AI だけ、App Store への 1 行リンクを出す。Apple と ChatGPT は `false` のままにする。
- 保存して `main` にマージすると、GitHub Pages が自動で更新される。

iCloud リンクを使う場合の取得手順は次のとおりです。

1. 「ショートカット」アプリで、対象のショートカットを開かずに長押しする。または詳細画面の共有ボタンを使う。
2. 「共有」から「iCloud リンクをコピー」を選ぶ。見当たらない場合は「リンクをコピー」を試す。
3. リンクは `https://www.icloud.com/shortcuts/` で始まる文字列です。
4. 自分以外の iPhone でも開けるか、Safari で一度確認する。

## 配布後の背面タップ設定

利用者向けの最短手順です。配布ページの折りたたみにも同じ内容を載せています。

1. 配布ページで使う AI を選ぶ。
2. 「（AI 名）用ショートカットを追加」をタップし、ショートカットを追加する。
3. 「設定」＞「アクセシビリティ」＞「タッチ」＞「背面タップ」＞「ダブルタップ」を開く。
4. 追加したショートカットを選ぶ。
5. 以降は背面を 2 回タップして起動する。

別の AI に変えるときは、配布ページで別 AI を選んで追加し、背面タップの割り当てを切り替えるだけです。

## うまくいかないとき

- ショートカットを追加できない: 配布ファイルが署名済み（先頭 `AEA1`）か、Safari で `.shortcut` を直接開けるかを確認する。
- スクショにショートカット画面が写る: 実行前に、質問したいアプリの画面へ戻ってから背面タップする。
- 共有シートに対象 AI が出ない: 対象アプリを入れ直し、共有シートの候補を編集して表示対象に加える。
- 質問が貼れない: 通知のあと、AI アプリの入力欄でペーストする。クリップボードの許可が出たら許可する。
- iCloud リンクが開けない: リンクを取り直し、`shortcuts.json` の URL に余分な空白や改行が入っていないか確認する。
