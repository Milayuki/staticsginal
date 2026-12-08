import re
import json, html, os, sys, urllib.parse
_ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = _ARGS[0] if _ARGS else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
_CLEAN = '--preview' not in sys.argv  # --preview: ссылки с .html, чтобы открывать файлы без сервера
BASE = '@font-face{font-family:"InterV";font-style:normal;font-display:swap;font-weight:100 900;src:url(fonts/inter-cyrillic-ext-wght-normal.woff2) format("woff2");unicode-range:U+0460-052F,U+1C80-1C8A,U+20B4,U+2DE0-2DFF,U+A640-A69F,U+FE2E-FE2F}\n@font-face{font-family:"InterV";font-style:normal;font-display:swap;font-weight:100 900;src:url(fonts/inter-cyrillic-wght-normal.woff2) format("woff2");unicode-range:U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116}\n@font-face{font-family:"InterV";font-style:normal;font-display:swap;font-weight:100 900;src:url(fonts/inter-latin-wght-normal.woff2) format("woff2");unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}\n' + open(os.path.join(os.path.dirname(__file__), 'base.css'), encoding='utf-8').read().replace('InterV', 'InterV')
import base64 as _b64, re as _re
_UNUSED = _re.sub(r'url\(fonts/([\w.-]+\.woff2)\)', lambda m: 'url(data:font/woff2;base64,' + _b64.b64encode(open(os.path.join(os.path.dirname(__file__), 'php/assets/fonts', m.group(1)), 'rb').read()).decode() + ')', BASE)

PHONE, PHONE_VIEW, GIS = '70000000000', '+7 700 000 00 00', 'https://2gis.ru'
NAME = 'Company Name'
# Адрес сайта — нужен для превью ссылок в WhatsApp/Telegram и для sitemap
DOMAIN = 'https://example.com'
# Телефоны для звонков в шапке (пример — заменить)
CALL = [('+7 (000) 000-00-00', '+70000000001'), ('+7 (700) 000-00-00', '+77000000000')]

T = {
 'ru': dict(home='Главная', nServices='Услуги', nWorks='Работы', nAbout='О компании', nOrder='Заявка', nContacts='Контакты',
  bWrite='Написать', city='', menu='Меню',
  h1='Надёжные услуги для стройки и производства',
  heroP='Опишите задачу — рассчитаем стоимость и сроки.',
  bWa='Связаться в WhatsApp', bOrder='Составить заявку', more='Подробнее', allSvc='Все услуги', allWorks='Смотреть все работы',
  sH='Услуги', sP='Стоимость и сроки — по заявке, ответим в WhatsApp.',
  wH='Наши работы', wP='Объекты и проекты компании.', all='Все', ex='Пример наполнения — заменить на данные компании',
  stH='Коротко о компании', noWorks='Проекты скоро появятся в этом разделе.',
  aH='О компании', aP='Выполняем производственные работы: от небольших заказов до объектов под ключ.',
  oH='Заявка за минуту', oP='Выберите услугу и параметры — сообщение в WhatsApp составится само.',
  oType='Вид работ', oVol='Объём', oVolPh='например, 40 м трубы', oTerm='Срок', oVisit='Нужен выезд на объект', oName='Имя', oCom='Комментарий',
  oMsg='Сообщение', oSend='Отправить в WhatsApp',
  hH='Как мы работаем', hP='Без лишних шагов: от сообщения до результата.',
  cH='Нам доверяют', logo='Логотип клиента',
  ctaH='Есть задача? Опишите её за минуту', ctaP='Выберите услугу, укажите объём и срок — заявка уйдёт в WhatsApp.',
  ctP='Быстрее всего — написать в WhatsApp. Сообщение уже будет подготовлено.', map='Открыть в 2ГИС',
  kCity='Город', kOffice='Офис', kPhone='Телефон', kHours='Режим работы',
  addr='ул. Примерная, 1', hours='Пн–Пт 9:00–18:00, Сб 9:00–14:00',
  rH='Реквизиты', rName='Компания', rNameV='ТОО «Название компании»', rBin='Рег. номер', rAddr='Юр. адрес',
  incl='Что входит', orderSvc='Заказать услугу', other='Другие услуги',
  fAbout='Производственные услуги.', fNav='Разделы', fRights='Все права защищены.',
  hello='Здравствуйте, обращаюсь из сайта.', mSvc='Услуга', mVol='Объём', mTerm='Срок', mVisit='Нужен выезд на объект', mName='Имя', mCom='Комментарий',
  terms=['Срочно', 'В течение недели', 'В течение месяца', 'Не срочно'],
  f1='Офис', f1s='Работаем с компаниями и частными заказчиками', f2='По вашему чертежу', f2s='Делаем по размерам и образцу',
  f3='Выезд на объект', f3s='Работы выполняем на месте', f4='Расчёт в WhatsApp', f4s='Ответим и назовём цену и срок',
  st1='год основания компании', st2='направления работ', st3v='24/7', st3='на связи с клиентами',
  p1='Вы пишете нам', p1s='Опишите задачу в WhatsApp, можно приложить фото или чертёж.',
  p2='Мы считаем', p2s='Оцениваем объём и присылаем стоимость и сроки.',
  p3='Выполняем', p3s='Делаем работу в согласованный срок, при необходимости — на объекте.',
  nFaq='Вопросы и ответы', faqP='Ответы на частые вопросы заказчиков.', nReviews='Отзывы', rvH='Отзывы клиентов', rvP='Что говорят о нашей работе заказчики.',
  rvEmpty='Отзывы скоро появятся. Работали с нами? Оставьте отзыв — мы опубликуем его здесь.', rvBtn='Оставить отзыв в WhatsApp', rvHello='Здравствуйте, хочу оставить отзыв о вашей работе.',
  nDocs='Документы', docsP='Регистрационные документы, допуски и сертификаты компании.', nPrivacy='Политика обработки данных', fCompany='Компания',
  d1='Свидетельство о регистрации', d2='Лицензии и допуски', d3='Сертификаты сварщиков', d4='Благодарственные письма', dDoc='Документ PDF или скан',
  nfH='Страница не найдена', nfP='Возможно, ссылка устарела или в адресе ошибка.',
  nNews='Новости', newsH='Новости компании', newsP='События, выполненные проекты и изменения в работе.', allNews='Все новости', back='Ко всем новостям', noNews='Новостей пока нет.', read='Читать'),
}

from en import EN
T['en'] = dict(EN)
import company as _co
NAME, DOMAIN = _co.NAME, _co.DOMAIN
IC = dict(_co.IC)
# иконки карточек на странице «О компании»
IC.update(
 ui_review='<path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
 ui_doc='<path d="M7 3h7l5 5v13H7z M14 3v5h5 M10 13h6 M10 17h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
 ui_faq='<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="12" cy="17.5" r="1" fill="currentColor"/>',
)
# key, page slug, ru(title, short, long, [incl]), en(...)
SVC = _co.SVC
for k, slug, ru, en in SVC:
    for L_, v in (('ru', ru), ('en', en)):
        T[L_][f's_{k}'], T[L_][f's_{k}_s'], T[L_][f's_{k}_l'] = v[0], v[1], v[2]
        for i in range(4): T[L_][f's_{k}_i{i}'] = v[3][i]
FAQ = _co.FAQ
for i, (ru, en) in enumerate(FAQ):
    T['ru'][f'q{i}'], T['ru'][f'a{i}'] = ru
    T['en'][f'q{i}'], T['en'][f'a{i}'] = en

VID_T = {
 'ru': {'vH': 'Как мы работаем', 'vP': 'Короткие ролики о работе компании.', 'vWatch': 'Смотреть видео', 'vClose': 'Закрыть',
   'v1h': 'Подготовка', 'v1p': 'Изучаем задачу и готовим всё необходимое.',
   'v2h': 'Выполнение', 'v2p': 'Делаем работу в согласованные сроки.',
   'noDocs': 'Документы появятся в этом разделе.', 'aBack': 'Все работы', 'aPh': 'фото', 'aPrev': 'Предыдущее фото', 'aNext': 'Следующее фото', 'v3h': 'Сдача результата', 'v3p': 'Проверяем результат и передаём его заказчику.'},
 'en': {'vH': 'How we work', 'vP': 'Short videos about our work.', 'vWatch': 'Watch video', 'vClose': 'Close',
   'v1h': 'Preparation', 'v1p': 'We study the task and prepare everything needed.',
   'v2h': 'Execution', 'v2p': 'We do the work within the agreed time.',
   'noDocs': 'Documents will appear in this section.', 'aBack': 'All projects', 'aPh': 'photos', 'aPrev': 'Previous photo', 'aNext': 'Next photo', 'v3h': 'Handover', 'v3p': 'We check the result and hand it over to the client.'}}
for _l, _d in VID_T.items(): T[_l].update(_d)
T['ru']['brand'] = T['en']['brand'] = NAME
from priv import PRIV as PRIV2
for L_, secs in PRIV2.items():
    for i, (title, blocks) in enumerate(secs):
        T[L_][f'Pv{i}'] = title
        for j, bl in enumerate(blocks):
            if isinstance(bl, list):
                for k, it in enumerate(bl): T[L_][f'Pl{i}_{j}_{k}'] = it
            else: T[L_][f'Pp{i}_{j}'] = bl
