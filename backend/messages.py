"""User-facing backend messages in every supported UI language.

The frontend sends its current language as `lang` (en / ru / kk). Anything the
user can read — validation errors, AI failures — is looked up here, so error
banners match the interface language. Unknown languages fall back to English.
"""

SUPPORTED_LANGS = ("en", "ru", "kk")
DEFAULT_LANG = "en"

# Used in the Gemini prompt ("write explanations in <name>").
LANGUAGE_NAMES = {"en": "English", "ru": "Russian", "kk": "Kazakh"}

MESSAGES: dict[str, dict[str, str]] = {
    # ---- main.py ---------------------------------------------------------
    "file_too_large": {
        "en": "That file is over 10 MB — please upload a smaller one.",
        "ru": "Файл больше 10 МБ — загрузите файл поменьше.",
        "kk": "Файл 10 МБ-тан үлкен — кішірек файл жүктеңіз.",
    },
    "no_input": {
        "en": "Provide a file or paste some contract text first.",
        "ru": "Сначала загрузите файл или вставьте текст договора.",
        "kk": "Алдымен файл жүктеңіз немесе шарт мәтінін қойыңыз.",
    },
    "too_long": {
        "en": "That document is too long for this MVP ({length:,} characters; "
        "limit {limit:,}). Try a shorter document.",
        "ru": "Документ слишком длинный для этой версии MVP ({length:,} символов; "
        "лимит — {limit:,}). Попробуйте документ покороче.",
        "kk": "Құжат осы MVP үшін тым ұзын ({length:,} таңба; шектеу — {limit:,}). "
        "Қысқарақ құжатты қолданып көріңіз.",
    },
    "sample_missing": {
        "en": "Sample contract not found.",
        "ru": "Пример договора не найден.",
        "kk": "Үлгі шарт табылмады.",
    },
    # ---- extraction.py ---------------------------------------------------
    "unsupported_type": {
        "en": "Unsupported file type '.{ext}' — please upload a PDF, DOCX, or TXT file.",
        "ru": "Неподдерживаемый тип файла «.{ext}» — загрузите PDF, DOCX или TXT.",
        "kk": "Қолдау көрсетілмейтін файл түрі «.{ext}» — PDF, DOCX немесе TXT жүктеңіз.",
    },
    "no_text": {
        "en": "We couldn't read any text from that file. If it's a scanned or "
        "image-based document, try pasting the text instead.",
        "ru": "Не удалось прочитать текст из файла. Если это скан или документ-изображение, "
        "попробуйте вставить текст вручную.",
        "kk": "Файлдан мәтінді оқи алмадық. Егер бұл сканерленген немесе сурет түріндегі "
        "құжат болса, мәтінді қолмен қойып көріңіз.",
    },
    "scan_too_many_pages": {
        "en": "This looks like a scanned PDF with {pages} pages. Text recognition works for up to "
        "{max} pages — try a shorter file or paste the text instead.",
        "ru": "Похоже, это скан PDF на {pages} стр. Распознавание текста работает для документов "
        "до {max} стр. — загрузите файл покороче или вставьте текст вручную.",
        "kk": "Бұл {pages} беттік сканерленген PDF сияқты. Мәтінді тану {max} бетке дейін жұмыс "
        "істейді — қысқарақ файл жүктеңіз немесе мәтінді қолмен қойыңыз.",
    },
    "pdf_unreadable": {
        "en": "We couldn't read that PDF ({error}). Try re-saving it, or paste the text instead.",
        "ru": "Не удалось прочитать этот PDF ({error}). Попробуйте пересохранить его "
        "или вставьте текст вручную.",
        "kk": "Бұл PDF файлын оқи алмадық ({error}). Қайта сақтап көріңіз немесе "
        "мәтінді қолмен қойыңыз.",
    },
    "pdf_no_pages": {
        "en": "That PDF appears to have no readable pages.",
        "ru": "В этом PDF, похоже, нет читаемых страниц.",
        "kk": "Бұл PDF-те оқуға болатын беттер жоқ сияқты.",
    },
    "docx_unreadable": {
        "en": "We couldn't read that DOCX file ({error}). Try re-saving it, or paste the text instead.",
        "ru": "Не удалось прочитать этот DOCX-файл ({error}). Попробуйте пересохранить его "
        "или вставьте текст вручную.",
        "kk": "Бұл DOCX файлын оқи алмадық ({error}). Қайта сақтап көріңіз немесе "
        "мәтінді қолмен қойыңыз.",
    },
    "bad_encoding": {
        "en": "That text file uses an encoding we couldn't read.",
        "ru": "Этот текстовый файл использует кодировку, которую не удалось прочитать.",
        "kk": "Бұл мәтіндік файл біз оқи алмайтын кодтауды пайдаланады.",
    },
    # ---- analysis.py -----------------------------------------------------
    "missing_api_key": {
        "en": "The analysis service is not configured yet. Please try again later.",
        "ru": "Сервис анализа ещё не настроен. Повторите попытку позже.",
        "kk": "Талдау қызметі әлі бапталмаған. Кейінірек қайталап көріңіз.",
    },
    "invalid_api_key": {
        "en": "The AI service is not configured correctly (the API key was rejected). Please contact the site owner.",
        "ru": "Сервис ИИ настроен неверно (ключ API отклонён). Пожалуйста, свяжитесь с владельцем сайта.",
        "kk": "ЖИ қызметі дұрыс бапталмаған (API кілті қабылданбады). Сайт иесіне хабарласыңыз.",
    },
    "ai_failed": {
        "en": "The AI service couldn't process this document right now. Please try again in a few minutes.",
        "ru": "Сервис ИИ сейчас не смог обработать документ. Повторите попытку через несколько минут.",
        "kk": "ЖИ қызметі қазір бұл құжатты өңдей алмады. Бірнеше минуттан кейін қайталап көріңіз.",
    },
    "ai_quota": {
        "en": "The AI service has reached its usage quota. Please try again later.",
        "ru": "Достигнут лимит запросов к сервису ИИ. Повторите попытку позже.",
        "kk": "ЖИ қызметінің сұрау лимиті таусылды. Кейінірек қайталап көріңіз.",
    },
    "rate_limited": {
        "en": "You're sending requests too quickly. Please wait a moment and try again.",
        "ru": "Слишком много запросов. Немного подождите и повторите попытку.",
        "kk": "Сұраулар тым жиі. Біраз күтіп, қайталап көріңіз.",
    },
    "server_busy": {
        "en": "The server is busy analyzing other documents. Please try again in a minute.",
        "ru": "Сервер занят анализом других документов. Повторите попытку через минуту.",
        "kk": "Сервер қазір басқа құжаттарды талдаумен бос емес. Бір минуттан кейін қайталап көріңіз.",
    },
    "text_too_short": {
        "en": "That text is too short to analyze — please paste the full contract.",
        "ru": "Текст слишком короткий для анализа — вставьте договор целиком.",
        "kk": "Мәтін талдау үшін тым қысқа — шарттың толық мәтінін қойыңыз.",
    },
    "pdf_encrypted": {
        "en": "That PDF is password-protected. Remove the password and upload it again, or paste the text instead.",
        "ru": "Этот PDF защищён паролем. Снимите защиту и загрузите файл снова или вставьте текст вручную.",
        "kk": "Бұл PDF құпиясөзбен қорғалған. Құпиясөзді алып тастап, қайта жүктеңіз немесе мәтінді қолмен қойыңыз.",
    },
    "ai_empty": {
        "en": "The AI returned an empty response. Please try again.",
        "ru": "ИИ вернул пустой ответ. Повторите попытку.",
        "kk": "ЖИ бос жауап қайтарды. Қайталап көріңіз.",
    },
    "ai_unreadable": {
        "en": "The AI returned output we couldn't read. Please try again.",
        "ru": "ИИ вернул ответ, который не удалось прочитать. Повторите попытку.",
        "kk": "ЖИ оқи алмайтын жауап қайтарды. Қайталап көріңіз.",
    },
    # ---- account_router.py / plans.py (S4-05) ----------------------------
    "csrf_failed": {
        "en": "This request was blocked for security reasons. Reload the page and try again.",
        "ru": "Запрос заблокирован из соображений безопасности. Обновите страницу и повторите попытку.",
        "kk": "Сұрау қауіпсіздік мақсатында бұғатталды. Бетті жаңартып, қайталап көріңіз.",
    },
    "email_invalid": {
        "en": "Enter a valid email address.",
        "ru": "Введите корректный адрес электронной почты.",
        "kk": "Дұрыс электрондық пошта мекенжайын енгізіңіз.",
    },
    "password_length": {
        "en": "The password must be {min} to {max} characters long.",
        "ru": "Пароль должен содержать от {min} до {max} символов.",
        "kk": "Құпиясөз {min}–{max} таңбадан тұруы керек.",
    },
    "email_taken": {
        "en": "An account with this email already exists. Sign in instead.",
        "ru": "Аккаунт с этим адресом уже существует. Войдите в него.",
        "kk": "Бұл мекенжаймен тіркелгі бар. Оның орнына кіріңіз.",
    },
    "auth_failed": {
        "en": "Wrong email or password.",
        "ru": "Неверный адрес электронной почты или пароль.",
        "kk": "Электрондық пошта немесе құпиясөз қате.",
    },
    "sign_in_required": {
        "en": "Sign in first to change your plan.",
        "ru": "Сначала войдите, чтобы сменить тариф.",
        "kk": "Тарифті өзгерту үшін алдымен кіріңіз.",
    },
    "invalid_plan": {
        "en": "Unknown plan. Choose Free, Basic or Business.",
        "ru": "Неизвестный тариф. Выберите «Бесплатный», «Базовый» или «Бизнес».",
        "kk": "Белгісіз тариф. «Тегін», «Базалық» немесе «Бизнес» тарифін таңдаңыз.",
    },
    "quota_exceeded": {
        "en": "Monthly limit reached on the {plan} plan: {used} of {limit} analyses used. "
        "See the plans to get more.",
        "ru": "Месячный лимит тарифа «{plan}» исчерпан: использовано анализов — {used} из {limit}. "
        "Посмотрите тарифы, чтобы получить больше.",
        "kk": "«{plan}» тарифінің айлық лимиті таусылды: пайдаланылған талдаулар — {used} / {limit}. "
        "Көбірек талдау үшін тарифтерді қараңыз.",
    },
    "request_too_large": {
        "en": "This request is too large.",
        "ru": "Слишком большой запрос.",
        "kk": "Сұрау тым үлкен.",
    },
    "invalid_request": {
        "en": "The request is invalid. Reload the page and try again.",
        "ru": "Некорректный запрос. Обновите страницу и повторите попытку.",
        "kk": "Сұрау дұрыс емес. Бетті жаңартып, қайталап көріңіз.",
    },
    "checkout_disabled": {
        "en": "Changing plans is not available yet. No payment has been taken.",
        "ru": "Смена тарифа пока недоступна. Оплата не списывалась.",
        "kk": "Тарифті өзгерту әзірге қолжетімсіз. Төлем алынған жоқ.",
    },
    "plan_free": {"en": "Free", "ru": "Бесплатный", "kk": "Тегін"},
    "plan_basic": {"en": "Basic", "ru": "Базовый", "kk": "Базалық"},
    "plan_business": {"en": "Business", "ru": "Бизнес", "kk": "Бизнес"},
    # ---- compare_router.py -----------------------------------------------
    "compare_both_required": {
        "en": "Both contract versions are required.",
        "ru": "Нужны обе версии договора.",
        "kk": "Шарттың екі нұсқасы да қажет.",
    },
    "compare_too_long": {
        "en": "Each version must be under {limit:,} characters.",
        "ru": "Каждая версия должна быть короче {limit:,} символов.",
        "kk": "Әр нұсқа {limit:,} таңбадан қысқа болуы керек.",
    },
    "compare_too_many_clauses": {
        "en": "A version has more than {limit:,} clauses; please compare smaller documents.",
        "ru": "В одной из версий больше {limit:,} пунктов; сравните документы поменьше.",
        "kk": "Нұсқалардың бірінде {limit:,} тармақтан көп; кішірек құжаттарды салыстырыңыз.",
    },
    "compare_bad_type": {
        "en": "{name}: only PDF, DOCX, TXT, and MD files are accepted.",
        "ru": "{name}: допустимы только файлы PDF, DOCX, TXT и MD.",
        "kk": "{name}: тек PDF, DOCX, TXT және MD файлдары қабылданады.",
    },
    "compare_file_too_large": {
        "en": "{name} is larger than {mb} MB.",
        "ru": "{name} больше {mb} МБ.",
        "kk": "{name} {mb} МБ-тан үлкен.",
    },
    "compare_file_too_long": {
        "en": "{name} is over {limit:,} characters.",
        "ru": "{name}: больше {limit:,} символов.",
        "kk": "{name}: {limit:,} таңбадан асады.",
    },
}


def normalize_lang(lang: str | None) -> str:
    """Return a supported language code, falling back to English."""
    code = (lang or "").strip().lower()[:2]
    return code if code in SUPPORTED_LANGS else DEFAULT_LANG


def msg(key: str, lang: str = DEFAULT_LANG, **params) -> str:
    """Look up message `key` in `lang` (English fallback) and fill {params}."""
    variants = MESSAGES[key]
    template = variants.get(normalize_lang(lang)) or variants[DEFAULT_LANG]
    return template.format(**params)
