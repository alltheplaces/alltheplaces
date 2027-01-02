import time

import pytest

from locations import hours
from locations.hours import (
    CLOSED_FR,
    CLOSED_IT,
    DAYS,
    DAYS_BG,
    DAYS_DE,
    DAYS_DK,
    DAYS_ES,
    DAYS_FR,
    DAYS_HU,
    DAYS_IT,
    DAYS_PL,
    DAYS_RU,
    DAYS_TR,
    DAYS_UA,
    DELIMITERS_DE,
    DELIMITERS_ES,
    DELIMITERS_FR,
    DELIMITERS_IT,
    DELIMITERS_RU,
    NAMED_DAY_RANGES_DK,
    NAMED_DAY_RANGES_IT,
    NAMED_DAY_RANGES_RU,
    NAMED_TIMES_IT,
    NAMED_TIMES_RU,
    OpeningHours,
    _normalise_hour_over_24,
    day_range,
    sanitise_day,
)


def test_day_range():
    for day in DAYS:
        assert day_range(day, day) == [day]
    for day, next_day in zip(DAYS, DAYS[1:] + DAYS[:1]):
        assert sorted(day_range(next_day, day), key=DAYS.index) == DAYS


def test_duplicates():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "17:00")
    o.add_range("Mo", "07:00", "17:00")

    assert o.as_opening_hours() == "Mo 07:00-17:00"


def test_times():
    o = OpeningHours()
    o.add_range("Mo", time.strptime("07:00", "%H:%M"), time.strptime("17:00", "%H:%M"))
    o.add_range("Tu", "09:00", "19:00")
    # Invalid ranges which should be ignored (single times, not ranges).
    o.add_range("We", "00:00", "00:00")
    o.add_range("Th", "15:55", "15:55")

    assert o.as_opening_hours() == "Mo 07:00-17:00; Tu 09:00-19:00"


def test_two_ranges():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "17:00")
    o.add_range("Tu", "07:00", "17:00")
    o.add_range("We", "07:00", "17:00")

    o.add_range("Fr", "08:00", "17:00")
    o.add_range("Sa", "08:00", "17:00")

    assert o.as_opening_hours() == "Mo-We 07:00-17:00; Fr-Sa 08:00-17:00"


def test_mixed_ranges():
    o = OpeningHours()
    o.add_range("Mo", "08:00", "17:00")
    o.add_range("Tu", "08:00", "17:00")
    o.add_range("We", "09:00", "18:00")
    o.add_range("Th", "09:00", "18:00")
    o.add_range("Fr", "07:00", "17:00")
    o.add_range("Su", "09:00", "17:00")

    assert o.as_opening_hours() == "Mo-Tu 08:00-17:00; We-Th 09:00-18:00; Fr 07:00-17:00; Su 09:00-17:00"


def test_closed_sunday():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "17:00")
    o.add_range("Tu", "07:00", "17:00")
    o.add_range("We", "07:00", "17:00")
    o.add_range("Th", "07:00", "17:00")
    o.add_range("Fr", "07:00", "17:00")
    o.add_range("Sa", "07:00", "17:00")

    assert o.as_opening_hours() == "Mo-Sa 07:00-17:00"


def test_closed_tuesday():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "17:00")
    o.add_range("We", "07:00", "17:00")
    o.add_range("Th", "07:00", "17:00")
    o.add_range("Fr", "07:00", "17:00")
    o.add_range("Sa", "07:00", "17:00")
    o.add_range("Su", "07:00", "17:00")

    assert o.as_opening_hours() == "Mo,We-Su 07:00-17:00"


def test_twentyfour_seven():
    o = OpeningHours()
    o.add_range("Mo", "0:00", "23:59")
    o.add_range("Tu", "0:00", "23:59")
    o.add_range("We", "0:00", "23:59")
    o.add_range("Th", "0:00", "23:59")
    o.add_range("Fr", "0:00", "23:59")
    o.add_range("Sa", "0:00", "23:59")
    o.add_range("Su", "0:00", "23:59")

    assert o.as_opening_hours() == "Mo-Su 00:00-24:00"


