<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-cache');
header('X-Content-Type-Options: nosniff');

$type = (string)($_GET['type'] ?? 'news');
if ($type === 'settings') { echo json_encode(public_settings(), JSON_UNESCAPED_UNICODE); exit; }

$files = ['news' => NEWS_FILE, 'works' => WORKS_FILE, 'reviews' => REVIEWS_FILE, 'docs' => DOCS_FILE, 'clients' => CLIENTS_FILE];
if (!isset($files[$type])) { http_response_code(400); echo '[]'; exit; }

$out = [];
foreach (load_items($files[$type]) as $n) {
    if (empty($n['published'])) continue;
    $out[] = [
        'id'     => (int)$n['id'],
        'date'   => (string)$n['date'],
        'title'  => ['ru' => (string)($n['title_ru'] ?? ''), 'en' => (string)($n['title_en'] ?? '')],
        'text'   => ['ru' => (string)($n['text_ru'] ?? ''), 'en' => (string)($n['text_en'] ?? '')],
        'image'  => (string)($n['image'] ?? ''),
        'file'   => (string)($n['file'] ?? ''),
        'svc'    => (string)($n['svc'] ?? ''),
        'author' => (string)($n['author'] ?? ''),
        'photos' => array_values(array_filter(array_map('strval', (array)($n['photos'] ?? [])), fn($x) => str_starts_with($x, 'uploads/'))),
    ];
}
echo json_encode($out, JSON_UNESCAPED_UNICODE);