T['ru']['toc'], T['en']['toc'] = 'Содержание', 'Contents'
_F = {
 'fH': ('Оставьте заявку — перезвоним', 'Leave a request — we will call you back'),
 'fP': ('Если удобнее не писать в WhatsApp, оставьте телефон: мы свяжемся с вами в рабочее время.', 'If WhatsApp is not convenient, leave your phone number and we will contact you during working hours.'),
 'fName': ('Имя', 'Name'), 'fPhone': ('Телефон', 'Phone'), 'fCom': ('Комментарий', 'Comment'),
 'fC1': ('Я даю согласие на обработку персональных данных и соглашаюсь с ', 'I consent to the processing of my personal data and accept the '),
 'fC2': ('политикой обработки данных', 'data processing policy'),
 'fC3': ('', ''),
 'fSend': ('Отправить заявку', 'Send request'),
 'fSending': ('Отправляем…', 'Sending…'),
 'fOk': ('Спасибо! Заявка отправлена, мы скоро свяжемся с вами.', 'Thank you! Your request has been sent; we will contact you soon.'),
 'fErrPhone': ('Укажите номер телефона полностью.', 'Please enter your full phone number.'),
 'fErrConsent': ('Отметьте согласие на обработку данных.', 'Please tick the consent box.'),
 'fErrRate': ('Слишком много заявок. Попробуйте позже или напишите в WhatsApp.', 'Too many requests. Please try again later or message us on WhatsApp.'),
 'fErrNet': ('Не удалось отправить. Напишите нам в WhatsApp.', 'Could not send. Please message us on WhatsApp.'),
 'fErrCaptcha': ('Подтвердите, что вы не робот.', 'Please confirm you are not a robot.'),
 'kCalls': ('Телефоны', 'Phones'), 'mapT': ('Офис на карте', 'Office on the map'),
 'docOpen': ('Открыть', 'Open'),
}
_F.update({
 'fH': ('Расскажите о задаче — подготовим коммерческое предложение', 'Tell us about your task and we will prepare a quotation'),
 'fP': ('Опишите объект, объём и сроки. Ответим в рабочее время и при необходимости уточним детали.', 'Describe the site, scope and timeline. We will reply during business hours and clarify details if needed.'),
 'cEye': ('Связаться', 'Contact'), 'cDirect': ('Или напрямую', 'Or directly'), 'cWa': ('Написать в WhatsApp →', 'Message on WhatsApp →'),
 'lfH': ('Заявка', 'Request'), 'lfS': ('Ответим в рабочее время', 'We reply during business hours'),
 'fCompany': ('Компания', 'Company'), 'fName': ('Имя контактного лица', 'Contact person'), 'fEmail': ('Email', 'Email'),
 'fCom': ('Опишите задачу: объект, объём, сроки', 'Describe the task: site, scope, timeline'),
 'fErrRate': ('Слишком много заявок. Попробуйте позже или позвоните нам.', 'Too many requests. Please try later or call us.'),
 'fErrNet': ('Не удалось отправить. Попробуйте ещё раз или позвоните нам.', 'Could not send. Please try again or call us.'),
 'bOrder': ('Оставить заявку', 'Leave a request'), 'bCon': ('Связаться', 'Contact us'), 'cmCall': ('Позвонить', 'Call'),
 'orderSvc': ('Заказать услугу', 'Order this service'),
 'oH': ('Заявка', 'Request'), 'oP': ('Оставьте контакты и опишите задачу — подготовим коммерческое предложение.', 'Leave your contacts and describe the task — we will prepare a quotation.'),
 'ctaH': ('Есть задача? Расскажите о ней', 'Have a task? Tell us about it'),
 'ctaP': ('Подготовим коммерческое предложение и согласуем сроки.', 'We will prepare a quotation and agree on the timeline.'),
  'fErrName': ('Укажите имя.', 'Please enter your name.'), 'fErrEmail': ('Укажите корректный email.', 'Please enter a valid email.'),
 'rDir': ('Генеральный директор', 'General Director'), 
 'rBank': ('Банк', 'Bank'), 'rIik': ('Счёт (IBAN)', 'Account (IBAN)'), 'rBik': ('БИК / SWIFT', 'BIC / SWIFT'), 'rKbe': ('Код получателя', 'Beneficiary code'),
 'devBy': ('Разработка сайта —', 'Website by'),
 'nfB': ('На главную', 'Back to home'),
 'vNow': ('Смотреть крупно', 'Watch full size'),
})
for k_, v_ in _F.items(): T['ru'][k_], T['en'][k_] = v_
TX = {
'hP': ('Просто и понятно — от первого обращения до результата.', 'Simple and clear, from your first message to the result.'),
'p1': ('Вы обращаетесь к нам', 'You get in touch'),
'p2': ('Обсуждаем задачу', 'We discuss the task'),
'p3': ('Делаем работу', 'We do the work'),
'ctP': ('Выберите удобный способ связи — ответим в рабочее время.', 'Choose the most convenient way to reach us — we reply during business hours.'),
'newsP': ('Что происходит в компании.', 'What is happening at the company.'),
'rvP': ('Отзывы наших заказчиков.', 'What our clients say.'),
'docsP': ('Документы компании.', 'Company documents.'),
}
for k_, v_ in TX.items(): T['ru'][k_], T['en'][k_] = v_
for k_, (ru_, en_) in _co.TEXTS.items(): T['ru'][k_], T['en'][k_] = ru_, en_

T['ru']['up'], T['en']['up'] = 'Наверх', 'Back to top'
T['en']['nPrivacy'] = 'Data processing policy'
T['ru']['offer'] = 'Информация на сайте носит справочный характер и не является публичной офертой.'
T['en']['offer'] = 'Information on this website is for reference only and does not constitute a public offer.'
missing = [k for k in T['ru'] if k not in T['en']]
assert not missing, missing
LANGS = ['ru', 'en']
LANG_LABEL = {'ru': 'РУС',  'en': 'ENG'}
HTML_LANG = {'ru': 'ru',  'en': 'en'}
OG_LOCALE = {'ru': 'ru_RU',  'en': 'en_US'}
PAGES = []

e = html.escape
def t(key, tag='span', attrs=''):
    return f'<{tag} data-i="{key}"{(" " + attrs) if attrs else ""}>{e(T["ru"][key])}</{tag}>'
def icon(k, size=''):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"{size}>{IC[k]}</svg>'
SLUG = {k: s for k, s, *_ in SVC}

SECA = {'nReviews': ' data-sec="reviews"', 'nDocs': ' data-sec="docs"', 'nFaq': ' data-sec="faq"'}
NAV = [('index.html', 'home'), ('services.html', 'nServices'), ('works.html', 'nWorks'), ('about.html', 'nAbout'), ('news.html', 'nNews'), ('order.html', 'nOrder'), ('contacts.html', 'nContacts')]