def test_no_opening_hours():
    o = OpeningHours()
    assert o.as_opening_hours() == ""


def test_multiple_times():
    o = OpeningHours()
    o.add_range("Mo", "08:00", "12:00")
    o.add_range("Mo", "13:00", "17:30")
    assert o.as_opening_hours() == "Mo 08:00-12:00,13:00-17:30"

    o2 = OpeningHours()
    o2.add_range("Tu", "09:00", "12:00")
    o2.add_range("Tu", "15:00", "17:00")
    assert o2.as_opening_hours() == "Tu 09:00-12:00,15:00-17:00"

    o3 = OpeningHours()
    o3.add_range("Tu", "15:00", "17:00")
    o3.add_range("Tu", "09:00", "12:00")
    assert o3.as_opening_hours() == "Tu 09:00-12:00,15:00-17:00"


def test_simple_over_midnight():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "02:00")
    assert o.as_opening_hours() == "Mo 07:00-24:00; Tu 00:00-02:00"


def test_hours_over_midnight_overide_closed_days_on_next_day():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "02:00")
    o.set_closed("Tu")
    assert o.as_opening_hours() == "Mo 07:00-24:00; Tu 00:00-02:00"


def test_formatting_does_not_clear_a_closed_day_after_overnight_hours():
    o = OpeningHours()
    o.add_range("Mo", "18:00", "02:00")
    o.set_closed("Tu")
    assert o.as_opening_hours() == "Mo 18:00-24:00; Tu 00:00-02:00"
    o.set_closed("Mo")
    assert o.as_opening_hours() == "Mo-Tu closed"


def test_formatting_empty_hours_keeps_them_empty():
    o = OpeningHours()
    assert o.as_opening_hours() == ""
    assert not o


def test_hours_over_midnight_removed_when_start_day_set_to_closed():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "02:00")
    o.set_closed("Mo")
    assert o.as_opening_hours() == "Mo closed"


def test_over_midnight():
    o = OpeningHours()
    o.add_range("Mo", "07:00", "02:00")
    o.add_range("Tu", "07:00", "02:00")
    o.add_range("We", "07:00", "02:00")
    o.add_range("Th", "07:00", "02:00")
    o.add_range("Fr", "07:00", "02:00")
    o.add_range("Sa", "07:00", "02:00")
    o.add_range("Su", "05:00", "03:00")

    assert (
        o.as_opening_hours() == "Mo 00:00-03:00,07:00-24:00; Tu-Sa 00:00-02:00,07:00-24:00; Su 00:00-02:00,05:00-24:00"
    )


def test_over_24_close_hour():
    o = OpeningHours()
    o.add_range("Mo", "09:00", "25:00")
    assert o.as_opening_hours() == "Mo 09:00-24:00; Tu 00:00-01:00"


def test_over_24_open_next_day():
    o = OpeningHours()
    o.add_range("Mo", "25:00", "27:00")
    assert o.as_opening_hours() == "Tu 01:00-03:00"


def test_over_24_open_close_under_24():
    o = OpeningHours()
    o.add_range("Mo", "25:00", "6:00")
    assert o.as_opening_hours() == "Tu 01:00-06:00"


def test_normalise_hour_over_24_under_24():
    assert _normalise_hour_over_24("09:00") == ("09:00", False)


def test_normalise_hour_over_24_exact_24():
    assert _normalise_hour_over_24("24:00") == ("00:00", True)


def test_normalise_hour_over_24_over_24():
    assert _normalise_hour_over_24("26:30") == ("02:30", True)


def test_add_range_time_without_separator_raises():
    o = OpeningHours()
    with pytest.raises(ValueError):
        o.add_range("Mo", "25", "26")


def test_add_range_time_with_non_numeric_hour_raises():
    o = OpeningHours()
    with pytest.raises(ValueError):
        o.add_range("Mo", "ab:00", "10:00")


