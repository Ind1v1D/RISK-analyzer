// All user-facing UI strings, one flat dictionary per language.
//
// - Keys are identical across languages (checked by `npm run check:i18n`).
// - {placeholders} are filled in by t(key, { name: value }).
// - A value that is an object holds plural forms chosen with Intl.PluralRules
//   from the `count` variable (English/Kazakh: one + other, Russian: one + few +
//   many + other).
//
// To add a language: add an entry to LANGUAGES, copy the `en` block below and
// translate it. Nothing else in the app needs to change.

export const DEFAULT_LANG = 'en'

// Labels are written in each language's own name so people can always find theirs.
export const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'ru', label: 'Русский' },
  { code: 'kk', label: 'Қазақша' },
]

const en = {
  'meta.title': 'ClauseCheck — spot risky clauses before you sign',

  'nav.home': 'Back to home',
  'nav.howItWorks': 'How it works',
  'nav.example': 'Example',
  'nav.compare': 'Compare versions',
  'nav.settings': 'Settings',
  'nav.themeToDark': 'Switch to dark theme',
  'nav.themeToLight': 'Switch to light theme',

  'hero.headline': 'Know what you’re signing.',
  'hero.sub':
    'Paste a contract or drop in a file — get a plain-language, clause-by-clause risk review in seconds.',
  'hero.seeExample': 'See Example Analysis',
  'hero.learnHow': 'Learn How It Works',
  'hero.compare': 'Compare contract versions',

  'compare.title': 'Compare contract versions',
  'compare.subtitle': 'Review what changed and whether the new version increases risk.',
  'compare.back': 'Back to analysis',
  'compare.version1': 'Earlier version',
  'compare.version2': 'New version',
  'compare.placeholder1': 'Paste the earlier contract text here…',
  'compare.placeholder2': 'Paste the new contract text here…',
  'compare.chooseFile': 'Choose PDF, DOCX, TXT, or MD file',
  'compare.clearFile': 'Remove file',
  'compare.privacy': 'Files are processed in memory and discarded after comparison; nothing is stored. Large uploads may briefly use a temporary file that is deleted right away. Comparison makes no AI call, except that scanned PDFs are sent to Gemini to read their text (OCR).',
  'compare.disclaimer': 'Automated rule-based comparison — not legal advice.',
  'ocr.notice': 'Text was read from a scanned document with OCR — check quotes against the original.',
  'compare.run': 'Compare contracts',
  'compare.loading': 'Comparing…',
  'compare.failed': 'Comparison failed. Please try again.',
  'compare.score': 'Risk score: {before} → {after}',
  'compare.before': 'Earlier version',
  'compare.after': 'New version',
  'compare.wordDiff': 'Word-by-word differences',
  'compare.verdict.riskier': 'Riskier',
  'compare.verdict.safer': 'Safer',
  'compare.verdict.no-changes': 'No changes',
  'compare.verdict.no-material-risk-change': 'No material risk change',
  'compare.status.added': 'Added',
  'compare.status.removed': 'Removed',
  'compare.status.modified': 'Modified',
  'compare.status.moved': 'Moved',
  'compare.status.unchanged': 'Unchanged',
  'compare.risk.protection-removed': 'Protection removed',
  'compare.risk.risk-increased': 'Risk increased',
  'compare.risk.risk-decreased': 'Risk decreased',
  'compare.risk.no-material-risk-change': 'No material risk change',

  'input.placeholder': 'Paste your contract or upload a file…',
  'input.upload': '📎 Upload File',
  'input.paste': '✎ Paste Text',
  'input.dropTitle': 'Drag & drop your contract here',
  'input.dropSub': 'or click to browse — PDF, DOCX, or TXT',
  'input.removeFile': 'Remove file',
  'input.privacyNote': 'Your file is deleted after the analysis. Not legal advice.',
  'input.submit': 'Analyze contract',
  'input.errUnsupported': 'Unsupported file — please use a PDF, DOCX, or TXT file.',
  'input.errTooLarge': 'That file is over 10 MB — please upload a smaller one.',

  'loading.title': 'Reviewing your contract…',
  'loading.step1': 'Reading your document…',
  'loading.step2': 'Identifying risky and unclear clauses…',
  'loading.step3': 'Writing plain-language explanations…',
  'loading.hint': 'This can take up to a minute when demand is high.',

  'results.title': 'Analysis results',
  'results.countHigh': '{count} high',
  'results.countMedium': '{count} medium',
  'results.countLow': '{count} low',
  'results.again': 'Analyze another contract',
  'results.docLabel': 'Your contract — flagged clauses highlighted',

  'panel.title': { one: '{count} clause flagged', other: '{count} clauses flagged' },
  'panel.notice': 'AI-generated starting points — not legal advice.',
  'panel.showFull': 'Show full clause',
  'panel.hideFull': 'Hide full clause',
  'panel.emptyTitle': 'No obvious red flags found.',
  'panel.emptyBody':
    'The AI didn’t flag anything that clearly needs attention — but it can miss things. Consider having a licensed attorney review the document before you sign.',
  'panel.unmatched': {
    one: '{count} flag couldn’t be located in the text but is listed above.',
    other: '{count} flags couldn’t be located in the text but are listed above.',
  },

  'risk.high': 'High risk',
  'risk.medium': 'Medium risk',
  'risk.low': 'Low risk',
  'mark.title': '{risk} — click to view explanation',

  'how.title': 'How it works',
  'how.step1.title': 'Upload or paste.',
  'how.step1.body':
    'PDF, DOCX, or plain text. Your document is processed in memory for this session only — it is never stored. A scanned PDF is sent to Gemini as a file so its text can be read (OCR); ClauseCheck does not store it.',
  'how.step2.title': 'AI first pass.',
  'how.step2.body':
    'Gemini reviews the contract for clauses that are risky, unclear, or unusually unfavorable, and classifies each by risk level.',
  'how.step3.title': 'Review the flags.',
  'how.step3.body':
    'See a contract summary, highlighted text and plain-language explanations, then download a PDF report and talk to a licensed attorney about what matters for your situation.',
  'how.note':
    'ClauseCheck is a first-pass issue-spotting aid — not legal advice, and not a substitute for a lawyer.',
  'how.close': 'Got it',

  'settings.title': 'Settings',
  'settings.language': 'Interface language',
  'settings.languageHint':
    'The AI’s explanations of flagged clauses will also be written in the selected language. The contract text itself is never changed.',
  'settings.close': 'Done',

  'disclaimer.text':
    '⚠ This tool does not provide legal advice and does not replace a licensed attorney. Flags are AI-generated starting points for your own review.',

  'errors.generic': 'Something went wrong while analyzing the contract.',
  'errors.network':
    'Couldn’t reach the server. Make sure the backend is running and try again.',

  'results.download': 'Download PDF report',
  'results.banner.title': 'AI-generated analysis.',
  'results.banner.body': 'It may miss issues or be wrong, and it is not legal advice. Confirm with a licensed lawyer before signing.',
  'summary.title': 'Contract summary',
  'summary.type': 'Contract type',
  'summary.parties': 'Parties',
  'summary.overview': 'Overview',
  'summary.keyTerms': 'Key terms',
  'print.title': 'ClauseCheck report',
  'print.generated': 'Generated: {date}',
  'print.document': 'Document: {name}',
  'print.pasted': 'Pasted text',
  'errors.timeout': 'The analysis took too long and was stopped. Please try again, or try a shorter document.',
  'errors.retryAfter': 'Try again in {count} s.',
}