BG_CSS = '''
.wm{font-weight:800;font-size:20px;letter-spacing:.02em;color:var(--ink);text-decoration:none;white-space:nowrap;min-width:0;overflow:hidden;text-overflow:ellipsis}@media(max-width:480px){.wm{font-size:16px;max-width:44vw}}@media(max-width:900px){div.bigic{display:none}}.fwm{display:block;font-size:20px;font-weight:800;color:#fff;margin-bottom:12px}
.si{display:grid;place-items:center;width:64px;height:64px;border-radius:14px;background:var(--hot);color:#fff;margin-bottom:6px}.si svg{width:32px;height:32px}
div.bigic{display:grid;place-items:center;width:180px;height:180px;border-radius:32px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);color:#fff}div.bigic svg{width:84px;height:84px}


.crumbs a{display:inline-block;padding:10px 0}
.cwa{display:inline-block;padding:10px 0}
.chk input{width:22px;height:22px;flex:none}
.dl.req dd.mono{font-family:ui-monospace,Menlo,Consolas,monospace;letter-spacing:.02em}
.hero{background-image:linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%)}
@media(max-width:900px){.hero{background-image:linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%)}}
@media(max-width:700px){.hero .facts{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:4px 16px}.hero .facts div{padding:14px 0 0}.hero .facts b{font-size:16px}.hero .facts span{font-size:13px}}
.nimg.empty{background:#0b1612 linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) center/cover no-repeat}
.nimg.empty::after{content:"";position:absolute;inset:0;margin:auto;width:46%;height:46%;clip-path:none;opacity:1;background:none}
.logo img{height:54px;width:auto}

.vband{background:#0b1612 linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) center/cover no-repeat;color:#fff}
.vband .lead{color:#b9cfc4}.vhead{max-width:640px;margin-bottom:28px}
.vstage{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:28px;align-items:stretch}
.vplayer{position:relative;aspect-ratio:4/3;border-radius:12px;overflow:hidden;background:#050b08;box-shadow:0 24px 60px rgba(0,0,0,.45)}
.vplayer video{width:100%;height:100%;object-fit:cover;display:block}
.vfull{position:absolute;right:14px;bottom:14px;display:flex;align-items:center;gap:8px;border:0;border-radius:6px;background:rgba(8,20,15,.72);color:#fff;font:600 14px InterV,sans-serif;padding:10px 14px;cursor:pointer}
.vfull svg{width:18px;height:18px}.vfull:hover{background:var(--hot)}
.vplay{position:absolute;inset:0;margin:auto;width:72px;height:72px;border-radius:50%;border:0;background:rgba(8,20,15,.7);display:grid;place-items:center;cursor:pointer;pointer-events:none;opacity:0;transition:opacity .25s}
.vplay svg{width:28px;height:28px;fill:#fff;margin-left:4px}.vplayer.paused .vplay{opacity:1;pointer-events:auto}
.vlist{list-style:none;margin:0;padding:0;display:grid;gap:12px;align-content:center}
.vitem{width:100%;text-align:left;display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 16px;padding:18px 20px;border-radius:10px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:#cfe0d7;cursor:pointer;font:inherit;transition:background .25s,border-color .25s}
.vitem:hover{background:rgba(255,255,255,.08)}.vitem.on{background:rgba(0,109,59,.28);border-color:rgba(76,193,132,.55);color:#fff}
.vn{font-weight:800;font-size:15px;color:#4cc184;padding-top:2px}.vt{display:grid;gap:6px}.vt b{font-size:17px;color:#fff}.vt span{font-size:14px;line-height:1.5}
.vitem:not(.on) .vt span{display:none}
.vbar{grid-column:1/-1;height:3px;border-radius:2px;background:rgba(255,255,255,.12);overflow:hidden;margin-top:10px}.vitem:not(.on) .vbar{display:none}
.vbar i{display:block;height:100%;width:0;background:#4cc184}
.vitem:focus-visible,.vfull:focus-visible{outline:3px solid #4cc184;outline-offset:2px}
@media(max-width:900px){.vstage{grid-template-columns:minmax(0,1fr)}}
.cband{background:#0b1612 linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) center/cover no-repeat;color:#fff}
.cta{background:#06301a linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) center/cover no-repeat}
.bgL{background:#f3f6f4 linear-gradient(160deg,#f6f9f7 0%,#eaf2ed 100%) center/cover no-repeat}.bgW2{background:#f3f6f4 linear-gradient(160deg,#f6f9f7 0%,#eaf2ed 100%) center/cover no-repeat}.bgG2{background:#f3f6f4 linear-gradient(160deg,#f6f9f7 0%,#eaf2ed 100%) center/cover no-repeat}
.phero.phP{background-image:linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%)}.phero.phC{background-image:linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%)}.phero.phB{background-image:linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%)}
.cblock{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(28px,5vw,64px);align-items:start}
.eyebrow{display:flex;align-items:center;gap:10px;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#4cc184;margin-bottom:14px}.eyebrow::before{content:"";width:22px;height:2px;background:currentColor}
.eyebrow.mute{color:#8fa79b}.eyebrow.mute::before{display:none}
.cinfo h2{color:#fff;margin:0 0 14px}.cinfo>p{color:#c3d6cc;margin:0;max-width:52ch}
.cdir{margin-top:28px;padding-top:24px;border-top:1px solid rgba(255,255,255,.14);display:grid;gap:10px;justify-items:start}
.cphone{font-size:clamp(24px,3vw,30px);font-weight:800;color:#fff;text-decoration:none}.cphone:hover{color:#4cc184}
.cwa{color:#4cc184;font-weight:700;text-decoration:none}.cwa:hover{text-decoration:underline}.chours{color:#8fa79b;font-size:14px}
.cblock .lf{background:#fff;color:var(--ink);border-radius:14px;padding:clamp(20px,3vw,32px);box-shadow:0 24px 60px rgba(0,0,0,.35);border:0;gap:12px}
.cblock .lf h3{margin:0}.lfs{margin:-4px 0 6px;color:var(--muted);font-size:14px}
.cblock .lf input[type=text],.cblock .lf input[type=tel],.cblock .lf input[type=email],.cblock .lf textarea{display:block;width:100%;margin:0;font:16px InterV,sans-serif;color:var(--ink);background:#f5f8f6;border:1px solid #e1e9e4;border-radius:8px;min-height:50px;padding:12px 14px}
.cblock .lf textarea{min-height:110px;resize:vertical}
.cblock .lf input:focus,.cblock .lf textarea:focus{outline:none;border-color:var(--hot);background:#fff;box-shadow:0 0 0 3px rgba(0,109,59,.15)}
.cblock .lf .btn{width:100%;justify-content:center;min-height:52px}
.cblock .consent{font-size:13px;color:var(--muted);font-weight:400}
@media(max-width:900px){.cblock{grid-template-columns:minmax(0,1fr)}}
.cm{position:fixed;right:max(18px,env(safe-area-inset-right));bottom:max(18px,env(safe-area-inset-bottom));z-index:40;display:flex;flex-direction:column;align-items:flex-end;gap:12px}
.cm .float{position:static;background:var(--hot);border:0;cursor:pointer;color:#fff}
.cm .float .i2{display:none}.cm.open .float .i1{display:none}.cm.open .float .i2{display:block}.cm.open .float{animation:none;background:#0b2e1e}
.cmenu{display:grid;gap:8px;justify-items:end}
.cmenu[hidden]{display:none}
.ci{display:flex;align-items:center;gap:10px;background:#fff;color:var(--ink);text-decoration:none;font-weight:700;font-size:15px;padding:8px 16px 8px 8px;border-radius:30px;box-shadow:0 8px 24px rgba(0,0,0,.18);animation:ciIn .2s ease-out both}
.ci:nth-child(2){animation-delay:.04s}.ci:nth-child(3){animation-delay:.08s}
.ci:hover{background:#eef5f1}
.cic{width:38px;height:38px;border-radius:50%;background:var(--hot);color:#fff;display:grid;place-items:center}.cic.wa{background:var(--wa)}.cic svg{width:20px;height:20px}
@keyframes ciIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.hbtn{white-space:nowrap}@media(max-width:700px){.hbtn{display:none}}
.nf{min-height:calc(100vh - 340px);display:grid;place-items:center;text-align:center}.nf .wrap{display:grid;justify-items:center;gap:14px}.nfc{font-size:clamp(72px,14vw,140px);line-height:1;font-weight:800;color:var(--hot)}.nf h1{margin:0}.nf p{margin:0 0 10px;color:var(--muted)}
button.btn{font-family:inherit;cursor:pointer;border:0}

.off{display:none!important}
.logos{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}@media(max-width:900px){.logos{grid-template-columns:repeat(2,minmax(0,1fr))}}.logo-c{background:#fff;border:1px solid var(--line);border-radius:8px;padding:16px;display:grid;place-items:center;gap:8px;text-align:center;font-size:14px;color:var(--muted);overflow-wrap:anywhere}.logo-c{min-height:120px;min-width:0}.logo-c img{width:100%;max-width:100%;height:76px;object-fit:contain}@media(max-width:480px){.logo-c{padding:10px;min-height:96px}.logo-c img{height:60px}}.logo-c img+span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}.logo-c{position:relative}

.art,.art p,.art h2,.ncard h3,.ncard p,.work h3,.wtxt,.rev,.rev p,.doc h3,.ahead h2,.ahead p,.vinfo p{overflow-wrap:anywhere;word-break:normal}
.ncard h3,.work h3,.doc h3{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.ncard p,.wtxt{display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.art img,.ahead img{max-width:100%;height:auto}
.art{max-width:780px;min-width:0}.works>*,.news>*,.revs>*,.docs>*{min-width:0}

.stats.st3c{grid-template-columns:repeat(3,minmax(0,1fr))}@media(max-width:700px){.stats.st3c{grid-template-columns:minmax(0,1fr)}}

.wlink{display:block;color:inherit;text-decoration:none}.wlink:hover h3{color:var(--hot)}
.wlink .ph img{transition:transform .35s}.wlink:hover .ph img{transform:scale(1.04)}
.wcnt{position:absolute;right:10px;bottom:10px;background:rgba(8,20,15,.78);color:#fff;font-size:13px;font-weight:600;padding:5px 9px;border-radius:4px;display:flex;align-items:center;gap:6px}
.wcnt svg{width:15px;height:15px;stroke:#fff;fill:none;stroke-width:2}
.ahead{max-width:780px;margin:14px 0 28px}.ahead h2{margin:0 0 8px}.ameta{color:var(--muted);font-size:14px;margin-bottom:14px}.ahead p{margin:0 0 10px}
.agrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:12px}
.agrid.one{grid-template-columns:minmax(0,860px)}
.aph{padding:0;border:0;background:#0c1a15;border-radius:8px;overflow:hidden;cursor:zoom-in;aspect-ratio:4/3;display:block;width:100%}
.aph img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .35s}.aph:hover img{transform:scale(1.04)}
.aph:focus-visible{outline:3px solid var(--hot);outline-offset:2px}
#pbox{border:0;padding:0;background:transparent;width:100vw;height:100dvh;max-width:none;max-height:none;margin:0}
#pbox::backdrop{background:rgba(5,12,9,.94)}
#pbox .pimg{position:absolute;inset:56px 64px;display:grid;place-items:center}
#pbox img{max-width:100%;max-height:100%;object-fit:contain;border-radius:4px;user-select:none}
#pbox .pc{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);color:#cde0d6;font-size:14px}
#pbox button{position:absolute;width:48px;height:48px;border-radius:50%;border:0;background:rgba(255,255,255,.12);cursor:pointer;display:grid;place-items:center}
#pbox button:hover{background:var(--hot)}#pbox button svg{width:22px;height:22px;stroke:#fff;fill:none;stroke-width:2.2}
#pbox .px{right:12px;top:12px}#pbox .pp{left:10px;top:50%;margin-top:-24px}#pbox .pn{right:10px;top:50%;margin-top:-24px}
@media(max-width:600px){#pbox .pimg{inset:60px 8px 52px}#pbox .pp,#pbox .pn{top:auto;bottom:6px;margin:0}#pbox .pp{left:12px}#pbox .pn{right:12px}}

#vbox{border:0;padding:0;background:#0c1a15;color:#fff;border-radius:10px;width:min(680px,94vw);max-height:94dvh;overflow:auto}
#vbox::backdrop{background:rgba(5,12,9,.85)}
#vbox video{width:100%;aspect-ratio:4/3;max-height:68dvh;background:#000;display:block;object-fit:contain}
.vinfo{padding:18px 22px 22px}.vinfo h3{margin:0 0 8px;color:#fff}.vinfo p{margin:0;color:#b9cfc4;font-size:15px}
.vcnt{font-size:13px;color:#9fbcae;margin-bottom:6px}.vcnt:empty{display:none}
.vclose{position:absolute;right:10px;top:10px;z-index:2;width:44px;height:44px;border-radius:50%;border:0;background:rgba(8,20,15,.75);cursor:pointer;display:grid;place-items:center}
.vclose svg{width:20px;height:20px;stroke:#fff;stroke-width:2.2;fill:none}.vclose:hover{background:var(--hot)}

.hero{background:#0c1a15 linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) right center/cover no-repeat;position:relative}
.hero::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,20,15,.94) 0,rgba(8,20,15,.86) 38%,rgba(8,20,15,.35) 70%,rgba(8,20,15,.1));pointer-events:none}
.hero>*{position:relative}
.hero .wrap:not(.facts){grid-template-columns:minmax(0,680px)!important;min-height:clamp(380px,52vh,560px);align-content:center}
.hero .facts{background:rgba(8,20,15,.6);backdrop-filter:blur(3px)}
@media(max-width:900px){.hero::before{background:linear-gradient(180deg,rgba(8,20,15,.9),rgba(8,20,15,.78))}.hero{background-position:70% center}}
.phero{background:#0d1a15 linear-gradient(135deg,#0b1612 0%,#0f2a1e 55%,#14402b 100%) right center/cover no-repeat}
.bgG{background:#f3f5f3 linear-gradient(160deg,#f6f9f7 0%,#eaf2ed 100%) center/cover no-repeat}
'''
EXTRA = '''
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.links a[aria-current=page]{color:#fff;box-shadow:inset 0 -2px 0 var(--hot)}
.links{flex-wrap:nowrap;gap:18px}.links a{padding:10px 0;white-space:nowrap}

.burger{display:none;background:none;border:1px solid #366b52;border-radius:6px;width:44px;height:44px;cursor:pointer;flex:none;flex-direction:column;align-items:center;justify-content:center;gap:5px}
.burger i{display:block;width:20px;height:2px;background:#fff}
.phero{background:var(--steel);color:#fff}
.phero p{color:#b9cfc4;font-size:18px;max-width:60ch;margin:16px 0 0}
.crumbs{font-size:14px;color:#9fbcae;margin-bottom:14px}.crumbs a{color:#cde0d6;text-decoration:none}.crumbs a:hover{color:#fff}
.shero{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:40px;align-items:center}
.shero .acts{margin-top:28px}
.bigic{width:200px;height:200px;clip-path:polygon(25% 6%,75% 6%,100% 50%,75% 94%,25% 94%,0 50%);background:linear-gradient(135deg,#6fd39c,#006d3b 60%,#043a22);color:#fff;display:grid;place-items:center}
.bigic svg{width:90px;height:90px}
.hot{background:var(--hot);color:#fff}.hot:hover{background:#005a30}
.line{background:transparent;color:inherit;box-shadow:inset 0 0 0 2px var(--line)}.line:hover{box-shadow:inset 0 0 0 2px var(--hot)}
.contact .line,.phero .line{box-shadow:inset 0 0 0 2px #4a7c63;color:#fff}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.scard{display:flex;flex-direction:column;gap:10px;padding:24px;background:var(--bg);border:1px solid var(--line);border-radius:8px;text-decoration:none;transition:border-color .2s,transform .2s}
.scard:hover{border-color:var(--hot);transform:translateY(-2px)}
.scard p{margin:0;color:var(--muted);font-size:15px;flex:1}
.go{color:var(--hot);font-weight:700;font-size:15px}
.more{margin:28px 0 0}
.tight{padding-top:0}
.cta{background:var(--hot);color:#fff}
.ctaw{display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap}
.ctaw p{margin:8px 0 0;color:#d6f1e1}
.cta .btn{background:#fff;color:var(--steel)}
.split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:48px}
.split .steps{grid-template-columns:minmax(0,1fr);margin-top:20px}
.incl{list-style:none;padding:0;margin:20px 0 0;display:grid;gap:0}
.incl li{padding:14px 0 14px 32px;border-top:1px solid var(--line);position:relative}
.incl li::before{content:"";position:absolute;left:0;top:18px;width:16px;height:16px;background:var(--hot);clip-path:polygon(25% 6%,75% 6%,100% 50%,75% 94%,25% 94%,0 50%)}
.filt{margin:0 0 24px}
.filt button{min-height:44px;padding:0 16px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);font:500 15px InterV,sans-serif;cursor:pointer}
.filt button.on{background:var(--steel);border-color:var(--steel);color:#fff}
.work[hidden]{display:none}
.cgrid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:48px}
.dl{background:var(--card);border:1px solid var(--line);margin-bottom:20px}
.dl dt{color:var(--muted)}.dl dd a{border-bottom-color:var(--line)}
.cgrid h2{font-size:24px;margin-bottom:16px}
.order .msg{top:88px}

.top2{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:12px}.top2 h2{margin:0}
.news{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.ncard{display:flex;flex-direction:column;background:var(--bg);border:1px solid var(--line);border-radius:8px;overflow:hidden;text-decoration:none;transition:border-color .2s,transform .2s}
.ncard:hover{border-color:var(--hot);transform:translateY(-2px)}
.nimg{aspect-ratio:16/9;background:linear-gradient(135deg,#1f4a35,#10301f) center/cover;position:relative}
.nimg.empty::after{content:"";position:absolute;left:50%;top:50%;width:56px;height:56px;margin:-28px 0 0 -28px;background:var(--hot);opacity:.85;clip-path:polygon(25% 6%,75% 6%,100% 50%,75% 94%,25% 94%,0 50%)}
.nbody{padding:18px 20px 20px;display:flex;flex-direction:column;gap:8px;flex:1}
.nbody time{font-size:13px;color:var(--muted)}
.nbody p{margin:0;color:var(--muted);font-size:15px;flex:1}
.art{max-width:760px}
.art .nimg{border-radius:8px;margin:20px 0 24px}
.art h2{margin:8px 0 0}
.art p{font-size:17px;margin:0 0 16px}
.art time{color:var(--muted);font-size:14px}
.backl{display:inline-block;margin-bottom:18px;color:var(--hot);font-weight:700;text-decoration:none}
.marq{background:var(--hot);color:#fff;overflow:hidden;white-space:nowrap;padding:14px 0;font-weight:700;font-size:17px}
.mtrack{display:inline-flex;align-items:center;gap:28px;padding-left:28px}
.mtrack i{width:12px;height:12px;background:#fff;opacity:.7;clip-path:polygon(25% 6%,75% 6%,100% 50%,75% 94%,25% 94%,0 50%);flex:none}
@media (prefers-reduced-motion:no-preference){
 .mtrack{animation:marq 40s linear infinite}
 .js .rv{opacity:.001;transform:translateY(10px);transition:opacity .3s ease-out,transform .3s ease-out}
 .js .rv.in{opacity:1;transform:none}
 .px{transition:transform .25s ease-out}
}
@keyframes marq{to{transform:translateX(-50%)}}
header.sc{box-shadow:0 6px 18px rgba(0,0,0,.25)}
@media(max-width:900px){.news{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.news{grid-template-columns:minmax(0,1fr)}}
[hidden]{display:none!important}
.lfw{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);gap:clamp(24px,4vw,56px);align-items:start}
.lf{display:grid;gap:16px;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:clamp(18px,3vw,28px)}
.lf label{font-weight:700;font-size:15px}
.lf input[type=tel]{display:block;width:100%;margin-top:8px;font:16px InterV,sans-serif;color:var(--ink);background:var(--field);border:1px solid var(--line);border-radius:6px;min-height:48px;padding:10px 12px}
.lf input[type=tel]:focus-visible{outline:3px solid var(--hot2);outline-offset:1px}
.lf input.bad{border-color:#c62828!important}
.lf .consent{font-weight:400!important;font-size:14px;align-items:flex-start;min-height:0}.lf .consent input{margin-top:2px;flex:none}
.lf .consent a{color:var(--hot)}
.lf .btn{justify-self:start}
.hp{position:absolute!important;left:-9999px;width:1px;height:1px;opacity:0}
.fmsg{margin:0;font-weight:600;min-height:1.4em}.fmsg.ok{color:#1f8a4c}.fmsg.err{color:#c62828}
.lf input.bad{border-color:#c62828}
.mapbox{position:relative;aspect-ratio:16/7;border-radius:10px;overflow:hidden;border:1px solid var(--line);background:var(--card)}
.mapbox iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.mapw h2{margin-bottom:16px}
.js-calls a{display:inline-block;padding:6px 0}
.doc a.dlink{color:var(--hot);font-weight:700;text-decoration:none;margin-top:auto}.doc .dico img{width:100%;height:100%;object-fit:cover;border-radius:6px}
@media(max-width:900px){.lfw{grid-template-columns:minmax(0,1fr)}.mapbox{aspect-ratio:4/3}}
.links a{flex:none}
header .nav{max-width:1440px}
@media(min-width:1261px) and (max-width:1290px){html[lang=ru] .phones{display:none}}

.policy{display:grid;grid-template-columns:260px minmax(0,1fr);gap:48px;align-items:start}
.toc{position:sticky;top:88px;font-size:14px;border-left:3px solid var(--hot);padding-left:16px}
.toc b{display:block;margin-bottom:8px}.toc ol{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.toc a{color:var(--muted);text-decoration:none}.toc a:hover{color:var(--hot)}
.policy .prose{max-width:780px}.policy .prose p{color:var(--ink);margin:0 0 12px}
.policy .prose h2{font-size:21px;margin:36px 0 12px;scroll-margin-top:84px}.policy .psec:first-child h2{margin-top:0}
.policy .prose ul{margin:0 0 14px;padding-left:22px;display:grid;gap:6px}.policy .prose li{padding-left:4px}
.policy .prose li::marker{color:var(--hot)}
@media(max-width:900px){.policy{grid-template-columns:minmax(0,1fr);gap:24px}.toc{position:static}}
.offer{margin:18px 0 0;font-size:13px;color:#8fae9f}
header{transition:transform .3s ease}
header.hide{transform:translateY(-100%)}
@media(prefers-reduced-motion:reduce){header{transition:none}}
.phones{display:flex;flex-direction:column;align-items:flex-end;line-height:1.25;flex:none}
.phones a{color:#fff;font-weight:700;font-size:14px;text-decoration:none;white-space:nowrap;padding:1px 0}
.phones a:hover{color:var(--hot2)}
.phones a:focus-visible,.mphones a:focus-visible{outline:3px solid var(--hot2);outline-offset:2px}
.mphones{display:none}
.links{gap:16px!important}.links a{font-size:15px}
@media(max-width:1260px){.phones{margin-left:auto}.nav .lang{margin-left:0}.mphones{display:flex;flex-direction:column;padding-top:8px}.mphones a{font-weight:700;color:#fff!important;border-bottom:0!important}}
@media(max-width:760px){.phones{display:none}.nav .lang{margin-left:auto}}
.totop{position:fixed;z-index:30;left:max(18px,env(safe-area-inset-left));bottom:max(18px,env(safe-area-inset-bottom));width:52px;height:52px;border-radius:50%;border:0;background:var(--steel);color:#fff;display:grid;place-items:center;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.28);opacity:0;transform:translateY(12px);transition:opacity .25s,transform .25s,background .2s}
.totop.on{opacity:1;transform:none}.totop:hover{background:var(--hot)}.totop svg{width:24px;height:24px}
.totop:focus-visible{outline:3px solid var(--hot2);outline-offset:3px}
:root[data-theme=dark] .totop{background:#285640}
.lang a{display:inline-flex;align-items:center;color:#9fbcae;font:700 13px InterV,sans-serif;min-height:36px;padding:0 10px;text-decoration:none}
.lang a[aria-current]{background:#285640;color:#fff}.lang a:hover{color:#fff}.lang a:focus-visible{outline:3px solid var(--hot2);outline-offset:-3px}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
a,button,summary,label,input,select,textarea{-webkit-tap-highlight-color:transparent;touch-action:manipulation}
img{max-width:100%}
.float{right:max(18px,env(safe-area-inset-right));bottom:max(18px,env(safe-area-inset-bottom))}
footer{padding-bottom:max(24px,calc(env(safe-area-inset-bottom) + 84px))}
.nav{padding-left:max(5vw,16px,env(safe-area-inset-left));padding-right:max(5vw,16px,env(safe-area-inset-right))}
body.menu{overflow:hidden}
@media(hover:none){.scard:hover,.ncard:hover{transform:none}}
@media(max-width:1260px){.links.open{max-height:calc(100dvh - 64px);overflow-y:auto}.links a{font-size:17px;min-height:48px;display:flex;align-items:center}}
@media(min-width:601px) and (max-width:900px){.hero .wrap:not(.facts){grid-template-columns:minmax(0,1fr)}.fig{max-width:520px;margin:0 auto;width:100%}.hero h1{font-size:44px}}
@media(max-width:600px){
 h1{font-size:clamp(23px,7.4vw,40px)}h2{font-size:clamp(22px,6.6vw,32px)}
 .band{padding:40px 16px}
 .hero p,.phero p{font-size:16.5px}
 .acts{flex-direction:column;align-items:stretch}.acts .btn{width:100%}
 .hero .facts{grid-template-columns:minmax(0,1fr)}.hero .facts div{padding:12px 0;border-bottom:1px solid #24503a}
 .stats{grid-template-columns:repeat(2,minmax(0,1fr))}
 .marq{font-size:15px;padding:11px 0}
 .chips.filt{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-inline:-16px;padding-inline:16px;scroll-snap-type:x proximity}
 .chips.filt::-webkit-scrollbar{display:none}.chips.filt button{flex:none;scroll-snap-align:start}
 .ctaw .btn{width:100%}
 .docs{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.doc{padding:14px}
 .faq summary{font-size:16px}
 .shero .acts{margin-top:22px}
 .msg{padding:18px}
 footer .fcols{grid-template-columns:1fr 1fr;gap:24px}footer .fcols>div:first-child{grid-column:1/-1}
 footer a{padding:7px 0}
}
@media(max-width:1260px){.logo{min-height:44px}.lang button,.lang a{min-height:44px}}
dd a.js-tel,dd a.js-wa{display:inline-block;padding:11px 0}
.doc h3{overflow-wrap:break-word}
h1,h2,h3,p,li,a{-webkit-hyphens:none;hyphens:none;overflow-wrap:normal;word-break:normal}
.cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr))!important}
@media(max-width:600px){.btn{white-space:normal;text-align:center;line-height:1.25;padding-block:10px}}
@media(max-width:420px){.docs{grid-template-columns:minmax(0,1fr)}.dico{aspect-ratio:16/9}}
@media(max-width:520px) and (min-width:361px){.logo span{display:inline;font-size:16px}}
@media(max-width:400px){.lang a{padding:0 7px}}
@media(max-width:360px){.lang button{padding:0 7px}.nav{gap:8px}.stats b{font-size:30px}}
@media(max-height:500px) and (orientation:landscape){.hero .wrap:not(.facts){grid-template-columns:minmax(0,1fr) minmax(0,.8fr)}.fig{max-height:70vh}.hero h1{font-size:34px}.links.open{max-height:calc(100dvh - 56px)}}
footer .fcols{grid-template-columns:1.4fr 1fr 1fr 1fr}
.faq{max-width:820px}
.faq details{border-top:1px solid var(--line)}.faq details:last-child{border-bottom:1px solid var(--line)}
.faq summary{cursor:pointer;list-style:none;padding:18px 40px 18px 0;font-weight:700;font-size:17px;position:relative}
.faq summary::-webkit-details-marker{display:none}
.faq summary::after{content:"";position:absolute;right:6px;top:24px;width:12px;height:12px;border-right:2.5px solid var(--hot);border-bottom:2.5px solid var(--hot);transform:rotate(45deg);transition:transform .2s}
.faq details[open] summary::after{transform:rotate(-135deg);top:30px}
.faq details p{margin:0 0 18px;color:var(--muted)}
.faq summary:focus-visible{outline:3px solid var(--hot2);outline-offset:2px}
.revs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.revs:empty{display:none}
.rev{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:24px;margin:0;position:relative}
.rev::before{content:"";position:absolute;left:24px;top:-8px;width:18px;height:18px;background:var(--hot);clip-path:polygon(25% 6%,75% 6%,100% 50%,75% 94%,25% 94%,0 50%)}
.rev blockquote{margin:0 0 14px;font-size:17px}
.rev figcaption{font-weight:700}.rev figcaption span{display:block;font-weight:400;color:var(--muted);font-size:14px}
.rvempty{max-width:620px;padding:32px;border:1px dashed var(--line);border-radius:10px}.rvempty p{margin:0 0 18px;font-size:17px}
.docs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.doc{border:1px solid var(--line);border-radius:8px;padding:22px;display:flex;flex-direction:column;gap:8px;color:var(--muted);font-size:14px}
.doc h3{color:var(--ink)}
.dico{width:100%;aspect-ratio:3/4;background:var(--card);border-radius:6px;display:grid;place-items:center;color:var(--muted);margin-bottom:6px}.dico svg{width:56px;height:56px}
.prose{max-width:760px}.prose h2{font-size:22px;margin:28px 0 8px}.prose h2:first-child{margin-top:0}.prose p{margin:0;color:var(--muted)}
.nimg img{width:100%;height:100%;object-fit:cover;display:block}.wtxt{margin:6px 0 0;color:var(--muted);font-size:14px}.work .ph.img{background-size:cover;background-position:center}.work .ph.img::before{display:none}
@media(max-width:900px){footer .fcols{grid-template-columns:1fr 1fr}.docs{grid-template-columns:repeat(2,minmax(0,1fr))}.revs{grid-template-columns:minmax(0,1fr)}}
@media(max-width:1260px){.burger{display:flex}.links{display:none;position:absolute;left:0;right:0;top:100%;background:var(--steel);flex-direction:column;gap:0;padding:8px max(5vw,16px) 16px;border-bottom:1px solid #1f4a35}.links.open{display:flex}.links a{padding:12px 0;border-bottom:1px solid #1e4532}.links a[aria-current=page]{box-shadow:none;color:var(--hot2)}.nav{position:relative}.lang{margin-left:auto}.tel{margin-left:0}}
@media(max-width:900px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.split,.cgrid{grid-template-columns:minmax(0,1fr)}.shero{grid-template-columns:minmax(0,1fr)}.bigic{display:none}}
@media(max-width:560px){.cards{grid-template-columns:minmax(0,1fr)}.nav{gap:10px}.nav .btn.wa{display:none}}

/* светлая шапка с логотипом */
header{background:#fff!important;color:#10201a;border-bottom:1px solid #dde9e2!important}
.logo img{display:block;height:48px;width:auto}
.flogo{display:block;height:56px;width:auto;margin-bottom:14px;opacity:.95}
.links a{color:#2b3a33!important}.links a:hover{color:#006d3b!important}
.links a[aria-current=page]{color:#006d3b!important;box-shadow:inset 0 -2px 0 #006d3b}
.phones a{color:#10201a}.phones a:hover{color:#006d3b}
.lang{border-color:#cfdcd4!important}.lang a{color:#5b6b63}.lang a:hover{color:#006d3b}.lang a[aria-current]{background:#006d3b;color:#fff}
.burger{border-color:#cfdcd4!important}.burger i{background:#10201a!important}
header.sc{box-shadow:0 6px 18px rgba(4,26,15,.12)}
@media(max-width:1260px){.links{background:#fff!important;border-bottom:1px solid #dde9e2!important}.links a{border-bottom-color:#e6eee9!important}.links a[aria-current=page]{box-shadow:none;color:#006d3b!important}.mphones a{color:#10201a!important}}
@media(max-width:520px){.logo img{height:40px}}
'''
import hashlib
VER_CSS = hashlib.md5((BASE + EXTRA + BG_CSS).encode()).hexdigest()[:8]

