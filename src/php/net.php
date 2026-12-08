<?php
declare(strict_types=1);
// Отправка почты (SMTP или mail()), Telegram, проверка Cloudflare Turnstile

function clean_header(string $s): string { return trim(str_replace(["\r", "\n"], '', $s)); }
function enc_subject(string $s): string { return '=?UTF-8?B?' . base64_encode($s) . '?='; }
/** @throws RuntimeException */
function send_mail(array $m, string $to, string $subject, string $text): void
{
    $to = clean_header($to); $from = clean_header($m['from'] ?: $m['user']);
    if (!filter_var($to, FILTER_VALIDATE_EMAIL) || !filter_var($from, FILTER_VALIDATE_EMAIL)) throw new RuntimeException('Неверный адрес почты.');
    $host = preg_replace('/^.*@/', '', $from);
    $headers = 'From: ' . enc_subject('Website') . " <$from>\r\nTo: <$to>\r\nSubject: " . enc_subject($subject)
        . "\r\nDate: " . date('r') . "\r\nMessage-ID: <" . bin2hex(random_bytes(12)) . "@$host>\r\nMIME-Version: 1.0\r\n"
        . "Content-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n";
    $body = chunk_split(base64_encode($text));
    if (($m['mode'] ?? 'smtp') === 'mail') {
        if (!mail($to, enc_subject($subject), $body, "From: <$from>\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64", '-f' . $from)) throw new RuntimeException('Хостинг не отправил письмо (mail).');
        return;
    }
    $sec = $m['secure'] ?? 'ssl';
    $ctx = stream_context_create(['ssl' => ['verify_peer' => true, 'verify_peer_name' => true, 'SNI_enabled' => true]]);
    $fp = @stream_socket_client(($sec === 'ssl' ? 'ssl://' : 'tcp://') . $m['host'] . ':' . (int)$m['port'], $en, $es, 15, STREAM_CLIENT_CONNECT, $ctx);
    if (!$fp) throw new RuntimeException('Нет соединения с почтовым сервером: ' . $es);
    stream_set_timeout($fp, 15);
    $read = function () use ($fp): array { $all = ''; while (($l = fgets($fp, 1024)) !== false) { $all .= $l; if (strlen($l) < 4 || $l[3] === ' ') break; } return [(int)substr($all, 0, 3), trim($all)]; };
    $cmd = function (string $c, array $ok) use ($fp, $read): string {
        if ($c !== '') fwrite($fp, $c . "\r\n");
        [$code, $msg] = $read();
        if (!in_array($code, $ok, true)) throw new RuntimeException('Почтовый сервер ответил: ' . mb_substr(preg_replace('/\s+/', ' ', $msg), 0, 160));
        return $msg;
    };
    try {
        $cmd('', [220]);
        $me = clean_header($_SERVER['SERVER_NAME'] ?? 'localhost');
        $cmd("EHLO $me", [250]);
        if ($sec === 'tls') {
            $cmd('STARTTLS', [220]);
            if (!stream_socket_enable_crypto($fp, true, STREAM_CRYPTO_METHOD_TLS_CLIENT)) throw new RuntimeException('Не удалось включить шифрование.');
            $cmd("EHLO $me", [250]);
        }
        if (($m['user'] ?? '') !== '') {
            $cmd('AUTH LOGIN', [334]);
            $cmd(base64_encode($m['user']), [334]);
            $cmd(base64_encode($m['pass']), [235]);
        }
        $cmd("MAIL FROM:<$from>", [250]);
        $cmd("RCPT TO:<$to>", [250, 251]);
        $cmd('DATA', [354]);
        $cmd($headers . "\r\n" . $body . "\r\n.", [250]);
        fwrite($fp, "QUIT\r\n");
    } finally { fclose($fp); }
}

/** POST-запрос наружу. Возвращает [код ответа, тело]. */
function http_post(string $url, array $data, int $timeout = 8): array
{
    $body = http_build_query($data);
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $body, CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => $timeout, CURLOPT_CONNECTTIMEOUT => $timeout, CURLOPT_SSL_VERIFYPEER => true]);
        $res = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); $err = curl_error($ch); curl_close($ch);
        if ($res === false) throw new RuntimeException('Нет соединения: ' . $err);
        return [$code, (string)$res];
    }
    $ctx = stream_context_create(['http' => ['method' => 'POST', 'header' => "Content-Type: application/x-www-form-urlencoded\r\n", 'content' => $body, 'timeout' => $timeout, 'ignore_errors' => true]]);
    $res = @file_get_contents($url, false, $ctx);
    if ($res === false) throw new RuntimeException('Нет соединения с ' . parse_url($url, PHP_URL_HOST));
    $code = 0; foreach ($http_response_header ?? [] as $h) if (preg_match('~^HTTP/\S+\s+(\d+)~', $h, $m)) $code = (int)$m[1];
    return [$code, $res];
}

/** @throws RuntimeException */
function tg_send(string $token, string $chat, string $text): void
{
    if (!preg_match('/^\d{5,}:[A-Za-z0-9_-]{30,}$/', $token)) throw new RuntimeException('Неверный токен бота.');
    if (!preg_match('/^(-?\d{3,}|@[A-Za-z0-9_]{4,})$/', $chat)) throw new RuntimeException('Неверный ID чата.');
    [$code, $res] = http_post('https://api.telegram.org/bot' . $token . '/sendMessage', ['chat_id' => $chat, 'text' => $text, 'disable_web_page_preview' => 'true']);
    $j = json_decode($res, true);
    if ($code !== 200 || empty($j['ok'])) throw new RuntimeException('Telegram ответил: ' . mb_substr((string)($j['description'] ?? $code), 0, 120));
}

function turnstile_ok(string $secret, string $token, string $ip): bool
{
    if ($token === '' || strlen($token) > 2048) return false;
    try {
        [, $res] = http_post('https://challenges.cloudflare.com/turnstile/v0/siteverify', ['secret' => $secret, 'response' => $token, 'remoteip' => $ip]);
        return !empty(json_decode($res, true)['success']);
    } catch (RuntimeException $e) { return false; }
}
