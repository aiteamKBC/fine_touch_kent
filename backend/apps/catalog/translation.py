from modeltranslation.translator import TranslationOptions, register

from .models import Collection, Finish, Product, ProductHotspot, ProductImage, ProductType


@register(Collection)
class CollectionTranslation(TranslationOptions):
    fields = ("name", "descriptor", "story", "seo_title", "seo_description")
    required_languages = {"ar": ("name",), "default": ()}


@register(ProductType)
class ProductTypeTranslation(TranslationOptions):
    fields = ("name",)
    required_languages = {"ar": ("name",), "default": ()}


@register(Finish)
class FinishTranslation(TranslationOptions):
    fields = ("name",)
    required_languages = {"ar": ("name",), "default": ()}


@register(Product)
class ProductTranslation(TranslationOptions):
    fields = (
        "name",
        "subtitle",
        "short_description",
        "description",
        "materials",
        "dimensions",
        "care",
        "seo_title",
        "seo_description",
    )
    required_languages = {"ar": ("name",), "default": ()}


@register(ProductImage)
class ProductImageTranslation(TranslationOptions):
    fields = ("alt",)


@register(ProductHotspot)
class ProductHotspotTranslation(TranslationOptions):
    fields = ("title", "text")
    required_languages = {"ar": ("title",), "default": ()}
