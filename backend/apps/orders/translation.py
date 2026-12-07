from modeltranslation.translator import TranslationOptions, register

from .models import ShippingZone


@register(ShippingZone)
class ShippingZoneTranslation(TranslationOptions):
    fields = ("governorate",)
    required_languages = {"ar": ("governorate",), "default": ()}
