# Company Portfolio Website with Admin Panel

A multi-page website template for a service company. It includes a home page, services, projects with photo albums, news, reviews, documents, FAQ, a request form, contacts and a privacy policy. The site comes in two languages (Russian and English) and has a file-based PHP admin panel. Requests from the form are sent to e-mail and Telegram.

There are no frameworks, no database and no npm. A Python generator builds static pages, and a small PHP backend runs the admin panel, the form and the dynamic content. It runs on ordinary shared hosting.

The full manual is in [docs/GUIDE.md](docs/GUIDE.md).

## Features

**Website**
- Two languages, each with its own URLs: `/ru/…` and `/en/…`. The root URL picks the language from the visitor's browser.
- Clean URLs without `.html` (`/en/services`). Old `.html` links redirect.
- Every news item and project has its own page: `/en/news/5`, `/en/works/12`.
- Projects have photo albums with a full-screen viewer that supports arrow keys and swipe.
- Request form with field validation and anti-spam protection:
  - a honeypot field;
  - a minimum fill-in time;
  - a per-IP rate limit;
  - Cloudflare Turnstile, optional.
- A floating contact button for call, WhatsApp and request.
- Responsive layout from 320 px, with a dark theme that follows the system setting.
- SEO:
  - `canonical`, `hreflang` and Open Graph tags;
  - a description for each page;
  - a dynamic `sitemap.xml` and `robots.txt`.
- No external fonts or libraries: the Inter font is bundled.

**Admin panel**
- Content:
  - news;
  - projects with albums;
  - reviews;
  - clients (logos);
  - documents (PDF).
- Incoming requests and an activity log.
- Settings:
  - phones, WhatsApp, e-mail, address;
  - map, business hours, company details.
- A text editor for site copy in both languages, so texts change without touching code.
- Toggles that show or hide site sections.
- Request notifications by SMTP e-mail and Telegram bot, with test buttons.
- Yandex Metrica (goals `whatsapp`, `call`, `lead`) and Cloudflare Turnstile.
- Security:
  - a secret admin URL and a one-time setup code;
  - lockout after failed logins;
  - CSRF protection and a session timeout.

The admin panel interface is in Russian.

## Requirements

- **Build:** Python 3.9 or newer. Only the standard library is used.
- **Hosting:**
  - PHP 8.1 or newer;
  - Apache or LiteSpeed with `mod_rewrite` and `mod_headers` (`.htaccess` support);
  - HTTPS.

## Quick start

```bash
git clone <repository-url> my-site
cd my-site
# 1. Set the company name, domain, services and texts
nano src/company.py
# 2. Build the site
python3 src/gen.py
```

The finished site is written to `dist/`. The first build also creates `src/secret.json`, which holds the admin panel URL and the one-time setup code. The generator prints both to the console. **Never publish this file.**

Next:
1. Upload the contents of `dist/` to the web root on your hosting, usually `public_html` or `httpdocs`.
2. Open `https://your-domain/<admin file from secret.json>`.
3. Enter the setup code, then choose a login and password.
4. Fill in Settings: contacts, notifications and services.

To preview locally:

```bash
python3 src/gen.py /tmp/site --preview   # .html links, works without a server
# or with PHP, so the admin panel and the form work:
cd dist && php -S localhost:8000
```

## Structure

```
src/
  company.py        main config: name, domain, services, FAQ, texts
  gen.py            page and style generator
  en.py             default English texts
  priv.py           privacy policy (sample)
  base.css          base styles
  app.tpl.js        site script
  admin.tpl.php     admin panel (template)
  admin_style.txt   admin panel styles
  news_sample.json  sample news item for previews without a server
  php/              backend and files copied to the site as-is
    .htaccess       URLs, redirects, security headers, caching
    lib.php         shared functions and default settings
    content.php     serves content and settings to pages
    submit.php      handles form requests
    item.php        news and project pages
    sitemap.php     sitemap
    net.php         e-mail and Telegram delivery
    data/           data (requests and settings are written here on the server)
    uploads/        photos and documents uploaded through the admin panel
    assets/         fonts and favicon
docs/GUIDE.md       full manual
```

## License

MIT. See [LICENSE](LICENSE).