def test_add_range_accepts_several_time_formats():
    o = OpeningHours()
    formats = ["%I:%M%p", "%I:%M %p", "%I%p", "%I %p"]
    o.add_range("Mo", "9am", "5:30 PM", time_format=formats)
    o.add_range("Tu", "9 AM", "5pm", time_format=formats)
    assert o.as_opening_hours() == "Mo 09:00-17:30; Tu 09:00-17:00"


def test_add_range_single_time_format_does_not_fall_back():
    o = OpeningHours()
    with pytest.raises(ValueError):
        o.add_range("Mo", "9am", "5pm", time_format="%I:%M%p")


def test_add_range_no_matching_time_format_raises():
    o = OpeningHours()
    with pytest.raises(ValueError):
        o.add_range("Mo", "9am", "5pm", time_format=["%H:%M", "%I:%M%p"])


def test_till_midnight():
    o = OpeningHours()
    o.add_range("Mo", "11:00", "23:00")
    o.add_range("Tu", "11:00", "23:00")
    o.add_range("We", "11:00", "23:00")
    o.add_range("Th", "11:00", "23:00")
    o.add_range("Fr", "11:00", "24:00")
    o.add_range("Sa", "11:00", "24:00")
    o.add_range("Su", "11:00", "23:00")

    assert o.as_opening_hours() == "Mo-Th,Su 11:00-23:00; Fr-Sa 11:00-24:00"


def test_till_midnight_formatted_as_zero_hour():
    o = OpeningHours()
    o.add_range("Mo", "11:00", "0:00")

    assert o.as_opening_hours() == "Mo 11:00-24:00"


def test_till_midnight_formatted_as_twenty_four_hour():
    o = OpeningHours()
    o.add_range("Mo", "11:00", "24:00")

    assert o.as_opening_hours() == "Mo 11:00-24:00"


def test_till_midnight_formatted_in_other_unusual_formats():
    o = OpeningHours()
    o.add_range("Mo", "11:00:00", "00:00:00", time_format="%H:%M:%S")

    assert o.as_opening_hours() == "Mo 11:00-24:00"

    o = OpeningHours()
    o.add_range("Mo", "11:00:00", "0:00:00", time_format="%H:%M:%S")

    assert o.as_opening_hours() == "Mo 11:00-24:00"

    o = OpeningHours()
    o.add_range("Mo", "11:00:00", "24:00:00", time_format="%H:%M:%S")

    assert o.as_opening_hours() == "Mo 11:00-24:00"


def test_sanitise_days():
    assert sanitise_day("Mo") == "Mo"
    assert sanitise_day("Mon") == "Mo"
    assert sanitise_day("MONDAY") == "Mo"
    assert sanitise_day("schema.org/monday") == "Mo"
    assert sanitise_day("https://schema.org/monday") == "Mo"
    assert sanitise_day("http://schema.org/monday") == "Mo"
    assert sanitise_day("http://purl.org/goodrelations/v1#Monday") == "Mo"
    assert sanitise_day("   Monday ") == "Mo"
    assert sanitise_day("not_a_day") is None
    assert sanitise_day("пон", DAYS_BG) == "Mo"
    assert sanitise_day("Съб. ", DAYS_BG) == "Sa"
    assert sanitise_day("Съб. ", DAYS_DE) is None
    assert sanitise_day("Mo", DAYS_DE) == "Mo"
    assert sanitise_day("Do", DAYS_DE) == "Th"
    assert sanitise_day("пн", DAYS_UA) == "Mo"
    assert sanitise_day("Нд.", DAYS_UA) == "Su"
    assert sanitise_day("середа", DAYS_UA) == "We"


DAY_MAPPERS = {
    name: value for name, value in vars(hours).items() if isinstance(value, dict) and name.startswith("DAYS_")
}


