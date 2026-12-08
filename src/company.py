# Данные компании и тексты сайта.
# Это главный файл для настройки шаблона: название, домен, услуги, вопросы и тексты.
# Тексты можно менять и позже, через админку (раздел «Тексты»), но значения по умолчанию берутся отсюда.

NAME = 'Company Name'              # название компании: шапка, подвал, заголовки страниц
DOMAIN = 'https://example.com'     # адрес сайта без слэша в конце: canonical, sitemap, hreflang
FOUNDED = '2020'                   # год основания для блока «Коротко о компании»

# Услуги: (ключ, адрес страницы, русский, английский).
# Каждый язык: (название, кратко для карточки, описание для страницы услуги, [пункты «Что входит»]).
# Адрес страницы — латиница и дефисы: service-<адрес>.html
SVC = [
 ('consult', 'consulting',
  ('Консультация', 'Разбираем задачу и предлагаем подходящее решение.',
   'Выясняем, что нужно сделать, оцениваем объём и сроки, предлагаем варианты решения и примерную стоимость.',
   ['Разбор задачи и требований', 'Оценка объёма и сроков', 'Варианты решения', 'Предварительный расчёт стоимости']),
  ('Consulting', 'We look into your task and suggest a suitable solution.',
   'We clarify what needs to be done, estimate scope and timeline, and suggest options with an approximate cost.',
   ['Task and requirements review', 'Scope and timeline estimate', 'Solution options', 'Preliminary cost estimate'])),
 ('design', 'design',
  ('Проектирование', 'Готовим техническое решение и документацию.',
   'Разрабатываем техническое решение под ваши требования и готовим документацию, по которой выполняются работы.',
   ['Техническое решение', 'Рабочая документация', 'Согласование с заказчиком', 'Спецификации и расчёты']),
  ('Design', 'We prepare the technical solution and documentation.',
   'We develop a technical solution to your requirements and prepare the documentation the work is based on.',
   ['Technical solution', 'Working documentation', 'Client approval', 'Specifications and calculations'])),
 ('works', 'works',
  ('Выполнение работ', 'Выполняем работы на объекте своими силами.',
   'Выполняем работы на объекте своей командой и со своим оборудованием, соблюдая сроки и требования безопасности.',
   ['Работа на объекте заказчика', 'Своя команда и оборудование', 'Соблюдение сроков', 'Охрана труда и безопасность']),
  ('Works', 'We carry out the work on site with our own team.',
   'We carry out the work on site with our own team and equipment, keeping to the timeline and safety requirements.',
   ['Work at the client’s site', 'Own team and equipment', 'Keeping to the timeline', 'Health and safety'])),
 ('support', 'support',
  ('Контроль и сопровождение', 'Проверяем результат и передаём документы.',
   'Проверяем качество на каждом этапе, оформляем исполнительную документацию и остаёмся на связи после сдачи работ.',
   ['Контроль качества на каждом этапе', 'Исполнительная документация', 'Сдача работ заказчику', 'Поддержка после сдачи']),
  ('Quality control and support', 'We check the result and hand over the documents.',
   'We check quality at every stage, prepare as-built documentation and stay in touch after handover.',
   ['Quality control at every stage', 'As-built documentation', 'Handover to the client', 'Support after handover'])),
]

# Иконки услуг: внутреннее содержимое <svg viewBox="0 0 24 24">, ключи как в SVC
IC = {
 'consult': '<path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M8 9.5h8M8 12.5h5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
 'design': '<path d="M4 20l4-1 11-11-3-3L5 16z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M14 7l3 3" stroke="currentColor" stroke-width="2"/>',
 'works': '<path d="M14 6a4 4 0 0 0-5 5l-5 5 3 3 5-5a4 4 0 0 0 5-5l-2 2-2-1-1-2z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
 'support': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M8.5 12l2.5 2.5 4.5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
}

# Вопросы и ответы: (русский вопрос, ответ), (английский вопрос, ответ)
FAQ = [
 (('Сколько стоят ваши услуги?', 'Стоимость зависит от объёма и сроков. Опишите задачу в заявке — мы подготовим расчёт.'),
  ('How much do your services cost?', 'The cost depends on scope and timeline. Describe your task in a request and we will prepare an estimate.')),
 (('Как быстро вы отвечаете на заявки?', 'В рабочее время — в течение дня. Если нужно срочно, позвоните или напишите в WhatsApp.'),
  ('How fast do you reply to requests?', 'Within a business day. If it is urgent, call us or message us on WhatsApp.')),
 (('Работаете ли вы с юридическими лицами?', 'Да, работаем по договору с полным пакетом закрывающих документов.'),
  ('Do you work with companies?', 'Yes, we work under contract with a full set of closing documents.')),
 (('Можно ли выполнить только часть работ?', 'Да. Можно заказать любую услугу отдельно или весь цикл целиком.'),
  ('Can you do only part of the work?', 'Yes. You can order any service separately or the full cycle.')),
 (('Какие документы вы предоставляете?', 'Договор, акты выполненных работ и исполнительную документацию по требованиям заказчика.'),
  ('What documents do you provide?', 'A contract, acceptance certificates and as-built documentation to the client’s requirements.')),
 (('Как оставить заявку?', 'Через форму на сайте, по телефону или в WhatsApp — как вам удобнее.'),
  ('How do I leave a request?', 'Through the form on the site, by phone or on WhatsApp, whichever suits you.')),
]

