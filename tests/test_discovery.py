import unittest

from msrp_crawler.discovery import _clean_search_result_url, _extract_candidate_links


class DiscoveryTests(unittest.TestCase):
    def test_extract_candidate_links_filters_for_price_hints(self) -> None:
        html = """
        <a href='/about'>About</a>
        <a href='/models/sedan'>Models</a>
        <a href='https://example.com/pricing'>Pricing</a>
        <a href='javascript:void(0)'>Ignore</a>
        """
        links = _extract_candidate_links("https://oem.example", html)
        self.assertEqual(
            links,
            [
                "https://oem.example/models/sedan",
                "https://example.com/pricing",
            ],
        )

    def test_clean_search_result_url_google_redirect(self) -> None:
        redirected = "https://www.google.com/url?q=https%3A%2F%2Fglobal.toyota%2Fen%2F&sa=U"
        self.assertEqual(_clean_search_result_url(redirected), "https://global.toyota/en/")


if __name__ == "__main__":
    unittest.main()