@pytest.mark.parametrize("days", DAY_MAPPERS.values(), ids=DAY_MAPPERS.keys())
def test_day_names_in_any_case(days):
    for name, day in days.items():
        for text in (name, name.lower(), name.upper()):
            assert sanitise_day(text, days) == day, text
            o = OpeningHours()
            o.add_ranges_from_string(f"{text}: 09:00-17:00", days=days)
            assert o.as_opening_hours() == f"{day} 09:00-17:00", text


def test_day_names_in_turkish_capitals():
    o = OpeningHours()
    o.add_ranges_from_string("PAZARTESİ-CUMARTESİ: 09:00-17:00", days=DAYS_TR)
    assert o.as_opening_hours() == "Mo-Sa 09:00-17:00"


def test_opening_hours_closed():
    oh = OpeningHours()
    oh.set_closed("Su")
    assert oh.as_opening_hours() == "Su closed"
    oh.set_closed(DAYS)
    assert oh.as_opening_hours() == "Mo-Su closed"


def test_add_ranges_from_string():
    o = OpeningHours()
    o.add_ranges_from_string("Monday-Wednesday: 5pm - 7pm")
    o.add_ranges_from_string("Monday-Wednesday 08:00-14:00")
    o.add_ranges_from_string("Monday to Tuesday: 15:00:01 to 16:35")
    o.add_ranges_from_string("Thurs 2PM-6:30P.M.")
    o.add_ranges_from_string(" Fri    9 a.m.  -  11am ")
    o.add_ranges_from_string("Weekends: 8:00 AM to 6:00 PM")
    assert (
        o.as_opening_hours()
        == "Mo-Tu 08:00-14:00,15:00-16:35,17:00-19:00; We 08:00-14:00,17:00-19:00; Th 14:00-18:30; Fr 09:00-11:00; Sa-Su 08:00-18:00"
    )

    o = OpeningHours()
    o.add_ranges_from_string("Monday to Thursday 7am to 7pm, Friday 12am to 11:59pm, Weekends CLOSED")
    assert o.as_opening_hours() == "Mo-Th 07:00-19:00; Fr 00:00-24:00; Sa-Su closed"

    o = OpeningHours()
    o.add_ranges_from_string("Monday to Tuesday 0:45 AM to 11:45 PM")
    assert o.as_opening_hours() == "Mo-Tu 00:45-23:45"

    o = OpeningHours()
    o.add_ranges_from_string("Sunday to Thursday 0800-1400, Wed-Sat 1300-1800")
    assert o.as_opening_hours() == "Mo-Tu,Su 08:00-14:00; We-Th 08:00-14:00,13:00-18:00; Fr-Sa 13:00-18:00"

    o = OpeningHours()
    o.add_ranges_from_string("Monday - Sunday: 00:00 - 23:59")
    assert o.as_opening_hours() == "Mo-Su 00:00-24:00"

    o = OpeningHours()
    o.add_ranges_from_string("Monday: 08:00 - Midday, 14:00 - Midnight   tue-sat: Midnight-0800")
    assert o.as_opening_hours() == "Mo 08:00-12:00,14:00-24:00; Tu-Sa 00:00-08:00"

    o = OpeningHours()
    o.add_ranges_from_string("Wed 2am-3am, 11am-1pm, 6pm-7pm, Thu midday-3:30pm 4:30pm-5:15pm")
    assert o.as_opening_hours() == "We 02:00-03:00,11:00-13:00,18:00-19:00; Th 12:00-15:30,16:30-17:15"

    o = OpeningHours()
    o.add_ranges_from_string(
        "MON-THU: 8:00 - 8:00 PM FRI: 8:00 AM - 10:00 PM SAT: 9:00 AM - 10:00 PM SUN: 9:00 AM - 8:00 PM"
    )
    assert o.as_opening_hours() == "Mo-Th 08:00-20:00; Fr 08:00-22:00; Sa 09:00-22:00; Su 09:00-20:00"

    o = OpeningHours()
    o.add_ranges_from_string("Mon-Thu: 9-5 PM, Fri: 12-8 AM, Sat: 12:30-6, Sun: 12-5 PM")
    assert o.as_opening_hours() == "Mo-Th 09:00-17:00; Fr 00:00-08:00; Sa 12:30-18:00; Su 12:00-17:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "Lunes a Domingo: 11:00 a 20:30 / Viernes y Sábado: 11:00 a 21:00",
        days=DAYS_ES,
        named_day_ranges={},
        delimiters=DELIMITERS_ES,
    )
    o.add_ranges_from_string(
        "Lunes a Sábado de 09:00 a 10:15 / Domingo de 09:00:00 a 10:00:00",
        days=DAYS_ES,
        named_day_ranges={},
        delimiters=DELIMITERS_ES,
    )
    assert (
        o.as_opening_hours()
        == "Mo-Th 09:00-10:15,11:00-20:30; Fr-Sa 09:00-10:15,11:00-20:30,11:00-21:00; Su 09:00-10:00,11:00-20:30"
    )

    o = OpeningHours()
    o.add_ranges_from_string(
        "{Sun|056:00AM-08:00PM}{Mon|05:00AM-09:00PM}{Tue|05:00AM-09:00PM}{Wed|05:00AM-09:00PM}{Thu|05:00AM-09:00PM}{Fri|05:00AM-09:00PM}{Sat|c}"
    )
    assert o.as_opening_hours() == "Mo-Fr 05:00-21:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "{Sun|056:00AM-08:00PM}{Mon|05:00AM-09:00PM}{Tue|05:00AM-09:00PM}{Wed|05:00AM-09:00PM}{Thu|05:00AM-09:00PM}{Fri|05:00AM-09:00PM}{Sat|c}",
        closed=["c"],
    )
    assert o.as_opening_hours() == "Mo-Fr 05:00-21:00; Sa closed"

    o = OpeningHours()
    o.add_ranges_from_string("Mo-Tu 06-12,We 14-18:30,Th 09-17,Fr 04-24,Sa-Su 00:00-11:59")
    assert (
        o.as_opening_hours() == "Mo-Tu 06:00-12:00; We 14:00-18:30; Th 09:00-17:00; Fr 04:00-24:00; Sa-Su 00:00-11:59"
    )

    o = OpeningHours()
    o.add_ranges_from_string(
        "[по будням: 10:00 - 21:00], [в субботу: 10:00 - 20:00], [в воскресенье: 10:00 - 21:00]",
        DAYS_RU,
        NAMED_DAY_RANGES_RU,
        NAMED_TIMES_RU,
        DELIMITERS_RU,
    )
    assert o.as_opening_hours() == "Mo-Fr,Su 10:00-21:00; Sa 10:00-20:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "pon.-sob. 10:00-18:00",
        DAYS_PL,
    )
    assert o.as_opening_hours() == "Mo-Sa 10:00-18:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "pn - pt 11:00 - 19:00",
        DAYS_PL,
    )
    assert o.as_opening_hours() == "Mo-Fr 11:00-19:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "pon-pt 08:00-19:00<br>sob 09:00-15:00",
        DAYS_PL,
    )
    assert o.as_opening_hours() == "Mo-Fr 08:00-19:00; Sa 09:00-15:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "lun 08:00-13:00;giorni feriali dalle 14:00 fino alle 18:00; prefestivi 12:00-16:00; domenica chiusi",
        DAYS_IT,
        NAMED_DAY_RANGES_IT,
        NAMED_TIMES_IT,
        DELIMITERS_IT,
        CLOSED_IT,
    )
    assert o.as_opening_hours() == "Mo 08:00-13:00,14:00-18:00; Tu-Fr 14:00-18:00; Sa 12:00-16:00; Su closed"

    o = OpeningHours()
    o.add_ranges_from_string(
        "tutti i giorni 08:00-13:00; feriali 15-18",
        DAYS_IT,
        NAMED_DAY_RANGES_IT,
        NAMED_TIMES_IT,
        DELIMITERS_IT,
        CLOSED_IT,
    )
    assert o.as_opening_hours() == "Mo-Fr 08:00-13:00,15:00-18:00; Sa-Su 08:00-13:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "all days 08:00-13:00; WEEKDAYS 15-18; friday closed",
    )
    assert o.as_opening_hours() == "Mo-Th 08:00-13:00,15:00-18:00; Fr closed; Sa-Su 08:00-13:00"

    o = OpeningHours()
    o.add_ranges_from_string(
        "Orario settimanale: lun - ven 9:00 - 13:00 / 15:00 - 19:30\nOrario continuato: sab 09:00 - 19:30Orario domenicale: 10:00 - 13:00 / 15:00 - 19:30",
        DAYS_IT,
        NAMED_DAY_RANGES_IT,
        NAMED_TIMES_IT,
        DELIMITERS_IT,
        CLOSED_IT,
    )
    assert o.as_opening_hours() == "Mo-Fr 09:00-13:00,15:00-19:30; Sa 09:00-19:30; Su 10:00-13:00,15:00-19:30"


