"""M0.3b: review enforcement files and agent deny rules (content checks only).

This cannot test Claude Code's own enforcement. `matches` below re-implements the
documented Bash rule matching (https://code.claude.com/docs/en/permissions): `*` is any
text, a trailing ` *` also matches the bare command, and a deny rule fires when any
subcommand of a compound command matches. Deny rules are defence in depth; the
server-side ruleset on `main` is the control (ADR 0022).
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
SEPARATORS = re.compile(r"&&|\|\||\|&|[;|&\n]")


def deny_rules() -> list[str]:
    data = json.loads((ROOT / ".claude/settings.json").read_text())
    assert list(data) == ["permissions"], "settings.json holds only permissions"
    assert list(data["permissions"]) == ["deny"], "only deny rules"
    return list(data["permissions"]["deny"])


def bash_patterns() -> list[str]:
    return [r[5:-1] for r in deny_rules() if r.startswith("Bash(") and r.endswith(")")]


def pattern_matches(pattern: str, sub: str) -> bool:
    tail = ""
    if pattern.endswith(" *"):
        pattern, tail = pattern[:-2], "( .*)?"
    regex = ".*".join(re.escape(part) for part in pattern.split("*")) + tail
    return re.fullmatch(regex, sub, re.DOTALL) is not None


def denied(command: str) -> bool:
    subs = [re.sub(r"^(\w+=\S* )+", "", s.strip()) for s in SEPARATORS.split(command)]
    return any(pattern_matches(p, s) for s in subs for p in bash_patterns())


BLOCKED = [
    "git push origin main",
    "git push main",
    "git push -u origin main",
    "git push origin HEAD:main",
    "git push origin feature:refs/heads/main",
    "git push origin refs/heads/main",
    "git push origin main:main",
    "git push --force",
    "git push --force origin feature",
    "git push origin feature --force",
    "git push -f",
    "git push -f origin feature",
    "git push origin feature -f",
    "git push --force-with-lease origin feature",
    "git push --force-if-includes origin feature",
    "git push origin +feature",
    "git push origin +HEAD:feature",
    "git push --mirror",
    "git push --all",
    "git push origin --delete feature",
    "git -C . push origin main",
    "git -C . push --force",
    "cd x && git push origin main",
    "FOO=1 git push -f",
    "gh pr merge 5",
    "gh pr merge --squash",
    "gh api repos/o/r --method POST",
    "gh api --method PUT repos/o/r",
    "gh api --method=PATCH repos/o/r",
    "gh api --method DELETE repos/o/r/rulesets/1",
    "gh api -X POST repos/o/r",
    "gh api repos/o/r -XPUT",
    "gh api -X GET repos/o/r",
    "gh api repos/o/r -f name=x",
    "gh api -f name=x repos/o/r",
    "gh api repos/o/r -F a=b",
    "gh api repos/o/r --field a=b",
    "gh api repos/o/r --raw-field a=b",
    "gh api repos/o/r --input body.json",
    "gh api graphql -f query=x",
    "gh repo edit --visibility private",
    "gh repo delete o/r",
    "gh secret set X",
    "gh variable set X",
    "gh workflow run ci.yml",
    "gh workflow disable ci.yml",
    "git config user.name x",
    "git config --global user.name x",
    "git config --unset user.name",
    "git -C . config core.hooksPath x",
    "terraform apply",
    "terraform destroy -auto-approve",
    "aws s3 cp a s3://b/c",
    "aws s3 rm s3://b/c",
    "aws s3api put-object --bucket b",
    "aws ec2 terminate-instances --instance-ids i",
    "aws iam create-user --user-name u",
]
ALLOWED = [
    "git push -u origin m0-w2/m0.3b-guardrails",
    "git push origin feature/main-menu",
    "git push origin fix/domain",
    "git status",
    "git commit -m 'update config'",
    "git remote get-url origin",
    "gh pr create --fill",
    "gh pr view 5",
    "gh run list",
    "gh api --method GET repos/o/r/rulesets",
    "gh api --method GET repos/o/r",
    "gh api repos/o/r",
    "make repo-check",
    "aws s3 ls",
    "terraform plan",
]


@pytest.mark.parametrize("command", BLOCKED)
def test_claude_settings_deny(command: str) -> None:
    assert denied(command), command


@pytest.mark.parametrize("command", ALLOWED)
def test_claude_settings_allow(command: str) -> None:
    assert not denied(command), command


def test_settings_blocks_build_writes() -> None:
    assert "Edit(/build/**)" in deny_rules()


def test_codeowners_and_pr_template() -> None:
    owner = re.search(r"github\.com[/:]([^/]+)/", _origin())
    assert owner
    lines = [
        ln.split()
        for ln in (ROOT / ".github/CODEOWNERS").read_text().splitlines()
        if ln.strip() and not ln.startswith("#")
    ]
    by_path = {ln[0]: ln[1:] for ln in lines}
    for path in [
        "*",
        "/contracts/",
        "/transforms/macros/temporal/",
        "/infra/",
        "/.github/",
        "/docs/adr/",
    ]:
        assert by_path.get(path) == [f"@{owner.group(1)}"], path
    assert not EMAIL.search((ROOT / ".github/CODEOWNERS").read_text())

    claude = (ROOT / "CLAUDE.md").read_text()
    dod = claude.split("## Definition of done")[1].split("\n## ")[0]
    items = re.findall(r"^- \[ \] (.+)$", dod, re.MULTILINE)
    assert len(items) == 7
    template = (ROOT / ".github/pull_request_template.md").read_text()
    for item in items:
        assert f"- [ ] {item}" in template, item


def _origin() -> str:
    import subprocess

    return subprocess.run(
        ["git", "remote", "get-url", "origin"],
        check=False,
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout


def test_rule_check_table() -> None:
    claude = (ROOT / "CLAUDE.md").read_text()
    rules = re.findall(r"^(\d+)\. \*\*", claude, re.MULTILINE)
    asks = re.findall(r"^- (.+)$", claude.split("## Ask before")[1].split("\n## ")[0], re.MULTILINE)
    assert len(rules) >= 14 and len(asks) == 4
    design = (ROOT / "docs/DESIGN.md").read_text()
    table = design.split("**Rule-to-check table.**")[1].split("\n### ")[0]
    for n in rules:
        assert re.search(rf"^\| {n} ", table, re.MULTILINE), f"rule {n} has no row"
    assert len(re.findall(r"^\| Ask before:", table, re.MULTILINE)) >= len(asks)
