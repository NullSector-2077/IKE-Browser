"""Prefer the document language, then the script, then compare language trigram profiles."""

import hashlib
import json
import os
import re
import zlib
from collections import Counter
from functools import lru_cache
from pathlib import Path

# Short, independent samples of everyday prose, one for every language of the catalog (also the
# sentences tools/translate-models.py tries each model with). A language is considered from text
# only if the catalog offers a model for it.
SAMPLES = {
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
    "af": "Dit is 'n kort beskrywing van die artikel. Lees meer oor die jongste nuus op ons webwerf. Jy kan"
            " die hele teks lees en dit met jou vriende deel.",
    "az": "Bu, məqalənin qısa təsviridir. Ən son xəbərlər haqqında daha çox məlumatı saytımızda tapın. "
            "Bütün mətni oxuya və dostlarınızla paylaşa bilərsiniz.",
    "be": "Гэта кароткае апісанне артыкула. Даведайцеся больш пра апошнія навіны на нашым сайце. Вы можаце "
            "прачытаць увесь тэкст і падзяліцца ім са сваімі сябрамі.",
    "bg": "Това е кратко описание на статията. Научете повече за последните новини на нашия сайт. Можете да"
            " прочетете целия текст и да го споделите с приятелите си.",
    "bn": "এটি নিবন্ধের একটি সংক্ষিপ্ত বিবরণ। আমাদের ওয়েবসাইটে সর্বশেষ খবর সম্পর্কে আরও জানুন। আপনি পুরো "
            "লেখাটি পড়তে এবং বন্ধুদের সাথে শেয়ার করতে পারেন।",
    "bs": "Ovo je kratak opis članka. Saznajte više o najnovijim vijestima na našoj web stranici. Možete "
            "pročitati cijeli tekst i podijeliti ga sa svojim prijateljima.",
    "cs": "Toto je krátký popis článku. Další informace o nejnovějších zprávách najdete na našem webu. Celý"
            " text si můžete přečíst a sdílet ho se svými přáteli.",
    "da": "Dette er en kort beskrivelse af artiklen. Læs mere om de seneste nyheder på vores hjemmeside. Du"
            " kan læse hele teksten og dele den med dine venner.",
    "et": "See on artikli lühikirjeldus. Loe uusimate uudiste kohta lähemalt meie veebilehelt. Saad lugeda "
            "kogu teksti ja jagada seda oma sõpradega.",
    "eu": "Hau artikuluaren deskribapen labur bat da. Jakin gehiago azken berriei buruz gure webgunean. "
            "Testu osoa irakur dezakezu eta zure lagunekin partekatu.",
    "fi": "Tämä on lyhyt kuvaus artikkelista. Lue lisää uusimmista uutisista verkkosivuiltamme. Voit lukea "
            "koko tekstin ja jakaa sen ystäviesi kanssa.",
    "fil": "Ito ay isang maikling paglalarawan ng artikulo. Alamin ang higit pa tungkol sa pinakabagong "
             "balita sa aming website. Maaari mong basahin ang buong teksto at ibahagi ito sa iyong mga "
             "kaibigan.",
    "gl": "Esta é unha breve descrición do artigo. Descubra máis sobre as últimas novas na nosa páxina. "
            "Pode ler o texto completo e compartilo cos seus amigos.",
    "he": "זהו תיאור קצר של המאמר. קראו עוד על החדשות האחרונות באתר שלנו. אפשר לקרוא את כל הטקסט ולשתף אותו"
            " עם החברים שלכם.",
    "hi": "यह लेख का एक संक्षिप्त विवरण है। हमारी वेबसाइट पर ताज़ा खबरों के बारे में और जानें। आप पूरा लेख "
            "पढ़ सकते हैं और इसे अपने दोस्तों के साथ साझा कर सकते हैं।",
    "hr": "Ovo je kratki opis članka. Doznajte više o najnovijim vijestima na našim stranicama. Cijeli "
            "tekst možete pročitati i podijeliti ga s prijateljima.",
    "hu": "Ez a cikk rövid leírása. Tudjon meg többet a legfrissebb hírekről a weboldalunkon. Elolvashatja "
            "a teljes szöveget, és megoszthatja a barátaival.",
    "hy": "Սա հոդվածի կարճ նկարագրությունն է։ Իմացեք ավելին վերջին նորությունների մասին մեր կայքում։ Կարող "
            "եք կարդալ ամբողջ տեքստը և կիսվել այն ձեր ընկերների հետ։",
    "id": "Ini adalah deskripsi singkat dari artikel tersebut. Cari tahu lebih lanjut tentang berita "
            "terbaru di situs web kami. Anda dapat membaca seluruh teks dan membagikannya kepada teman-teman "
            "Anda.",
    "is": "Þetta er stutt lýsing á greininni. Kynntu þér nýjustu fréttirnar á vefsíðunni okkar. Þú getur "
            "lesið allan textann og deilt honum með vinum þínum.",
    "ja": "これは記事の短い説明です。最新のニュースについては、私たちのウェブサイトをご覧ください。全文を読んで、友達と共有することができます。",
    "ka": "ეს არის სტატიის მოკლე აღწერა. გაიგეთ მეტი უახლესი ამბების შესახებ ჩვენს ვებსაიტზე. შეგიძლიათ "
            "წაიკითხოთ მთელი ტექსტი და გაუზიაროთ მეგობრებს.",
    "ko": "이것은 기사에 대한 짧은 설명입니다. 저희 웹사이트에서 최신 뉴스에 대해 자세히 알아보세요. 전체 글을 읽고 친구들과 공유할 수 있습니다.",
    "lt": "Tai trumpas straipsnio aprašymas. Sužinokite daugiau apie naujausias žinias mūsų svetainėje. "
            "Galite perskaityti visą tekstą ir pasidalyti juo su draugais.",
    "lv": "Šis ir īss raksta apraksts. Uzziniet vairāk par jaunākajām ziņām mūsu tīmekļa vietnē. Jūs varat "
            "izlasīt visu tekstu un dalīties ar to ar saviem draugiem.",
    "mk": "Ова е краток опис на статијата. Дознајте повеќе за најновите вести на нашата веб-страница. "
            "Можете да го прочитате целиот текст и да го споделите со вашите пријатели.",
    "mr": "हे लेखाचे थोडक्यात वर्णन आहे. आमच्या संकेतस्थळावर ताज्या बातम्यांविषयी अधिक जाणून घ्या. तुम्ही "
            "संपूर्ण मजकूर वाचू शकता आणि तो तुमच्या मित्रांसोबत शेअर करू शकता.",
    "nb": "Dette er en kort beskrivelse av artikkelen. Les mer om de siste nyhetene på nettstedet vårt. Du "
            "kan lese hele teksten og dele den med vennene dine.",
    "ro": "Aceasta este o scurtă descriere a articolului. Aflați mai multe despre ultimele știri pe site-ul"
            " nostru. Puteți citi întregul text și îl puteți distribui prietenilor.",
    "sk": "Toto je krátky opis článku. Viac informácií o najnovších správach nájdete na našej stránke. Celý"
            " text si môžete prečítať a zdieľať ho so svojimi priateľmi.",
    "sl": "To je kratek opis članka. Več o najnovejših novicah preberite na naši spletni strani. Celotno "
            "besedilo lahko preberete in ga delite s prijatelji.",
    "sq": "Ky është një përshkrim i shkurtër i artikullit. Mësoni më shumë për lajmet e fundit në faqen "
            "tonë të internetit. Mund ta lexoni të gjithë tekstin dhe ta ndani me miqtë tuaj.",
    "sr": "Ово је кратак опис чланка. Сазнајте више о најновијим вестима на нашем сајту. Можете да "
            "прочитате цео текст и да га поделите са својим пријатељима.",
    "sv": "Det här är en kort beskrivning av artikeln. Läs mer om de senaste nyheterna på vår webbplats. Du"
            " kan läsa hela texten och dela den med dina vänner.",
    "sw": "Haya ni maelezo mafupi ya makala hii. Pata maelezo zaidi kuhusu habari za hivi punde kwenye "
            "tovuti yetu. Unaweza kusoma maandishi yote na kuyashiriki na marafiki zako.",
    "ta": "இது கட்டுரையின் சுருக்கமான விளக்கம். எங்கள் இணையதளத்தில் சமீபத்திய செய்திகளைப் பற்றி மேலும் "
            "அறியுங்கள். முழு உரையையும் படித்து உங்கள் நண்பர்களுடன் பகிரலாம்.",
    "th": "นี่คือคำอธิบายสั้น ๆ ของบทความ ดูข้อมูลเพิ่มเติมเกี่ยวกับข่าวล่าสุดได้ที่เว็บไซต์ของเรา "
            "คุณสามารถอ่านข้อความทั้งหมดและแบ่งปันกับเพื่อนของคุณได้",
    "ur": "یہ مضمون کی ایک مختصر وضاحت ہے۔ ہماری ویب سائٹ پر تازہ ترین خبروں کے بارے میں مزید جانیں۔ آپ "
            "پورا متن پڑھ سکتے ہیں اور اسے اپنے دوستوں کے ساتھ شیئر کر سکتے ہیں۔",
    "vi": "Đây là mô tả ngắn về bài viết. Tìm hiểu thêm về những tin tức mới nhất trên trang web của chúng "
            "tôi. Bạn có thể đọc toàn bộ văn bản và chia sẻ với bạn bè.",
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


_PACKS = Path(__file__).with_name("resources") / "lang"
_TOP = 400
_UI_MARKS = re.compile(r"%[sd]|&(?=\w)|https?://\S+|I\.K\.E\.")


def _in_half(key):
    """Half of a pack's texts, each chosen by its own English words, not by its place (1.1.46): every
    other one, as before, changed with each text added or taken out, and eight taken out made Hindi
    too like Marathi."""
    return zlib.crc32(key.encode("utf-8")) & 1


def _top_trigrams(lang):
    """A language's 400 most frequent trigrams, the most frequent first: from its sample and from
    I.K.E.'s own language pack (the interface's words, thousands of them: the short samples alone
    mix up close languages, Spanish and Galician, Bulgarian and Macedonian). English: the packs'
    own keys."""
    text = SAMPLES.get(lang, "")
    try:
        strings = json.loads(_pack(lang).read_text("utf-8"))["strings"]
        pieces = [key if lang == "en" else value for key, value in strings.items()
                  if isinstance(value, str) and _in_half(key)]
        text += " " + _UI_MARKS.sub(" ", " ".join(pieces))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return [gram for gram, _ in _trigrams(text).most_common(_TOP)]


def _pack(lang):
    return _PACKS / ("it.json" if lang == "en" else lang + ".json")


# The trigrams of each language are kept in the cache folder (1.1.44). They were worked out again
# in every session, at the first page that does not say its language: 34 language packs read and
# counted in the interface's thread, which stood still for about 0.2 s while the page loaded.
# Kept by what they were worked out from (the pack's file, its size and time, the sample, how many):
# another pack or sample is counted again, a damaged copy too. The same trigrams in the same order.
_KEPT_NAME = "language-trigrams.json"
_kept = {"folder": None, "langs": {}, "changed": False}


def _keep_folder():
    from .config import CACHE_DIR
    return CACHE_DIR


def _source(lang):
    """What a language's trigrams are worked out from, as the kept copy names it."""
    pack = _pack(lang)
    try:
        st = pack.stat()
        stamp = [st.st_mtime_ns, st.st_size]
    except OSError:
        stamp = None
    sample = hashlib.sha256(SAMPLES.get(lang, "").encode("utf-8")).hexdigest()[:16]
    return [str(pack), stamp, sample, _TOP, "half by text"]


def _kept_langs():
    folder = _keep_folder()
    if _kept["folder"] != folder:
        langs = {}
        try:
            langs = json.loads((Path(folder) / _KEPT_NAME).read_text("utf-8"))
        except (OSError, ValueError):
            pass
        _kept.update(folder=folder, langs=langs if isinstance(langs, dict) else {}, changed=False)
    return _kept["langs"]


def _save_kept():
    """Write what was worked out since the last time (once for all the languages of a page)."""
    if not _kept["changed"] or _kept["folder"] is None:
        return
    _kept["changed"] = False
    folder = Path(_kept["folder"])
    tmp = folder / ("%s.%d.tmp" % (_KEPT_NAME, os.getpid()))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(_kept["langs"], ensure_ascii=True), "utf-8")
        os.replace(tmp, folder / _KEPT_NAME)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass


@lru_cache(maxsize=None)
def _ranks(lang):
    """A language's 400 most frequent trigrams, by rank (see _top_trigrams)."""
    source = _source(lang)
    grams = None
    try:
        kept = _kept_langs().get(lang)
        if (isinstance(kept, dict) and kept.get("from") == source and isinstance(kept.get("grams"), list)
                and len(kept["grams"]) <= _TOP and len(set(kept["grams"])) == len(kept["grams"])
                and all(isinstance(gram, str) and len(gram) == 3 for gram in kept["grams"])):
            grams = kept["grams"]
    except (OSError, TypeError, AttributeError):
        pass
    if grams is None:
        grams = _top_trigrams(lang)
        try:
            _kept_langs()[lang] = {"from": source, "grams": grams}
            _kept["changed"] = True
        except (OSError, TypeError):
            pass
    return {gram: rank for rank, gram in enumerate(grams)}


def _closeness(sample, lang):
    """1 for the same ranking of the sample's most frequent trigrams, 0 for none in common."""
    ranks = _ranks(lang)
    top = [gram for gram, _ in sample.most_common(150)]
    return 1 - sum(abs(ranks[gram] - i) if gram in ranks else _TOP for i, gram in enumerate(top)) / (_TOP * len(top))


# The letters of a script tell its language when only one language of the catalog is written in it
# (trigrams of Greek or Korean tell little more than their letters); a script several languages
# share leaves the choice to the trigrams of those languages only.
_SCRIPTS = tuple((langs, re.compile("[%s]" % letters)) for langs, letters in (
    (("el",), "\u0370-\u03ff\u1f00-\u1fff"), (("he",), "\u0590-\u05ff"), (("hy",), "\u0530-\u058f"),
    (("ka",), "\u10a0-\u10ff"), (("th",), "\u0e00-\u0e7f"), (("bn",), "\u0980-\u09ff"),
    (("ta",), "\u0b80-\u0bff"), (("ko",), "\uac00-\ud7af\u1100-\u11ff\u3130-\u318f"),
    (("ar", "ur"), "\u0600-\u06ff"), (("hi", "mr"), "\u0900-\u097f"),
    (("ru", "uk", "bg", "be", "mk", "sr"), "\u0400-\u04ff"),
))
# The letters each Cyrillic language writes (1.1.49): a text with others is not in it. Trigrams of
# Russian and Bulgarian were within 0.01 of each other on a short sentence, while "ы" settles it.
_ALPHABETS = {
    "ru": "абвгдеёжзийклмнопрстуфхцчшщъыьэюя", "uk": "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя",
    "be": "абвгдеёжзійклмнопрстуўфхцчшыьэюя", "bg": "абвгдежзийклмнопрстуфхцчшщъьюяѝ",
    "mk": "абвгдѓежзѕијклљмнњопрстќуфхцчџш", "sr": "абвгдђежзијклљмнњопрстћуфхцчџш",
}
_NOT_LATIN = frozenset(lang for langs, _ in _SCRIPTS for lang in langs) | {"ja", "zh"}
_HAN = re.compile(r"[\u4e00-\u9fff]")
_KANA = re.compile(r"[\u3040-\u30ff]")