os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)

def page(fname, title_key, body, page_title=None, noindex=False):
    _ph = {'works.html': 'phC', 'about.html': 'phP', 'order.html': 'phP', 'contacts.html': 'phB', 'news.html': 'phC', 'faq.html': 'phP', 'docs.html': 'phP', 'reviews.html': 'phC'}.get(fname)
    if _ph: body = body.replace('class="band phero"', f'class="band phero {_ph}"', 1)
    links = ''.join(f'<a href="{h}"{" aria-current=\"page\"" if h == fname or (fname.startswith("service-") and h == "services.html") else ""} data-i="{k}">{e(T["ru"][k])}</a>' for h, k in NAV[1:])
    clinks = ''.join(f'<a href="{h}" data-i="{k}"{SECA.get(k, "")}>{e(T["ru"][k])}</a>' for h, k in [('about.html', 'nAbout'), ('reviews.html', 'nReviews'), ('docs.html', 'nDocs'), ('faq.html', 'nFaq'), ('privacy.html', 'nPrivacy')])
    flinks = ''.join(f'<a href="{h}" data-i="{k}">{e(T["ru"][k])}</a>' for h, k in NAV)
    title = page_title or T['ru'][title_key]
    PH = ''.join(f'<a href="tel:{c}">{v}</a>' for v, c in CALL)
    doc = f'''<!DOCTYPE html>
__HTMLTAG__
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="referrer" content="strict-origin-when-cross-origin">
{"<meta name=\"robots\" content=\"noindex\">" if noindex else ""}
__META__
<link rel="stylesheet" href="assets/style.css?v={VER_CSS}">
</head>
<body data-title="{title_key}">
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
 <symbol id="i-wa" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.8-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.1 5.1 0 0 0 1.1 2.7 11.6 11.6 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3Z"/></symbol>
</svg>
<header>
 <nav class="nav" aria-label="Меню">
  <a class="logo wm" href="index.html">{NAME}</a>
  <div class="links" id="links">{links}<div class="mphones">{PH}</div></div>
  <div class="phones">{PH}</div>
  <div class="lang" role="group" aria-label="Язык">__LANGSW__</div>
  <a class="btn hot hbtn" href="order.html" data-i="bOrder">{T['ru']['bOrder']}</a>
  <button class="burger" type="button" aria-expanded="false" aria-controls="links"><span class="sr" data-i="menu">{T['ru']['menu']}</span><i></i><i></i><i></i></button>
 </nav>
</header>
<main>
{body}
</main>
<footer>
 <div class="wrap">
  <div class="fcols">
   <div><b class="fwm">{NAME}</b>{t('fAbout')}</div>
   <div><b data-i="fNav">{T['ru']['fNav']}</b>{flinks}</div>
   <div><b data-i="fCompany">{T['ru']['fCompany']}</b>{clinks}</div>
   <div><b data-i="nContacts">{T['ru']['nContacts']}</b><a class="js-tel js-phone" href="tel:+{PHONE}">{PHONE_VIEW}</a><a class="js-wa" href="#">WhatsApp</a>{t('addr')}<br>{t('hours')}</div>
  </div>
  <p class="offer" data-i="offer">{T['ru']['offer']}</p>
  <div class="fbot"><span>© <span class="yr">2026</span> {NAME}. {t('fRights')}</span>{t('city')}</div>
 </div>
</footer>
<button class="totop" type="button" id="totop" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg><span class="sr" data-i="up">Наверх</span></button>
<div class="cm" id="cm"><div class="cmenu" id="cmenu" hidden>
 <a class="ci js-tel" href="tel:+{PHONE}"><span class="cic"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg></span><span data-i="cmCall">{T['ru']['cmCall']}</span></a>
 <a class="ci js-wa" href="#"><span class="cic wa"><svg><use href="#i-wa"/></svg></span><span>WhatsApp</span></a>
 <a class="ci" href="order.html"><span class="cic"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg></span><span data-i="bOrder">{T['ru']['bOrder']}</span></a>
</div><button class="float cmb" id="cmb" type="button" aria-expanded="false" aria-controls="cmenu"><span class="sr" data-i="bCon">{T['ru']['bCon']}</span><svg class="i1" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M8 9.5h8M8 12.5h5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><svg class="i2" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg></button></div>
<script src="assets/app.js?v={VER_JS}"></script>
</body>
</html>
'''
    if fname == '404.html':
        doc = doc.replace('href="assets/', 'href="/assets/').replace('src="assets/', 'src="/assets/').replace('href="index.html"', 'href="/index.html"')
    PAGES.append((fname, title_key, page_title is not None, noindex, doc))

