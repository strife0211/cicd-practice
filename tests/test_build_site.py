from build_site import format_result


def test_whole_number_has_no_decimal_point():
    assert format_result(4.0) == "4"


def test_decimal_is_kept():
    assert format_result(2.5) == "2.5"