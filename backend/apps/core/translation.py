from modeltranslation.translator import TranslationOptions, register

from .models import (
    Catalogue,
    CataloguePage,
    CataloguePhoto,
    HomePage,
    HomeSection,
    HomeSectionItem,
    MediaSlot,
    Page,
    SiteSettings,
    TrustStat,
)


@register(HomeSection)
class HomeSectionTranslation(TranslationOptions):
    fields = ("title", "subtitle", "eyebrow", "button_text", "secondary_text")


@register(HomeSectionItem)
class HomeSectionItemTranslation(TranslationOptions):
    fields = ("title", "body")


@register(SiteSettings)
class SiteSettingsTranslation(TranslationOptions):
    fields = ("company_name", "address", "hours")
    required_languages = {"ar": ("company_name",), "default": ()}


@register(TrustStat)
class TrustStatTranslation(TranslationOptions):
    fields = ("label",)
    required_languages = {"ar": ("label",), "default": ()}


@register(Page)
class PageTranslation(TranslationOptions):
    fields = ("title", "body", "seo_title", "seo_description")
    required_languages = {"ar": ("title",), "default": ()}


@register(MediaSlot)
class MediaSlotTranslation(TranslationOptions):
    fields = ("alt",)


@register(HomePage)
class HomePageTranslation(TranslationOptions):
    fields = ("title", "subtitle", "corporate_title", "corporate_button")


@register(Catalogue)
class CatalogueTranslation(TranslationOptions):
    fields = (
        "eyebrow",
        "title",
        "tagline",
        "description",
        "browse_label",
        "download_label",
        "highlights",
    )


@register(CataloguePage)
class CataloguePageTranslation(TranslationOptions):
    fields = ("title", "subtitle")
    required_languages = {"ar": ("title",), "default": ()}


@register(CataloguePhoto)
class CataloguePhotoTranslation(TranslationOptions):
    fields = ("caption",)
