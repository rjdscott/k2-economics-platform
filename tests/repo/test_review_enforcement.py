"""M0.3b: review enforcement files and agent deny rules (content checks only).

This cannot test Claude Code's own enforcement. `denied` below re-implements the
documented Bash rule matching (https://code.claude.com/docs/en/permissions, read
2026-12-04), checked against the matcher in Claude Code 2.1.336:
- `*` is any text; a trailing ` *` also matches the bare command, but only when it is the
  rule's only wildcard; runs of spaces and tabs count as one space;
- a rule ending in `:*` is the legacy prefix form, matched literally, so a `*` before it is
  never expanded and the rule never fires. No rule may end that way; `git push * :**`
  spells "contains ` :`" without it;
- a deny rule fires when any subcommand matches: commands split at `&&`, `||`, `;`, `|`,
  `|&`, `&`, newlines, `( )`, `$( )` and backticks;
- leading variable assignments and the wrappers `timeout`, `time`, `nice`, `nohup`,
  `stdbuf`, `command`, `builtin`, `noglob`, bare `xargs` and `env` (refused live, re-review
  003) are stripped; quotes and backslash escapes are removed;
- a heredoc body is data, not commands.
The emulator departs in one way, towards denying more: separators and parentheses inside
quotes still split the command. Deny rules are defence in depth; the server-side ruleset on
`main` is the control (ADR 0022).

Bypasses inherent to prefix matching (review R-003, re-review R-030), which only the
ruleset stops:
- another spelling of the program: `/usr/bin/git push --force`, `sh -c '...'`,
  `python3 -c` with `subprocess`, `exec`, `eval`, `xargs` with flags, a Makefile recipe or
  script that runs the command, `git push --exec=<cmd>`;
- shell expansion the matcher does not perform: ANSI-C quoting (`git $'config' ...`, run
  live) and brace expansion;
- the API reached another way: `curl` with `$(gh auth token)`;
- values the text does not show: variables (`B=main; git push origin $B`), implicit
  refspecs (`git push` or `git push origin HEAD` while on `main`), glob refspecs
  (`'refs/heads/*:refs/heads/*'`), aliases already in the user's git or gh config,
  `GIT_CONFIG_COUNT` and `GIT_CONFIG_PARAMETERS` in the environment;
- short-flag clusters the rules cannot enumerate: `git push -uvfq` (`f` neither first
  nor last), `git push -ud` (`d` not first), a `gh api` cluster led by a boolean short
  flag other than `-i` (gh 2.45 has none);
- other commands that write git configuration as a side effect: `git push -u` (needed),
  `git branch --set-upstream-to`, `git checkout --track`, `git worktree add`,
  `gh repo set-default`, `gh auth setup-git`, `git maintenance register`. Under
  `push.default=simple` none of them can point a bare `git push` at `main`.
Quoting, escapes, subshells and wrappers are not bypasses: `"HEAD:main"`, `ma''in`,
`ma\\in`, a subshell, `timeout 5 git push` and `env git push` were refused live.

False positives accepted to keep the bypasses closed (review R-013) are in
`FALSE_POSITIVES`. Deny rules beat allow rules, so none can be re-allowed.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OWNER = "@rjdscott"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
SEPARATORS = re.compile(r"&&|\|\||\|&|\$\(|[;|&\n`()]")
# Leading assignments and the wrappers the matcher strips before matching.
PREFIXES = re.compile(
    r"^(?:(?:\w+=\S*|timeout(?: -\S+)* \S+|time|nice(?: -n \S+)?|nohup|stdbuf(?: -\S+)+"
    r"|command(?! -v)|builtin|noglob|env|xargs(?! -)) )+"
)
QUOTES = re.compile(r"\\(.)|['\"]")
SPACES = re.compile(r"[ \t]+")
# `<<WORD`, `<<-WORD`, `<<'WORD'` or `<<"WORD"`, the rest of that line, the body, the end line.
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*)\n.*?\n[ \t]*\3[ \t]*(?=\n|$)", re.DOTALL)


def deny_rules() -> list[str]:
    data = json.loads((ROOT / ".claude/settings.json").read_text())
    assert list(data) == ["permissions"], "settings.json holds only permissions"
    assert list(data["permissions"]) == ["deny"], "only deny rules"
    return list(data["permissions"]["deny"])


def bash_patterns() -> list[str]:
    return [r[5:-1] for r in deny_rules() if r.startswith("Bash(") and r.endswith(")")]


def pattern_matches(pattern: str, sub: str) -> bool:
    pattern, tail = SPACES.sub(" ", pattern.strip()), ""
    if pattern.endswith(" *") and pattern.count("*") == 1:
        pattern, tail = pattern[:-2], "( .*)?"
    regex = ".*".join(re.escape(part) for part in pattern.split("*")) + tail
    return re.fullmatch(regex, sub, re.DOTALL) is not None


def denied(command: str) -> bool:
    command = HEREDOC.sub(r"\1", command)
    subs = [SPACES.sub(" ", QUOTES.sub(r"\1", s)).strip() for s in SEPARATORS.split(command)]
    return any(pattern_matches(p, PREFIXES.sub("", s)) for s in subs for p in bash_patterns())


def test_emulator_follows_the_documented_examples() -> None:
    # Rows of the "Wildcard patterns" table in the permissions documentation.
    assert pattern_matches("ls *", "ls") and not pattern_matches("ls *", "lsof")
    assert pattern_matches("ls*", "lsof")
    assert pattern_matches("git * main", "git push origin main")
    assert not pattern_matches("git * main", "git log")
    assert pattern_matches("* --help *", "npm --help x")
    assert not pattern_matches("* --help *", "npm --help")


def test_no_rule_uses_the_legacy_prefix_form() -> None:
    # A rule ending in `:*` is a literal prefix; any `*` before that suffix is never expanded.
    assert [r for r in deny_rules() if r.endswith(":*)")] == []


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
    "cat <<EOF > notes.md\nbody\nEOF\ngit push origin main",
    # Wrappers, quotes, escapes, subshells and spacing, as the matcher reads them.
    "timeout 5 git push --force",
    "nice -n 5 git push origin main",
    "nohup git push -f",
    "command git push --force",
    "env git push origin main",
    "env FOO=1 git push origin main",
    "git log | xargs git push --force",
    "git push origin 'main'",
    "git push origin ma''in",
    "git push origin ma\\in",
    'git push origin "HEAD:main"',
    "(git push --force)",
    'echo "$(git push origin main)"',
    "echo `git push --force`",
    "git  push   --force",
    "git\tpush --force",
    "gh pr merge 5",
    "gh pr merge --squash",
    "gh api repos/o/r --method POST",
    "gh api --method PUT repos/o/r",
    "gh api --method=PATCH repos/o/r",
    "gh api --method DELETE repos/o/r/rulesets/1",
    "gh api -X POST repos/o/r",
    "gh api repos/o/r -XPUT",
    "gh api repos/o/r -f name=x",
    "gh api -f name=x repos/o/r",
    "gh api repos/o/r -F a=b",
    "gh api repos/o/r --field a=b",
    "gh api repos/o/r --raw-field a=b",
    "gh api repos/o/r --input body.json",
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

# Review R-003: forms the rules missed. Each was allowed before the rules that close it.
BLOCKED_R003 = [
    # Options before the subcommand.
    "gh pr -R o/r merge 3",
    "gh pr -Ro/r merge --squash",
    "gh pr --repo o/r merge 3",
    "gh pr --repo=o/r merge",
    "gh workflow -R o/r run ci.yml",
    "gh workflow --repo o/r disable ci.yml",
    "git -c push.default=current push --force",
    "git -c remote.origin.push=HEAD:refs/heads/main push",
    "git --git-dir=.git push origin main",
    "git --git-dir .git push --force",
    "git --no-pager push origin main",
    "git --work-tree=. push origin main",
    "git -p push origin main",
    "git -P push --force",
    "git -C . -c x=y push",
    "git --git-dir=.git config user.name x",
    "git --no-pager config core.hooksPath x",
    # Short-flag clusters and abbreviated long options.
    "gh api -iX PUT repos/o/r/pulls/3/merge",
    "gh api -iXPUT repos/o/r/pulls/3/merge",
    "gh api -iiX PUT repos/o/r",
    "gh api -if name=x repos/o/r",
    "gh api repos/o/r -iF a=b",
    "git push -uf origin feature",
    "git push -vf",
    "git push origin feature -uf",
    "git push -qvf origin feature",
    "git push -d origin feature",
    "git push origin -d feature",
    "git push -du origin feature",
    "git push --mir origin",
    "git push --del origin feature",
    "git push --al origin",
    "git push --branches origin",
    "git push --prune origin 'refs/heads/*:refs/heads/*'",
    # Other spellings of main.
    "git push origin HEAD:heads/main",
    "git push origin heads/main",
    # Aliases and configuration for one command.
    "gh alias set pm 'pr merge'",
    "gh alias import aliases.yml",
    "git -c alias.p=push p origin main",
    "git -C . -c alias.p=push p origin main",
    "git --config-env=alias.p=P p origin main",
    # Remotes are configuration too.
    "git remote set-url origin https://example.invalid/r.git",
    "git remote add x https://example.invalid/r.git",
    "git remote rename origin x",
    "git remote remove origin",
    "git remote rm origin",
    "git -C . remote set-url origin x",
    # A push to main through the API.
    "gh repo sync o/r --force",
    # The extras already present, written another way.
    "terraform -chdir=infra apply",
    "terraform -chdir=infra apply -auto-approve",
    "tofu -chdir=infra destroy",
    "aws --profile p s3 rm s3://b/c",
    "aws --region r s3 cp a s3://b/c",
    "aws s3api copy-object --bucket b --key k --copy-source x",
    "aws ec2 authorize-security-group-ingress --group-id g",
    "aws lambda invoke --function-name f out.json",
    # False positives these rules add, accepted (see FALSE_POSITIVES).
    "aws s3 ls",
    "aws sts get-caller-identity",
    "git -C . push -u origin feature",
    "git -C . remote -v",
    "git -c core.pager=cat log",
    "git push -u origin fix/perf",
    "gh pr -R o/r create --title 'feat: merge the wave'",
    "terraform plan -destroy",
]

# Re-review R-029 and R-030: forms the rules missed. Each was allowed before the rules
# that close it.
BLOCKED_REREVIEW = [
    # Options before the gh subcommand (R-029).
    "gh -R o/r pr merge 3",
    "gh --repo o/r pr merge 3",
    "gh --repo=o/r pr merge --squash",
    "gh -R o/r secret set X",
    "gh -R o/r variable set X",
    "gh -R o/r workflow run ci.yml",
    # HTTP methods in mixed case; gh sends them upper-cased (R-029).
    "gh api --method Put repos/o/r/pulls/3/merge",
    "gh api --method=Patch repos/o/r",
    "gh api --method Post repos/o/r/merges",
    "gh api repos/o/r/git/refs/heads/x --method Delete",
    # Other ways to push or delete a remote branch (R-030).
    "git push origin :feature",
    "git push origin :refs/heads/feature feature-2",
    "git subtree push --prefix=docs origin feature",
    "git send-pack --force ../r.git main",
    "git -C . send-pack ../r.git feature",
    # False positives these rules add, accepted (see FALSE_POSITIVES).
    "gh --version",
    "gh -R o/r pr view 3",
    "gh api --method GET repos/o/r",
    "gh api --method GET repos/o/r/rulesets",
]

ALLOWED = [
    "git push -u origin m0-w2/m0.3b-guardrails",
    "git push origin feature/main-menu",
    "git push origin fix/domain",
    "git push --follow-tags origin feature",
    "git push -u origin perf-tuning",
    "git push -u origin fix/ref-docs",
    "git push -u origin feat/x && gh pr create --base main --title 'feat: x' --fill",
    "git status",
    "git log --oneline -5",
    "git -C . log --oneline",
    "git commit -m 'update config'",
    "git commit -m 'fix(guardrails): deny force push to main'",
    "git remote get-url origin",
    "cat <<'EOF' > notes.md\ngit push origin main\nEOF",
    "gh pr create --fill",
    "gh pr view 5",
    "gh pr view 5 -R o/r",
    "gh pr list --repo o/r",
    "gh run list",
    "gh pr list",
    "gh pr checks 3",
    "gh version",
    "git push origin HEAD:feature",
    "gh api repos/o/r",
    "gh api repos/o/r/branches --paginate --jq '.[].name'",
    "make repo-check",
    "terraform plan",
    "terraform fmt -check",
    "terraform validate",
]

# Denied although harmless, with the way round each (review R-013).
FALSE_POSITIVES = [
    "git config --get user.name",  # every `git config` read; `git var GIT_AUTHOR_IDENT`
    "gh secret list",  # `gh secret` and `gh variable` are denied whole
    "gh variable list",
    "gh api -X GET repos/o/r",  # GET is the default: drop `-X`
    "gh api --method GET repos/o/r/branches/patch-1",  # any `--method`: GET needs no flag
    "gh api graphql -f query=x",  # queries and mutations look alike
    "aws s3 cp s3://b/k ./k",  # every `aws` command; the owner runs them
    "git push -u origin feat/c++-parser",  # `+` in a branch name reads as a force refspec
]


@pytest.mark.parametrize("command", BLOCKED)
def test_claude_settings_deny(command: str) -> None:
    assert denied(command), command


@pytest.mark.parametrize("command", BLOCKED_R003)
def test_claude_settings_deny_review_r003(command: str) -> None:
    assert denied(command), command


@pytest.mark.xfail(strict=True, reason="re-review R-029 and R-030, rules land next")
@pytest.mark.parametrize("command", BLOCKED_REREVIEW)
def test_claude_settings_deny_rereview(command: str) -> None:
    assert denied(command), command


@pytest.mark.parametrize("command", ALLOWED)
def test_claude_settings_allow(command: str) -> None:
    assert not denied(command), command


@pytest.mark.parametrize("command", FALSE_POSITIVES)
def test_claude_settings_false_positives_are_known(command: str) -> None:
    assert denied(command), command


def test_settings_blocks_build_writes() -> None:
    assert "Edit(/build/**)" in deny_rules()


def codeowners() -> dict[str, list[str]]:
    text = (ROOT / ".github/CODEOWNERS").read_text()
    assert not EMAIL.search(text)
    lines = [ln.split() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    return {ln[0]: ln[1:] for ln in lines}


def test_codeowners_and_pr_template() -> None:
    by_path = codeowners()
    for path in [
        "*",
        "/contracts/",
        "/transforms/macros/temporal/",
        "/infra/",
        "/.github/",
        "/docs/adr/",
    ]:
        assert by_path.get(path) == [OWNER], path

    claude = (ROOT / "CLAUDE.md").read_text()
    dod = claude.split("## Definition of done")[1].split("\n## ")[0]
    items = re.findall(r"^- \[ \] (.+)$", dod, re.MULTILINE)
    assert len(items) == 7
    template = (ROOT / ".github/pull_request_template.md").read_text()
    for item in items:
        assert f"- [ ] {item}" in template, item


def test_codeowners_names_the_enforcement_files() -> None:
    # Review R-014: these stay owned if `*` is ever narrowed.
    by_path = codeowners()
    for path in ["/.claude/", "/Makefile", "/.pre-commit-config.yaml", "/ops/scripts/"]:
        assert by_path.get(path) == [OWNER], path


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
