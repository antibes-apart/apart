"""Offline checks for the one-off event audit."""
import json
import re
import unittest
from datetime import datetime, timezone

import events_gsc as audit


class EventsGsc(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 2, 9, tzinfo=timezone.utc)
        self.env = dict(GITHUB_REPOSITORY=audit.REPO, GITHUB_REF="refs/heads/main",
                        GITHUB_EVENT_NAME="issue_comment", GITHUB_ACTOR=audit.OWNER,
                        GITHUB_RUN_ATTEMPT="1", GITHUB_SHA="a"*40, GITHUB_WORKFLOW_SHA="a"*40,
                        GITHUB_RUN_ID="123", GITHUB_WORKFLOW_REF=audit.REPO +
                        "/.github/workflows/apart-events-gsc.yml@refs/heads/main")
        user = dict(login=audit.OWNER, id=audit.OWNER_ID)
        self.event = dict(action="created", repository=dict(id=audit.REPO_ID, full_name=audit.REPO),
                          issue=dict(id=audit.ISSUE_ID, number=audit.ISSUE, locked=True), sender=user,
                          comment=dict(user=user, author_association="OWNER",
                                       created_at="2027-01-02T08:59:00Z", updated_at="2027-01-02T08:59:00Z",
                                       body="/apart-events-gsc 2027-01-02"))

    def test_owner_and_window(self):
        self.assertEqual(str(audit.validate(self.env, self.event, self.now)), "2027-01-02")
        self.event["comment"]["body"] += " extra"
        with self.assertRaises(ValueError):
            audit.validate(self.env, self.event, self.now)
        self.event["comment"]["body"] = "/apart-events-gsc 2027-01-02"
        with self.assertRaises(ValueError):
            audit.validate(self.env, self.event, self.now.replace(hour=10))

    def test_exact_domain_filter(self):
        self.assertTrue(re.search(audit.PAGE_RE, "https://www.apartantibes.com/fr/guides/carnaval-nice.html"))
        self.assertFalse(re.search(audit.PAGE_RE, "https://www.apartantibes.com.evil/fr/guides/carnaval.html"))
        self.assertFalse(re.search(audit.PAGE_RE, "https://www.apartantibes.com/contact.html"))

    def test_three_windows_and_dimensions(self):
        calls = []
        def http(url, headers, body):
            if "oauth2" in url:
                return dict(scope=audit.READONLY, token_type="Bearer", access_token="test")
            payload = json.loads(body)
            calls.append(payload)
            return {"rows": []}
        data = audit.collect(dict(GSC_OAUTH_CLIENT_ID="a", GSC_OAUTH_CLIENT_SECRET="b",
                                  GSC_OAUTH_REFRESH_TOKEN="c"), self.now.date(), http)
        self.assertEqual(set(data), {"7", "28", "90"})
        self.assertEqual(len(calls), 9)
        self.assertTrue(all(c["dataState"] == "final" and c["dimensionFilterGroups"] for c in calls))
        self.assertEqual(data["7"]["period"]["startDate"], "2026-12-23")
        self.assertEqual(data["90"]["period"]["endDate"], "2026-12-29")

    def test_history_is_separate_and_within_retention(self):
        self.event["comment"]["body"] = "/apart-events-history 2027-01-02"
        self.assertEqual(str(audit.validate(self.env, self.event, self.now)), "2027-01-02")
        calls = []
        def http(url, headers, body):
            if "oauth2" in url:
                return dict(scope=audit.READONLY, token_type="Bearer", access_token="test")
            calls.append(json.loads(body))
            return {"rows": []}
        data = audit.collect(dict(GSC_OAUTH_CLIENT_ID="a", GSC_OAUTH_CLIENT_SECRET="b",
                                  GSC_OAUTH_REFRESH_TOKEN="c"), self.now.date(), http, history=True)
        self.assertEqual(set(data), {"history"})
        self.assertEqual(data["history"]["period"]["startDate"], "2025-09-03")
        self.assertEqual(len(calls), 3)

    def test_reject_broader_oauth_scope(self):
        def http(*args):
            return dict(scope=audit.READONLY+" write", token_type="Bearer", access_token="test")
        with self.assertRaises(ValueError):
            audit.collect(dict(GSC_OAUTH_CLIENT_ID="a", GSC_OAUTH_CLIENT_SECRET="b",
                               GSC_OAUTH_REFRESH_TOKEN="c"), self.now.date(), http)


if __name__ == "__main__":
    unittest.main()
