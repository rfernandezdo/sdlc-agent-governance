"""Tests de la software factory (sin red: fetcher y gh falsos)."""

from datetime import datetime, timezone
from pathlib import Path

import yaml

from factory import watch

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 23, tzinfo=timezone.utc)

FEED = """<?xml version="1.0"?><rss><channel>
<item><title>Copilot hooks now support preToolUse</title><link>https://x/1</link><guid>g1</guid>
<pubDate>Mon, 21 Dec 2026 10:00:00 +0000</pubDate><description>&lt;p&gt;Hooks for agents&lt;/p&gt;</description></item>
<item><title>Copilot hooks old news</title><link>https://x/2</link><guid>g2</guid>
<pubDate>Mon, 01 Jun 2026 10:00:00 +0000</pubDate><description>hooks</description></item>
<item><title>Unrelated pancake feature</title><link>https://x/3</link><guid>g3</guid>
<pubDate>Mon, 21 Dec 2026 10:00:00 +0000</pubDate><description>nothing</description></item>
</channel></rss>"""

CFG = {
    "lookback_days": 14,
    "max_issues_per_run": 2,
    "changelog": {
        "feed": "feed",
        "ignore": ["ignored phrase"],
        "topics": [{"keywords": ["hooks"], "steps": ["12"]}],
    },
    "learn": {
        "catalog": "catalog",
        "modules": [{"uid": "m1", "baseline": "2026-01-01T00:00:00+00:00", "steps": ["09"]}],
    },
    "actions": {"scan": "sol"},
}


class FakeFetcher:
    def __init__(self, modified="2026-01-01T00:00:00+00:00", present=True, tag="v9"):
        self.modified, self.present, self.tag = modified, present, tag

    def text(self, url):
        return FEED

    def json(self, url):
        mods = [{"uid": "m1", "title": "M1", "url": "https://l/m1?x=1", "last_modified": self.modified}] if self.present else []
        return {"modules": mods}

    def latest_release(self, repo):
        return self.tag


class FakeGh:
    def __init__(self, known=()):
        self.known, self.created = set(known), []

    def existing_ids(self):
        return self.known

    def create_issue(self, title, body, labels):
        self.created.append((title, body, labels))
        return f"issue-{len(self.created)}"


def _root(tmp_path):
    d = tmp_path / "sol" / "03-outputs"
    d.mkdir(parents=True)
    (d / "ci.yml").write_text("steps:\n  - uses: actions/checkout@v4\n  - uses: x/pinned@abcdef1\n", encoding="utf-8")
    return tmp_path


def test_parse_feed_and_changelog_filters(tmp_path):
    items = watch.parse_feed(FEED)
    assert items[0]["summary"] == "Hooks for agents"
    found = watch.changelog_findings(items, CFG, NOW)
    assert [f.id for f in found] == ["changelog:g1"]  # g2 fuera de ventana, g3 sin tema
    assert found[0].steps == ["12"]
    cfg = {**CFG, "changelog": {**CFG["changelog"], "ignore": ["hooks now"]}}
    assert watch.changelog_findings(items, cfg, NOW) == []


def test_match_steps_is_whole_word():
    assert watch.match_steps("webhooks", CFG["changelog"]["topics"])[0] == []
    assert watch.match_steps("New Hooks!", CFG["changelog"]["topics"])[0] == ["12"]


def test_learn_baseline_and_missing_module():
    assert watch.learn_findings(FakeFetcher().json(""), CFG) == []
    newer = watch.learn_findings(FakeFetcher(modified="2026-06-01T00:00:00+00:00").json(""), CFG)
    assert len(newer) == 1 and newer[0].steps == ["09"] and "?" not in newer[0].url
    missing = watch.learn_findings(FakeFetcher(present=False).json(""), CFG)
    assert missing[0].id == "learn-missing:m1"


def test_action_findings_compares_major_and_skips_pinned(tmp_path):
    root = _root(tmp_path)
    found = watch.action_findings(root, CFG, lambda repo: "v9")
    assert [f.id for f in found] == ["action:actions/checkout:v9"]
    assert found[0].steps == ["03"]
    assert watch.action_findings(root, CFG, lambda repo: "v4.2.0") == []
    assert watch.action_findings(root, CFG, lambda repo: None) == []


def test_run_dedupes_caps_and_dry_run(tmp_path):
    root = _root(tmp_path)
    fetcher = FakeFetcher(modified="2026-06-01T00:00:00+00:00")
    gh = FakeGh()
    result = watch.run(CFG, fetcher, gh, root=root, now=NOW)
    assert result["found"] == 3 and len(gh.created) == 2 and len(result["deferred"]) == 1
    title, body, labels = gh.created[0]
    assert "<!-- factory-item: changelog:g1 -->" in body and "course-update" in labels and "lights-on" in labels
    known = {watch.MARKER_RE.findall(b)[0] for _, b, _ in gh.created}
    gh2 = FakeGh(known)
    again = watch.run(CFG, fetcher, gh2, root=root, now=NOW)
    assert again["already_known"] == 2 and len(gh2.created) == 1
    gh3 = FakeGh()
    dry = watch.run(CFG, fetcher, gh3, root=root, dry_run=True, now=NOW)
    assert gh3.created == [] and dry["created"][0].startswith("(dry-run)")


def test_sources_yml_is_valid():
    cfg = yaml.safe_load((ROOT / "factory" / "sources.yml").read_text(encoding="utf-8"))
    for key in ("lookback_days", "max_issues_per_run", "changelog", "learn", "actions"):
        assert key in cfg
    assert (ROOT / cfg["actions"]["scan"]).is_dir()


def _wf(name):
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def test_factory_workflows_are_guarded_and_least_privilege():
    for name in ("factory-watch.yml", "factory-assign.yml"):
        wf = _wf(name)
        assert wf["permissions"] == {"contents": "read", "issues": "write"}
        job = next(iter(wf["jobs"].values()))
        assert "github.repository == 'rfernandezdo/sdlc-agent-governance'" in job["if"]


def test_assign_requires_agent_ready_and_human_permission():
    text = (ROOT / ".github" / "workflows" / "factory-assign.yml").read_text(encoding="utf-8")
    assert "agent-ready" in text and "COPILOT_ASSIGN_TOKEN" in text
    assert "admin|maintain|write" in text


def test_copilot_setup_steps_job_id_and_agents_md():
    wf = _wf("copilot-setup-steps.yml")
    assert list(wf["jobs"]) == ["copilot-setup-steps"]
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "ruff check --isolated ." in agents and "pytest -q tests course/tests" in agents