def test_add_ranges_from_string_danish_weekdays():
    o = OpeningHours()
    o.add_ranges_from_string("Hverdage 10:00-18:00 Lørdag 10:00-16:00", DAYS_DK, NAMED_DAY_RANGES_DK)
    assert o.as_opening_hours() == "Mo-Fr 10:00-18:00; Sa 10:00-16:00"


def test_add_ranges_from_string_hungarian_sunday():
    o = OpeningHours()
    o.add_ranges_from_string("Hé-Pé 9:00-18:00 Szo 9:00-13:00 Va 10:00-12:00", DAYS_HU)
    assert o.as_opening_hours() == "Mo-Fr 09:00-18:00; Sa 09:00-13:00; Su 10:00-12:00"


def test_oh_as_bool():
    # https://github.com/alltheplaces/alltheplaces/pull/8779#issue-2395034394
    o = OpeningHours()
    assert not o

    o = OpeningHours()
    o.add_range("Mo", "09:00", "17:00")
    assert o

    o = OpeningHours()
    o.set_closed("Mo")
    assert o


@pytest.mark.parametrize(
    "ranges_string,kwargs,expected",
    [
        ("Thursday to Monday 10:00-17:00", {}, "Mo,Th-Su 10:00-17:00"),
        ("Fri-Mon 9am-12pm, 1pm-5pm", {}, "Mo,Fr-Su 09:00-12:00,13:00-17:00"),
        ("Wed-Fri 9:00-17:00, Sat - Tue: Closed", {}, "Mo-Tu,Sa-Su closed; We-Fr 09:00-17:00"),
        ("Do bis Mo 9:00-17:00", {"days": DAYS_DE, "delimiters": DELIMITERS_DE}, "Mo,Th-Su 09:00-17:00"),
        ("Jueves a Lunes 9:00 a 17:00", {"days": DAYS_ES, "delimiters": DELIMITERS_ES}, "Mo,Th-Su 09:00-17:00"),
    ],
)
def test_add_ranges_from_string_wrapping_around_the_week(ranges_string, kwargs, expected):
    o = OpeningHours()
    o.add_ranges_from_string(ranges_string, **kwargs)
    assert o.as_opening_hours() == expected


