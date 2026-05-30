"""
Tests for billing.calculator.
"""

from datetime import datetime

import pytest

from billing.calculator import (
    apply_coupon,
    apply_dynamic_tax,
    apply_loyalty_discount,
    booking_fee,
    bulk_discount,
    cap_price,
    compute_bulk_total,
    compute_refund,
    compute_subtotal,
    compute_total,
    convert_currency,
    is_weekend_rate,
    loyalty_points_earned,
    parse_iso_date,
    price_with_tax,
    round_money,
    split_payment,
    tax_breakdown,
    validate_coupon,
    validate_tax_number,
)


class TestPriceWithTax:
    @pytest.mark.parametrize(
        ("net", "expected"),
        [
            (0.0, 0.0),
            (10.0, 12.1),
            (19.995, 24.19),
        ],
    )
    def test_non_negative_values_are_taxed_and_rounded(self, net, expected):
        assert price_with_tax(net) == expected

    @pytest.mark.parametrize("negative", [-0.01, -1.0, -100])
    def test_negative_raises(self, negative):
        with pytest.raises(ValueError) as exc_info:
            price_with_tax(negative)
        assert str(exc_info.value) == "net must be non‑negative"


class TestApplyCoupon:
    @pytest.mark.parametrize(
        ("coupon", "expected"),
        [
            ("SPORT10", 90.0),
            ("sport10", 90.0),
            ("NEWUSER5", 95.0),
            ("BLACKFRIDAY", 75.0),
        ],
    )
    def test_valid_coupon_is_case_insensitive(self, coupon, expected):
        assert apply_coupon(100.0, coupon) == expected

    @pytest.mark.parametrize("coupon", [None, "", "NOPE"])
    def test_missing_or_invalid_coupon_keeps_price(self, coupon):
        assert apply_coupon(123.45, coupon) == 123.45

    def test_coupon_discount_rounds_half_up(self):
        assert apply_coupon(10.05, "NEWUSER5") == 9.55


class TestPipeline:
    def test_happy_flow_eur(self):
        assert compute_total(10.0, 2) == 25.41

    def test_happy_flow_with_coupon(self):
        assert compute_total(10.0, 2, "SPORT10") == 22.87

    def test_compute_total_rejects_invalid_quantity(self):
        with pytest.raises(ValueError) as exc_info:
            compute_total(10.0, 0)
        assert str(exc_info.value) == "qty must be positive"


class TestSubtotalAndFees:
    @pytest.mark.parametrize(
        ("unit_price", "qty", "expected"),
        [
            (7.25, 1, 7.25),
            (7.25, 3, 21.75),
            (0.335, 3, 1.01),
        ],
    )
    def test_compute_subtotal_multiplies_and_rounds(self, unit_price, qty, expected):
        assert compute_subtotal(unit_price, qty) == expected

    @pytest.mark.parametrize("qty", [0, -1])
    def test_compute_subtotal_requires_positive_quantity(self, qty):
        with pytest.raises(ValueError) as exc_info:
            compute_subtotal(10.0, qty)
        assert str(exc_info.value) == "qty must be positive"

    @pytest.mark.parametrize(("qty", "expected"), [(0, 0.0), (1, 0.5), (3, 1.5)])
    def test_booking_fee_is_per_ticket(self, qty, expected):
        assert booking_fee(qty) == expected


class TestCouponsAndValidation:
    @pytest.mark.parametrize("code", ["SPORT10", "sport10", "newuser5", "BLACKFRIDAY"])
    def test_validate_coupon_accepts_known_codes_case_insensitively(self, code):
        assert validate_coupon(code) is True

    @pytest.mark.parametrize("code", ["", "SPORT11", "BLACK-FRIDAY"])
    def test_validate_coupon_rejects_unknown_codes(self, code):
        assert validate_coupon(code) is False


class TestSplitPayment:
    def test_split_payment_even_parts(self):
        assert split_payment(12.0, 3) == [4.0, 4.0, 4.0]

    def test_split_payment_adjusts_last_part_to_preserve_total(self):
        amounts = split_payment(10.0, 3)

        assert amounts == [3.33, 3.33, 3.34]
        assert round_money(sum(amounts)) == 10.0

    def test_split_payment_single_part(self):
        assert split_payment(7.235, 1) == [7.24]

    @pytest.mark.parametrize("parts", [0, -2])
    def test_split_payment_requires_positive_parts(self, parts):
        with pytest.raises(ValueError) as exc_info:
            split_payment(10.0, parts)
        assert str(exc_info.value) == "parts must be > 0"