def phead(key, lead_key=None, crumb=None):
    c = f'<nav class="crumbs"><a href="index.html" data-i="home">{T["ru"]["home"]}</a>' + (f' / <a href="{crumb[0]}" data-i="{crumb[1]}">{T["ru"][crumb[1]]}</a>' if crumb else '') + '</nav>'
    return f'<section class="band phero"><div class="wrap">{c}{t(key, "h1")}{t(lead_key, "p") if lead_key else ""}</div></section>'

def svc_cards(skip=None):
    return '<div class="cards">' + ''.join(
        f'<a class="scard" href="service-{s}.html"><span class="si" aria-hidden="true">{icon(k)}</span>{t("s_" + k, "h3")}{t("s_" + k + "_s", "p")}<span class="go" data-i="more">{T["ru"]["more"]}</span></a>'
        for k, s, *_ in SVC if k != skip) + '</div>'

def works_grid(n=None, filt=False):
    chips = ''
    if filt:
        chips = '<div class="chips filt" role="group" hidden>' + f'<button type="button" class="on" data-f="all" data-i="all">{T["ru"]["all"]}</button>' + ''.join(
            f'<button type="button" data-f="{k}" data-i="s_{k}">{T["ru"]["s_" + k]}</button>' for k, *_ in SVC) + '</div>'
    lim = f' data-limit="{n}"' if n else ''
    empty = t("noWorks", "p", 'class="lead wempty"') if filt else ''
    return chips + f'<div class="works" data-dyn="works"{lim}></div>' + empty

