import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from maze import parse_feed, ranked, write_reports, feed_url

NOW = datetime(2026, 12, 13, 20, 0, tzinfo=timezone.utc)

RSS = b'''<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Agency hiring remote short-form video editor</title><link>https://news.google.com/articles/test1</link><pubDate>Sun, 13 Dec 2026 19:00:00 GMT</pubDate></item>
<item><title>Agency hiring remote short-form video editor</title><link>https://news.google.com/articles/test2</link><pubDate>Sun, 13 Dec 2026 19:00:00 GMT</pubDate></item>
<item><title>Best video editing tips this year</title><link>https://news.google.com/articles/tips</link><pubDate>Sun, 13 Dec 2026 19:00:00 GMT</pubDate></item>
<item><title>Looking for a freelance AI video editor</title><link>https://news.google.com/articles/old</link><pubDate>Sun, 01 Nov 2026 19:00:00 GMT</pubDate></item>
</channel></rss>'''

class MazeTests(unittest.TestCase):
    def test_query_is_encodable_and_https(self):
        self.assertTrue(feed_url('video editor "hiring"').startswith('https://news.google.com/rss/search?'))

    def test_only_recent_buyer_signals_and_deduplication(self):
        items = parse_feed(RSS, 'fixture')
        self.assertEqual(len(items), 4)
        rows = ranked(items, NOW)
        self.assertEqual(len(rows), 1)
        self.assertGreaterEqual(rows[0]['score'], 70)
        self.assertIn('UNVERIFIED', rows[0]['status'])

    def test_report_does_not_claim_sales(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = ranked(parse_feed(RSS, 'fixture'), NOW)
            write_reports(rows, ['Sample failure'], Path(directory), NOW)
            content = (Path(directory) / 'report.md').read_text()
            self.assertIn('unverified', content.lower())
            self.assertIn('No messages were sent', content)
            self.assertIn('Sample failure', content)
            self.assertTrue((Path(directory) / 'candidates.csv').exists())
            self.assertTrue((Path(directory) / 'run.json').exists())

if __name__ == '__main__':
    unittest.main()
