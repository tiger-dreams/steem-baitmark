# Baitmark

[English](../../README.md) · [한국어](ko.md) · **简体中文** · [Español](es.md) · [Русский](ru.md) · [日本語](ja.md)

<a href="https://www.npmjs.com/package/steem-baitmark"><picture><source type="image/svg+xml" srcset="../assets/npm-version.svg"><img src="../assets/npm-package.png" alt="在 npm 下载 (v0.1.1)" width="112" height="24"></picture></a> · [报告误判或误拦截](https://github.com/tiger-dreams/steem-baitmark/issues/new)

如果正常链接被拦截，请提交 GitHub Issue，说明原因，并附上 SHA-256 指纹（如有）。请勿发布可点击的可疑链接、私钥或个人信息。

Baitmark 收集在 Steem 公开评论中发现的加密货币钓鱼链接，对其进行审核，并按版本维护**精确到单个 URL 的 SHA-256 指纹列表**。Steem 是数据来源；钓鱼目标可以是任何币种、钱包或服务。本项目不是 Steem、Steemit 或 [PhishDestroy](https://github.com/phishdestroy/destroylist) 的官方名单。

## 使用数据

| 文件 | 用途 |
| --- | --- |
| [comment-reviewed-url-sha256.txt](../../data/comment-reviewed-url-sha256.txt) | 已确认的 URL 指纹，排序后每行一个，使用小写十六进制。 |
| [reviews.json](../../data/reviews.json) | 指纹、审核日期、状态与原因代码。存疑和已移除的条目不进入确认列表。 |
| [manifest.json](../../data/manifest.json) | 软件包版本、条目数量和数据校验和。校验和不是数字签名。 |
| [覆盖范围记录](../coverage.md) | 历史抽样范围与统计数字，不代表实时覆盖情况。 |

```sh
npm install steem-baitmark
```

npm 软件包只提供已审核数据、清单、README 和软件包元数据，不包含扫描器、候选报告、可执行代码或依赖。每个指纹仅匹配**一个规范化后的 URL**，不适用于整个域名或发帖账号。未命中不代表链接安全。

比对 HTTP(S) URL 时，将协议和 ASCII 主机名转为小写，去掉主机名末尾的点、默认端口（HTTP 80、HTTPS 443）和片段标识；没有路径时使用 `/`。保留路径与查询的原始编码，包括仅有 `?` 的空查询。对规范化字符串的 UTF-8 字节计算 SHA-256，再比较小写十六进制指纹。存在歧义的 URL 按[规范化测试](../../tests/test_catalog.py)的规则排除。

## 扫描和审核

扫描器通过公开的 SteemWorld SDS 索引按顺序读取已最终确认的 Steem 区块，并通过预设的公开 Steem RPC 节点获取区块信息和当前评论。主帖写入仅计数，不检测正文中的钓鱼内容；任意层级的评论写入都参与检测，包括旧帖下的新评论及评论编辑。对于以补丁形式保存的编辑，扫描器检查其中的新增内容及上下文片段，并尝试从 Steem 获取当前评论。片段可能缺少上下文，也可能只包含链接的一部分。若内容已删除或再次编辑，不能据此还原当时的准确文本。扫描器只读取公开链数据，不打开或解析评论链接的目标地址。

需要 Python 3.9 或以上版本，仅使用标准库。

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/block_scan.py --out "$review_dir/first.json"
# 再次运行时，用成功报告中的 last_scanned_block 替换 BLOCK。
python3 tools/block_scan.py --after BLOCK --out "$review_dir/next.json"
```

首次运行未指定 `--after` 时，从此前 24 小时的已确认区块开始。可用 `--through BLOCK` 指定已确认的结束区块。单次扫描有范围上限；尚未追上链进度时，从成功报告的 `last_scanned_block` 继续。报告应保存在仓库之外，且只有在处理完范围连续的成功报告后才能更新检查点。区块范围读取失败时，从上次检查点重试，不跳过缺失区块。旧命令 `tools/catalog.py scan` 仍可用于近期动态抽样，但不能提供按区块的覆盖。

候选结果**不等于已确认的钓鱼链接**。虚假空投、诱导连接钱包或输入密码、显示地址与实际地址不符，都可作为审核线索。短链接、共享主机、近似名称及账号声誉不能单独作为依据。只有经可靠证据确认的指纹才进入列表，误报或废弃条目标记为 `removed`。扫描不会自动发布或拦截任何内容。无法识别的 URL 格式、无法获取的正文和链接打开后的实际行为不在扫描范围内。

## 维护软件包

审核后更新 `data/reviews.json`，重新生成确认列表并验证软件包：

```sh
python3 tools/catalog.py export
python3 tools/catalog.py export --check
python3 tools/npm_bundle.py --write
python3 -m unittest discover -s tests
npm pack --dry-run --ignore-scripts
```

仅在已审核数据发生变化时发布。生成清单前更新版本号，合并已审核的提交后再推送 `npm-v<版本>` 标签。手动运行[发布工作流](../../.github/workflows/publish-npm.yml)只会执行验证。项目使用 [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/)，不存储长期 npm 令牌。npm 0.1.1 仅用于验证自动发布，与 0.1.0 包含相同的两条已审核记录。

Baitmark 自行维护的扫描器、文档和已审核指纹列表采用 [MIT 许可证](../../LICENSE)。npm 上的许可信息将在下一次数据发布时更新。
