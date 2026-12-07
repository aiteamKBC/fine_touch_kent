"""
Seed catalog from the supplied product images (spec §16).

Image paths are relative to ``backend/seed/images/`` (the two folders from
Kent-Shopify-Images.zip). Descriptions are formal placeholders marked
``[COPY REVIEW]`` in each product's internal notes for the client to replace.
Arabic collection names are placeholder transliterations (spec §16.3).
"""

FILORA = "Shopify-Filora-White"
SHOP = "Shopify-Images"
# Black Leyenda photos from the client's team library, flattened onto white.
LEYENDA_BLACK = "Kent-Leyenda-Black"

PRODUCT_TYPES = [
    ("full-sets", "أطقم كاملة", "Full Sets"),
    ("desk-pads", "دسك باد", "Desk Pads"),
    ("nameplates", "لوحات الأسماء", "Nameplates"),
    ("pen-holders", "حوامل الأقلام", "Pen Holders"),
    ("trays-files", "صواني وحوامل ملفات", "Trays & File Holders"),
    ("boxes", "علب وصناديق", "Boxes"),
    ("accessories", "إكسسوارات", "Accessories"),
]

FINISHES = [
    ("walnut-black", "جوز طبيعي مع جلد أسود", "Walnut & Black Leather", "#8A5A36"),
    ("mahogany-black", "ماهوجني مع جلد أسود", "Mahogany & Black Leather", "#5E2C1C"),
    ("black-gold", "أسود مع ذهبي", "Black & Gold", "#1B1A18"),
    ("black-silver", "أسود مع فضي", "Black & Silver", "#2A2927"),
]

COLLECTIONS = [
    {
        "slug": "leyenda",
        "name": ("ليندا", "Leyenda"),
        "descriptor": (
            "حضور رئاسي بلوحة اسم ذهبية",
            "A presidential presence with a gold nameplate",
        ),
        "story": (
            "صُممت مجموعة ليندا لتمنح مكتب صاحب القرار حضورًا رئاسيًا يليق بمكانته؛ "
            "خشب ماهوجني دافئ، وجلد أسود فاخر، ولوحة اسم ذهبية تتصدّر المشهد.",
            "Leyenda was designed to give the decision-maker's desk a presidential presence: "
            "warm mahogany, fine black leather and a gold nameplate at its centre.",
        ),
        "image": f"{SHOP}/Shopify-leyenda-14.jpg",
        "is_featured": True,
    },
    {
        "slug": "filora",
        "name": ("فيلورا", "Filora"),
        "descriptor": ("خطوط ناعمة وخشب دافئ", "Soft lines, warm wood"),
        "story": (
            "تجمع فيلورا بين الخطوط الناعمة ودفء خشب الجوز الطبيعي، في اثنتي عشرة قطعة "
            "متناسقة تنظّم المكتب بهدوء وأناقة.",
            "Filora pairs soft lines with the warmth of natural walnut across twelve "
            "coordinated pieces that bring calm order to the desk.",
        ),
        "image": f"{SHOP}/Shopify-filora.jpg",
    },
    {
        "slug": "cardian",
        "name": ("كارديان", "Cardian"),
        "descriptor": ("هندسة عصرية بلمسة كلاسيكية", "Modern geometry, classic touch"),
        "story": (
            "تقدّم كارديان هندسة عصرية واضحة الملامح، تخففها لمسة كلاسيكية من خشب الماهوجني "
            "والجلد الأسود.",
            "Cardian offers crisp modern geometry, softened by a classic touch of mahogany "
            "and black leather.",
        ),
        "image": f"{SHOP}/Shopify-cardian-pino.jpg",
    },
    {
        "slug": "lilac",
        "name": ("ليلاك", "Lilac"),
        "descriptor": ("أناقة متكاملة بساعة مكتب", "Complete elegance with a desk clock"),
        "story": (
            "ليلاك طقم متكامل يجمع أدوات المكتب الأساسية في تكوين واحد متناغم، ويكتمل بساعة "
            "مكتب أنيقة.",
            "Lilac brings the essential desk pieces together in one harmonious composition, "
            "completed by an elegant desk clock.",
        ),
        "image": f"{SHOP}/Shopify-lilac.jpg",
    },
    {
        "slug": "trust",
        "name": ("ترست", "Trust"),
        "descriptor": ("الوقار في أبسط صوره", "Dignity in its simplest form"),
        "story": (
            "ترست تعبير عن الوقار في أبسط صوره: قطع متزنة بخطوط هادئة تمنح المكتب حضورًا "
            "رصينًا دون تكلّف.",
            "Trust expresses dignity in its simplest form: balanced pieces with quiet lines "
            "that give the desk a composed presence without excess.",
        ),
        "image": f"{SHOP}/Shopify-trust.jpg",
    },
]

