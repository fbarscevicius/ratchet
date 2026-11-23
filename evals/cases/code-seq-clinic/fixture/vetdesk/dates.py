"""Ages."""


def age_on(born_on, day):
    """Whole years from born_on to day. The birthday itself counts; 29 February counts on 1 March."""
    years = day.year - born_on.year
    if (day.month, day.day) < (born_on.month, born_on.day):
        years -= 1
    return years
