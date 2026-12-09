# Baitmark

Baitmark는 스팀잇의 공개 댓글에서 암호화폐 피싱을 찾고, 검토를 마친 링크를 정확한 URL 단위로 버전 관리하는 독립 프로젝트입니다. Steem은 조사 출처이며, 탐지 대상을 STEEM이나 Steemit 사칭으로 한정하지 않습니다. Steem, Steemit 또는 PhishDestroy의 공식 목록이 아닙니다.

## 데이터

| 파일 | 용도 |
| --- | --- |
| [comment-reviewed-url-sha256.txt](data/comment-reviewed-url-sha256.txt) | 차단 판단에 사용할 수 있는 검토 완료 URL의 SHA-256 지문. 한 줄에 하나씩 정렬한 앱 탑재용 목록입니다. |
| [reviews.json](data/reviews.json) | 지문, 검토 날짜, 상태, 검토 사유 분류. 의심 또는 제외 상태는 차단용 파일에 나오지 않습니다. |
| [샘플 조사 기록](docs/coverage.md) | 조사 범위와 새로 발견한 후보 수. 후보의 원문, 계정명, 링크는 공개하지 않습니다. |

첫 목록은 글릿에서 이미 검토한 **정확한 URL 2건**으로 시작합니다. 도메인 전체나 같은 계정이 쓴 다른 댓글을 차단하지 않습니다. 이 목록에 없다고 해서 안전하다는 뜻도 아닙니다.

### 앱에서 비교하는 법

HTTP(S) URL의 스킴·ASCII 호스트를 소문자로 바꾸고, 호스트 끝의 점과 기본 포트(HTTP 80, HTTPS 443), 프래그먼트를 제거합니다. 경로가 없으면 `/`를 사용하고, 퍼센트 인코딩된 경로와 쿼리는 그대로 둡니다. 정규화한 문자열의 UTF-8 바이트를 SHA-256으로 해시해 소문자 16진수로 비교합니다. [예제 및 검증](tests/test_catalog.py)을 참고하세요.

## 앱 릴리즈마다 갱신

1. 최신 공개 글의 댓글을 표본 조사합니다. [Steem 공식 읽기 API](https://developers.steem.io/apidefinitions/condenser-api)만 사용합니다. 게시글 본문은 분석하지 않으며, 댓글 안의 링크는 열거나 리디렉션을 따라가지 않습니다. GitHub나 앱이 상시로 글·댓글을 감시하지 않습니다.
2. 후보는 로컬 보고서에서 확인합니다. 주소 불일치, 가짜 에어드롭·무료 코인·송금 배수 보상, 지갑 연결·서명·복구 문구 입력 유도 등은 검토 후보를 고르는 신호입니다. 마크다운·HTML과 생 링크를 확인하고, 링크 주변에서 보안 경고와 비밀번호 변경 유도 또는 잔액과 공식 명의 문구가 함께 나오는지 봅니다. Steemit 유사 주소 또는 단축 링크도 별도 신호로 기록하지만, 단축 서비스나 공유 호스팅 도메인 자체를 차단하지 않습니다. 코인 이름이 나오거나 이런 표현이 보인다는 이유만으로 차단하지 않습니다. 이미 신고되어 검토된 동일 URL이나 신뢰할 수 있는 근거로 확인한 URL만 차단 목록에 넣습니다. 게시자 계정이나 평판은 차단 기준이 아닙니다. 정당한 링크이거나 오탐이면 `removed`로 표시하고 목록에서 즉시 제외합니다.
3. 목록을 생성하고 테스트합니다. 변경과 조사 범위를 기록하고 새 태그를 붙입니다. 앱에는 고정된 태그의 지문 파일과 SHA-256을 검토한 뒤 복사합니다. 검토되지 않은 후보가 자동으로 앱에 들어가지 않습니다.

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/catalog.py scan --limit 80 --out "$review_dir/review-local.json"
# 검토가 끝난 항목만 data/reviews.json에 반영합니다.
python3 tools/catalog.py export
python3 tools/catalog.py export --check
```

Python 3.9+ 표준 라이브러리만 사용합니다. 조사 범위는 최신 전체 및 `kr` 피드의 루트 글(중복 제거)과 해당 글의 첫 단계 답글입니다. 답글 속 답글, 다른 기간, 링크가 없는 스팸, 스캐너가 파싱하지 못한 표기, 페이지의 실제 동작은 이 표본 조사에 포함되지 않습니다.

### 수정·제외 요청

[Issues](../../issues)에 지문과 수정 이유만 남겨 주세요. 클릭 가능한 의심 링크, 댓글 원문, 개인 정보, 계정 키 또는 토큰은 올리지 마세요. 공개 후보 목록이나 원본 증거를 올려 달라는 요청은 받지 않습니다.

설계 참고: [PhishDestroy](https://github.com/phishdestroy/destroylist). 이 저장소의 초기 데이터는 자체 검토 항목이며 PhishDestroy 목록을 복제하지 않았습니다.

---

**Baitmark** publishes independently reviewed, versioned **exact-URL fingerprints** for crypto phishing links observed in Steem comments. Steem is the source, not a limit on which coins or wallets can be targeted. The first snapshot has two reviewed entries. The sampler reads public Steem RPC directly, never opens comment link destinations, and writes candidate results outside the repo for manual review. It is not a comprehensive safety verdict. For a correction, file an issue with the digest and a short explanation, without posting live links or private data.

## npm 배포 (데이터 전용)

npm 배포본에는 검토된 SHA-256 지문 파일과 버전·항목 수·체크섬을 담은 매니페스트만 포함합니다. 스캔 도구나 후보 데이터, 실행 코드, 의존성은 넣지 않습니다. 매니페스트 체크섬은 파일 동일성 확인용이며 서명이 아닙니다. iOS와 Android가 원격 데이터를 검증하는 서명 피드는 별도입니다.

- 로컬 확인: `python3 tools/npm_bundle.py`, `python3 -m unittest discover -s tests`, `npm pack --dry-run --ignore-scripts`.
- 최초 설정: npm 소유자 계정에서 첫 패키지 버전을 발행한 뒤 [Trusted Publishing](https://docs.npmjs.com/trusted-publishers/)에 GitHub 소유자 `tiger-dreams`, 리포 `steem-baitmark`, 워크플로 `publish-npm.yml`을 지정하고 직접 발행을 허용합니다. npm 장기 토큰은 저장하지 않습니다.
- 첫 버전을 직접 발행한 커밋에는 발행 트리거와 구분되는 `npm-baseline-v0.1.0` 태그를 붙입니다. 다음 자동 버전이 같은 데이터를 재발행하지 않는지 비교하는 기준입니다.
- 다음 발행: 검토 완료 데이터가 바뀌면 내보내기 파일과 패키지 버전을 갱신하고 `python3 tools/npm_bundle.py --write`를 실행합니다. 검토한 커밋을 main에 반영한 뒤 `npm-v<버전>` 태그를 푸시하면 발행됩니다. GitHub Actions 화면의 수동 실행은 **검증만** 합니다.

0.1.1은 npm Trusted Publishing을 검증하기 위한 최초 자동 발행입니다. 검토된 URL 지문은 0.1.0과 같습니다. 이후 버전부터는 검토된 목록이 바뀔 때만 발행합니다.