# --------------------------------------------------------------------------- copy templates

MATERIAL_PHRASE = {
    "walnut-black": (
        "خشب الجوز الطبيعي والجلد الطبيعي الأسود مع تفاصيل بلون ذهبي",
        "natural walnut wood and genuine black leather with gold-tone details",
    ),
    "mahogany-black": (
        "خشب الماهوجني الطبيعي والجلد الطبيعي الأسود مع تفاصيل بلون ذهبي",
        "natural mahogany wood and genuine black leather with gold-tone details",
    ),
    "black-gold": (
        "الكريستال والمعدن الأسود مع تفاصيل بلون ذهبي",
        "crystal and black-finish metal with gold-tone details",
    ),
}

MATERIALS_LIST = {
    "walnut-black": (
        "خشب جوز طبيعي · جلد طبيعي أسود · تفاصيل بلون ذهبي",
        "Natural walnut wood · Genuine black leather · Gold-tone details",
    ),
    "mahogany-black": (
        "خشب ماهوجني طبيعي · جلد طبيعي أسود · تفاصيل بلون ذهبي",
        "Natural mahogany wood · Genuine black leather · Gold-tone details",
    ),
    "black-gold": (
        "كريستال · معدن بتشطيب أسود · تفاصيل بلون ذهبي",
        "Crystal · Black-finish metal · Gold-tone details",
    ),
}

CARE = (
    "يُنظَّف الخشب بقطعة قماش ناعمة وجافة، ويُعتنى بالجلد بمنظف مخصص للجلود الطبيعية. "
    "يُحفظ بعيدًا عن أشعة الشمس المباشرة ومصادر الحرارة والرطوبة.",
    "Clean the wood with a soft, dry cloth and care for the leather with a cleaner made for "
    "natural leather. Keep away from direct sunlight, heat and humidity.",
)