@pytest.mark.parametrize(
    "ranges_string,kwargs",
    [
        ("Fri and Mon 9:00-17:00", {}),
        ("Viernes y Lunes 9:00 a 17:00", {"days": DAYS_ES, "delimiters": DELIMITERS_ES}),
        ("ven, lun 9:00-17:00", {"days": DAYS_IT, "delimiters": DELIMITERS_IT}),
    ],
)
def test_add_ranges_from_string_two_days_do_not_wrap_around_the_week(ranges_string, kwargs):
    o = OpeningHours()
    o.add_ranges_from_string(ranges_string, **kwargs)
    assert o.day_hours["Mo"]
    assert not o.day_hours["Sa"]
    assert not o.day_hours["Su"]


def test_alternating_days_are_grouped():
    o = OpeningHours()
    for day in ["Mo", "We", "Fr"]:
        o.add_range(day, "08:00", "12:00")
        o.add_range(day, "12:30", "15:30")
    o.set_closed(["Tu", "Th", "Sa", "Su"])
    assert o.as_opening_hours() == "Mo,We,Fr 08:00-12:00,12:30-15:30; Tu,Th,Sa-Su closed"


def test_parsed_midnight_closing_time():
    hours = OpeningHours()
    hours.add_range("Su", time.strptime("18:00", "%H:%M"), time.strptime("00:00", "%H:%M"))
    hours.set_closed("Mo")
    assert hours.as_opening_hours() == "Mo closed; Su 18:00-24:00"


