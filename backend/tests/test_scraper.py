from app.scraper.bulletin import NYU_Bulletin_Scraper


def test_bulletin_parser_regex():
    scraper = NYU_Bulletin_Scraper("http://example.com")

    # Test valid credits string
    test_credits = "4.000 Credits"
    match = scraper.credits_pattern.search(test_credits)
    assert match is not None
    assert float(match.group(1)) == 4.0

    # Test float credits
    test_credits_float = "3.5 Credits"
    match = scraper.credits_pattern.search(test_credits_float)
    assert match is not None
    assert float(match.group(1)) == 3.5

    # Test mixed text
    test_mixed = "Variable 1-4 credits"
    match = scraper.credits_pattern.search(test_mixed)
    assert match is not None
    assert float(match.group(1)) == 1.0  # First match
