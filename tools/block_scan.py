"""Read-only finalized Steem block scanner. Writes a private candidate report."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import unquote
from urllib.request import Request, build_opener

from catalog import ROOT, NoRedirect, build, candidates

SDS = "https://sds.steemworld.org/blocks_api/getOpsInBlockRange"
NODES = ("https://api.steemit.com", "https://steemapi.boylikegirl.club", "https://api.steem.fans")
METHODS = {"get_dynamic_global_properties", "get_block_header", "get_content"}
RANGE = 250
BUDGET = 60_000
MAX_BODY = 24_000_000
DMP = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@\r?\n")
REF = re.compile(r"[a-z0-9][a-z0-9.-]{1,15}\Z")

def request_json(url, payload=None):
    data = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    req = Request(url, data=data, headers={"Content-Type":"application/json","User-Agent":"steem-baitmark/0.4"})
    with build_opener(NoRedirect()).open(req, timeout=24) as response:
        raw = response.read(MAX_BODY + 1)
    if len(raw) > MAX_BODY:
        raise ValueError("API response exceeds scan limit")
    return json.loads(raw)

def rpc(method, args):
    if method not in METHODS:
        raise ValueError("unsupported read method")
    for node in NODES:
        try:
            doc = request_json(node, {"jsonrpc":"2.0","id":1,"method":"condenser_api."+method,"params":args})
            if isinstance(doc, dict) and doc.get("id") == 1 and not doc.get("error") and isinstance(doc.get("result"),dict):
                return doc["result"]
        except (OSError,ValueError):
            pass
    raise OSError(f"Steem read API unavailable: {method}")

def fetch_range(start, end):
    for attempt in range(3):
        try:
            doc = request_json(f"{SDS}/{start}-{end}/0/comment")
            if not isinstance(doc,dict) or doc.get("code") != 0 or doc.get("error"):
                raise ValueError("SteemWorld reported a range error")
            rows=doc.get("result")
            if not isinstance(rows,list) or len(rows) != end-start+1:
                raise ValueError("incomplete block range")
            return rows
        except (ValueError,OSError):
            if attempt < 2:
                time.sleep(attempt + 1)
    raise OSError(f"unable to read complete blocks {start}..{end}")

def live_content(author, permlink):
    result = rpc("get_content", [author, permlink])
    if not result.get("author") and result.get("id") == 0:
        return None
    if (result.get("author"),result.get("permlink")) != (author,permlink) or not isinstance(result.get("body"),str):
        raise ValueError("current content identity does not match request")
    return result["body"]

def ts(block):
    stamp = rpc("get_block_header",[block]).get("timestamp")
    if not isinstance(stamp,str):
        raise ValueError("missing block timestamp")
    return datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)

def bootstrap(get_time, last):
    target = get_time(last)-timedelta(hours=24)
    low,high = max(1,last-28_802),last
    if get_time(low)>target:
        raise ValueError("could not establish a 24-hour start block")
    while low+1<high:
        mid=(low+high)//2
        if get_time(mid)<=target:
            low=mid
        else:
            high=mid
    return low

def ranges(after, through):
    if not 0 < after <= through or through-after > BUDGET:
        raise ValueError("invalid or oversized scan range")
    return [(start,min(start+RANGE-1,through)) for start in range(after+1,through+1,RANGE)]

def scan_blocks(fetch, get_content, after, through, confirmed, workers=6):
    report = dict(after_block=after,last_scanned_block=through,blocks=through-after,
                  root_writes=0,reply_writes=0,patch_writes=0,patch_current_unavailable=0)
    found, seen, current_cache = {},set(),{}
    def read(bounds):
        start,end=bounds
        rows=fetch(start,end)
        if not isinstance(rows,list) or len(rows)!=end-start+1:
            raise ValueError("incomplete block range")
        return rows
    chunks=ranges(after,through)
    # Contiguous waves limit public API load and how many remote bodies are in memory.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for offset in range(0,len(chunks),workers):
            for rows in pool.map(read,chunks[offset:offset+workers]):
                for ops in rows:
                    if not isinstance(ops,list):
                        raise ValueError("invalid operations in block")
                    for op in ops:
                        if not isinstance(op,list) or len(op)!=2 or op[0]!="comment" or not isinstance(op[1],dict):
                            raise ValueError("invalid comment operation")
                        item=op[1]
                        author, permlink, parent, body=(item.get(k) for k in ("author","permlink","parent_author","body"))
                        if not (isinstance(author,str) and REF.fullmatch(author)
                                and isinstance(permlink,str) and 0<len(permlink)<=256
                                and isinstance(parent,str) and isinstance(body,str)):
                            raise ValueError("invalid comment operation fields")
                        if not parent:
                            report["root_writes"]+=1
                            continue
                        ref=(author,permlink)
                        seen.add(ref)
                        report["reply_writes"]+=1
                        if DMP.match(body):
                            report["patch_writes"]+=1
                            patch=body[:100_000].splitlines()
                            texts=["\n".join(unquote(line[1:]) for line in patch if line.startswith(("+"," ")))]
                            if ref not in current_cache:
                                current_cache[ref]=get_content(*ref)
                            current=current_cache[ref]
                            if current is None:
                                report["patch_current_unavailable"]+=1
                            else:
                                texts.append(current)
                        else:
                            texts=[body]
                        for text in texts:
                            for key,signals in candidates(text,confirmed):
                                hit=found.setdefault(key,{"signals":set(),"refs":set()})
                                hit["signals"].update(signals)
                                hit["refs"].add(ref)
    report["unique_replies"]=len(seen)
    report["candidates"]=[
        dict(sha256=k,signals=sorted(v["signals"]),occurrences=len(v["refs"]),
             public_comment_refs=[dict(author=a,permlink=p) for a,p in sorted(v["refs"])[:5]])
        for k,v in sorted(found.items())
    ]
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after",type=int,help="previously completed block; default: roughly 24 hours back")
    parser.add_argument("--through",type=int,help="optional upper block at or below the finalized head")
    parser.add_argument("--out",required=True,type=Path,help="new report path in a private directory outside this repository")
    args=parser.parse_args()
    out=args.out.resolve()
    if out.is_relative_to(ROOT) or out.exists():
        parser.error("report must be a new path outside this repository")
    started=time.monotonic()
    try:
        lib=rpc("get_dynamic_global_properties",[]).get("last_irreversible_block_num")
        if type(lib) is not int or lib<=1:
            raise ValueError("invalid finalized block")
        target=lib if args.through is None else args.through
        if not 1<target<=lib:
            raise ValueError("upper block must be finalized")
        after=bootstrap(ts,target) if args.after is None else args.after
        complete=min(target,after+BUDGET)
        known=set(build(json.loads((ROOT/"data/reviews.json").read_text())).splitlines())
        report=scan_blocks(fetch_range,live_content,after,complete,known)
        report.update(target_block=target, blocks_remaining=target-complete,
                      through_utc=ts(complete).isoformat(timespec="seconds"),
                      after_utc=ts(after).isoformat(timespec="seconds"),
                      elapsed_seconds=round(time.monotonic()-started,2),
                      checked_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        with os.fdopen(os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as file:
            json.dump(report,file,indent=2)
        summary={k:v for k,v in report.items() if k!="candidates"}
        summary["candidate_links"]=len(report["candidates"])
        print(json.dumps(summary))
    except (OSError,ValueError) as exc:
        # Responses, candidate bodies and URLs never enter logs.
        if str(exc).startswith(("unable to read complete blocks ","Steem read API unavailable: ")):
            parser.exit(1,str(exc)+"\n")
        parser.exit(1,"Block scan incomplete or invalid; do not advance the checkpoint.\n")

if __name__=="__main__":
    main()
