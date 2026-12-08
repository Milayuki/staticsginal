<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';

$L  = in_array($_GET['l'] ?? '', ['ru', 'en'], true) ? $_GET['l'] : 'ru';
$t  = ($_GET['t'] ?? '') === 'works' ? 'works' : 'news';
$id = (int)($_GET['id'] ?? 0);

function pk(array $n, string $f, string $L): string { $v = trim((string)($n[$f . '_' . $L] ?? '')); return $v !== '' ? $v : trim((string)($n[$f . '_ru'] ?? '')); }
function pic_ok($p): bool { return is_string($p) && (bool)preg_match('#^uploads/[a-f0-9]{20}\.(webp|jpg)$#', $p); }
function not_found(): void { http_response_code(404); header('Content-Type: text/html; charset=utf-8'); readfile(__DIR__ . '/404.html'); exit; }

$item = null;
foreach (load_items($t === 'works' ? WORKS_FILE : NEWS_FILE) as $n) {
    if ((int)$n['id'] === $id && !empty($n['published'])) { $item = $n; break; }
}
$tpl = @file_get_contents(__DIR__ . "/$L/$t.html");
if (!$item || $tpl === false) not_found();

$I = require __DIR__ . '/item_i18n.php';
$I = $I[$L];
$https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
$host = preg_replace('/[^a-z0-9.\-:]/i', '', (string)($_SERVER['HTTP_HOST'] ?? 'localhost'));
$base = ($https ? 'https://' : 'http://') . $host;
$self = "/$L/$t/$id";

$title = pk($item, 'title', $L);
$text  = pk($item, 'text', $L);
$paras = '';
foreach (preg_split('/\n\s*\n/', str_replace("\r", '', $text)) as $p) if (trim($p) !== '') $paras .= '<p>' . nl2br(h(trim($p))) . '</p>';
$date = preg_match('/^(\d{4})-(\d{2})-(\d{2})$/', (string)($item['date'] ?? ''), $m) ? "$m[3].$m[2].$m[1]" : '';

$photos = [];
if (pic_ok($item['image'] ?? '')) $photos[] = $item['image'];
foreach ((array)($item['photos'] ?? []) as $p) if (pic_ok($p) && !in_array($p, $photos, true)) $photos[] = $p;
$cover = $photos[0] ?? '';

if ($t === 'news') {
    $html = '<article class="art"><a class="backl" href="/' . $L . '/news">← ' . h($I['back']) . '</a><br><time>' . $date . '</time><h2>' . h($title) . '</h2>'
          . ($cover ? '<div class="nimg"><img src="/' . h($cover) . '" alt=""></div>' : '') . $paras . '</article>';
    $doc = str_replace('<div id="newsView" hidden></div><div class="news" id="newsList"></div>', '<div id="newsView">' . $html . '</div><div class="news" id="newsList" hidden></div>', $tpl);
} else {
    $svc = (string)($I['s_' . ($item['svc'] ?? '')] ?? '');
    $meta = implode(' · ', array_filter([$svc, $date, $photos ? count($photos) . ' ' . $I['aPh'] : '']));
    $grid = '';
    foreach ($photos as $i => $p) $grid .= '<button class="aph" type="button" data-n="' . $i . '"><img src="/' . h($p) . '" alt="' . h($title) . ' — ' . ($i + 1) . '" loading="lazy" decoding="async"></button>';
    $html = '<a class="backl" href="/' . $L . '/works">← ' . h($I['aBack']) . '</a><div class="ahead"><h2>' . h($title) . '</h2><div class="ameta">' . h($meta) . '</div>' . $paras . '</div>'
          . ($grid ? '<div class="agrid' . (count($photos) === 1 ? ' one' : '') . '">' . $grid . '</div>' : '');
    $doc = str_replace('<section class="band" id="albumBand" hidden><div class="wrap" id="album"></div></section>', '<section class="band" id="albumBand"><div class="wrap" id="album">' . $html . '</div></section>', $tpl);
    $doc = preg_replace('/<section class="band ([^"]*\bhidealb\b[^"]*)"/', '<section class="band $1" hidden', $doc);
}

$doc = str_replace(['data-root="../"', '="../'], ['data-root="/" data-item="' . $t . '"', '="/'], $doc);
$doc = preg_replace_callback('/href="(?![\/#]|https?:|tel:|mailto:|data:)([^"]*)"/', fn($m) => 'href="/' . $L . '/' . ($m[1] === './' ? '' : $m[1]) . '"', $doc);
foreach (['ru', 'en'] as $x) $doc = preg_replace('#href="/' . $x . '/' . $t . '(\.html)?" hreflang#', 'href="/' . $x . '/' . $t . '/' . $id . '" hreflang', $doc);

$desc = mb_substr(trim(preg_replace('/\s+/', ' ', $text)), 0, 180);
$full = $title . ' — ' . $I['brand'];
$doc = preg_replace('#<title>.*?</title>#s', '<title>' . h($full) . '</title>', $doc, 1);
$doc = preg_replace('#<meta name="description" content="[^"]*">#', '<meta name="description" content="' . h($desc !== '' ? $desc : $title) . '">', $doc, 1);
$doc = preg_replace('#<meta property="og:title" content="[^"]*">#', '<meta property="og:title" content="' . h($full) . '">', $doc, 1);
$doc = preg_replace('#<meta property="og:description" content="[^"]*">#', '<meta property="og:description" content="' . h($desc !== '' ? $desc : $title) . '">', $doc, 1);
$doc = preg_replace('#<meta property="og:url" content="[^"]*">#', '<meta property="og:url" content="' . h($base . $self) . '">', $doc, 1);
$doc = preg_replace('#<link rel="canonical" href="[^"]*">#', '<link rel="canonical" href="' . h($base . $self) . '">', $doc, 1);
if ($cover) $doc = preg_replace('#<meta property="og:image" content="[^"]*">#', '<meta property="og:image" content="' . h($base . '/' . $cover) . '">', $doc, 1);
$doc = preg_replace_callback('#<link rel="alternate" hreflang="([a-zA-Z-]+)" href="[^"]*/(ru|en)/[^"]*">#', fn($m) => '<link rel="alternate" hreflang="' . $m[1] . '" href="' . h($base) . '/' . $m[2] . '/' . $t . '/' . $id . '">', $doc);

header('Content-Type: text/html; charset=utf-8');
header('Cache-Control: no-cache');
echo $doc;