FACTS = '<div class="wrap facts">' + ''.join(f'<div>{t(f"f{i}", "b")}{t(f"f{i}s")}</div>' for i in range(1, 5)) + '</div>'
STATS = '<div class="stats st3c">' + ''.join(f'<div><b>{v}</b>{t(k)}</div>' for v, k in [(_co.FOUNDED, 'st1'), (str(len(SVC)), 'st2')]) + f'<div><b data-i="st3v">{T["ru"]["st3v"]}</b>{t("st3")}</div></div>'
STEPS = '<div class="steps">' + ''.join(f'<div class="step">{t(f"p{i}", "h3")}{t(f"p{i}s", "p")}</div>' for i in range(1, 4)) + '</div>'
LOGOS = '<div class="logos">' + ''.join(f'<div data-i="logo">{T["ru"]["logo"]}</div>' for _ in range(6)) + '</div>'
EX = ''
def SEC(key, html): return html.replace('<section ', f'<section data-sec="{key}" ', 1)
def CTA():
    return f'<section class="band cta"><div class="wrap ctaw"><div>{t("ctaH", "h2")}{t("ctaP", "p")}</div><a class="btn hot" href="order.html" data-i="bOrder">{T["ru"]["bOrder"]}</a></div></section>'
def band(inner, cls=''):
    return f'<section class="band {cls}"><div class="wrap">{inner}</div></section>'

MARQ = ''.join(f'{t("s_" + k)}<i></i>' for k, *_ in SVC)

# index
js = open(os.path.join(os.path.dirname(__file__), 'app.tpl.js'), encoding='utf-8').read()
for _L in T:
    for _k in [k for k in T[_L] if k in ('ex', 'logo', 'st4', 'st4v') or re.match(r'w\d+$', k)]: T[_L].pop(_k)
_JK = {L: {k: v for k, v in T[L].items() if k.startswith('s_') or re.search(r'\b' + re.escape(k) + r'\b', js)} for L in T if L in LANGS}
js = js.replace('__T__', json.dumps(_JK, ensure_ascii=False)).replace('__PHONE__', PHONE).replace('__NEWS__', open(os.path.join(os.path.dirname(__file__), 'news_sample.json'), encoding='utf-8').read()).replace('__SVC__', json.dumps([s[0] for s in SVC]))
VER_JS = hashlib.md5(js.encode()).hexdigest()[:8]


VSTAGES = [('v1', 'clip_01_graco,clip_05_crew'), ('v2', 'clip_02_spray_mid,clip_03_spray_close'), ('v3', 'clip_04_result')]
VIDEO = ''  # блок с видео: см. docs/GUIDE.md, раздел «Видео»
page('index.html', 'home', f'''<section class="band hero"><div class="wrap">
 <div>{t("city", "div", 'class="place"')}{t("h1", "h1")}{t("heroP", "p")}
  <div class="acts"><a class="btn hot" href="order.html" data-i="bOrder">{T["ru"]["bOrder"]}</a><button class="btn ghost js-cm" type="button" data-i="bCon">{T["ru"]["bCon"]}</button></div></div>
 </div>{FACTS}</section>
<div class="marq" aria-hidden="true" data-sec="marquee"><div class="mtrack">{MARQ}{MARQ}</div></div>
{band(t("sH", "h2") + t("sP", "p", 'class="lead"') + svc_cards(), "svc bgG")}
{VIDEO}
{band(t("wH", "h2") + t("wP", "p", 'class="lead"') + works_grid(3) + f'<p class="more"><a class="btn line" href="works.html" data-i="allWorks">{T["ru"]["allWorks"]}</a></p>', "wband").replace('class="band wband"', 'data-sec="works" class="band wband" hidden', 1)}
{SEC('stats', band(t("stH", "h2") + STATS, "bgL"))}
{band('<div class="top2">' + t("newsH", "h2") + f'<a class="btn line" href="news.html" data-i="allNews">{T["ru"]["allNews"]}</a></div>' + EX + '<div class="news" id="newsLatest"></div>', "svc bgW2").replace('<section ', '<section data-sec="news" ', 1)}
{CTA()}''', page_title=T['ru']['h1'])

page('services.html', 'nServices', phead('sH', 'sP') + band(svc_cards(), "bgG") + CTA())

for k, slug, ru, en in SVC:
    incl = '<ul class="incl">' + ''.join(f'<li>{t(f"s_{k}_i{i}")}</li>' for i in range(4)) + '</ul>'
    page(f'service-{slug}.html', f's_{k}', f'''<section class="band phero"><div class="wrap shero">
 <div><nav class="crumbs"><a href="index.html" data-i="home">{T["ru"]["home"]}</a> / <a href="services.html" data-i="nServices">{T["ru"]["nServices"]}</a></nav>
 {t("s_" + k, "h1")}{t("s_" + k + "_l", "p")}
 <div class="acts"><a class="btn hot" href="order.html" data-i="orderSvc">{T["ru"]["orderSvc"]}</a><button class="btn ghost js-cm" type="button" data-i="bCon">{T["ru"]["bCon"]}</button></div></div>
 <div class="bigic" aria-hidden="true">{icon(k)}</div></div></section>
{band(f'<div class="split"><div>{t("incl", "h2")}{incl}</div><div>{t("hH", "h2")}{STEPS}</div></div>')}
{band(t("wH", "h2") + f'<div class="works" data-dyn="works" data-svc="{k}"></div>', "tight wband").replace('class="band tight wband"', 'data-sec="works" class="band tight wband" hidden', 1)}
{band(t("other", "h2") + svc_cards(skip=k), "svc")}''')

page('works.html', 'nWorks', phead('wH', 'wP') + '<section class="band" id="albumBand" hidden><div class="wrap" id="album"></div></section>' + band(works_grid(filt=True), 'svc hidealb') + VIDEO.replace('class="band ', 'class="band hidealb ', 1) + CTA())

page('news.html', 'nNews', phead('newsH', 'newsP') + band(EX + '<div id="newsView" hidden></div><div class="news" id="newsList"></div>'))

faq = '<div class="faq">' + ''.join(f'<details{" open" if i == 0 else ""}><summary>{t(f"q{i}")}</summary>{t(f"a{i}", "p")}</details>' for i in range(len(FAQ))) + '</div>'
page('faq.html', 'nFaq', phead('nFaq', 'faqP', ('about.html', 'nAbout')) + band(EX + faq) + CTA())
page('reviews.html', 'nReviews', phead('rvH', 'rvP', ('about.html', 'nAbout')) + band(f'<div class="revs" id="reviews"></div><div class="rvempty" id="rvEmpty">{t("rvEmpty", "p")}<a class="btn wa" id="rvBtn" href="#" target="_blank" rel="noopener"><svg><use href="#i-wa"/></svg>{t("rvBtn")}</a></div>'))
def LEADFORM():
    inp = lambda n, k, typ='text', extra='': f'<label><span class="sr" data-i="{k}">{e(T["ru"][k])}</span><input type="{typ}" name="{n}" maxlength="{120 if n != "phone" else 30}" placeholder="{e(T["ru"][k])}{" *" if n in ("phone", "name", "email") else ""}" data-ph="{k}"{extra}></label>'
    return f'''<div class="cblock"><div class="cinfo">{t("cEye", "span", 'class="eyebrow"')}{t("fH", "h2")}{t("fP", "p")}
 <div class="cdir">{t("cDirect", "span", 'class="eyebrow mute"')}<a class="cphone js-tel js-phone" href="tel:+{PHONE}">{PHONE_VIEW}</a><a class="cwa js-wa" href="#" data-i="cWa">{T["ru"]["cWa"]}</a>{t("hours", "span", 'class="chours"')}</div></div>
<form class="lf" id="leadForm" novalidate>{t("lfH", "h3")}{t("lfS", "p", 'class="lfs"')}
 {inp("name", "fName", extra=' required autocomplete="name"')}
 {inp("phone", "fPhone", "tel", ' required autocomplete="tel" inputmode="tel"')}{inp("email", "fEmail", "email", ' required autocomplete="email"')}
 <label><span class="sr" data-i="fCom">{T["ru"]["fCom"]}</span><textarea name="comment" maxlength="1000" placeholder="{e(T["ru"]["fCom"])}" data-ph="fCom"></textarea></label>
 <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
 <label class="chk consent"><input type="checkbox" name="consent" value="1" required><span>{t("fC1")}<a href="privacy.html" target="_blank" data-i="fC2">{T["ru"]["fC2"]}</a>{t("fC3")}</span></label>
 <div class="tsbox" id="tsBox"></div>
 <button class="btn hot" type="submit" data-i="fSend">{T["ru"]["fSend"]}</button>
 <p class="fmsg" id="fmsg" role="status" aria-live="polite"></p>
</form></div>'''
MAP = f'''<div class="mapw" hidden>{t("mapT", "h2")}<div class="mapbox"><iframe id="ymap" title="Map" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe></div></div>'''