def _by_script(text, options):
    """A language, or the languages that share the text's script, or ("", None) for Latin text."""
    letters = re.findall(r"[^\W\d_]", text)
    if not letters:
        return "", None
    sample = "".join(letters)
    kana, han = len(_KANA.findall(sample)), len(_HAN.findall(sample))
    if kana + han > len(letters) / 2:                 # kana: Japanese, without it Chinese
        lang = "ja" if kana >= len(letters) / 20 else "zh"
        return (lang if lang in options else ""), set()
    for langs, script in _SCRIPTS:
        if len(script.findall(sample)) > len(letters) / 2:
            candidates = options.intersection(langs)
            return (candidates.pop() if len(candidates) == 1 else ""), candidates
    return "", None


def _written_with(text, candidates):
    """The candidates whose alphabet has the text's letters, more than one in a hundred of them
    foreign excluding a language (a quoted name stays allowed); all of them if none is left."""
    letters = [c for c in text.lower() if "\u0400" <= c <= "\u04ff"]
    fit = {lang for lang in candidates if lang not in _ALPHABETS
           or sum(c not in _ALPHABETS[lang] for c in letters) <= len(letters) / 100}
    return fit or candidates


def detect_language(declared, text, supported=()):
    """Return a language tag or an empty string when the sample is inconclusive."""
    declared = language_code(declared)
    if declared and declared.lower() not in ("und", "zxx"):
        return declared
    if not isinstance(text, str) or len(text.strip()) < 12:
        return ""
    options = {lang.lower().split("-")[0] for lang in supported}
    by_script, candidates = _by_script(text[:2048], options)
    if by_script:
        return by_script
    options = _written_with(text[:2048], candidates) if candidates is not None else options - _NOT_LATIN
    if len(text.strip()) < 36:
        return ""
    sample = _trigrams(text[:2048])
    if not sample:
        return ""
    scores = sorted(((_closeness(sample, lang), lang) for lang in options), reverse=True)
    _save_kept()
    if not scores:
        return ""
    score, lang = scores[0]
    return lang if score >= 0.25 and (len(scores) == 1 or score - scores[1][0] >= 0.01) else ""
