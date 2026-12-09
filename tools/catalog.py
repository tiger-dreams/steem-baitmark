"""Read-only sampling and verified exact-URL hash export for Steem comments."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
RPC = "https://api.steemit.com"
ALLOWED = {"condenser_api.get_discussions_by_created", "condenser_api.get_content_replies"}
CANONICAL_HOSTS = {"steemit.com", "www.steemit.com", "steemitkorea.com", "www.steemitkorea.com"}
HEX = re.compile(r"[a-f0-9]{64}\Z")
CODE = re.compile(r"```[\s\S]*?(?:```|\Z)|`[^`\n]*`")
MARKDOWN = re.compile(r'(?<!!)\[([^\]\n]{1,1000})\]\(\s*<?(https?://[^\s)>]+)>?', re.I)
ANCHOR = re.compile(r'<a\b[^>]*?\shref\s*=\s*(["\'])(.*?)\1[^>]*>(.*?)</a\s*>', re.I | re.S)
LURE = re.compile(
    r'\b(claim|collect|redeem|receive|get|unlock)\b.{0,60}\b(reward|bonus|airdrop|steem|tokens?)\b|'
    r'\b(verify|validate|recover)\b.{0,48}\b(account|wallet|key|identity)\b|'
    r'(?:보상|보너스|에어드랍).{0,14}(?:받기|수령|청구)|(?:계정|지갑|키).{0,12}(?:인증|확인|복구)',
    re.I,
)


WALLET_PROMPT = re.compile(
    r'\b(?:connect|reconnect|sync|verify|validate|unlock|restore|recover)\b.{0,28}\bwallet\b|'
    r'\b(?:enter|submit|provide|share|reveal|confirm)\b.{0,32}\b(?:seed phrase|recovery phrase|private key)\b|'
    r'\bsign\b.{0,46}\b(?:wallet|transaction|message|approval)\b|'
    r'지갑.{0,16}(?:연결|연동|인증|확인|복구|서명)|(?:복구\s*문구|시드\s*문구|개인\s*키).{0,14}(?:입력|제출|공유)',
    re.I,
)
CRYPTO_OFFER = re.compile(
    r'\b(?:air\s*drop|token giveaway|crypto giveaway)\b|'
    r'\b(?:bitcoin|ethereum|solana|bnb|xrp|ada|btc|eth|sol|usdt|usdc|crypto)\b.{0,28}\b(?:giveaway|bonus|reward|presale)\b|'
    r'\b(?:claim|redeem|collect|receive|get)\s+(?:up\s+to\s+)?\d+(?:[.,]\d+)?\s+\$?(?-i:[A-Z][A-Z0-9]{1,9})\b|'
    r'\b(?:send|deposit|transfer)\b.{0,45}\b(?:receive|get|earn|return)\b.{0,24}\b(?:double|triple|[\d.]+x)\b|'
    r'에어\s*드[랍롭]|(?:코인|토큰|암호화폐).{0,16}(?:무료\s*지급|증정|보너스)|'
    r'(?:송금|입금|보내면).{0,30}(?:두\s*배|[2-9]\s*배)',
    re.I,
)
CALL_TO_ACTION = re.compile(
    r'(?:click here|here|open|claim now|get started|continue|지금 받기|여기(?:\s*클릭)?|바로가기)[.!…]?',
    re.I,
)
EDUCATIONAL_LABEL = re.compile(
    r"^(?:how to\b|guide to\b|docs\b|documentation\b|never\b|do not\b|don't\b|가이드\b|주의\b)", re.I
)

def crypto_signals(label, prior_text):
    if EDUCATIONAL_LABEL.match(label):
        return set()
    # Only short action captions inherit context, and only from the same line.
    text = prior_text + " " + label if CALL_TO_ACTION.fullmatch(label) else label
    signals = set()
    if WALLET_PROMPT.search(text):
        signals.add("wallet-or-secret-prompt")
    if CRYPTO_OFFER.search(text):
        signals.add("crypto-offer")
    return signals

def canonical(raw):
    """Keep the encoded path/query; omit fragments and reject ambiguous URLs."""
    if not raw or re.search(r"[\\\s\x00-\x1f\x7f]", raw):
        return None
    try:
        u = urlsplit(raw)
        host = (u.hostname or "").strip(".").lower()
        if (u.scheme not in {"http", "https"} or not host or u.username is not None
                or not re.fullmatch(r"[a-z0-9][a-z0-9.\-]*", host)
                or ".." in host or not re.fullmatch(r"[!-~]*", (u.path + u.query))
                or re.search(r"%(?![0-9a-fA-F]{2})", u.path + u.query)
                or re.search(r'[<>"`{}|^]', u.path + u.query)):
            return None
        port = u.port
        suffix = f":{port}" if port is not None and port != {"https":443,"http":80}[u.scheme] else ""
        query = ("?" + u.query) if "?" in raw.split("#", 1)[0] else ""
        return f"{u.scheme}://{host}{suffix}{u.path or '/'}{query}"
    except ValueError:
        return None

def candidates(body, confirmed):
    """Return digest and signals, never actual destinations or raw text."""
    body = CODE.sub("", body[:100_000])
    links = [(m[1], m[2], m.start()) for m in MARKDOWN.finditer(body)]
    links += [(re.sub(r"<[^>]+>", "", m[3]), m[2], m.start()) for m in ANCHOR.finditer(body)]
    found = {}
    for label, raw, offset in links[:250]:
        key = canonical(html.unescape(raw))
        if not key:
            continue
        digest = hashlib.sha256(key.encode()).hexdigest()
        host = urlsplit(key).hostname
        label = html.unescape(label).strip()
        display = canonical(label)
        signals = set()
        if digest in confirmed:
            signals.add("already-reviewed")
        if display and urlsplit(display).hostname != host:
            signals.add("different-displayed-host")
        if host not in CANONICAL_HOSTS:
            if LURE.search(label) and not EDUCATIONAL_LABEL.match(label):
                signals.add("reward-or-account-prompt")
            start = max(offset - 180, body.rfind("\n", 0, offset) + 1, 0)
            prior = body[start:offset]
            signals.update(crypto_signals(label, html.unescape(prior)))
        if signals:
            found.setdefault(digest, set()).update(signals)
    return sorted(found.items())

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def rpc(method, params):
    if method not in ALLOWED:
        raise ValueError("RPC operation not allowed")
    request = Request(RPC, data=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(),
                      headers={"Content-Type":"application/json","User-Agent":"steem-baitmark/0.2"})
    with build_opener(NoRedirect()).open(request, timeout=10) as response:
        raw=response.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("RPC response too large")
    result=json.loads(raw).get("result")
    if not isinstance(result, list):
        raise ValueError("invalid RPC response")
    return result

def scan(call, tags, limit, confirmed):
    roots={}
    failed_feeds = 0
    for tag in tags:
        try:
            for post in call("condenser_api.get_discussions_by_created", [{"tag":tag,"limit":limit,"truncate_body":1}]):
                if isinstance(post, dict) and post.get("author") and post.get("permlink"):
                    roots[(post["author"],post["permlink"])]=post
        except (ValueError, OSError):
            failed_feeds += 1
    def replies(root):
        if not root.get("children"):
            return [], False
        try:
            return call("condenser_api.get_content_replies", [root["author"],root["permlink"]])[:500], False
        except (ValueError, OSError):
            return [], True
    active = [post for post in roots.values() if root_count(post)]
    report = {"requested_feed_count":len(tags), "failed_feeds":failed_feeds,
              "root_posts":len(roots), "replied_threads_checked":0, "failed_threads":0, "comments":0}
    found={}
    seen=set()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for comments, failed in pool.map(replies, active):
            report["failed_threads"] += int(failed)
            report["replied_threads_checked"] += int(not failed)
            for item in comments:
                if not isinstance(item,dict) or not isinstance(item.get("body"),str):
                    continue
                ref=(item.get("author"),item.get("permlink"))
                if not all(isinstance(s,str) and 0<len(s)<=260 for s in ref) or ref in seen:
                    continue
                seen.add(ref)
                for fingerprint, signals in candidates(item["body"], confirmed):
                    hit=found.setdefault(fingerprint, {"signals":set(), "public_comment_refs":[]})
                    hit["signals"].update(signals)
                    hit["public_comment_refs"].append({"author":ref[0],"permlink":ref[1]})
    report["comments"]=len(seen)
    report["candidates"]=[{"sha256":d,"signals":sorted(v["signals"]),
                           "occurrences":len(v["public_comment_refs"]),
                           "public_comment_refs":v["public_comment_refs"][:5]} for d,v in sorted(found.items())]
    return report

def root_count(post):
    children = post.get("children")
    return isinstance(children, int) and children > 0

def build(data):
    if data.get("schema") != 1 or not isinstance(data.get("entries"), list):
        raise ValueError("unknown review schema")
    seen=set()
    confirmed=[]
    for row in data["entries"]:
        if set(row) != {"sha256","status","reviewed_on","reason"}:
            raise ValueError("unrecognized review fields")
        key=row["sha256"]
        if (not HEX.fullmatch(key) or key in seen or row["status"] not in {"suspected","confirmed","removed"}
                or row["reason"] not in {"incident-review","trusted-source-corroboration","false-positive","retired"}):
            raise ValueError("invalid or duplicate review entry")
        date.fromisoformat(row["reviewed_on"])
        seen.add(key)
        if row["status"]=="confirmed":
            if row["reason"] not in {"incident-review","trusted-source-corroboration"}:
                raise ValueError("confirmed entries need a review reason")
            confirmed.append(key)
    return "".join(x+"\n" for x in sorted(confirmed))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd", required=True)
    export=sub.add_parser("export")
    export.add_argument("--check", action="store_true")
    sample=sub.add_parser("scan")
    sample.add_argument("--limit", type=int, default=60, choices=range(1,101), metavar="1..100")
    sample.add_argument("--out", type=Path, required=True, help="new private report file outside this repository")
    args=parser.parse_args()
    bundle=ROOT/"data/comment-reviewed-url-sha256.txt"
    compiled=build(json.loads((ROOT/"data/reviews.json").read_text()))
    if args.cmd=="export":
        if args.check:
            if bundle.read_text()!=compiled:
                parser.error("generated bundle is out of date")
        else:
            bundle.write_text(compiled)
        return
    out=args.out.resolve()
    if out.is_relative_to(ROOT) or out.exists():
        parser.error("report must be a new path outside this repository")
    report=scan(rpc, ["","kr"], args.limit, set(compiled.splitlines()))
    report["checked_utc"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    with os.fdopen(os.open(out, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600),"w") as fp:
        json.dump(report, fp, indent=2)
    summary={k:v for k,v in report.items() if k!="candidates"}
    summary["candidate_links"]=len(report["candidates"])
    summary["unreviewed_links"]=sum("already-reviewed" not in c["signals"] for c in report["candidates"])
    print(json.dumps(summary))
    if summary["failed_feeds"] == summary["requested_feed_count"]:
        parser.exit(1,"Steem RPC sampling unavailable\n")

if __name__=="__main__":
    main()
