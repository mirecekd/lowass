# scripts/backfill_titles.py
"""One-off: give the LOWASS meeting memories already stored in agentmemory a title.

  python -m scripts.backfill_titles [--apply] [--limit N] [--url URL] [--tunnel] [--model ID]

Old head:  LOWASS meeting summary (<sid>)          New head:  LOWASS meeting summary (<sid>) <title>
(the head memlink.remember_payload writes for a meeting with a title; the body below the head stays unchanged).
DRY RUN IS THE DEFAULT: the LLM is asked for one title per meeting (sid), a sid -> title table is printed, nothing is written.
--apply writes. --limit N = at most N meetings. Re-running is safe: a record whose head already has a title is skipped, and a
meeting whose text says it had no real work content (the model answers NONE) is skipped.

agentmemory REST endpoints (Bearer secret from AGENTMEMORY_SECRET or ~/.agentmemory/secret, never printed):
  GET  /agentmemory/memories?latest=true&agentId=*&limit=1000[&cursor=]  every latest memory of ALL projects with the FULL
                                                                          content (search only returns truncated titles)
  GET  /agentmemory/memories/<id>                                         one memory, whole content (re-read before and after)
  POST /agentmemory/remember {content, project, type, concepts, agentId}  create; there is NO update endpoint. The server
                                                                          itself supersedes a latest memory of the same project
                                                                          and agent with >70% the same words: the old one stays as
                                                                          isLatest=false history, the new one lists it in `supersedes`
  POST /agentmemory/forget {memoryId}                                     delete one memory (irreversible)
Per record: re-read the old one, create the titled one, re-read the new one; only if the server did NOT supersede the old one
by itself is the old one deleted with /forget, after the new one is confirmed. Nothing is deleted when anything looks wrong.
The LLM is the one LOWASS uses (LITELLM_BASE_URL / LITELLM_API_KEY from .env): one stateless chat completion per meeting."""
from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable

from scripts.backfill_titles_core import PROMPT, apply_record, group_by_sid, propose
from scripts.backfill_titles_rest import Rest, RestError, read_secret

DEFAULT_URL = "http://127.0.0.1:3111"
LLM_TOKENS = 300


def make_rest(args: argparse.Namespace, cfg) -> tuple[Rest, Callable[[], None]]:
    """The REST client and the function that closes the tunnel."""
    secret = read_secret(dict(os.environ))
    if args.tunnel:
        from lowass.move_link import AmLink

        link = AmLink(cfg)
        link.__enter__()
        if link.client is None:
            link.__exit__(None, None, None)
            raise RestError(link.error or "the agentmemory tunnel is not available")
        return Rest(link.client.base, link.client.secret or secret), lambda: link.__exit__(None, None, None)
    if not secret:
        raise RestError("no secret: set AGENTMEMORY_SECRET or create ~/.agentmemory/secret")
    return Rest(args.url, secret), lambda: None


def make_asker(cfg, model: str) -> Callable[[str], str]:
    from lowass.llm import Completer

    base, key = cfg.env("LITELLM_BASE_URL"), cfg.env("LITELLM_API_KEY")
    if not (base and key):
        raise RestError("LITELLM_BASE_URL / LITELLM_API_KEY are not in .env")
    llm = Completer(base, key, model or cfg.section("facts").get("model") or cfg.models()[1], timeout=120.0)
    return lambda text: llm.complete(PROMPT, text, LLM_TOKENS)


def run(args: argparse.Namespace, rest: Rest, ask: Callable[[str], str], out=sys.stdout) -> int:
    groups = group_by_sid(rest.list_memories())
    todo = [g for g in groups if g.untitled]
    print(f"{len(groups)} meetings with LOWASS memories, {len(todo)} not (fully) titled; "
          f"{'APPLY' if args.apply else 'dry run'}", file=out)
    done = failed = 0
    for group in todo[: args.limit or None]:
        try:
            title, why = propose(group, ask)
        except Exception as exc:  # noqa: BLE001 - one failed LLM call must not stop the table
            title, why = "", f"LLM failed: {type(exc).__name__}: {exc}"
            failed += 1
        labels = "+".join(f"{r.label}[{r.project}]" for r in group.records)
        if not title:
            print(f"{group.sid}  {labels}  -> (skipped: {why})", file=out)
            continue
        print(f"{group.sid}  {labels}  -> {title}", file=out)
        if not args.apply:
            continue
        for record in group.untitled:
            try:
                status = apply_record(rest, record, title)
            except RestError as exc:
                status = f"FAILED {exc}"
            failed += not status.startswith("ok")
            done += status.startswith("ok")
            print(f"    {record.label}: {status}", file=out)
    print(f"records written: {done}, not written: {failed}" if args.apply else "dry run: nothing written", file=out)
    return 1 if failed else 0


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="backfill_titles", description="Title the stored LOWASS meeting memories (dry run by default).")
    ap.add_argument("--apply", action="store_true", help="write the titled memories (default: only print the table)")
    ap.add_argument("--limit", type=int, default=0, metavar="N", help="at most N meetings (default: all)")
    ap.add_argument("--url", default=os.environ.get("AGENTMEMORY_URL", DEFAULT_URL), help=f"server URL (default {DEFAULT_URL})")
    ap.add_argument("--tunnel", action="store_true", help="open the [agentmemory] ssh tunnel of lowass.toml first")
    ap.add_argument("--model", default="", help="LLM model id (default: [facts].model, else the default model)")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    from lowass.config import load

    cfg = load()
    close: Callable[[], None] | None = None
    try:
        rest, close = make_rest(args, cfg)
        return run(args, rest, make_asker(cfg, args.model))
    except RestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        if close is not None:
            close()


if __name__ == "__main__":
    sys.exit(main())
