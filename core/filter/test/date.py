# Regression guard for: the date filter failed on dates such as 31 February
from datetime import datetime

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings


def test_a_day_past_the_end_of_the_month_means_its_last_day(filepath):
    date = get_from_cache(LibraryExportSettings).filter_date.before
    date.year, date.month, date.day = 2024, 2, 31

    assert date.to_datetime().date() == datetime(2024, 2, 29).date()
