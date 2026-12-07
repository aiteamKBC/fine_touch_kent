from django.test import SimpleTestCase

from .admin import csv_safe


class CsvExportSafetyTests(SimpleTestCase):
    def test_signed_expressions_are_escaped_even_when_they_start_with_a_digit(self):
        for value in ("+1+2", "-1+2", "=1+2", "@SUM(1,2)", "\n=1+2"):
            with self.subTest(value=value):
                self.assertEqual(csv_safe(value), "'" + value)

    def test_plain_international_phone_numbers_remain_readable(self):
        self.assertEqual(csv_safe("+201001234567"), "+201001234567")
        self.assertEqual(csv_safe("Customer name"), "Customer name")
        self.assertEqual(csv_safe(None), "")
