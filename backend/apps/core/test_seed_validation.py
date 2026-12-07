from django.test import SimpleTestCase

from .management.commands.seed_site import SITE_FIELDS, valid


class SiteSeedValidationTests(SimpleTestCase):
    def test_invalid_numeric_settings_are_rejected(self):
        for field, values in {
            "founded_year": ["abc", "20", "2024x"],
            "free_shipping_threshold": ["free", "-1", "NaN"],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertFalse(valid(value, SITE_FIELDS[field][1]))

    def test_valid_values_and_optional_placeholders(self):
        self.assertTrue(valid("2024", SITE_FIELDS["founded_year"][1]))
        self.assertTrue(valid("1500.50", SITE_FIELDS["free_shipping_threshold"][1]))
        self.assertTrue(valid("sales@example.com", SITE_FIELDS["sales_email"][1]))
        self.assertFalse(valid("[FOUNDED_YEAR]", SITE_FIELDS["founded_year"][1]))
        self.assertFalse(valid("[SALES_EMAIL]", SITE_FIELDS["sales_email"][1]))