const ru = {
  'meta.title': 'ClauseCheck — найдите рискованные пункты до подписания',

  'nav.home': 'На главную',
  'nav.howItWorks': 'Как это работает',
  'nav.example': 'Пример',
  'nav.compare': 'Сравнить версии',
  'nav.settings': 'Настройки',
  'nav.themeToDark': 'Включить тёмную тему',
  'nav.themeToLight': 'Включить светлую тему',

  'hero.headline': 'Знайте, что подписываете.',
  'hero.sub':
    'Вставьте договор или загрузите файл — за считаные секунды получите разбор рисков по каждому пункту простым языком.',
  'hero.seeExample': 'Посмотреть пример анализа',
  'hero.learnHow': 'Узнать, как это работает',
  'hero.compare': 'Сравнить версии договора',
  'compare.title': 'Сравнение версий договора',
  'compare.subtitle': 'Посмотрите, что изменилось и повысился ли риск в новой версии.',
  'compare.back': 'Назад к анализу',
  'compare.version1': 'Предыдущая версия',
  'compare.version2': 'Новая версия',
  'compare.placeholder1': 'Вставьте текст предыдущей версии договора…',
  'compare.placeholder2': 'Вставьте текст новой версии договора…',
  'compare.chooseFile': 'Выбрать PDF, DOCX, TXT или MD',
  'compare.clearFile': 'Удалить файл',
  'compare.privacy': 'Файлы обрабатываются в памяти и удаляются после сравнения; ничего не сохраняется. Крупные файлы могут ненадолго попасть во временный файл, который сразу удаляется. Сравнение не обращается к ИИ, кроме сканов PDF: они отправляются в Gemini для распознавания текста (OCR).',
  'compare.disclaimer': 'Автоматическое сравнение по правилам — не юридическая консультация.',
  'ocr.notice': 'Текст считан из скана с помощью OCR — сверяйте цитаты с оригиналом.',
  'compare.run': 'Сравнить договоры',
  'compare.loading': 'Сравниваем…',
  'compare.failed': 'Не удалось сравнить версии. Попробуйте ещё раз.',
  'compare.score': 'Уровень риска: {before} → {after}',
  'compare.before': 'Предыдущая версия',
  'compare.after': 'Новая версия',
  'compare.wordDiff': 'Различия по словам',
  'compare.verdict.riskier': 'Риск выше',
  'compare.verdict.safer': 'Риск ниже',
  'compare.verdict.no-changes': 'Изменений нет',
  'compare.verdict.no-material-risk-change': 'Существенного изменения риска нет',
  'compare.status.added': 'Добавлено',
  'compare.status.removed': 'Удалено',
  'compare.status.modified': 'Изменено',
  'compare.status.moved': 'Перемещено',
  'compare.status.unchanged': 'Без изменений',
  'compare.risk.protection-removed': 'Защита удалена',
  'compare.risk.risk-increased': 'Риск вырос',
  'compare.risk.risk-decreased': 'Риск снизился',
  'compare.risk.no-material-risk-change': 'Существенного изменения риска нет',

  'input.placeholder': 'Вставьте текст договора или загрузите файл…',
  'input.upload': '📎 Загрузить файл',
  'input.paste': '✎ Вставить текст',
  'input.dropTitle': 'Перетащите договор сюда',
  'input.dropSub': 'или нажмите, чтобы выбрать файл — PDF, DOCX или TXT',
  'input.removeFile': 'Удалить файл',
  'input.privacyNote': 'Ваш файл удаляется после анализа. Это не юридическая консультация.',
  'input.submit': 'Проанализировать договор',
  'input.errUnsupported': 'Неподдерживаемый файл — используйте PDF, DOCX или TXT.',
  'input.errTooLarge': 'Файл больше 10 МБ — загрузите файл поменьше.',

  'loading.title': 'Анализируем ваш договор…',
  'loading.step1': 'Читаем документ…',
  'loading.step2': 'Ищем рискованные и неясные пункты…',
  'loading.step3': 'Готовим объяснения простым языком…',
  'loading.hint': 'При высокой нагрузке это может занять до минуты.',

  'results.title': 'Результаты анализа',
  'results.countHigh': 'Высокий: {count}',
  'results.countMedium': 'Средний: {count}',
  'results.countLow': 'Низкий: {count}',
  'results.again': 'Проанализировать другой договор',
  'results.docLabel': 'Ваш договор — отмеченные пункты выделены',

  'panel.title': {
    one: 'Отмечен {count} пункт',
    few: 'Отмечено {count} пункта',
    many: 'Отмечено {count} пунктов',
    other: 'Отмечено {count} пункта',
  },
  'panel.notice': 'Отправные точки, подготовленные ИИ, — не юридическая консультация.',
  'panel.showFull': 'Показать пункт целиком',
  'panel.hideFull': 'Скрыть пункт',
  'panel.emptyTitle': 'Явных рисков не найдено.',
  'panel.emptyBody':
    'ИИ не отметил ничего, что явно требует внимания, но он может что-то упустить. Перед подписанием стоит показать документ лицензированному юристу.',
  'panel.unmatched': {
    one: '{count} отметку не удалось найти в тексте, но она указана выше.',
    few: '{count} отметки не удалось найти в тексте, но они указаны выше.',
    many: '{count} отметок не удалось найти в тексте, но они указаны выше.',
    other: '{count} отметки не удалось найти в тексте, но они указаны выше.',
  },

  'risk.high': 'Высокий риск',
  'risk.medium': 'Средний риск',
  'risk.low': 'Низкий риск',
  'mark.title': '{risk} — нажмите, чтобы увидеть пояснение',

  'how.title': 'Как это работает',
  'how.step1.title': 'Загрузите или вставьте.',
  'how.step1.body':
    'PDF, DOCX или обычный текст. Документ обрабатывается только в памяти в рамках этой сессии и нигде не сохраняется. Скан PDF отправляется в Gemini как файл для распознавания текста (OCR); ClauseCheck его не сохраняет.',
  'how.step2.title': 'Первичный анализ ИИ.',
  'how.step2.body':
    'Gemini проверяет договор на рискованные, неясные или необычно невыгодные пункты и определяет уровень риска для каждого.',
  'how.step3.title': 'Изучите отметки.',
  'how.step3.body':
    'Изучите краткое содержание договора, выделенный текст и пояснения простым языком, скачайте PDF-отчёт и обсудите с лицензированным юристом то, что важно именно в вашей ситуации.',
  'how.note':
    'ClauseCheck помогает лишь первично выявить проблемные места — это не юридическая консультация и не замена юристу.',
  'how.close': 'Понятно',

  'settings.title': 'Настройки',
  'settings.language': 'Язык интерфейса',
  'settings.languageHint':
    'Пояснения ИИ к найденным пунктам тоже будут написаны на выбранном языке. Сам текст договора не меняется.',
  'settings.close': 'Готово',

  'disclaimer.text':
    '⚠ Этот инструмент не оказывает юридических консультаций и не заменяет лицензированного юриста. Отметки подготовлены ИИ и служат лишь отправной точкой для вашей собственной проверки.',

  'errors.generic': 'Что-то пошло не так при анализе договора.',
  'errors.network':
    'Не удалось связаться с сервером. Убедитесь, что бэкенд запущен, и повторите попытку.',

  'results.download': 'Скачать PDF-отчёт',
  'results.banner.title': 'Анализ создан ИИ.',
  'results.banner.body': 'Он может упустить проблемы или ошибаться и не является юридической консультацией. Перед подписанием проконсультируйтесь с лицензированным юристом.',
  'summary.title': 'Краткое содержание договора',
  'summary.type': 'Тип договора',
  'summary.parties': 'Стороны',
  'summary.overview': 'Суть договора',
  'summary.keyTerms': 'Ключевые условия',
  'print.title': 'Отчёт ClauseCheck',
  'print.generated': 'Создан: {date}',
  'print.document': 'Документ: {name}',
  'print.pasted': 'Вставленный текст',
  'errors.timeout': 'Анализ занял слишком много времени и был остановлен. Повторите попытку или загрузите документ покороче.',
  'errors.retryAfter': 'Повторите через {count} с.',
}

