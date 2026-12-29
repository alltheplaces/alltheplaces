from ci.list_spiders import longest_first


def test_longest_first_orders_by_previous_duration_then_name():
    spiders = ["b_us", "a_us", "slow_us", "new_us"]
    durations = {"a_us": 10, "b_us": 10, "slow_us": 3600}

    assert longest_first(spiders, durations) == ["slow_us", "a_us", "b_us", "new_us"]
