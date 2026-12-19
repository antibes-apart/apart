import json
from pathlib import Path
import re
import unittest

from build import SITE
from verify_stay_funnel_export import DECISIONS, MODULES

class StayFunnelTest(unittest.TestCase):
    def test_exact_visible_breadcrumb_matches_safe_schema(self):
        for p in DECISIONS:
            raw=(SITE/p).read_text()
            nav=re.search(r'<nav class="stay-breadcrumb".*?</nav>',raw,re.S).group()
            schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S).group(1))
            self.assertEqual(schema["@type"],"BreadcrumbList")
            self.assertEqual({i["@type"] for i in schema["itemListElement"]},{"ListItem"})
            self.assertEqual([x["position"] for x in schema["itemListElement"]],[1,2,3])
            self.assertEqual([x["item"] for x in schema["itemListElement"]],
                             ["https://www.apartantibes.com/","https://www.apartantibes.com/about.html", "https://www.apartantibes.com/"+p])
            for i in schema["itemListElement"]:
                from html import escape
                self.assertIn(escape(i["name"]),nav)
            self.assertEqual(nav.count('aria-current="page"'),1)
            body=re.search(r'<section class="stay-questions">.*?</section>',raw,re.S).group()
            self.assertEqual(body.count("<dt>"),2)
            self.assertEqual(body.count('href="/"'),1)
            self.assertNotRegex(raw,r'(?i)aggregateRating|"offers"|availabilityChecking|telemetry|gtag')

    def test_same_context_and_one_explicit_inquiry(self):
        for route in MODULES:
            raw=(SITE/route).read_text()
            body=re.search(r'<section class="stay-planning">.*?</section>',raw,re.S).group()
            self.assertEqual(body.count('href="/"'),1)
            expected="/contact.html?lang=fr#enquiry" if route.startswith("fr/") else "/contact.html#enquiry"
            self.assertEqual(body.count(expected),1)
            self.assertEqual(body.count("#enquiry"),1)

if __name__=="__main__":
    unittest.main()
