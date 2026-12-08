<?php
declare(strict_types=1);
// Приём заявок с формы обратной связи
require __DIR__ . '/lib.php';
require __DIR__ . '/net.php';

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

const RATE_LIMIT  = 5;     // заявок с одного IP
const RATE_WINDOW = 3600;  // за час

function out(int $code, array $data): never { http_response_code($code); echo json_encode($data, JSON_UNESCAPED_UNICODE); exit; }
function field(string $k, int $max): string { return mb_substr(trim(str_replace(["\r\n", "\r"], "\n", (string)($_POST[$k] ?? ''))), 0, $max); }

if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(405, ['ok' => false, 'error' => 'method']);
if (!is_dir(DATA_DIR)) mkdir(DATA_DIR, 0750, true);

$ip = (string)($_SERVER['REMOTE_ADDR'] ?? '');
$set = load_settings();

// ловушка для ботов: скрытое поле должно быть пустым, форма — заполняться не быстрее 3 секунд
$ts = (int)($_POST['ts'] ?? 0);
if (($_POST['website'] ?? '') !== '' || $ts <= 0 || time() - intdiv($ts, 1000) < 3) out(200, ['ok' => true]);

// ограничение частоты
$rate = read_json(RATE_FILE);
$now = time();
foreach ($rate as $k => $list) { $rate[$k] = array_values(array_filter($list, fn($t) => $t > $now - RATE_WINDOW)); if (!$rate[$k]) unset($rate[$k]); }
if (count($rate[$ip] ?? []) >= RATE_LIMIT) out(429, ['ok' => false, 'error' => 'rate']);

$name    = field('name', 80);
$phone   = field('phone', 30);
$comment = field('comment', 1000);
$email   = field('email', 120);
if ($name === '') out(422, ['ok' => false, 'error' => 'name']);
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) out(422, ['ok' => false, 'error' => 'email']);
$lang    = in_array($_POST['lang'] ?? '', ['ru', 'en'], true) ? $_POST['lang'] : 'ru';
$digits  = preg_replace('/\D/', '', $phone);
if (strlen($digits) < 10 || strlen($digits) > 15) out(422, ['ok' => false, 'error' => 'phone']);
if (empty($_POST['consent'])) out(422, ['ok' => false, 'error' => 'consent']);

if ($set['turnstile']['secret'] !== '' && !turnstile_ok($set['turnstile']['secret'], (string)($_POST['cf-turnstile-response'] ?? ''), $ip)) out(422, ['ok' => false, 'error' => 'captcha']);

$rate[$ip][] = $now;
write_json(RATE_FILE, $rate);

$leads = read_json(LEADS_FILE);
$id = array_reduce($leads, fn($m, $l) => max($m, (int)$l['id']), 0) + 1;
$lead = ['id' => $id, 't' => $now, 'name' => $name, 'email' => $email, 'phone' => $phone, 'comment' => $comment, 'lang' => $lang, 'ip' => $ip, 'new' => true];
array_unshift($leads, $lead);
write_json(LEADS_FILE, array_slice($leads, 0, 2000));

$text = "Новая заявка с сайта\n\nИмя: " . ($name ?: '—') . "\nТелефон: $phone\nEmail: " . ($email ?: '—') . "\nКомментарий: " . ($comment ?: '—') . "\nЯзык сайта: " . strtoupper($lang) . "\nВремя: " . date('d.m.Y H:i');
$errs = [];
if ($set['lead_email'] !== '' && ($set['mail']['host'] !== '' || $set['mail']['mode'] === 'mail')) {
    try { send_mail($set['mail'], $set['lead_email'], 'Заявка с сайта: ' . ($name ?: $phone), $text); } catch (RuntimeException $e) { $errs[] = 'почта: ' . $e->getMessage(); }
}
if ($set['tg']['token'] !== '' && $set['tg']['chat'] !== '') {
    try { tg_send($set['tg']['token'], $set['tg']['chat'], $text); } catch (RuntimeException $e) { $errs[] = 'Telegram: ' . $e->getMessage(); }
}
if ($errs) {
    $leads = read_json(LEADS_FILE);
    foreach ($leads as $i => $l) if ((int)$l['id'] === $id) $leads[$i]['notify_error'] = implode('; ', $errs);
    write_json(LEADS_FILE, $leads);
}
out(200, ['ok' => true]);