# Each Arabic template's grammatical subject (طقم / سطح / قطعة) fixes the verb agreement,
# so the product name never has to agree with anything.
# type: (short_ar, short_en, desc_ar, desc_en, masculine_subject)
TYPE_COPY = {
    "full-sets": (
        "طقم مكتب تنفيذي متكامل",
        "A complete executive desk set",
        "{name}: طقم مكتب متكامل يجمع القطع الأساسية للمكتب التنفيذي في تكوين واحد متناسق. "
        "صُنع الطقم من {m}، بعناية تليق بمكاتب القيادات والجهات الرسمية.",
        "The {name} is a complete executive desk set that brings the essential pieces together "
        "in one coordinated composition. It is crafted from {m}, with the care expected in the "
        "offices of leaders and official institutions.",
        True,
    ),
    "desk-pads": (
        "سطح كتابة فاخر",
        "A fine writing surface",
        "{name}: سطح كتابة فاخر يحمي المكتب ويمنحه حضورًا هادئًا ومنظمًا. "
        "صُنع من {m}، بخياطة دقيقة وحواف متقنة التشطيب.",
        "The {name} is a fine writing surface that protects the desk and gives it a calm, "
        "orderly presence. It is crafted from {m}, with precise stitching and carefully "
        "finished edges.",
        True,
    ),
    "nameplates": (
        "قطعة تعريف رسمية بصاحب المكتب",
        "A formal nameplate for the office holder",
        "{name}: قطعة تعرّف بصاحب المكتب بحضور رسمي أنيق. "
        "صُنعت من {m}، وتُحفر بالاسم والمنصب بدقة متناهية.",
        "The {name} introduces the office holder with formal elegance. It is crafted from {m} "
        "and engraved with name and title in exacting detail.",
        False,
    ),
    "pen-holders": (
        "حامل أنيق لأدوات الكتابة",
        "An elegant holder for writing instruments",
        "{name}: قطعة تحفظ أدوات الكتابة في متناول اليد بترتيب أنيق. "
        "صُنعت من {m}، بتشطيب يدوي متقن.",
        "The {name} keeps writing instruments close at hand in elegant order. It is crafted "
        "from {m}, with a carefully hand-finished surface.",
        False,
    ),
    "trays-files": (
        "منظّم عملي للأوراق والملفات",
        "A practical organizer for papers and files",
        "{name}: قطعة عملية تنظّم الأوراق والملفات وتحافظ على صفاء سطح المكتب. "
        "صُنعت من {m}، بخطوط متزنة وتشطيب دقيق.",
        "The {name} organizes papers and files and keeps the desk surface clear. It is crafted "
        "from {m}, with balanced lines and a precise finish.",
        False,
    ),
    "boxes": (
        "علبة أنيقة لمستلزمات المكتب",
        "An elegant box for desk essentials",
        "{name}: قطعة أنيقة تحفظ مستلزمات المكتب بعيدًا عن الأنظار. صُنعت من {m}، بتفاصيل متقنة.",
        "The {name} keeps desk essentials neatly out of sight. It is crafted from {m}, with "
        "meticulous detailing.",
        False,
    ),
    "accessories": (
        "قطعة مكمّلة للمكتب التنفيذي",
        "A finishing piece for the executive desk",
        "{name}: قطعة مكمّلة تضيف إلى المكتب لمسة من الأناقة العملية. "
        "صُنعت من {m}، بعناية في أدق التفاصيل.",
        "The {name} adds a touch of practical elegance to the desk. It is crafted from {m}, "
        "with care in every detail.",
        False,
    ),
}

PERSONALIZATION_SENTENCE = (
    (
        "ويمكن تخصيصه بالاسم أو المنصب أو الشعار الرسمي.",
        "ويمكن تخصيصها بالاسم أو المنصب أو الشعار الرسمي.",
    ),
    "It can be personalized with a name, title or official emblem.",
)


def product_copy(slug_type: str, finish: str, name_ar: str, name_en: str, personalizable: bool):
    short_ar, short_en, desc_ar, desc_en, masculine = TYPE_COPY[slug_type]
    m_ar, m_en = MATERIAL_PHRASE[finish]
    description_ar = desc_ar.format(name=name_ar, m=m_ar)
    description_en = desc_en.format(name=name_en, m=m_en)
    if personalizable:
        description_ar += " " + PERSONALIZATION_SENTENCE[0][0 if masculine else 1]
        description_en += " " + PERSONALIZATION_SENTENCE[1]
    return {
        "short_description_ar": f"{short_ar} من {m_ar}.",
        "short_description_en": f"{short_en} in {m_en}.",
        "description_ar": description_ar,
        "description_en": description_en,
        "materials_ar": MATERIALS_LIST[finish][0],
        "materials_en": MATERIALS_LIST[finish][1],
        "care_ar": CARE[0],
        "care_en": CARE[1],
    }


# --------------------------------------------------------------------------- products
# images: (relative path, finish slug or None, is_primary)
# purchasable_target: priced later in admin, then is_purchasable turned on (spec §16.4).


