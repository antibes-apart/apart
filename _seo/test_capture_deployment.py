"""Free capture routing: no automatic GSC/DataForSEO trigger or secrets."""
import unittest
from unittest.mock import patch
from capture_deployment import capture
from dispatch import REPO, REPO_ID

SHA = "a" * 40
ENV = dict(GITHUB_EVENT_NAME="push", GITHUB_REPOSITORY=REPO, GITHUB_REPOSITORY_ID=str(REPO_ID),
           GITHUB_REF="refs/heads/main", GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=SHA,
           GITHUB_TOKEN="fake", SEO_OPS_STORAGE_TOKEN="fake")


class Capture(unittest.TestCase):
    def test_exact_capture_wait(self):
        answers = [{"object":{"sha":SHA}}, {"workflow_runs":[dict(head_sha=SHA,status="in_progress")]},
                   {"object":{"sha":SHA}}, {"workflow_runs":[dict(head_sha=SHA,status="completed",conclusion="success",id=3,run_attempt=1)]}]
        with patch("capture_deployment.request", side_effect=answers), patch("capture_deployment.Storage") as store, \
             patch("capture_deployment.exact_deployment", return_value=({"run":3},{},{})) as exact, \
             patch("capture_deployment.inventory",return_value={"page":"current"}), \
             patch("capture_deployment.durable_manifest") as durable:
            self.assertEqual(capture(ENV,sleep=lambda _:None,attempts=2),"exact-render-proof-verified")
            exact.assert_called_once_with(ENV,dict(run=3,attempt=1,commit=SHA))
            durable.assert_called_once_with(store.return_value,{"run":3},{},{},{"page":"current"})

    def test_no_pr_or_superseded_or_failed_capture(self):
        with patch("capture_deployment.request") as api, patch("capture_deployment.Storage") as store:
            with self.assertRaises(ValueError):
                capture(dict(ENV,GITHUB_EVENT_NAME="pull_request"),attempts=1)
            api.assert_not_called()
            api.return_value=dict(object=dict(sha="b"*40))
            self.assertEqual(capture(ENV,attempts=1),"superseded-main")
            api.side_effect=[{"object":{"sha":SHA}}, {"workflow_runs":[dict(head_sha=SHA,status="completed",conclusion="failure")]}]
            with self.assertRaises(ValueError):
                capture(ENV,attempts=1)
            store.assert_not_called()

    def test_bounded_wait(self):
        with patch("capture_deployment.request", side_effect=[{"object":{"sha":SHA}}, {"workflow_runs":[]}]), \
             patch("capture_deployment.Storage") as store:
            with self.assertRaises(ValueError):
                capture(ENV,sleep=lambda _:None,attempts=1)
            store.assert_not_called()