def test_parsed_midnight_to_midnight_is_ignored():
    hours = OpeningHours()
    midnight = time.strptime("00:00", "%H:%M")
    hours.add_range("Mo", midnight, midnight)
    assert hours.as_opening_hours() == ""


@pytest.mark.parametrize(
    "ranges_string,expected",
    [
        # A. `h` time notation
        ("Du lundi au vendredi : 9h30 - 19h", "Mo-Fr 09:30-19:00"),
        ("Du lundi au dimanche de 07h00 - 21h00", "Mo-Su 07:00-21:00"),
        (
            "Lu - Sa 07h00 - 20h00 / Dimanche et jours fériés 09h00 - 19h00",
            "Mo-Sa 07:00-20:00; Su 09:00-19:00",
        ),
        ("Lundi 08 h 00 - 12 h 00", "Mo 08:00-12:00"),
        ("Lundi 08 h 30 - 12 h 00 Lundi 14 h 00 - 18 h 00", "Mo 08:30-12:00,14:00-18:00"),
        ("Lundi 11h00 - 15h00 15h00 - 22h00", "Mo 11:00-15:00,15:00-22:00"),
        ("Lundi 12h00 - 15h00 15h00 - 00h00", "Mo 12:00-15:00,15:00-24:00"),
        # B. Always open idioms
        ("24h/24 7j/7", "Mo-Su 00:00-24:00"),
        ("24h / 24 ~ 7 jours / 7", "Mo-Su 00:00-24:00"),
        ("24/24 7/7", "Mo-Su 00:00-24:00"),
        ("non stop", "Mo-Su 00:00-24:00"),
        ("centre ouvert 7J/7 et 24H/24", "Mo-Su 00:00-24:00"),
        ("24h / 24 - 7 jours / 7", "Mo-Su 00:00-24:00"),
        # C. All-week phrase around one time span
        ("6h-22h ~ 7 jours / 7", "Mo-Su 06:00-22:00"),
        ("07h00-22h00 / 7 Jours sur 7", "Mo-Su 07:00-22:00"),
        ("6h30-23h00 7J/7", "Mo-Su 06:30-23:00"),
        ("7 jours sur 7 - 7 H-22H", "Mo-Su 07:00-22:00"),
        ("Tous les jours de 7h à 21h", "Mo-Su 07:00-21:00"),
        ("de 6h à 22h30 tous les jours", "Mo-Su 06:00-22:30"),
        ("6h-22h tous les jours y compris les jours fériés", "Mo-Su 06:00-22:00"),
        # D. Time span stated before the day range
        ("7h-20h du lu-sa, 8h-18h dimanche et jours fériés", "Mo-Sa 07:00-20:00; Su 08:00-18:00"),
        ("5h-21h du lu-sa, 8h-21h le dimanche, fermé les jours fériés", "Mo-Sa 05:00-21:00; Su 08:00-21:00"),
        (
            "7h-21h du lu-ve, 8h-19h sa, 12h-16h dimanche et jours fériés",
            "Mo-Fr 07:00-21:00; Sa 08:00-19:00; Su 12:00-16:00",
        ),
        ("7h-22h du lu-sa, fermé dimanche et jours fériés", "Mo-Sa 07:00-22:00; Su closed"),
        ("07H00 - 20H00 fermée le dimanche", "Mo-Sa 07:00-20:00; Su closed"),
        (
            "8h30 à 19h du lundi au samedi, 8h30-12h30 dimanches et jours fériés",
            "Mo-Sa 08:30-19:00; Su 08:30-12:30",
        ),
        # E. `de X à Y`, bare `a` for `à`
        ("du lundi au samedi de 8h a 20 h dimanche de 9h a 12h", "Mo-Sa 08:00-20:00; Su 09:00-12:00"),
        # F. Bare time span, no day mentioned
        ("7h-20h", "Mo-Su 07:00-20:00"),
        ("07h00 / 22h00", "Mo-Su 07:00-22:00"),
        # G. `et` as a day-list connector (not a range unless `entre ... et ...`)
        ("Samedi et Dimanche : Fermé", "Sa-Su closed"),
        ("lundi et mercredi : 9h-12h", "Mo,We 09:00-12:00"),
        ("entre lundi et mercredi : 9h-12h", "Mo-We 09:00-12:00"),
        # H. Bare space-separated times with no delimiter
        ("Lundi : 13h 14h 18h 19h", "Mo 13:00-14:00,18:00-19:00"),
        ("Lundi 12h00 23h00", "Mo 12:00-23:00"),
        # I. Regression guards & additional edge cases
        ("Le samedi : 10 à 20h", "Sa 10:00-20:00"),
        ("Lundi : 07:30 - 18:30", "Mo 07:30-18:30"),
        ("Dimanche : fermé", "Su closed"),
        ("Lundi-Samedi 9h-19h non stop", "Mo-Sa 09:00-19:00"),
        # J. Separator between the days and their first value
        ("Du lundi au vendredi, de 9h à 18h", "Mo-Fr 09:00-18:00"),
        ("Du lundi au vendredi; de 9h à 18h", "Mo-Fr 09:00-18:00"),
        ("Du lundi au vendredi / de 9h à 18h", "Mo-Fr 09:00-18:00"),
        ("Dimanche, fermé", "Su closed"),
        ("Dimanche; fermé", "Su closed"),
        ("Dimanche / fermé", "Su closed"),
        # K. Exclusions are not supported
        ("Tous les jours sauf le dimanche de 9h à 19h", ""),
        ("Tous les jours sauf jours fériés de 9h à 19h", "Mo-Su 09:00-19:00"),
        # L. Holiday clauses are dropped along with their times
        ("Lundi au samedi 9h-19h; jours fériés 10h-12h", "Mo-Sa 09:00-19:00"),
        ("Lundi au samedi 9h-19h et jours fériés 10h-12h", "Mo-Sa 09:00-19:00"),
        ("9h-19h du lundi au samedi, 10h-12h les jours fériés", "Mo-Sa 09:00-19:00"),
        ("Lundi au samedi 9h-19h; Dimanche, jours fériés : fermé", "Mo-Sa 09:00-19:00; Su closed"),
        ("Tous les jours, jours fériés inclus, de 9h à 18h", "Mo-Su 09:00-18:00"),
        ("9h-19h; jours fériés 10h-12h", "Mo-Su 09:00-19:00"),
    ],
)
def test_add_ranges_from_string_french_locale(ranges_string, expected):
    o = OpeningHours()
    o.add_ranges_from_string(ranges_string, locale="fr")
    assert o.as_opening_hours() == expected


def test_add_ranges_from_string_french_locale_with_explicit_kwargs():
    o = OpeningHours()
    o.add_ranges_from_string(
        "Samedi et Dimanche : Fermé",
        days=DAYS_FR,
        named_day_ranges={},
        delimiters=DELIMITERS_FR,
        closed=CLOSED_FR,
        locale="fr_FR",
    )
    assert o.as_opening_hours() == "Sa-Su closed"


def test_add_ranges_from_string_unknown_locale_raises():
    o = OpeningHours()
    with pytest.raises(ValueError):
        o.add_ranges_from_string("Monday 09:00-17:00", locale="xx")
