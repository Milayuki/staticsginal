<?php
declare(strict_types=1);

const DATA_DIR      = __DIR__ . '/data';
const NEWS_FILE     = DATA_DIR . '/news.data.php';
const WORKS_FILE    = DATA_DIR . '/works.data.php';
const REVIEWS_FILE  = DATA_DIR . '/reviews.data.php';
const CONFIG_FILE   = DATA_DIR . '/config.php';
const ATTEMPTS_FILE = DATA_DIR . '/attempts.data.php';
const GUARD         = "<?php http_response_code(404); exit; ?>\n";
const UPLOAD_DIR    = __DIR__ . '/uploads';
const MAX_IMAGE     = 15 * 1024 * 1024;

function read_json(string $file, array $default = []): array
{
    if (!is_file($file)) return $default;
    $raw = (string)file_get_contents($file);
    if (str_starts_with($raw, GUARD)) $raw = substr($raw, strlen(GUARD));
    $data = json_decode($raw, true);
    return is_array($data) ? $data : $default;
}

function write_json(string $file, array $data): void
{
    $tmp = $file . '.' . bin2hex(random_bytes(4)) . '.tmp';
    file_put_contents($tmp, GUARD . json_encode($data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
    rename($tmp, $file);
}

function load_news(): array { return load_items(NEWS_FILE); }

function load_items(string $file): array
{
    $news = read_json($file);
    usort($news, fn($a, $b) => strcmp($b['date'] ?? '', $a['date'] ?? '') ?: (($b['id'] ?? 0) <=> ($a['id'] ?? 0)));
    return $news;
}

function h(?string $s): string
{
    return htmlspecialchars((string)$s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

const SETTINGS_FILE = DATA_DIR . '/settings.data.php';
const LEADS_FILE    = DATA_DIR . '/leads.data.php';
const RATE_FILE     = DATA_DIR . '/rate.data.php';
const DOCS_FILE     = DATA_DIR . '/docs.data.php';
const CLIENTS_FILE  = DATA_DIR . '/clients.data.php';
const TEXTS_FILE    = DATA_DIR . '/texts.data.php';
const SECTIONS = [
    'marquee' => 'Бегущая строка с услугами (главная)',
    'video'   => 'Работа на участке — видео (главная, «Работы»)',
    'works'   => 'Наши работы — блок на главной и на страницах услуг',
    'stats'   => 'Коротко о компании (главная, «О компании»)',
    'news'    => 'Новости — блок на главной',
    'steps'   => 'Как мы работаем',
    'clients' => 'Нам доверяют («О компании»)',
    'reviews' => 'Отзывы — ссылки в меню и подвале',
    'docs'    => 'Документы — ссылки',
    'faq'     => 'Вопросы и ответы — ссылки',
];

const DEFAULT_SETTINGS = [
    'wa'        => '77000000000',
    'phones'    => [['view' => '+7 (000) 000-00-00', 'tel' => '+70000000001'], ['view' => '+7 (700) 000-00-00', 'tel' => '+77000000000']],
    'email'     => '',
    'req'       => ['name' => ['ru' => '', 'en' => ''], 'bin' => '', 'dir' => ['ru' => '', 'en' => ''], 'legal' => ['ru' => '', 'en' => ''], 'bank' => '', 'iik' => '', 'bik' => '', 'kbe' => ''],
    'hide'      => ['reviews', 'docs'],
    'hours'     => ['ru' => '', 'en' => ''],
    'address'   => ['ru' => 'ул. Примерная, 1, офис 1', 'en' => '1 Example St, office 1'],
    'map'       => ['lat' => '', 'lon' => ''],
    'metrika'   => '',
    'lead_email'=> '',
    'mail'      => ['mode' => 'smtp', 'host' => '', 'port' => 465, 'secure' => 'ssl', 'user' => '', 'pass' => '', 'from' => ''],
    'tg'        => ['token' => '', 'chat' => ''],
    'turnstile' => ['site' => '', 'secret' => ''],
];

function load_settings(): array
{
    $s = array_replace(DEFAULT_SETTINGS, read_json(SETTINGS_FILE));
    foreach (['address', 'hours', 'map', 'mail', 'tg', 'turnstile', 'req'] as $k) $s[$k] = array_replace(DEFAULT_SETTINGS[$k], is_array($s[$k]) ? $s[$k] : []);
    return $s;
}

/** Только то, что можно показать посетителям. */
function public_settings(): array
{
    $s = load_settings();
    return ['wa' => $s['wa'], 'phones' => $s['phones'], 'hide' => array_values(array_intersect(array_keys(SECTIONS), (array)$s['hide'])), 'address' => $s['address'], 'hours' => $s['hours'], 'email' => $s['email'], 'req' => $s['req'], 'texts' => read_json(TEXTS_FILE), 'map' => $s['map'],
            'metrika' => $s['metrika'], 'turnstile' => $s['turnstile']['site']];
}