const kk = {
  'meta.title': 'ClauseCheck — қол қоймас бұрын тәуекелді тармақтарды анықтаңыз',

  'nav.home': 'Басты бетке',
  'nav.howItWorks': 'Қалай жұмыс істейді',
  'nav.example': 'Мысал',
  'nav.compare': 'Нұсқаларды салыстыру',
  'nav.settings': 'Баптаулар',
  'nav.themeToDark': 'Қараңғы тақырыпқа ауысу',
  'nav.themeToLight': 'Жарық тақырыпқа ауысу',

  'hero.headline': 'Не нәрсеге қол қоятыныңызды біліңіз.',
  'hero.sub':
    'Шарт мәтінін қойыңыз немесе файлды жүктеңіз — бірнеше секундта әр тармақ бойынша жеңіл тілмен жазылған тәуекел талдауын алыңыз.',
  'hero.seeExample': 'Талдау мысалын көру',
  'hero.learnHow': 'Қалай жұмыс істейтінін білу',
  'hero.compare': 'Шарт нұсқаларын салыстыру',
  'compare.title': 'Шарт нұсқаларын салыстыру',
  'compare.subtitle': 'Өзгерістерді және жаңа нұсқада тәуекелдің өскен-өспегенін көріңіз.',
  'compare.back': 'Талдауға оралу',
  'compare.version1': 'Алдыңғы нұсқа',
  'compare.version2': 'Жаңа нұсқа',
  'compare.placeholder1': 'Шарттың алдыңғы нұсқасын осында қойыңыз…',
  'compare.placeholder2': 'Шарттың жаңа нұсқасын осында қойыңыз…',
  'compare.chooseFile': 'PDF, DOCX, TXT немесе MD файлын таңдау',
  'compare.clearFile': 'Файлды алып тастау',
  'compare.privacy': 'Файлдар жадта өңделіп, салыстырудан кейін жойылады; ештеңе сақталмайды. Үлкен файлдар уақытша файлға түсуі мүмкін, ол бірден жойылады. Салыстыру ЖИ-ді қолданбайды, тек сканерленген PDF файлдары мәтінді тану (OCR) үшін Gemini-ге жіберіледі.',
  'compare.disclaimer': 'Ережелер негізінде автоматты салыстыру — заңгерлік кеңес емес.',
  'ocr.notice': 'Мәтін сканерленген құжаттан OCR арқылы оқылды — дәйексөздерді түпнұсқамен салыстырып тексеріңіз.',
  'compare.run': 'Шарттарды салыстыру',
  'compare.loading': 'Салыстырылуда…',
  'compare.failed': 'Салыстыру сәтсіз аяқталды. Қайталап көріңіз.',
  'compare.score': 'Тәуекел деңгейі: {before} → {after}',
  'compare.before': 'Алдыңғы нұсқа',
  'compare.after': 'Жаңа нұсқа',
  'compare.wordDiff': 'Сөзбе-сөз айырмашылықтар',
  'compare.verdict.riskier': 'Тәуекел жоғары',
  'compare.verdict.safer': 'Тәуекел төмен',
  'compare.verdict.no-changes': 'Өзгеріс жоқ',
  'compare.verdict.no-material-risk-change': 'Тәуекел елеулі өзгермеген',
  'compare.status.added': 'Қосылды',
  'compare.status.removed': 'Жойылды',
  'compare.status.modified': 'Өзгертілді',
  'compare.status.moved': 'Орны ауысты',
  'compare.status.unchanged': 'Өзгеріссіз',
  'compare.risk.protection-removed': 'Қорғау алынып тасталды',
  'compare.risk.risk-increased': 'Тәуекел өсті',
  'compare.risk.risk-decreased': 'Тәуекел азайды',
  'compare.risk.no-material-risk-change': 'Тәуекел елеулі өзгермеген',

  'input.placeholder': 'Шарт мәтінін қойыңыз немесе файл жүктеңіз…',
  'input.upload': '📎 Файл жүктеу',
  'input.paste': '✎ Мәтін қою',
  'input.dropTitle': 'Шартты осы жерге сүйреп әкелңіз',
  'input.dropSub': 'немесе файлды таңдау үшін басыңыз — PDF, DOCX немесе TXT',
  'input.removeFile': 'Файлды жою',
  'input.privacyNote': 'Файлыңыз талдаудан кейін жойылады. Бұл заңгерлік кеңес емес.',
  'input.submit': 'Шартты талдау',
  'input.errUnsupported': 'Қолдау көрсетілмейтін файл — PDF, DOCX немесе TXT пайдаланыңыз.',
  'input.errTooLarge': 'Файл 10 МБ-тан үлкен — кішірек файл жүктеңіз.',

  'loading.title': 'Шартыңыз талданып жатыр…',
  'loading.step1': 'Құжат оқылуда…',
  'loading.step2': 'Тәуекелді және түсініксіз тармақтар анықталуда…',
  'loading.step3': 'Жеңіл тілмен түсіндірмелер жазылуда…',
  'loading.hint': 'Жүктеме жоғары болса, бұл бір минутқа дейін созылуы мүмкін.',

  'results.title': 'Талдау нәтижелері',
  'results.countHigh': 'Жоғары: {count}',
  'results.countMedium': 'Орташа: {count}',
  'results.countLow': 'Төмен: {count}',
  'results.again': 'Басқа шартты талдау',
  'results.docLabel': 'Сіздің шартыңыз — белгіленген тармақтар ерекшеленген',

  'panel.title': { one: '{count} тармақ белгіленді', other: '{count} тармақ белгіленді' },
  'panel.notice': 'ЖИ дайындаған бастапқы белгілер — заңгерлік кеңес емес.',
  'panel.showFull': 'Тармақты толық көрсету',
  'panel.hideFull': 'Тармақты жасыру',
  'panel.emptyTitle': 'Айқын тәуекелдер табылмады.',
  'panel.emptyBody':
    'ЖИ назар аударуды қажет ететін ештеңе белгілеген жоқ, бірақ ол бірдеңені көзден таса қалдыруы мүмкін. Қол қоймас бұрын құжатты лицензиясы бар заңгерге көрсеткен жөн.',
  'panel.unmatched': {
    one: '{count} белгіні мәтіннен табу мүмкін болмады, бірақ ол жоғарыда көрсетілген.',
    other: '{count} белгіні мәтіннен табу мүмкін болмады, бірақ олар жоғарыда көрсетілген.',
  },

  'risk.high': 'Жоғары тәуекел',
  'risk.medium': 'Орташа тәуекел',
  'risk.low': 'Төмен тәуекел',
  'mark.title': '{risk} — түсініктемені көру үшін басыңыз',

  'how.title': 'Қалай жұмыс істейді',
  'how.step1.title': 'Жүктеңіз немесе қойыңыз.',
  'how.step1.body':
    'PDF, DOCX немесе қарапайым мәтін. Құжат осы сеанс барысында тек жадта өңделеді және еш жерде сақталмайды. Сканерленген PDF мәтінді тану (OCR) үшін Gemini-ге файл ретінде жіберіледі; ClauseCheck оны сақтамайды.',
  'how.step2.title': 'ЖИ-дің алғашқы талдауы.',
  'how.step2.body':
    'Gemini шартты тәуекелді, түсініксіз немесе әдеттен тыс тиімсіз тармақтарға тексеріп, әрқайсысына тәуекел деңгейін береді.',
  'how.step3.title': 'Белгілерді қарап шығыңыз.',
  'how.step3.body':
    'Шарттың қысқаша мазмұнын, ерекшеленген мәтін мен жеңіл тілмен жазылған түсіндірмелерді қарап шығыңыз, PDF-есепті жүктеп алыңыз да, өз жағдайыңызға қатысты маңызды мәселелерді лицензиясы бар заңгермен талқылаңыз.',
  'how.note':
    'ClauseCheck — мәселелерді алдын ала анықтауға арналған құрал. Бұл заңгерлік кеңес емес және заңгердің орнын баспайды.',
  'how.close': 'Түсінікті',

  'settings.title': 'Баптаулар',
  'settings.language': 'Интерфейс тілі',
  'settings.languageHint':
    'Табылған тармақтарға ЖИ түсіндірмелері де таңдалған тілде жазылады. Шарттың өз мәтіні өзгермейді.',
  'settings.close': 'Дайын',

  'disclaimer.text':
    '⚠ Бұл құрал заңгерлік кеңес бермейді және лицензиясы бар заңгердің орнын баспайды. Белгілерді жасанды интеллект дайындаған, олар тек өз тексеруіңізге арналған бастапқы нүкте ғана.',

  'errors.generic': 'Шартты талдау кезінде бірдеңе дұрыс болмады.',
  'errors.network':
    'Серверге қосыла алмадық. Бэкенд іске қосылғанын тексеріп, қайталап көріңіз.',

  'results.download': 'PDF-есепті жүктеп алу',
  'results.banner.title': 'Талдауды жасанды интеллект жасады.',
  'results.banner.body': 'Ол кейбір мәселелерді байқамай қалуы немесе қателесуі мүмкін және заңгерлік кеңес болып табылмайды. Қол қоймас бұрын лицензиясы бар заңгермен кеңесіңіз.',
  'summary.title': 'Шарттың қысқаша мазмұны',
  'summary.type': 'Шарт түрі',
  'summary.parties': 'Тараптар',
  'summary.overview': 'Шолу',
  'summary.keyTerms': 'Негізгі талаптар',
  'print.title': 'ClauseCheck есебі',
  'print.generated': 'Жасалған уақыты: {date}',
  'print.document': 'Құжат: {name}',
  'print.pasted': 'Қойылған мәтін',
  'errors.timeout': 'Талдау тым ұзаққа созылып, тоқтатылды. Қайталап көріңіз немесе қысқарақ құжатты жүктеңіз.',
  'errors.retryAfter': '{count} секундтан кейін қайталап көріңіз.',
}

export const translations = { en, ru, kk }
