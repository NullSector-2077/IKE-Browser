"""Prefer the document language, then compare small language trigram profiles."""

import re
from collections import Counter

# Short, independent samples of everyday prose. A language is considered
# from text only if the catalog offers a model for it.
_SAMPLES = {
    "de": "Dies ist eine kurze Beschreibung. Weitere Informationen finden Sie auf unserer Seite. Lesen Sie den "
          "ganzen Artikel und erfahren Sie mehr über die neuesten Nachrichten und unsere Angebote.",
    "en": "This is a short description of the article. Find out more about the latest news and information "
          "on our website. You can read the entire story or share it with your friends.",
    "es": "Esta es una breve descripción del artículo. Encontrará más información sobre las últimas noticias "
          "en nuestra página. Puede leer el texto completo y compartirlo con sus amigos.",
    "fr": "Voici une courte description de cet article. Pour en savoir plus, consultez les dernières "
          "actualités et les informations sur notre site. Vous pouvez lire le texte en entier.",
    "it": "Questa è una breve descrizione dell'articolo. Scopri le ultime notizie e tutte le informazioni "
          "sul nostro sito. Puoi leggere il testo completo e condividerlo con i tuoi amici.",
    "nl": "Dit is een korte beschrijving van het artikel. Lees meer over het laatste nieuws op onze "
          "website. Je kunt het volledige verhaal lezen en met je vrienden delen.",
    "pl": "To jest krótki opis artykułu. Więcej informacji można znaleźć na naszej stronie. "
          "Przeczytaj całą historię i podziel się nią ze znajomymi.",
    "pt": "Esta é uma breve descrição do artigo. Saiba mais sobre as últimas notícias no nosso site. "
          "Você pode ler a reportagem completa e compartilhar com seus amigos.",
    "ru": "Это краткое описание статьи. Узнайте больше о последних новостях на нашем сайте. "
          "Вы можете прочитать весь текст и поделиться им со своими друзьями.",
    "ca": "Aquesta és una breu descripció de l'article. Trobareu més informació sobre les últimes notícies "
          "al nostre lloc web. Podeu llegir tot el text i compartir-lo amb els vostres amics.",
    "el": "Αυτή είναι μια σύντομη περιγραφή του άρθρου. Μάθετε περισσότερα για τις τελευταίες ειδήσεις "
          "στον ιστότοπό μας. Μπορείτε να διαβάσετε όλο το κείμενο και να το μοιραστείτε με τους φίλους σας.",
    "tr": "Bu, makalenin kısa bir açıklamasıdır. Son haberler hakkında daha fazla bilgiyi sitemizde "
          "bulabilirsiniz. Haberin tamamını okuyabilir ve arkadaşlarınızla paylaşabilirsiniz.",
    "ar": "هذا وصف قصير للمقال. تعرف على المزيد حول آخر الأخبار والمعلومات على موقعنا. "
          "يمكنك قراءة القصة كاملة ومشاركتها مع أصدقائك.",
    "zh": "这是文章的简短描述。在我们的网站上了解最新新闻和更多信息。您可以阅读全文并与您的朋友分享。",
    "uk": "Це короткий опис статті. Дізнайтеся більше про останні новини на нашому сайті. "
          "Ви можете прочитати весь текст і поділитися ним зі своїми друзями.",
}


def language_code(value):
    """Normalize a BCP 47 declaration without guessing an absent language."""
    if not isinstance(value, str):
        return ""
    value = value.strip().replace("_", "-")
    return value if re.fullmatch(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*", value) else ""


def _trigrams(text):
    text = " " + " ".join(re.findall(r"[^\W\d_]+", text.lower())) + " "
    return Counter(text[index:index + 3] for index in range(len(text) - 2))


_PROFILES = {lang: set(_trigrams(sample)) for lang, sample in _SAMPLES.items()}
# A script that only one language of the catalog is written in decides by itself: trigrams of
# Greek, Arabic or Chinese text tell little more than their letters (kana: Japanese, not Chinese).
_SCRIPTS = (("el", re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]")), ("ar", re.compile(r"[\u0600-\u06ff]")),
            ("zh", re.compile(r"[\u4e00-\u9fff]")))
_KANA = re.compile(r"[\u3040-\u30ff]")


def _by_script(text, options):
    letters = re.findall(r"[^\W\d_]", text)
    if not letters:
        return ""
    sample = "".join(letters)
    for lang, script in _SCRIPTS:
        if lang in options and len(script.findall(sample)) > len(letters) / 2 \
                and len(_KANA.findall(sample)) < len(letters) / 20:
            return lang
    return ""


def detect_language(declared, text, supported=()):
    """Return a language tag or an empty string when the sample is inconclusive."""
    declared = language_code(declared)
    if declared and declared.lower() not in ("und", "zxx"):
        return declared
    if not isinstance(text, str) or len(text.strip()) < 12:
        return ""
    options = {lang.lower().split("-")[0] for lang in supported}
    by_script = _by_script(text[:2048], options)
    if by_script:
        return by_script
    if len(text.strip()) < 36:
        return ""
    sample = _trigrams(text[:2048])
    if not sample:
        return ""
    scores = sorted(
        ((sum(sample[gram] for gram in profile) / sum(sample.values()), lang)
         for lang, profile in _PROFILES.items() if lang in options),
        reverse=True,
    )
    if not scores:
        return ""
    score, lang = scores[0]
    return lang if score >= 0.18 and (len(scores) == 1 or score - scores[1][0] >= 0.06) else ""