# Тексты сайта: ключ → (русский, английский). Перекрывают значения по умолчанию из gen.py.
TEXTS = {
 'h1': ('Надёжные решения для вашего бизнеса', 'Reliable solutions for your business'),
 'heroP': ('Консультируем, проектируем и выполняем работы под ключ. Расскажите о задаче — предложим решение и сроки.',
           'We consult, design and deliver turnkey work. Tell us about your task and we will suggest a solution and timeline.'),
 'sP': ('Берём на себя весь цикл работ. Стоимость и сроки обсуждаем под каждую задачу.', 'We handle the full cycle of work. Price and timeline are agreed for each task.'),
 'f1': ('Быстрый ответ', 'Fast reply'), 'f1s': ('Отвечаем на заявки в рабочее время', 'We reply to requests during business hours'),
 'f2': ('Под вашу задачу', 'Tailored to your task'), 'f2s': ('Решение подбираем по требованиям', 'Solutions based on your requirements'),
 'f3': ('Своя команда', 'Own team'), 'f3s': ('Работаем своими силами и оборудованием', 'We work with our own crew and equipment'),
 'f4': ('Порядок в документах', 'Documents in order'), 'f4s': ('Вся отчётность — вовремя', 'All reporting on time'),
 'aP': ('Мы помогаем компаниям решать задачи под ключ: от первой консультации до сдачи результата.', 'We help companies get things done turnkey, from the first consultation to the handover.'),
 'fAbout': ('Услуги для бизнеса под ключ.', 'Turnkey business services.'),
 'p1s': ('Оставляете заявку на сайте, звоните или пишете — как вам удобнее.', 'Leave a request on the site, call or message us, whichever suits you.'),
 'p2s': ('Разбираемся в деталях, предлагаем решение и согласовываем стоимость и сроки.', 'We look into the details, suggest a solution and agree on price and timeline.'),
 'p3s': ('Выполняем всё, о чём договорились, и держим вас в курсе на каждом этапе.', 'We deliver what was agreed and keep you informed at every stage.'),
 'stH': ('Коротко о компании', 'At a glance'),
 'st1': ('год основания компании', 'year the company was founded'),
 'st2': ('направления работ', 'service lines'),
 'st3v': ('Онлайн', 'Online'), 'st3': ('заявки и консультации через сайт', 'requests and consultations via the site'),
 'addr': ('ул. Примерная, 1, офис 1', '1 Example St, office 1'),
 'city': ('Услуги для бизнеса', 'Business services'),
 'd3': ('Сертификаты', 'Certificates'),
}

# Описания страниц для поисковиков: имя файла → (русский, английский)
DESC = {
 'index.html': ('Консультация, проектирование, выполнение работ и сопровождение под ключ. Оставьте заявку на сайте.', 'Consulting, design, works and support, turnkey. Leave a request on the site.'),
 'services.html': ('Услуги компании: консультация, проектирование, выполнение работ, контроль и сопровождение.', 'Our services: consulting, design, works, quality control and support.'),
 'works.html': ('Проекты компании с фотографиями.', 'Company projects with photos.'),
 'about.html': ('О компании: как мы работаем и чем можем помочь.', 'About the company: how we work and how we can help.'),
 'news.html': ('Новости компании.', 'Company news.'),
 'order.html': ('Оставьте заявку — подготовим предложение и согласуем сроки.', 'Leave a request and we will prepare a quote and agree on the timeline.'),
 'contacts.html': ('Контакты компании: телефон, WhatsApp и форма заявки.', 'Contacts: phone, WhatsApp and request form.'),
 'reviews.html': ('Отзывы заказчиков.', 'Client reviews.'),
 'docs.html': ('Документы компании.', 'Company documents.'),
 'faq.html': ('Ответы на частые вопросы.', 'Answers to common questions.'),
 'privacy.html': ('Политика обработки персональных данных.', 'Personal data processing policy.'),
}