def _p(slug, ar, en, ptype, collection, finish, images, **flags):
    return {
        "slug": slug,
        "name": (ar, en),
        "type": ptype,
        "collection": collection,
        "finish": finish,
        "finishes": flags.pop("finishes", [finish]),
        "images": images,
        **flags,
    }


def _f(file):
    return f"{FILORA}/{file}"


def _s(file):
    return f"{SHOP}/{file}"


WB, MB, BG, BS = "walnut-black", "mahogany-black", "black-gold", "black-silver"

PRODUCTS = [
    # ---- Filora (walnut-black)
    _p(
        "filora-full-set",
        "طقم فيلورا الكامل",
        "Filora Complete Set",
        "full-sets",
        "filora",
        WB,
        [(_s("Shopify-filora.jpg"), WB, True), (_f("Kent-Filora-00-full-set.jpg"), WB, False)],
        is_full_set=True,
        is_personalizable=True,
        piece_count=12,
        featured=True,
        subtitle=("طقم مكتبي متكامل", "Complete desk set"),
    ),
    _p(
        "filora-desk-pad",
        "دسك باد فيلورا",
        "Filora Desk Pad",
        "desk-pads",
        "filora",
        MB,
        [
            (_s("Shopify-filora-desk-pad.jpg"), MB, True),
            (_f("Kent-Filora-01-desk-pad.jpg"), WB, False),
        ],
        finishes=[WB, MB],
    ),
    _p(
        "filora-name-holder",
        "حامل اسم فيلورا مع قلم",
        "Filora Name Holder with Pen",
        "nameplates",
        "filora",
        WB,
        [(_f("Kent-Filora-02-name-holder.jpg"), WB, True)],
        is_personalizable=True,
    ),
    _p(
        "filora-file-holder",
        "حامل ملفات فيلورا",
        "Filora File Holder",
        "trays-files",
        "filora",
        WB,
        [(_f("Kent-Filora-03-file-holder.jpg"), WB, True)],
    ),
    _p(
        "filora-phone-holder",
        "حامل موبايل فيلورا",
        "Filora Phone Holder",
        "accessories",
        "filora",
        WB,
        [(_f("Kent-Filora-04-phone-holder.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-2-tier-tray",
        "صينية أوراق فيلورا بدورين",
        "Filora 2-Tier Document Tray",
        "trays-files",
        "filora",
        WB,
        [(_f("Kent-Filora-05-2-tier-tray.jpg"), WB, True)],
    ),
    _p(
        "filora-tissue-box",
        "علبة مناديل فيلورا",
        "Filora Tissue Box",
        "boxes",
        "filora",
        WB,
        [(_f("Kent-Filora-06-tissue-box.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-coaster-set",
        "طقم كوستر فيلورا",
        "Filora Coaster Set",
        "accessories",
        "filora",
        WB,
        [(_f("Kent-Filora-07-coaster-set.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-pen-cup",
        "حامل أقلام فيلورا",
        "Filora Pen Cup",
        "pen-holders",
        "filora",
        WB,
        [(_f("Kent-Filora-08-pen-cup.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-memo-holder",
        "حامل ورق ملاحظات فيلورا",
        "Filora Memo Holder",
        "accessories",
        "filora",
        WB,
        [(_f("Kent-Filora-09-memo-holder.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-letter-opener",
        "فتاحة رسائل فيلورا",
        "Filora Letter Opener",
        "accessories",
        "filora",
        WB,
        [(_f("Kent-Filora-10-letter-opener.jpg"), WB, True)],
        purchasable_target=True,
    ),
    _p(
        "filora-card-box",
        "علبة كروت فيلورا",
        "Filora Card Box",
        "boxes",
        "filora",
        WB,
        [(_f("Kent-Filora-11-card-box.jpg"), WB, True)],
        purchasable_target=True,
    ),
    # ---- Leyenda (mahogany-black)
    _p(
        "leyenda-14-piece-set",
        "طقم ليندا ١٤ قطعة",
        "Leyenda 14-Piece Set",
        "full-sets",
        "leyenda",
        MB,
        [
            (_s("Shopify-leyenda-14.jpg"), MB, True),
            (f"{LEYENDA_BLACK}/Kent-Leyenda-14-black.jpg", BS, False),
        ],
        finishes=[MB, BS],
        is_full_set=True,
        is_personalizable=True,
        piece_count=14,
        featured=True,
        subtitle=("طقم 14 قطعة", "14-piece set"),
    ),
    _p(
        "leyenda-12-piece-set",
        "طقم ليندا ١٢ قطعة",
        "Leyenda 12-Piece Set",
        "full-sets",
        "leyenda",
        MB,
        [
            (_s("Shopify-leyenda-12.jpg"), MB, True),
            (f"{LEYENDA_BLACK}/Kent-Leyenda-12-black.jpg", BS, False),
        ],
        finishes=[MB, BS],
        is_full_set=True,
        piece_count=12,
        subtitle=("طقم 12 قطعة", "12-piece set"),
    ),
    _p(
        "leyenda-nameplate",
        "لوحة اسم ليندا الذهبية",
        "Leyenda Gold Nameplate",
        "nameplates",
        "leyenda",
        MB,
        [(_s("Shopify-leyenda-nameplate.jpg"), MB, True)],
        is_personalizable=True,
        featured=True,
    ),
    _p(
        "leyenda-crystal-pen-stand",
        "حامل أقلام كريستال ليندا بساعة",
        "Leyenda Crystal Pen Stand with Clock",
        "pen-holders",
        "leyenda",
        BG,
        [(_s("Shopify-leyenda-crystal-stand.jpg"), BG, True)],
        is_personalizable=True,
    ),
    # ---- Cardian (mahogany-black, judged from the renders)
    _p(
        "cardian-pino-set",
        "طقم كارديان بينو",
        "Cardian Pino Set",
        "full-sets",
        "cardian",
        MB,
        [(_s("Shopify-cardian-pino.jpg"), MB, True)],
        is_full_set=True,
        is_personalizable=True,
        featured=True,
        subtitle=("طقم بينو", "Pino set"),
    ),
    _p(
        "cardian-document-tray",
        "صينية أوراق كارديان",
        "Cardian Document Tray",
        "trays-files",
        "cardian",
        MB,
        [(_s("Shopify-cardian-tray.jpg"), MB, True)],
    ),
    # ---- Lilac (walnut-black, judged from the renders)
    _p(
        "lilac-set",
        "طقم ليلاك",
        "Lilac Set",
        "full-sets",
        "lilac",
        WB,
        [(_s("Shopify-lilac.jpg"), WB, True)],
        is_full_set=True,
        is_personalizable=True,
        subtitle=("طقم مكتبي", "Desk set"),
    ),
    _p(
        "lilac-set-with-clock",
        "طقم ليلاك بالساعة",
        "Lilac Set with Clock",
        "full-sets",
        "lilac",
        WB,
        [(_s("Shopify-lilac-clock.jpg"), WB, True)],
        is_full_set=True,
        is_personalizable=True,
        featured=True,
        subtitle=("طقم مكتبي بالساعة", "Desk set with clock"),
    ),
    # ---- Trust (mahogany-black, judged from the render)
    _p(
        "trust-set",
        "طقم ترست",
        "Trust Set",
        "full-sets",
        "trust",
        MB,
        [(_s("Shopify-trust.jpg"), MB, True)],
        is_full_set=True,
        is_personalizable=True,
        featured=True,
        subtitle=("طقم مكتبي متكامل", "Complete desk set"),
    ),
]

COPY_REVIEW_NOTE = (
    "[COPY REVIEW] Placeholder description, materials and care text written for launch — "
    "replace with approved copy. Dimensions not supplied yet."
)
PRICE_TODO_NOTE = (
    "TODO [PRICE]: purchasable target (spec §16.4). Set price_egp, then turn on "
    "“purchasable”. show_price is already on."
)