docs = '<div class="docs" data-dyn="docs"></div>' + t('noDocs', 'p', 'class="lead dempty"')
page('docs.html', 'nDocs', phead('nDocs', 'docsP', ('about.html', 'nAbout')) + band(EX + docs) + CTA())
def _priv():
    secs = PRIV2['ru']; out = []
    toc = '<nav class="toc">' + t('toc', 'b') + '<ol>' + ''.join(f'<li><a href="#p{i+1}" data-i="Pv{i}">{e(secs[i][0])}</a></li>' for i in range(len(secs))) + '</ol></nav>'
    for i, (title, blocks) in enumerate(secs):
        h = f'<h2 id="p{i+1}" data-i="Pv{i}">{e(title)}</h2>'
        for j, bl in enumerate(blocks):
            if isinstance(bl, list): h += '<ul>' + ''.join(f'<li data-i="Pl{i}_{j}_{k}">{e(it)}</li>' for k, it in enumerate(bl)) + '</ul>'
            else: h += f'<p data-i="Pp{i}_{j}">{e(bl)}</p>'
        out.append(f'<section class="psec">{h}</section>')
    return f'<div class="policy">{toc}<div class="prose">' + ''.join(out) + '</div></div>'
priv = EX + _priv()
page('privacy.html', 'nPrivacy', phead('nPrivacy') + band(priv))
NF_ABS = True
page('404.html', 'nfH', f'<section class="band nf"><div class="wrap"><b class="nfc">404</b>{t("nfH", "h1")}{t("nfP", "p")}<a class="btn hot" href="/index.html" data-i="nfB">{T["ru"]["nfB"]}</a></div></section>', noindex=True)
ABOUT_LINKS = '<div class="cards">' + ''.join(f'<a class="scard" href="{h}"{SECA.get(k, "")}><span class="hx">{icon(ic)}</span>{t(k, "h3")}{t(p, "p")}<span class="go" data-i="more">{T["ru"]["more"]}</span></a>' for h, k, p, ic in [('reviews.html', 'nReviews', 'rvP', 'ui_review'), ('docs.html', 'nDocs', 'docsP', 'ui_doc'), ('faq.html', 'nFaq', 'faqP', 'ui_faq')]) + '</div>'

page('about.html', 'nAbout', phead('aH', 'aP') + SEC('stats', band(t("stH", "h2") + STATS, "bgL")) + SEC('steps', band(t("hH", "h2") + t("hP", "p", 'class="lead"') + STEPS, "svc bgG2")) + SEC('clients', band(t("cH", "h2") + '<div class="logos" data-dyn="clients"></div>', "wband").replace('class="band wband"', 'class="band wband" hidden', 1)) + band(ABOUT_LINKS, "svc") + CTA())

terms = ''.join(f'<option{" selected" if i == 1 else ""}>{e(x)}</option>' for i, x in enumerate(T['ru']['terms']))
chips = ''.join(f'<label class="chip"><input type="radio" name="svc" value="{k}"{" checked" if k == "weld" else ""}>{t("s_" + k)}</label>' for k, *_ in SVC)
page('order.html', 'nOrder', phead('oH', 'oP') + band(LEADFORM(), 'cband') + SEC('steps', band(t("hH", "h2") + STEPS, "svc bgG2")))

page('contacts.html', 'nContacts', phead('nContacts', 'ctP') + f'''<section class="band"><div class="wrap cgrid">
 <div><dl class="dl">
  {t("kCity", "dt")}{t("city", "dd")}{t("kOffice", "dt")}{t("addr", "dd")}
  {t("kPhone", "dt")}<dd><a class="js-tel js-phone" href="tel:+{PHONE}">{PHONE_VIEW}</a></dd>
  <dt>WhatsApp</dt><dd><a class="js-wa js-phone" href="#">{PHONE_VIEW}</a></dd>
  {t("kCalls", "dt")}<dd class="js-calls">{"".join(f'<a href="tel:{c}">{v}</a><br>' for v, c in CALL)}</dd>
  <dt class="js-emrow" hidden>E-mail</dt><dd class="js-emrow" hidden><a class="js-email" href="#"></a></dd>
  {t("kHours", "dt")}{t("hours", "dd")}</dl>
  <div class="acts"><a class="btn hot" href="order.html" data-i="bOrder">{T["ru"]["bOrder"]}</a><a class="btn line" id="gis" href="https://2gis.ru/search/{urllib.parse.quote(T['ru']['addr'])}" target="_blank" rel="noopener" data-i="map">{T["ru"]["map"]}</a></div></div>
 <div class="reqbox" hidden>{t("rH", "h2")}<dl class="dl req">{t("rName", "dt")}<dd data-r="name"></dd>{t("rBin", "dt")}<dd data-r="bin" class="mono"></dd>{t("rDir", "dt")}<dd data-r="dir"></dd>{t("rAddr", "dt")}<dd data-r="legal"></dd>{t("rBank", "dt")}<dd data-r="bank"></dd>{t("rIik", "dt")}<dd data-r="iik" class="mono"></dd>{t("rBik", "dt")}<dd data-r="bik" class="mono"></dd>{t("rKbe", "dt")}<dd data-r="kbe"></dd></dl></div>
</div></section>''' + band(MAP, "tight") + band(LEADFORM(), "cband"))


import shutil
for root, dirs, files in os.walk(os.path.join(os.path.dirname(__file__), 'php')):
    for f in files:
        src = os.path.join(root, f); rel = os.path.relpath(src, os.path.join(os.path.dirname(__file__), 'php'))
        os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True); shutil.copy(src, os.path.join(OUT, rel))
open(os.path.join(OUT, 'assets/style.css'), 'w', encoding='utf-8').write(BASE + EXTRA + BG_CSS)

_SP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'secret.json')
if not os.path.exists(_SP):
    import secrets as _sec
    _c = _sec.token_hex(12).upper()
    json.dump({'admin': f'panel-{_sec.token_hex(5)}.php', 'setup': '-'.join(_c[i:i + 6] for i in range(0, 24, 6))}, open(_SP, 'w'), indent=1)
    print('Создан secret.json: адрес админки и код первого входа (не публикуйте его)')
SEC = json.load(open(_SP))
adm = open(os.path.join(os.path.dirname(__file__), 'admin.tpl.php'), encoding='utf-8').read()
adm = adm.replace('__STYLE__', open(os.path.join(os.path.dirname(__file__), 'admin_style.txt'), encoding='utf-8').read()).replace('__SELF__', SEC['admin']).replace('__SVC_LIST__', '[' + ', '.join("'%s' => '%s'" % (k, T['ru']['s_' + k].replace("'", "\\'")) for k, *_ in SVC) + ']')
open(os.path.join(OUT, SEC['admin']), 'w', encoding='utf-8').write(adm)
open(os.path.join(OUT, 'data/setup.data.php'), 'w', encoding='utf-8').write('<?php http_response_code(404); exit; ?>\n' + json.dumps({'code': SEC['setup']}))
print('ok', sorted(os.listdir(OUT)))

js = re.sub(r'(?m)^\s*//[^\n]*\n', '', js)
open(os.path.join(OUT, 'assets/app.js'), 'w', encoding='utf-8').write(js.replace('href="news.html#', 'href="news#').replace("'works.html#", "'works#") if _CLEAN else js)


open(os.path.join(OUT, 'site.webmanifest'), 'w', encoding='utf-8').write(json.dumps({'name': NAME, 'short_name': NAME, 'start_url': '/', 'display': 'browser', 'background_color': '#ffffff', 'theme_color': '#0b2e1e',
  'icons': [{'src': 'assets/img/favicon.svg', 'sizes': 'any', 'type': 'image/svg+xml'}]}, ensure_ascii=False))

import re
TAG_RE = re.compile(r'(<(\w+)\b[^>]*?\bdata-i="([^"]+)"[^>]*>)([^<]*)(</\2>)')
def translate(doc, L):
    tr = T[L]
    doc = TAG_RE.sub(lambda m: m.group(1) + (e(tr[m.group(3)]) if isinstance(tr.get(m.group(3)), str) else m.group(4)) + m.group(5), doc)
    doc = re.sub(r'placeholder="[^"]*" data-ph="(\w+)"', lambda m: f'placeholder="{e(tr[m.group(1)])}{" *" if m.group(1) in ("fPhone", "fName", "fEmail") else ""}" data-ph="{m.group(1)}"', doc)
    doc = re.sub(r'(<select id="term">)(.*?)(</select>)', lambda m: m.group(1) + ''.join(f'<option{" selected" if i == 1 else ""}>{e(x)}</option>' for i, x in enumerate(tr['terms'])) + m.group(3), doc, flags=re.S)
    if L == 'en': doc = doc.replace(NAME, tr['brand'])
    return doc

CLEAN = _CLEAN

DESC = dict(_co.DESC)
def desc(L, fname):
    i = LANGS.index(L)
    if fname in DESC: return DESC[fname][i]
    if fname.startswith('service-'):
        k = next(k for k, sl, *_ in SVC if f'service-{sl}.html' == fname)
        x = T[L][f's_{k}_l']
        return x if len(x) <= 165 else x[:160].rsplit(' ', 1)[0].rstrip(',.;') + '…'
    return T[L]['fAbout']
