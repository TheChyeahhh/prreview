from __future__ import annotations

import json
import re
import subprocess

_URL_RE = re.compile(r"github\.com/([^/]+/[^/]+)/pull/(\d+)")
_SHORT_RE = re.compile(r"^([^#\s]+/[^#\s]+)#(\d+)$")
_NUM_RE = re.compile(r"^\d+$")

MAX_DIFF_CHARS = 20_000


def _validate_number(num: str) -> None:
    if not num.isdigit() or not (1 <= int(num) <= 999_999):
        raise ValueError(f"Invalid PR number: {num!r}")


def parse_input(raw: str) -> tuple[str | None, str]:
    """Return (repo_or_None, pr_number). repo is None if using local context."""
    raw = raw.strip()
    m = _URL_RE.search(raw)
    if m:
        repo, num = m.group(1), m.group(2)
        _validate_number(num)
        return repo, num
    m = _SHORT_RE.match(raw)
    if m:
        repo, num = m.group(1), m.group(2)
        _validate_number(num)
        return repo, num
    if _NUM_RE.match(raw):
        _validate_number(raw)
        return None, raw
    raise ValueError(
        f"Cannot parse PR reference: {raw!r}\n"
        "Accepted formats:\n"
        "  https://github.com/owner/repo/pull/123\n"
        "  owner/repo#123\n"
        "  123  (run inside the repo)"
    )


def _run(cmd: list[str]) -> tuple[int, str, str]:
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def fetch_pr(repo: str | None, number: str) -> dict:
    base = ["gh", "pr", "view", number]
    if repo:
        base += ["--repo", repo]

    # Metadata
    code, out, err = _run(base + [
        "--json",
        "title,body,state,author,baseRefName,headRefName,"
        "files,reviews,comments,labels,url,additions,deletions",
    ])
    if code != 0:
        raise RuntimeError(
            f"gh CLI error fetching PR metadata: {err}\n"
            "Make sure you are authenticated: gh auth login"
        )
    metadata = json.loads(out)

    # Diff
    diff_cmd = ["gh", "pr", "diff", number]
    if repo:
        diff_cmd += ["--repo", repo]
    code, diff, err = _run(diff_cmd)
    if code != 0:
        diff = "(diff unavailable)"

    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + f"\n\n... [diff truncated: showing first {MAX_DIFF_CHARS} chars] ..."

    metadata["_diff"] = diff
    return metadata


def build_prompt(pr: dict, repo: str | None) -> str:
    title = pr.get("title", "")
    body = pr.get("body", "") or "(no description)"
    base = pr.get("baseRefName", "main")
    head = pr.get("headRefName", "")
    author = pr.get("author", {}).get("login", "unknown")
    url = pr.get("url", "")
    additions = pr.get("additions", 0)
    deletions = pr.get("deletions", 0)
    files = pr.get("files", [])
    file_list = "\n".join(f"  {f.get('path', '')}" for f in files[:30])
    labels = ", ".join(l["name"] for l in pr.get("labels", [])) or "none"
    diff = pr.get("_diff", "")

    # Existing review comments for context
    reviews = pr.get("reviews", [])[:3]
    review_text = ""
    if reviews:
        parts = [
            f"@{r.get('author', {}).get('login', '?')} ({r.get('state', '')}): "
            f"{(r.get('body') or '')[:300]}"
            for r in reviews
        ]
        review_text = "\nExisting reviews:\n" + "\n".join(parts)

    return f"""You are a senior software engineer performing a thorough code review.

Review this pull request and respond in this EXACT format:

## Summary
2-3 sentences describing what this PR does and why.

## Issues
List every issue found. For each one:
**[SEVERITY] [TYPE]** — `file:line` if identifiable
Description of the issue and why it matters.

Severity: CRITICAL / HIGH / MEDIUM / LOW
Type: BUG / SECURITY / PERFORMANCE / LOGIC / STYLE / TEST

If no issues are found, write: No issues found.

## Suggestions
Numbered list of improvements that are not blockers — better approaches, missing edge cases, docs, tests.

## Verdict
One of:
✅ APPROVE — ready to merge
❌ REQUEST CHANGES — must fix before merging
💬 NEEDS DISCUSSION — design questions before proceeding

One sentence justifying the verdict.

---
PR: {url}
Author: @{author}
Branch: {head} → {base}
Labels: {labels}
Changes: +{additions} -{deletions} across {len(files)} file(s)

Changed files:
{file_list}

Title: {title}

Description:
{body[:2000]}
{review_text}

Diff:
{diff}"""
