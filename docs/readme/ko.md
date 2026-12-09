# Baitmark

[English](../../README.md) · **한국어** · [简体中文](zh-CN.md) · [Español](es.md) · [Русский](ru.md) · [日本語](ja.md)

<a href="https://www.npmjs.com/package/steem-baitmark"><picture><source type="image/svg+xml" srcset="../assets/npm-version.svg"><img src="../assets/npm-package.png" alt="npm에서 다운로드 (v0.1.1)" width="112" height="24"></picture></a> · [오탐·오차단 신고](https://github.com/tiger-dreams/steem-baitmark/issues/new)

정상 링크가 차단됐다면 GitHub 이슈에 이유와 SHA-256 지문(알고 있다면)을 남겨주세요. 클릭 가능한 의심 링크, 개인 키, 개인정보는 올리지 마세요.

Baitmark는 Steem 공개 댓글에서 발견된 암호화폐 피싱 URL을 검토하고, **정확한 URL 단위의 SHA-256 지문**을 버전별로 관리합니다. Steem은 조사 출처이며, 탐지 대상을 STEEM이나 Steemit 사칭으로 한정하지 않습니다. Steem, Steemit 또는 [PhishDestroy](https://github.com/phishdestroy/destroylist)의 공식 목록이 아닙니다.

## 데이터 사용

| 파일 | 용도 |
| --- | --- |
| [comment-reviewed-url-sha256.txt](../../data/comment-reviewed-url-sha256.txt) | 확인된 URL 지문. 한 줄에 하나씩 정렬한 소문자 SHA-256 값입니다. |
| [reviews.json](../../data/reviews.json) | 지문, 검토 날짜, 상태, 판정 사유. 의심 또는 제외 상태는 확인 목록에 포함되지 않습니다. |
| [manifest.json](../../data/manifest.json) | 패키지 버전, 항목 수, 파일 체크섬. 체크섬은 서명이 아닙니다. |
| [조사 기록](../coverage.md) | 이전 표본 조사의 범위와 건수. 실시간 스캔 현황이 아닙니다. |

```sh
npm install steem-baitmark
```

npm에는 검토된 데이터, 매니페스트, README와 패키지 정보가 들어갑니다. 스캐너, 후보 보고서, 실행 코드, 의존성은 없습니다. 지문은 **정규화된 URL 하나**에만 대응합니다. 도메인 전체나 작성자 계정에는 적용하지 않으며, 목록에 없다고 안전한 것은 아닙니다.

HTTP(S) URL에서 스킴과 ASCII 호스트를 소문자로 바꾸고, 호스트 끝의 점과 기본 포트(HTTP 80, HTTPS 443), 프래그먼트를 제거합니다. 경로가 없으면 `/`를 사용합니다. 인코딩된 경로와 쿼리는 빈 쿼리 구분자까지 그대로 둡니다. 정규화한 문자열의 UTF-8 바이트를 SHA-256으로 해시하고 소문자 16진수 값으로 비교하세요. 모호한 URL의 제외 기준은 [정규화 테스트](../../tests/test_catalog.py)를 참고하세요.

## 정기 스캔과 검토

공개 SteemWorld SDS 인덱스로 확정된 Steem 블록을 순서대로 읽고, 블록 정보와 현재 댓글 본문은 지정된 공개 Steem RPC에서 조회합니다. 원글의 작성·수정 기록은 집계만 합니다. 피싱 검사는 댓글과 대댓글을 깊이 제한 없이 대상으로 합니다. 오래된 글에 새로 달린 댓글과 수정된 댓글도 포함합니다. 수정 내용이 패치 형식이면 추가된 부분과 주변 문맥을 확인하고, Steem에서 현재 댓글 본문 조회도 시도합니다. 조각만으로는 문맥이나 링크 전체를 파악하지 못할 수 있습니다. 이미 지워졌거나 다시 수정됐다면 당시 본문을 정확히 재현하지 못할 수 있습니다. 공개 체인 데이터만 읽고 댓글 속 링크를 열거나 접속하지 않습니다.

Python 3.9 이상이 필요하며 표준 라이브러리만 사용합니다.

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/block_scan.py --out "$review_dir/first.json"
# 다음 실행에서 BLOCK을 성공한 보고서의 last_scanned_block 값으로 바꿉니다.
python3 tools/block_scan.py --after BLOCK --out "$review_dir/next.json"
```

`--after`를 생략하면 직전 24시간의 확정 블록부터 시작합니다. `--through BLOCK`으로 마지막 확정 블록을 지정할 수 있습니다. 한 번에 읽는 범위에는 상한이 있으므로 밀린 구간은 성공한 보고서의 `last_scanned_block`부터 이어 읽습니다. 보고서는 저장소 밖에 두고, 빠진 구간 없이 수집한 보고서를 처리한 뒤에만 확인 지점을 저장하세요. 조회에 실패하면 이전 지점부터 재시도합니다. 기존 `tools/catalog.py scan`은 최신 피드 표본용으로 남겨 두었습니다.

의심 후보는 피싱 확정이 아닙니다. 가짜 에어드롭, 지갑 연결이나 비밀번호 입력 유도, 표시 주소와 실제 목적지 불일치는 검토 신호입니다. 단축 링크, 공유 호스팅, 이름 유사성, 작성자 평판만으로는 차단하지 않습니다. 신뢰할 수 있는 근거로 확인한 지문만 목록에 넣고, 오탐이나 폐기 항목은 `removed`로 표시합니다. 스캔 결과는 자동 발행·차단하지 않습니다. 인식하지 못하는 URL 형식, 가져올 수 없는 본문, 링크 목적지에서 벌어지는 동작은 검사할 수 없습니다.

## 패키지 관리

검토가 끝난 항목만 `data/reviews.json`에 반영하고 목록을 재생성·검증합니다.

```sh
python3 tools/catalog.py export
python3 tools/catalog.py export --check
python3 tools/npm_bundle.py --write
python3 -m unittest discover -s tests
npm pack --dry-run --ignore-scripts
```

검토 완료 데이터가 바뀌었을 때만 발행합니다. 매니페스트 생성 전에 패키지 버전을 올리고, 검토한 커밋을 병합한 뒤 `npm-v<버전>` 태그를 푸시하세요. [발행 워크플로](../../.github/workflows/publish-npm.yml)를 수동으로 실행하면 검증만 합니다. 장기 npm 토큰 없이 [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/)을 사용합니다. npm 0.1.1은 연결 확인을 위한 한 번의 예외였으며 0.1.0과 동일한 지문 두 건을 담았습니다.

Baitmark 자체 스캐너·문서·검토한 지문 목록에는 [MIT 라이선스](../../LICENSE)를 적용합니다. npm의 라이선스 표시는 다음 데이터 배포에 반영됩니다.
