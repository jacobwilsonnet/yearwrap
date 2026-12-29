"""A calendar year in the local time zone, with a real start and a real end."""

from datetime import date, datetime, timedelta

# Apple databases count from 2001-01-01 UTC.
APPLE_EPOCH = 978307200


def default_year(now):
    """The current year, or last year while it is still January."""
    return now.year - 1 if now.month == 1 else now.year


class Period:
    def __init__(self, year, now=None):
        now = now or datetime.now()
        self.year = year
        self.start = datetime(year, 1, 1)
        self.end = datetime(year + 1, 1, 1)  # exclusive
        self.complete = now >= self.end
        self.first_day = date(year, 1, 1)
        self.last_day = date(year, 12, 31) if self.complete else now.date()
        # Naive datetimes are local, so timestamp() applies the local zone and DST.
        self.start_ts = self.start.timestamp()
        self.end_ts = self.end.timestamp()

    @property
    def days(self):
        """Days of the year that have happened so far."""
        return max(1, (self.last_day - self.first_day).days + 1)

    @property
    def midpoint(self):
        return self.first_day + timedelta(days=self.days // 2)


def through_same_day(daily, last_day):
    """Total of {iso date: n} up to the same month and day as last_day.

    Lets an unfinished year be compared with the same stretch of an earlier one.
    """
    cutoff = last_day.strftime("%m-%d")
    return sum(n for day, n in daily.items() if day[5:] <= cutoff)
