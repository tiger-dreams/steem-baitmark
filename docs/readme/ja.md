# Baitmark

[English](../../README.md) · [한국어](ko.md) · [简体中文](zh-CN.md) · [Español](es.md) · [Русский](ru.md) · **日本語**

<a href="https://www.npmjs.com/package/steem-baitmark"><picture><source type="image/svg+xml" srcset="../assets/npm-version.svg"><img src="../assets/npm-package.png" alt="npm からダウンロード (v0.1.1)" width="112" height="24"></picture></a> · [誤検知・誤ブロックを報告](https://github.com/tiger-dreams/steem-baitmark/issues/new)

正常なリンクがブロックされた場合は、GitHub の Issue に理由と、分かる場合は SHA-256 フィンガープリントを記載してください。クリックできる不審なリンク、秘密鍵、個人情報は投稿しないでください。

Baitmark は、Steem の公開コメントで見つかった暗号資産フィッシングのリンクを審査し、**URL 単位の SHA-256 フィンガープリント**をバージョン管理するプロジェクトです。Steem は調査元であり、標的となる通貨やウォレット、サービスは限定しません。Steem、Steemit、[PhishDestroy](https://github.com/phishdestroy/destroylist) の公式リストではありません。

## データの利用

| ファイル | 内容 |
| --- | --- |
| [comment-reviewed-url-sha256.txt](../../data/comment-reviewed-url-sha256.txt) | 確認済みのフィンガープリントをソートした一覧。小文字の 16 進数で 1 行につき 1 件です。 |
| [reviews.json](../../data/reviews.json) | フィンガープリント、審査日、判定状態、理由コード。疑いの段階や除外された項目は確認済みリストに入りません。 |
| [manifest.json](../../data/manifest.json) | パッケージのバージョン、件数、データのチェックサム。チェックサムは電子署名ではありません。 |
| [調査範囲の記録](../coverage.md) | 過去のサンプル調査範囲と件数。リアルタイムの状況を示すものではありません。 |

```sh
npm install steem-baitmark
```

npm パッケージには、確認済みデータ、マニフェスト、README、パッケージのメタデータが含まれます。スキャナー、候補レポート、実行コード、依存パッケージは含まれません。フィンガープリントは**正規化した URL 1 件**に対応し、同じドメイン全体や投稿者アカウントには適用されません。一覧にないことは、安全であることを意味しません。

HTTP(S) URL の照合では、スキームと ASCII ホスト名を小文字に変換し、ホスト末尾のドット、既定のポート（HTTP 80、HTTPS 443）、フラグメントを取り除きます。パスがない場合は `/` を使います。エンコードされたパスとクエリは、クエリが空の場合の `?` も含め、そのまま維持します。正規化した文字列の UTF-8 バイト列を SHA-256 でハッシュ化し、小文字の 16 進数で比較します。解釈が曖昧な URL の除外基準は[正規化テスト](../../tests/test_catalog.py)を参照してください。

## スキャンと審査

公開インデックスの SteemWorld SDS を通じて、確定済みの Steem ブロックを順に読み取ります。ブロック情報と現在のコメント本文の取得には、指定した公開 Steem RPC を使います。元の投稿への書き込みは件数だけを集計し、本文は検査しません。コメントや返信への書き込みは階層を問わず調べます。古いスレッドに付いた新しいコメントと編集も対象です。差分形式の編集では、追加された部分と前後の文脈を確認し、現在のコメント本文の取得も試みます。断片だけでは文脈やリンク全体が分からないことがあり、本文が削除されたり、さらに編集されたりした場合は当時の正確な本文も再現できません。スキャナーは公開チェーンのデータを読み取るだけで、コメント内のリンクを開いたり接続先を解決したりしません。

Python 3.9 以上が必要です。標準ライブラリのみを使用します。

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/block_scan.py --out "$review_dir/first.json"
# 次回は成功したレポートの last_scanned_block を BLOCK に指定します。
python3 tools/block_scan.py --after BLOCK --out "$review_dir/next.json"
```

`--after` を省略した初回は、直近 24 時間の確定済みブロックから始まります。`--through BLOCK` で最後に読む確定済みブロックを指定できます。1 回の読み取り範囲には上限があります。未処理の範囲が残っている場合は、成功したレポートの `last_scanned_block` から再開してください。レポートはリポジトリの外に保存し、抜けのない正常なレポートを処理した後にだけチェックポイントを更新します。範囲の取得に失敗したときは、前回のチェックポイントからやり直します。従来の `tools/catalog.py scan` は新着フィードのサンプリング用で、ブロック範囲を網羅するものではありません。

候補は**フィッシングと確認済みではありません**。偽のエアドロップ、ウォレット接続やパスワード入力の誘導、表示と実際のリンク先の違いは審査の手がかりです。短縮 URL、共有ホスティング、類似名、投稿者の評判だけで判断しません。信頼できる証拠で確認した指紋のみ登録し、誤検知や無効になった項目は `removed` とします。スキャンは自動公開や自動ブロックを行いません。未対応の URL 表記、取得できない本文、リンク先での実際の動作は調査対象外です。

## パッケージの保守

審査済みの項目を `data/reviews.json` に反映し、確認済みリストを再生成してパッケージを検証します。

```sh
python3 tools/catalog.py export
python3 tools/catalog.py export --check
python3 tools/npm_bundle.py --write
python3 -m unittest discover -s tests
npm pack --dry-run --ignore-scripts
```

審査済みデータに変更がある場合のみ公開します。マニフェストを生成する前にパッケージのバージョンを上げ、審査済みのコミットをマージして `npm-v<バージョン>` タグをプッシュします。[公開ワークフロー](../../.github/workflows/publish-npm.yml)の手動実行は検証のみです。[npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) を利用するため、長期の npm トークンを保存する必要はありません。npm 0.1.1 は自動公開を検証するための一度限りのリリースで、0.1.0 と同じ審査済みの 2 件が含まれています。

Baitmark 独自のスキャナー、文書、審査済みフィンガープリント一覧には [MIT ライセンス](../../LICENSE)を適用します。npm のライセンス表記は次回のデータリリースで更新されます。