class TestCurrencyConversion:
    @pytest.mark.parametrize(
        ("currency", "expected"),
        [
            ("EUR", 92.0),
            ("eur", 92.0),
            ("USD", 100.0),
            ("GBP", 80.0),
        ],
    )
    def test_convert_currency_uses_supported_rates_case_insensitively(
        self, currency, expected
    ):
        assert convert_currency(92.0, currency) == expected

    def test_convert_currency_rounds_half_up(self):
        assert convert_currency(1.0, "GBP") == 0.87

    def test_convert_currency_rejects_unknown_currency(self):
        with pytest.raises(KeyError) as exc_info:
            convert_currency(1.0, "JPY")
        assert exc_info.value.args == ("Unsupported currency JPY",)


class TestDatesAndRates:
    def test_parse_iso_date_returns_datetime_with_time(self):
        parsed = parse_iso_date("2026-05-30T13:45:12")

        assert parsed == datetime(2026, 5, 30, 13, 45, 12)

    @pytest.mark.parametrize(
        ("date", "expected"),
        [
            (datetime(2026, 5, 29), False),
            (datetime(2026, 5, 30), True),
            (datetime(2026, 5, 31), True),
        ],
    )
    def test_weekend_rate_is_true_only_for_saturday_and_sunday(self, date, expected):
        assert is_weekend_rate(date) is expected


class TestRefundsAndDiscounts:
    @pytest.mark.parametrize(
        ("total_paid", "percentage", "expected"),
        [
            (123.45, 0.0, 0.0),
            (123.45, 1.0, 123.45),
            (123.45, 0.5, 61.73),
        ],
    )
    def test_compute_refund_accepts_percentage_boundaries(
        self, total_paid, percentage, expected
    ):
        assert compute_refund(total_paid, percentage) == expected

    @pytest.mark.parametrize("percentage", [-0.01, 1.01])
    def test_compute_refund_rejects_percentages_outside_zero_one(self, percentage):
        with pytest.raises(ValueError) as exc_info:
            compute_refund(100.0, percentage)
        assert str(exc_info.value) == "percentage 0..1"

    @pytest.mark.parametrize(
        ("qty", "expected"),
        [
            (9, 0.0),
            (10, 0.08),
            (19, 0.08),
            (20, 0.15),
        ],
    )
    def test_bulk_discount_thresholds(self, qty, expected):
        assert bulk_discount(qty) == expected

    @pytest.mark.parametrize(
        ("unit_price", "qty", "expected"),
        [
            (10.0, 9, 108.9),
            (10.0, 10, 111.32),
            (10.0, 20, 205.7),
        ],
    )
    def test_compute_bulk_total_applies_discount_before_tax(
        self, unit_price, qty, expected
    ):
        assert compute_bulk_total(unit_price, qty) == expected


class TestTaxHelpers:
    def test_tax_breakdown_returns_original_net_and_tax(self):
        assert tax_breakdown(10.005) == (10.005, 2.1)

    @pytest.mark.parametrize(
        ("tax_num", "expected"),
        [
            ("LV1234567890", True),
            ("lv1234567890", False),
            ("LV123", False),
            ("EE1234567890", False),
        ],
    )
    def test_validate_tax_number_checks_prefix_and_length(self, tax_num, expected):
        assert validate_tax_number(tax_num) is expected

    @pytest.mark.parametrize(
        ("country", "expected"),
        [
            ("LV", 121.0),
            ("lv", 121.0),
            ("EE", 120.0),
            ("", 120.0),
        ],
    )
    def test_apply_dynamic_tax_uses_latvia_rate_only_for_lv(self, country, expected):
        assert apply_dynamic_tax(100.0, country) == expected


class TestLoyaltyAndPriceCaps:
    @pytest.mark.parametrize(
        ("net", "expected"),
        [
            (49.99, 0),
            (50.0, 1),
            (199.99, 3),
            (200.0, 4),
        ],
    )
    def test_loyalty_points_are_truncated_to_integer_points(self, net, expected):
        assert loyalty_points_earned(net) == expected

    @pytest.mark.parametrize(
        ("gross", "points", "expected"),
        [
            (10.0, 0, 10.0),
            (10.0, 25, 9.75),
            (0.2, 50, 0.0),
        ],
    )
    def test_apply_loyalty_discount_subtracts_one_cent_per_point(
        self, gross, points, expected
    ):
        assert apply_loyalty_discount(gross, points) == expected

    @pytest.mark.parametrize(
        ("price", "cap", "expected"),
        [
            (9.99, 10.0, 9.99),
            (10.0, 10.0, 10.0),
            (10.01, 10.0, 10.0),
        ],
    )
    def test_cap_price_returns_lower_value(self, price, cap, expected):
        assert cap_price(price, cap) == expected


class TestRounding:
    @pytest.mark.parametrize(
        ("value", "decimals", "expected"),
        [
            (1.234, 2, 1.23),
            (1.235, 2, 1.24),
            (1.25, 1, 1.3),
            (1.0, 0, 1.0),
        ],
    )
    def test_round_money_uses_decimal_half_up(self, value, decimals, expected):
        assert round_money(value, decimals) == expected

    def test_round_money_defaults_to_two_decimals(self):
        assert round_money(1.234) == 1.23