def url(L, fname): return f"{DOMAIN}/{L}/{'' if fname == 'index.html' else (fname[:-5] if CLEAN else fname)}"
def clean(d):
    if not CLEAN: return d
    return re.sub(r'href="((?:\.\./|/)?(?:[a-z]{2}/)?)([a-z0-9-]+)\.html', lambda m: 'href="' + (m.group(1) or './' if m.group(2) == 'index' else m.group(1) + m.group(2)), d)
def meta(L, fname, title_key, is_h1, noindex):
    tr = T[L]; brand = tr['brand']
    title = tr['h1'] if is_h1 else tr[title_key]
    alt = ''.join(f'<link rel="alternate" hreflang="{HTML_LANG[x]}" href="{url(x, fname)}">\n' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{url("ru", fname)}">\n'
    return (f'<title>{e(title)} — {e(brand)}</title>\n'
            f'<meta name="description" content="{e(desc(L, fname))}">\n'
            '<meta name="theme-color" content="#0b2e1e">\n'
            '<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">\n'
            '<link rel="manifest" href="../site.webmanifest">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{e(brand)}">\n<meta property="og:locale" content="{OG_LOCALE[L]}">\n'
            f'<meta property="og:title" content="{e(title)} — {e(brand)}">\n<meta property="og:description" content="{e(desc(L, fname))}">\n'
            f'<meta property="og:url" content="{url(L, fname)}">\n'
            '<meta name="twitter:card" content="summary">\n'
            f'<link rel="canonical" href="{url(L, fname)}">\n' + ('' if noindex else alt))

for L in LANGS:
    os.makedirs(os.path.join(OUT, L), exist_ok=True)
    for fname, tk, is_h1, noindex, doc in PAGES:
        sw = ''.join(f'<a href="../{x}/{fname}" hreflang="{HTML_LANG[x]}" lang="{HTML_LANG[x]}" data-l="{x}"{" aria-current=\"true\"" if x == L else ""}>{LANG_LABEL[x]}</a>' for x in LANGS)
        d = doc.replace('__HTMLTAG__', f'<html lang="{HTML_LANG[L]}" data-lang="{L}" data-root="../">').replace('__LANGSW__', sw).replace('__META__', meta(L, fname, tk, is_h1, noindex))
        d = d.replace('href="assets/', 'href="../assets/').replace('src="assets/', 'src="../assets/').replace('poster="assets/', 'poster="../assets/')
        d = translate(d, L)
        if fname == '404.html':
            if L == 'ru':
                r = d.replace('data-root="../"', 'data-root="/"').replace('"../', '"/')
                r = re.sub(r'href="([a-z0-9-]+\.html)', r'href="/ru/\1', r).replace('href="/ru/404.html', 'href="/404.html')
                r = r.replace('href="/ru/ru/', 'href="/ru/')
                r = re.sub(r'href="/(ru|en)/404\.html"', r'href="/\1/"', r)
                open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(clean(r))
            continue
        open(os.path.join(OUT, L, fname), 'w', encoding='utf-8').write(clean(d))

open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{NAME}</title>
<link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
""" + ''.join(f'<link rel="alternate" hreflang="{HTML_LANG[x]}" href="{url(x, "index.html")}">\n' for x in LANGS) + f"""<link rel="alternate" hreflang="x-default" href="{url('ru', 'index.html')}">
<script>(function(){{var l='ru';try{{var s=localStorage.getItem('lang');if(s==='ru'||s==='en'){{l=s}}else{{var n=(navigator.languages&&navigator.languages[0]||navigator.language||'').toLowerCase();if(n.indexOf('en')===0)l='en';}}}}catch(e){{}}location.replace(l+'/');}})();</script>
<noscript><meta http-equiv="refresh" content="0;url=ru/"></noscript>
<style>body{{font:16px system-ui,sans-serif;background:#0b2e1e;color:#fff;display:grid;place-items:center;min-height:100vh;margin:0}}a{{color:#4cc184;margin:0 10px}}</style>
</head><body><p><a href="ru/">Русский</a><a href="en/">English</a></p></body></html>
""")

pages = sorted(p[0] for p in PAGES if p[0] != '404.html')
open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /data/\n\nSitemap: ' + DOMAIN + '/sitemap.xml\n')
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + ''.join(
    f'  <url><loc>{url(L, p)}</loc>' + ''.join(f'<xhtml:link rel="alternate" hreflang="{HTML_LANG[x]}" href="{url(x, p)}"/>' for x in LANGS) + '</url>\n' for p in pages for L in LANGS) + '</urlset>\n')

_IT = {L: {k: T[L][k] for k in ['back', 'aBack', 'aPh', 'brand'] + [f's_{x[0]}' for x in SVC]} for L in LANGS}
open(os.path.join(OUT, 'item_i18n.php'), 'w', encoding='utf-8').write("<?php\nreturn json_decode(<<<'JSON'\n" + json.dumps(_IT, ensure_ascii=False) + "\nJSON, true);\n")
os.rename(os.path.join(OUT, 'sitemap.xml'), os.path.join(OUT, 'sitemap-static.xml'))

_TG = [('Главная страница', [('city', 'Надпись над заголовком', 0), ('h1', 'Главный заголовок', 0), ('heroP', 'Текст под заголовком', 1), ('f1', 'Пункт 1 — заголовок', 0), ('f1s', 'Пункт 1 — текст', 0), ('f2', 'Пункт 2 — заголовок', 0), ('f2s', 'Пункт 2 — текст', 0), ('f3', 'Пункт 3 — заголовок', 0), ('f3s', 'Пункт 3 — текст', 0), ('f4', 'Пункт 4 — заголовок', 0), ('f4s', 'Пункт 4 — текст', 0), ('sH', 'Услуги — заголовок', 0), ('sP', 'Услуги — подзаголовок', 1), ('stH', 'Коротко о компании — заголовок', 0), ('st1', 'Год основания — подпись', 0), ('st2', 'Число услуг — подпись', 0), ('st3', 'Третий показатель — подпись', 0), ('ctaH', 'Блок «Есть задача» — заголовок', 0), ('ctaP', 'Блок «Есть задача» — текст', 1)]),
 ('Видео «Работа на участке»', [('vH', 'Заголовок', 0), ('vP', 'Подзаголовок', 1), ('v1h', 'Этап 1 — название', 0), ('v1p', 'Этап 1 — текст', 1), ('v2h', 'Этап 2 — название', 0), ('v2p', 'Этап 2 — текст', 1), ('v3h', 'Этап 3 — название', 0), ('v3p', 'Этап 3 — текст', 1)]),
 ('Услуги', [x for k, *_ in SVC for x in [(f's_{k}', f'{T["ru"]["s_" + k]} — название', 0), (f's_{k}_s', f'{T["ru"]["s_" + k]} — кратко (карточка)', 1), (f's_{k}_l', f'{T["ru"]["s_" + k]} — описание на странице', 1)] + [(f's_{k}_i{i}', f'{T["ru"]["s_" + k]} — «Что входит», пункт {i + 1}', 0) for i in range(8) if f's_{k}_i{i}' in T['ru']]]),
 ('О компании и «Как мы работаем»', [('aH', 'О компании — заголовок', 0), ('aP', 'О компании — текст', 1), ('hH', 'Как мы работаем — заголовок', 0), ('hP', 'Как мы работаем — подзаголовок', 1), ('p1', 'Шаг 1', 0), ('p1s', 'Шаг 1 — текст', 1), ('p2', 'Шаг 2', 0), ('p2s', 'Шаг 2 — текст', 1), ('p3', 'Шаг 3', 0), ('p3s', 'Шаг 3 — текст', 1)]),
 ('Заявка и контакты', [('fH', 'Форма — заголовок', 0), ('fP', 'Форма — текст', 1), ('lfH', 'Карточка формы — заголовок', 0), ('lfS', 'Карточка формы — подпись', 0), ('oP', 'Страница «Заявка» — подзаголовок', 1), ('ctP', 'Страница «Контакты» — подзаголовок', 1)]),
 ('Вопросы и ответы', [x for i in range(len(FAQ)) for x in [(f'q{i}', f'Вопрос {i + 1}', 0), (f'a{i}', f'Ответ {i + 1}', 1)]]),
 ('Подвал', [('fAbout', 'Текст под логотипом', 1)])]
_TGO = [{'title': g, 'keys': [{'k': k, 'label': lab, 'long': bool(lg), 'def': {L: T[L].get(k, '') for L in LANGS}} for k, lab, lg in ks if k in T['ru']]} for g, ks in _TG]
open(os.path.join(OUT, 'texts_i18n.php'), 'w', encoding='utf-8').write("<?php\nreturn json_decode(<<<'JSON'\n" + json.dumps(_TGO, ensure_ascii=False) + "\nJSON, true);\n")

def _purge_css(path, roots):
    import glob
    words = set()
    for r in roots:
        for f in glob.glob(os.path.join(r, '**', '*.*'), recursive=True):
            if f.endswith(('.html', '.js', '.php')) and not f.endswith('style.css'):
                words.update(re.findall(r'[A-Za-z_][\w-]*', open(f, encoding='utf-8', errors='ignore').read()))
    css = open(path, encoding='utf-8').read()
    def keep_sel(sel):
        return all(c in words for c in re.findall(r'[.#]([A-Za-z_][\w-]*)', re.sub(r'\([^)]*\)', '', sel)))
    def walk(t):
        out, i = [], 0
        while i < len(t):
            j = t.find('{', i)
            if j < 0: out.append(t[i:]); break
            head = t[i:j].strip(); d, k = 1, j + 1
            while d and k < len(t):
                d += {'{': 1, '}': -1}.get(t[k], 0); k += 1
            body = t[j + 1:k - 1]
            if head.startswith('@media') or head.startswith('@supports'):
                inner = walk(body)
                if inner.strip(): out.append(head + '{' + inner + '}')
            elif head.startswith('@'):
                out.append(head + '{' + body + '}')
            else:
                sels = [x for x in head.split(',') if keep_sel(x)]
                if sels: out.append(','.join(x.strip() for x in sels) + '{' + body + '}')
            i = k
        return ''.join(out)
    new = walk(css)
    open(path, 'w', encoding='utf-8').write(new)
    return len(css), len(new)
print('css purge', _purge_css(os.path.join(OUT, 'assets', 'style.css'), [OUT]))
