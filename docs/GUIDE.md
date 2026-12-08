# Guide

A step-by-step guide, from setting up the template to launching the site and using the admin panel.

## Contents

1. [How the template works](#1-how-the-template-works)
2. [Setting up for a company](#2-setting-up-for-a-company)
3. [Appearance](#3-appearance)
4. [Building](#4-building)
5. [Deploying to hosting](#5-deploying-to-hosting)
6. [First admin login](#6-first-admin-login)
7. [Using the admin panel](#7-using-the-admin-panel)
8. [Requests and notifications](#8-requests-and-notifications)
9. [Search engines and analytics](#9-search-engines-and-analytics)
10. [Updating the site](#10-updating-the-site)
11. [Security](#11-security)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. How the template works

The site has two parts.

- **Static pages.** The generator `src/gen.py` builds them from texts and templates. They are plain HTML files, so they load fast and index well.
- **PHP backend.** It handles everything that changes without a rebuild:
  - news, projects, reviews and documents;
  - incoming requests;
  - contacts and texts edited in the admin panel.

  Data is stored as files in `data/`; no database is needed.

When a page opens, it requests current data from `content.php` and fills it in. Changes made in the admin panel therefore appear at once. You only need to rebuild after changing code, design or structure.

## 2. Setting up for a company

Almost everything is set in one file, `src/company.py`.

| What | Where in `company.py` |
|---|---|
| Company name | `NAME` |
| Site URL | `DOMAIN`, e.g. `https://my-company.com`, no trailing slash |
| Year founded | `FOUNDED` |
| Services | `SVC` |
| Service icons | `IC` |
| FAQ | `FAQ` |
| Texts for the home page and other pages | `TEXTS` |
| Page descriptions for search engines | `DESC` |

### Services

Each service is an entry in the `SVC` list:

```python
('consult', 'consulting',
 ('Консультация', 'Short card text (RU)', 'Service page text (RU)',
  ['Item 1', 'Item 2', 'Item 3', 'Item 4']),
 ('Consulting', 'Short card text', 'Service page text',
  ['Item 1', 'Item 2', 'Item 3', 'Item 4'])),
```

- The first value is the internal key: Latin letters, no spaces. The icon with the same key is looked up in `IC`.
- The second value is the page slug. Here the page URL is `/en/service-consulting`.
- Then come the Russian and English texts. The "What's included" list must have exactly four items.

You can have any number of services; the count on the home page updates automatically. Rebuild the site after adding or removing a service.

### Service icons

`IC` holds the inner markup of a 24×24 SVG, with strokes set to `currentColor`. Icons from [Lucide](https://lucide.dev) or [Tabler](https://tabler.io/icons) work well. Copy the content of the `<svg>` tag without the tag itself.

### Texts

`TEXTS` is a dictionary of `key: (russian, english)`. These are the default texts. Later they can be changed in the admin panel under "Тексты" (Texts) without a rebuild.

The full list of keys is in `src/gen.py` (the `T` dictionary) and in `src/en.py`. Any of them can be overridden in `TEXTS`.

### Privacy policy

`src/priv.py` is a **neutral sample**. Before launch:
1. Replace the `[...]` placeholders with the company name, address and registration number.
2. Check the text against the data protection law of the company's country. Requirements differ between countries. If in doubt, have a lawyer review it.

## 3. Appearance

### Colors

The main colors are CSS variables at the top of `src/base.css`:

| Variable | Used for |
|---|---|
| `--hot` | main accent color: buttons, icons, links |
| `--steel` | dark background |
| `--ink` | main text |
| `--muted` | secondary text |
| `--wa` | WhatsApp buttons |

The dark section backgrounds are gradients in `src/gen.py`: the hero, page headers and the request block. Search for `linear-gradient(135deg,#0b1612`.

### Logo

The template uses a text logo: the company name from `NAME`. To use an image instead:
1. Put the file in `src/php/assets/img/`, e.g. `logo.svg`.
2. In `src/gen.py`, find `<a class="logo wm" href="index.html">{NAME}</a>` and replace it with
   `<a class="logo" href="index.html"><img src="assets/img/logo.svg" alt="{NAME}" height="48"></a>`.

The browser tab icon is `src/php/assets/img/favicon.svg`.

### Background images and link preview image

The template has no photos: backgrounds are gradients. To add a photo:
- **Hero background.** Put the photo in `src/php/assets/img/`. In the `.hero` styles in `src/gen.py`, replace the gradient with `url(img/file-name.webp)`.
- **Messenger link previews.** Add a 1200×630 image and a `<meta property="og:image" …>` line in the `meta()` function in `src/gen.py`.

### Video

The video section is disabled: `VIDEO = ''` in `src/gen.py`. The player code is kept in the site script. To bring the section back:
1. Write a section with `.vstage`, `.vplayer` and `.vitem` elements.
2. Put the videos in `src/php/assets/video/`.

### Site sections

Any section can be turned off without touching code: Admin panel → "Настройки" (Settings) → "Блоки на сайте" (Site sections). The "Projects" and "Clients" sections hide themselves until they have content.

## 4. Building

```bash
python3 src/gen.py            # build into dist/
python3 src/gen.py path/to/folder
python3 src/gen.py /tmp/site --preview   # preview version, works without a server
```

The first build creates `src/secret.json`:

```json
{ "admin": "panel-xxxxxxxxxx.php", "setup": "XXXXXX-XXXXXX-XXXXXX-XXXXXX" }
```

- `admin` is the admin panel file name. The admin URL is `https://domain/panel-xxxxxxxxxx.php`.
- `setup` is the one-time setup code.

The file is listed in `.gitignore`. Use a separate file for each client. To change the admin URL or the setup code, delete `secret.json` and rebuild.

The generator removes unused CSS rules and adds version tags to asset files, so browsers do not show old styles after an update.

## 5. Deploying to hosting

1. Check the PHP version in the hosting panel. You need 8.1 or newer.
2. Make a backup if the domain already has a site.
3. Upload the **contents** of `dist/` to the web root (`public_html`, `httpdocs` or `www`). The easiest way is to zip `dist/`, upload the archive and extract it in the hosting file manager.
4. Make sure the hidden files `.htaccess` and `.user.ini` were uploaded. Some FTP clients hide them by default.
5. Enable HTTPS, for example Let's Encrypt in the hosting panel. The site redirects all URLs to HTTPS.
6. PHP must be able to write to `data/` and `uploads/`.

**If the domain already has a site,** do not delete its files right away. Move them into a separate folder, e.g. `_old`, and delete them once the new site works.

Do not touch these:
- hosting service folders such as `cgi-bin` and `.well-known`;
- domain verification files: `google….html`, `yandex_….html`, `mailru-domain….html`.

## 6. First admin login

1. Open `https://domain/panel-xxxxxxxxxx.php`. The file name is in `secret.json`.
2. Enter the setup code.
3. Choose a login and a password. The password needs at least 12 characters and must contain both letters and digits.

After this, the setup code stops working.

**Forgot the password?** Delete `data/config.php` on the server. Content, requests and settings are kept. The admin panel will ask for the setup code again.

## 7. Using the admin panel

The admin panel interface is in Russian. Main sections:

| Section | What it does |
|---|---|
| Новости (News) | Title, text, photo, date. Each news item gets its own page. |
| Работы (Projects) | Service type, description, cover image and an album of up to 40 photos. |
| Отзывы (Reviews) | Name, company, text. |
| Клиенты (Clients) | Logos for the "Clients" block on the About page. |
| Документы (Documents) | PDF files up to 10 MB: certificates, licenses. |
| Заявки (Requests) | All requests from the site. New ones are highlighted. |
| Тексты (Texts) | Site texts in both languages. An empty field means the default text. |
| Настройки (Settings) | Site sections, contacts, company details, notifications, services. |
| Безопасность (Security) | Login and activity log. |

Tips:
- English text is optional. If a field is empty, the English version shows the Russian text.
- Photos are resized and recompressed automatically. Phone photos up to 15 MB can be uploaded as they are.
- The company details block on the Contacts page appears only after it is filled in.
- The map appears once the office coordinates are set in Contacts. You can find them on any online map by clicking the building.

## 8. Requests and notifications

Every request from the site is saved under "Заявки" (Requests), even if notifications are not set up.

**E-mail (SMTP)** is set up under Settings → Notifications:

| Provider | Server | Port | Encryption |
|---|---|---|---|
| Gmail | smtp.gmail.com | 465 | SSL |
| Yandex | smtp.yandex.ru | 465 | SSL |
| Mail.ru | smtp.mail.ru | 465 | SSL |

Use an **app password**, not the regular mailbox password. You create it in the mail account's security settings. A separate mailbox such as `noreply@domain` is best.

**Telegram:**
1. Create a bot with @BotFather and copy the token.
2. Send the bot any message.
3. Find your chat ID, for example with @userinfobot.
4. Paste the token and the chat ID in the admin panel and click the test button.

**Spam protection** works out of the box:
- a hidden honeypot field;
- a minimum form fill-in time;
- at most 5 requests per hour from one IP.

If spam still gets through, enable Cloudflare Turnstile. Get the keys at dash.cloudflare.com → Turnstile and paste them under Settings → Services.

## 9. Search engines and analytics

**Google Search Console:**
1. Choose the "URL prefix" property type and enter `https://domain/`.
2. Verify ownership with the HTML file: upload it to the web root.
3. Under Sitemaps, add `sitemap.xml`.
4. Use URL Inspection → Request indexing for the main pages.

**Bing Webmaster Tools / Yandex Webmaster:** the same steps.
1. Add the site.
2. Verify it with a file.
3. Submit `https://domain/sitemap.xml`.

**Yandex Metrica:**
1. Create a counter at metrika.yandex.ru. You do not need to paste any code into the site.
2. Enter the counter number under Settings → Services.
3. Create goals of type "JavaScript event" with the IDs `whatsapp`, `call` and `lead`.

## 10. Updating the site

After changing code, styles or `company.py`:
1. Rebuild: `python3 src/gen.py`.
2. Upload everything from `dist/` to the hosting **except the `data/` and `uploads/` folders**. On the server they hold the settings, requests, admin password and uploaded files.

A convenient way to pack the update:

```bash
cd dist && zip -r ../update.zip . -x 'data/*' -x 'uploads/*'
```

Then extract the archive on the hosting and overwrite the existing files.

**Backups.** Download the `data/` and `uploads/` folders from the server regularly. They contain everything added through the admin panel.

## 11. Security

- Never publish `src/secret.json` or the server's `data/` and `uploads/` folders.
- `data/` is blocked from direct access by `.htaccess`, and each data file also has a PHP guard.
- Scripts cannot run in `uploads/`.
- `.htaccess` sets security headers: CSP, HSTS, X-Frame-Options and others. If you add third-party services, such as a chat widget or another map, add their domains to `Content-Security-Policy`. Otherwise the browser blocks them.
- Admin login:
  - repeated wrong passwords trigger an increasing lockout;
  - the session ends after 30 minutes of inactivity.

## 12. Troubleshooting

**Internal Server Error (500) or a hosting page about an `.htaccess` error.**
The hosting does not allow one of the directives in `.htaccess`. Comment out blocks one at a time with `#` to find the one that causes it. It is usually `Options` or `php_flag`.

**Images uploaded through the admin panel do not open.**
Check `uploads/.htaccess`. Some hosts need only the `FilesMatch` block in it.

**The admin panel says "Установка недоступна" (Setup unavailable).**
`data/setup.data.php` is missing: upload the `data/` folder from the build. If the login has already been set up, the file is not needed.

**Styles did not update after uploading.**
Reload the page without the browser cache: Ctrl+F5.

**Requests do not arrive by e-mail.**
Click the test button under Notifications. The admin panel shows the mail server's response. The cause is usually a regular password used instead of an app password, or a wrong port.
