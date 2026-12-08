<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
require __DIR__ . '/net.php';

const MAX_ATTEMPTS  = 5;       // неверных попыток до блокировки IP
const LOCK_BASE     = 900;     // первая блокировка 15 мин, дальше x4, максимум сутки
const LOCK_MAX      = 86400;
const GLOBAL_LIMIT  = 50;      // неверных попыток со всех IP за час — вход закрывается для всех на 10 мин
const IDLE_TTL      = 1800;    // выход после 30 мин бездействия
const ABS_TTL       = 28800;   // сессия не дольше 8 часов
const SETUP_FILE    = DATA_DIR . '/setup.data.php';
const GUARD_FILE    = DATA_DIR . '/guard.data.php';
const LOG_FILE      = DATA_DIR . '/log.data.php';
const SELF          = '__SELF__';
// Код подтверждения на почту при входе. false — вход только по логину и паролю.
const EMAIL_2FA     = false;
// Разрешённые IP для входа (пусто — любой). Пример: ['95.56.1.2', '2.134.5.6']
const ALLOW_IPS     = [];

$https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || (($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https');
session_name('__Host-s' . substr(md5(__FILE__), 0, 6));
if (!$https) session_name('s' . substr(md5(__FILE__), 0, 6));
session_set_cookie_params(['lifetime' => 0, 'path' => '/', 'secure' => $https, 'httponly' => true, 'samesite' => 'Strict']);
ini_set('session.use_strict_mode', '1');
ini_set('session.use_only_cookies', '1');
session_start();

header('X-Frame-Options: DENY');
header('X-Content-Type-Options: nosniff');
header('X-Robots-Tag: noindex, nofollow, noarchive');
header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');

$ip = (string)($_SERVER['REMOTE_ADDR'] ?? '0');
if (ALLOW_IPS && !in_array($ip, ALLOW_IPS, true)) { http_response_code(404); exit; }

if (!is_dir(DATA_DIR)) mkdir(DATA_DIR, 0750, true);
if (!is_dir(UPLOAD_DIR)) mkdir(UPLOAD_DIR, 0755, true);

/* ---------- служебное ---------- */
function redirect(string $q = ''): never { header('Location: ' . SELF . $q); exit; }
function flash(string $m): void { $_SESSION['flash'] = $m; }
function check_csrf(): void
{
    if (!hash_equals($_SESSION['csrf'] ?? '', (string)($_POST['csrf'] ?? ''))) { http_response_code(400); exit('Сессия устарела. Обновите страницу.'); }
}
function log_event(string $ev): void
{
    $log = read_json(LOG_FILE);
    array_unshift($log, ['t' => time(), 'ip' => (string)($_SERVER['REMOTE_ADDR'] ?? ''), 'ev' => $ev]);
    write_json(LOG_FILE, array_slice($log, 0, 300));
}
function save_config(array $c): void
{
    $tmp = CONFIG_FILE . '.' . bin2hex(random_bytes(4)) . '.tmp';
    file_put_contents($tmp, "<?php\nreturn " . var_export($c, true) . ";\n", LOCK_EX);
    rename($tmp, CONFIG_FILE);
    if (function_exists('opcache_invalidate')) opcache_invalidate(CONFIG_FILE, true);
}

/* ---------- защита от подбора ---------- */
function guard_blocked(string $ip): int
{
    $g = read_json(GUARD_FILE);
    $now = time();
    $left = max(0, (int)($g['global_until'] ?? 0) - $now, (int)($g['ip'][$ip]['until'] ?? 0) - $now);
    return $left;
}
function guard_fail(string $ip): void
{
    $g = read_json(GUARD_FILE);
    $now = time();
    $a = $g['ip'][$ip] ?? ['n' => 0, 'until' => 0, 'lvl' => 0];
    $a['n']++;
    if ($a['n'] >= MAX_ATTEMPTS) { $a['until'] = $now + min(LOCK_BASE * 4 ** $a['lvl'], LOCK_MAX); $a['lvl']++; $a['n'] = 0; }
    $a['seen'] = $now;
    $g['ip'][$ip] = $a;
    $g['fails'] = array_values(array_filter($g['fails'] ?? [], fn($t) => $t > $now - 3600));
    $g['fails'][] = $now;
    if (count($g['fails']) >= GLOBAL_LIMIT) { $g['global_until'] = $now + 600; $g['fails'] = []; }
    foreach ($g['ip'] as $k => $v) if (($v['seen'] ?? 0) < $now - 7 * 86400) unset($g['ip'][$k]);
    write_json(GUARD_FILE, $g);
}
function guard_ok(string $ip): void
{
    $g = read_json(GUARD_FILE);
    unset($g['ip'][$ip]);
    write_json(GUARD_FILE, $g);
}
function wait_text(int $s): string { return $s >= 3600 ? ceil($s / 3600) . ' ч.' : ceil($s / 60) . ' мин.'; }

/* ---------- почта: формы и коды ---------- */
function mail_from_post(): array
{
    $mode = ($_POST['m_mode'] ?? '') === 'mail' ? 'mail' : 'smtp';
    $sec = in_array($_POST['m_secure'] ?? '', ['ssl', 'tls', 'none'], true) ? $_POST['m_secure'] : 'ssl';
    return ['mode' => $mode, 'host' => clean_header((string)($_POST['m_host'] ?? '')), 'port' => (int)($_POST['m_port'] ?? 465), 'secure' => $sec,
        'user' => clean_header((string)($_POST['m_user'] ?? '')), 'pass' => (string)($_POST['m_pass'] ?? ''), 'from' => clean_header((string)($_POST['m_from'] ?? ''))];
}
function mail_check(array $m, string $email): string
{
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) return 'Укажите почту для кодов.';
    if ($m['mode'] === 'smtp' && ($m['host'] === '' || $m['port'] < 1 || $m['port'] > 65535)) return 'Укажите сервер и порт почты.';
    if (!filter_var($m['from'] ?: $m['user'], FILTER_VALIDATE_EMAIL)) return 'Укажите адрес отправителя.';
    return '';
}
/** Создаёт код, кладёт в сессию и отправляет. */
function send_code(array $m, string $email, string $purpose): void
{
    $code = (string)random_int(100000, 999999);
    $salt = bin2hex(random_bytes(8));
    $_SESSION['otp'] = ['h' => hash('sha256', $salt . $code), 's' => $salt, 'exp' => time() + 600, 'tries' => 0, 'p' => $purpose, 'sent' => time()];
    $ip = (string)($_SERVER['REMOTE_ADDR'] ?? '');
    send_mail($m, $email, 'Код входа: ' . $code, "Код подтверждения для панели управления сайта: $code\n\nДействует 10 минут. IP запроса: $ip\n\nЕсли вы не входили в панель — смените пароль.");
}
function code_ok(string $in, string $purpose): bool
{
    $o = $_SESSION['otp'] ?? null;
    if (!$o || $o['p'] !== $purpose || $o['exp'] < time() || $o['tries'] >= 5) return false;
    $_SESSION['otp']['tries']++;
    if (preg_match('/^\d{6}$/', $in) && hash_equals($o['h'], hash('sha256', $o['s'] . $in))) { unset($_SESSION['otp']); return true; }
    return false;
}
function mask(string $e): string { [$a, $d] = explode('@', $e) + ['', '']; return mb_substr($a, 0, 2) . str_repeat('•', max(1, mb_strlen($a) - 2)) . '@' . $d; }

/* ---------- фото ---------- */
function save_image(array $f): string
{
    if (($f['error'] ?? UPLOAD_ERR_NO_FILE) === UPLOAD_ERR_NO_FILE) return '';
    if ($f['error'] !== UPLOAD_ERR_OK) throw new RuntimeException('Не удалось загрузить фото.');
    if ($f['size'] > MAX_IMAGE) throw new RuntimeException('Фото больше 15 МБ.');
    $mime = (new finfo(FILEINFO_MIME_TYPE))->file($f['tmp_name']);
    if (!in_array($mime, ['image/jpeg', 'image/png', 'image/webp'], true)) throw new RuntimeException('Допустимы только JPG, PNG или WEBP.');
    $info = @getimagesize($f['tmp_name']);
    if (!$info || $info[0] < 1 || $info[0] > 12000 || $info[1] > 12000) throw new RuntimeException('Файл не похож на изображение.');
    $src = @imagecreatefromstring((string)file_get_contents($f['tmp_name']));
    if (!$src) throw new RuntimeException('Не удалось обработать фото.');
    $w = imagesx($src); $h = imagesy($src);
    $nw = min(2000, $w); $nh = (int)round($h * $nw / $w);
    $dst = imagecreatetruecolor($nw, $nh);
    imagefill($dst, 0, 0, imagecolorallocate($dst, 255, 255, 255));
    imagecopyresampled($dst, $src, 0, 0, 0, 0, $nw, $nh, $w, $h);
    $name = bin2hex(random_bytes(10));
    if (function_exists('imagewebp')) { $file = $name . '.webp'; imagewebp($dst, UPLOAD_DIR . '/' . $file, 82); }
    else { $file = $name . '.jpg'; imagejpeg($dst, UPLOAD_DIR . '/' . $file, 85); }
    imagedestroy($src); imagedestroy($dst);
    return 'uploads/' . $file;
}
/** Документ: PDF до 10 МБ или изображение. */
function save_doc(array $f): string
{
    if (($f['error'] ?? UPLOAD_ERR_NO_FILE) === UPLOAD_ERR_NO_FILE) return '';
    if ($f['error'] !== UPLOAD_ERR_OK) throw new RuntimeException('Не удалось загрузить файл.');
    $mime = (new finfo(FILEINFO_MIME_TYPE))->file($f['tmp_name']);
    if ($mime !== 'application/pdf') return save_image($f);
    if ($f['size'] > 10 * 1024 * 1024) throw new RuntimeException('PDF больше 10 МБ.');
    $h = fopen($f['tmp_name'], 'rb'); $head = fread($h, 5); fclose($h);
    if ($head !== '%PDF-') throw new RuntimeException('Файл не похож на PDF.');
    $file = 'uploads/' . bin2hex(random_bytes(10)) . '.pdf';
    if (!move_uploaded_file($f['tmp_name'], __DIR__ . '/' . $file)) throw new RuntimeException('Не удалось сохранить файл.');
    @chmod(__DIR__ . '/' . $file, 0644);
    return $file;
}
function remove_image(string $path): void
{
    if (preg_match('~^uploads/[a-f0-9]{20}\.(webp|jpg|pdf)$~', $path) && is_file(__DIR__ . '/' . $path)) unlink(__DIR__ . '/' . $path);
}

/* ---------- состояние ---------- */
if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = bin2hex(random_bytes(32));
$csrf = $_SESSION['csrf'];
$flash = $_SESSION['flash'] ?? null; unset($_SESSION['flash']);
$error = '';
$config = is_file(CONFIG_FILE) ? (require CONFIG_FILE) : null;
$ua = hash('sha256', (string)($_SERVER['HTTP_USER_AGENT'] ?? ''));
$now = time();

$logged = $config && !empty($_SESSION['auth'])
    && ($_SESSION['ua'] ?? '') === $ua
    && ($_SESSION['t'] ?? 0) > $now - IDLE_TTL
    && ($_SESSION['start'] ?? 0) > $now - ABS_TTL;
if (!$logged && !empty($_SESSION['auth'])) { $_SESSION = ['csrf' => $csrf]; session_regenerate_id(true); $error = 'Сессия завершена. Войдите снова.'; }
if ($logged) $_SESSION['t'] = $now;
$pre = $config && !$logged && !empty($_SESSION['pre']) && ($_SESSION['pre_t'] ?? 0) > $now - 300;

$mode = !$config ? 'setup' : ($logged ? 'list' : ($pre ? 'code' : 'login'));
if (!$config && !empty($_SESSION['setup'])) $mode = 'setup2';
$view = $mode;

const MAX_PHOTOS = 40;
const TYPES = [
    'news'    => ['label' => 'Новости', 'add' => 'Добавить новость', 'file' => NEWS_FILE, 'image' => true],
    'works'   => ['label' => 'Работы', 'add' => 'Добавить работу', 'file' => WORKS_FILE, 'image' => true],
    'reviews' => ['label' => 'Отзывы', 'add' => 'Добавить отзыв', 'file' => REVIEWS_FILE, 'image' => false],
    'clients' => ['label' => 'Клиенты', 'add' => 'Добавить клиента', 'file' => CLIENTS_FILE, 'image' => true],
    'docs'    => ['label' => 'Документы', 'add' => 'Добавить документ', 'file' => DOCS_FILE, 'image' => false],
];
const SVC_LIST = __SVC_LIST__;
$type = (string)($_POST['type'] ?? $_GET['type'] ?? 'news');
if (!isset(TYPES[$type])) $type = 'news';

/* ---------- обработка форм ---------- */
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    check_csrf();
    $action = (string)($_POST['action'] ?? '');

    if (!$config && $action === 'setup') {
        $setup = read_json(SETUP_FILE);
        $u = trim((string)($_POST['user'] ?? ''));
        $p = (string)($_POST['pass'] ?? '');
        if ($b = guard_blocked($ip)) $error = 'Слишком много попыток. Повторите через ' . wait_text($b);
        elseif (empty($setup['code']) || !hash_equals($setup['code'], trim((string)($_POST['code'] ?? '')))) { guard_fail($ip); $error = 'Неверный код установки.'; }
        elseif (!preg_match('/^[A-Za-z0-9_.-]{4,32}$/', $u) || in_array(strtolower($u), ['admin', 'administrator', 'root', 'user', 'test'], true)) $error = 'Логин: 4–32 символа латиницей. Простые логины вроде admin запрещены.';
        elseif (mb_strlen($p) < 12 || !preg_match('/\d/', $p) || !preg_match('/\p{L}/u', $p)) $error = 'Пароль: не короче 12 символов, буквы и цифры.';
        elseif ($p !== (string)($_POST['pass2'] ?? '')) $error = 'Пароли не совпадают.';
        elseif (stripos($p, $u) !== false) $error = 'Пароль не должен содержать логин.';
        elseif (!EMAIL_2FA) {
            save_config(['user' => $u, 'hash' => password_hash($p, PASSWORD_DEFAULT), 'email' => '', 'mail' => [], 'recovery' => []]);
            @unlink(SETUP_FILE);
            log_event('Создан администратор');
            flash('Администратор создан. Войдите.');
            redirect();
        }
        elseif ($e = mail_check($m = mail_from_post(), $email = trim((string)($_POST['email'] ?? '')))) $error = $e;
        else {
            try {
                send_code($m, $email, 'setup');
                $_SESSION['setup'] = ['user' => $u, 'hash' => password_hash($p, PASSWORD_DEFAULT), 'email' => $email, 'mail' => $m];
                redirect();
            } catch (RuntimeException $ex) { $error = 'Письмо не отправилось. ' . $ex->getMessage(); }
        }
        $view = 'setup';
    } elseif (!$config && $action === 'setup2' && !empty($_SESSION['setup'])) {
        $s = $_SESSION['setup'];
        if (isset($_POST['back'])) { unset($_SESSION['setup'], $_SESSION['otp']); redirect(); }
        if (!code_ok(trim((string)($_POST['otp'] ?? '')), 'setup')) { $error = 'Код не подошёл или устарел.'; $view = 'setup2'; if (($_SESSION['otp']['tries'] ?? 5) >= 5) { unset($_SESSION['setup'], $_SESSION['otp']); flash('Слишком много ошибок, начните заново.'); redirect(); } }
        else {
            $codes = []; $hashes = [];
            for ($i = 0; $i < 8; $i++) { $c = strtoupper(bin2hex(random_bytes(5))); $c = substr($c, 0, 5) . '-' . substr($c, 5); $codes[] = $c; $hashes[] = password_hash($c, PASSWORD_DEFAULT); }
            save_config(['user' => $s['user'], 'hash' => $s['hash'], 'email' => $s['email'], 'mail' => $s['mail'], 'recovery' => $hashes]);
            @unlink(SETUP_FILE);
            unset($_SESSION['setup']);
            log_event('Создан администратор');
            $_SESSION['codes'] = $codes;
            redirect('?codes=1');
        }
    } elseif ($config && $action === 'login') {
        if ($b = guard_blocked($ip)) $error = 'Вход временно заблокирован. Повторите через ' . wait_text($b);
        else {
            $okUser = hash_equals($config['user'], (string)($_POST['user'] ?? ''));
            $okPass = password_verify((string)($_POST['pass'] ?? ''), $config['hash']);
            if ($okUser && $okPass && (!EMAIL_2FA || empty($config['email']))) {
                guard_ok($ip);
                session_regenerate_id(true);
                $_SESSION = ['csrf' => bin2hex(random_bytes(32)), 'auth' => true, 't' => time(), 'start' => time(), 'ua' => $ua];
                log_event('Успешный вход');
                redirect();
            }
            if ($okUser && $okPass) {
                session_regenerate_id(true);
                $_SESSION['pre'] = true; $_SESSION['pre_t'] = time();
                try { send_code($config['mail'], $config['email'], 'login'); }
                catch (RuntimeException $ex) { $_SESSION['mailerr'] = 'Письмо с кодом не отправилось. Войдите по резервному коду.'; log_event('Ошибка отправки кода: ' . $ex->getMessage()); }
                redirect();
            }
            guard_fail($ip); log_event('Неверный пароль');
            usleep(random_int(300000, 700000));
            $error = 'Неверный логин или пароль.';
        }
        $view = 'login';
    } elseif ($config && $action === 'code' && $pre) {
        if ($b = guard_blocked($ip)) { $_SESSION = ['csrf' => $csrf]; $error = 'Вход временно заблокирован. Повторите через ' . wait_text($b); $view = 'login'; }
        else {
            $in = strtoupper(trim((string)($_POST['otp'] ?? '')));
            $ok = false;
            if (code_ok($in, 'login')) $ok = true;
            elseif (preg_match('/^[0-9A-F]{5}-[0-9A-F]{5}$/', $in)) {
                foreach ($config['recovery'] as $i => $hsh) if (password_verify($in, $hsh)) {
                    unset($config['recovery'][$i]); $config['recovery'] = array_values($config['recovery']);
                    save_config($config); $ok = true; log_event('Вход по резервному коду, осталось ' . count($config['recovery'])); break;
                }
            }
            if ($ok) {
                guard_ok($ip);
                session_regenerate_id(true);
                $_SESSION = ['csrf' => bin2hex(random_bytes(32)), 'auth' => true, 't' => time(), 'start' => time(), 'ua' => $ua];
                log_event('Успешный вход');
                redirect();
            }
            guard_fail($ip); log_event('Неверный код подтверждения');
            usleep(random_int(300000, 700000));
            $error = 'Неверный код.';
            $view = 'code';
        }
    } elseif ($config && $action === 'resend' && $pre) {
        $last = (int)($_SESSION['otp']['sent'] ?? 0);
        $_SESSION['resends'] = ($_SESSION['resends'] ?? 0) + 1;
        if (time() - $last < 60) $error = 'Повторно отправить можно через ' . (60 - (time() - $last)) . ' сек.';
        elseif ($_SESSION['resends'] > 3) $error = 'Лимит повторных отправок исчерпан. Войдите заново позже.';
        else { try { send_code($config['mail'], $config['email'], 'login'); $flash = 'Новый код отправлен.'; } catch (RuntimeException $ex) { $error = 'Письмо не отправилось. Войдите по резервному коду.'; } }
        $view = 'code';
    } elseif ($logged && $action === 'mail' && EMAIL_2FA) {
        $email = trim((string)($_POST['email'] ?? '')); $m = mail_from_post();
        if ($m['pass'] === '' && ($config['mail']['user'] ?? '') === $m['user']) $m['pass'] = (string)($config['mail']['pass'] ?? '');
        if (!password_verify((string)($_POST['old'] ?? ''), $config['hash'])) $error = 'Текущий пароль неверный.';
        elseif ($e = mail_check($m, $email)) $error = $e;
        else {
            try { send_code($m, $email, 'mail'); $_SESSION['newmail'] = ['email' => $email, 'mail' => $m]; flash('Код отправлен на ' . $email . '. Введите его ниже.'); redirect('?security=1'); }
            catch (RuntimeException $ex) { $error = 'Письмо не отправилось. ' . $ex->getMessage(); }
        }
        $view = 'security';
    } elseif ($logged && $action === 'mailconfirm' && !empty($_SESSION['newmail'])) {
        if (code_ok(trim((string)($_POST['otp'] ?? '')), 'mail')) {
            $config['email'] = $_SESSION['newmail']['email']; $config['mail'] = $_SESSION['newmail']['mail']; save_config($config);
            unset($_SESSION['newmail']); log_event('Изменена почта для кодов'); flash('Почта для кодов изменена.'); redirect('?security=1');
        }
        $error = 'Код не подошёл или устарел.'; $view = 'security';
    } elseif ($logged && $action === 'logout') {
        log_event('Выход'); $_SESSION = []; session_destroy(); redirect();
    } elseif ($logged && $action === 'save') {
        $T = TYPES[$type]; $list = read_json($T['file']);
        $id = (int)($_POST['id'] ?? 0); $idx = null;
        foreach ($list as $i => $n) if ((int)$n['id'] === $id) $idx = $i;
        $item = $idx !== null ? $list[$idx] : ['id' => array_reduce($list, fn($m, $n) => max($m, (int)$n['id']), 0) + 1, 'image' => ''];
        foreach (['title_ru' => 200, 'title_en' => 200, 'text_ru' => 10000, 'text_en' => 10000, 'author' => 120] as $k => $max) $item[$k] = mb_substr(trim((string)($_POST[$k] ?? '')), 0, $max);
        $item['svc'] = in_array($_POST['svc'] ?? '', array_keys(SVC_LIST), true) ? $_POST['svc'] : '';
        $d = (string)($_POST['date'] ?? ''); $dt = DateTime::createFromFormat('!Y-m-d', $d);
        $item['date'] = ($dt && $dt->format('Y-m-d') === $d) ? $d : date('Y-m-d');
        $item['published'] = !empty($_POST['published']);
        $miss = $type === 'reviews' ? ($item['author'] === '' || $item['text_ru'] === '') : $item['title_ru'] === '';
        if ($miss) { $error = $type === 'reviews' ? 'Укажите автора и текст отзыва.' : 'Укажите заголовок на русском.'; $view = 'form'; $edit = $item; }
        else {
            try {
                if ($type === 'docs') {
                    $doc = save_doc($_FILES['file'] ?? []);
                    if ($doc !== '') { remove_image((string)($item['file'] ?? '')); $item['file'] = $doc; }
                    if (empty($item['file'])) throw new RuntimeException('Прикрепите файл документа (PDF или фото).');
                }
                if ($T['image']) {
                    $img = save_image($_FILES['image'] ?? []);
                    if ($img !== '' || !empty($_POST['remove_image'])) { remove_image((string)$item['image']); $item['image'] = $img; }
                }
                if ($type === 'works') {
                    $photos = array_values(array_map('strval', (array)($item['photos'] ?? [])));
                    $del = array_map('strval', (array)($_POST['remove_photos'] ?? []));
                    foreach ($photos as $i => $ph) if (in_array($ph, $del, true)) { remove_image($ph); unset($photos[$i]); }
                    $photos = array_values($photos);
                    $up = $_FILES['photos'] ?? null;
                    if ($up && is_array($up['name'] ?? null)) {
                        foreach (array_keys($up['name']) as $i) {
                            if (count($photos) >= MAX_PHOTOS) throw new RuntimeException('В альбоме не больше ' . MAX_PHOTOS . ' фото.');
                            $one = ['name' => $up['name'][$i], 'type' => $up['type'][$i], 'tmp_name' => $up['tmp_name'][$i], 'error' => $up['error'][$i], 'size' => $up['size'][$i]];
                            $ph = save_image($one); if ($ph !== '') $photos[] = $ph;
                        }
                    }
                    $item['photos'] = $photos;
                }
                if ($idx !== null) $list[$idx] = $item; else $list[] = $item;
                write_json($T['file'], $list);
                flash($item['published'] ? 'Сохранено и опубликовано.' : 'Сохранено как черновик.');
                redirect('?type=' . $type);
            } catch (RuntimeException $e) { $error = $e->getMessage(); $view = 'form'; $edit = $item; }
        }
    } elseif ($logged && $action === 'delete') {
        $f = TYPES[$type]['file']; $list = read_json($f); $id = (int)($_POST['id'] ?? 0);
        foreach ($list as $i => $n) if ((int)$n['id'] === $id) { remove_image((string)($n['image'] ?? '')); remove_image((string)($n['file'] ?? '')); foreach ((array)($n['photos'] ?? []) as $ph) remove_image((string)$ph); unset($list[$i]); }
        write_json($f, array_values($list));
        flash('Удалено.'); redirect('?type=' . $type);
    } elseif ($logged && $action === 'toggle') {
        $f = TYPES[$type]['file']; $list = read_json($f); $id = (int)($_POST['id'] ?? 0);
        foreach ($list as $i => $n) if ((int)$n['id'] === $id) $list[$i]['published'] = empty($n['published']);
        write_json($f, $list); redirect('?type=' . $type);
    } elseif ($logged && $action === 'password') {
        $old = (string)($_POST['old'] ?? ''); $p = (string)($_POST['pass'] ?? '');
        if (!password_verify($old, $config['hash'])) $error = 'Текущий пароль неверный.';
        elseif (mb_strlen($p) < 12 || !preg_match('/\d/', $p) || !preg_match('/\p{L}/u', $p)) $error = 'Пароль: не короче 12 символов, буквы и цифры.';
        elseif ($p !== (string)($_POST['pass2'] ?? '')) $error = 'Пароли не совпадают.';
        else { $config['hash'] = password_hash($p, PASSWORD_DEFAULT); save_config($config); log_event('Пароль изменён'); flash('Пароль изменён.'); redirect('?security=1'); }
        $view = 'security';
    } elseif ($logged && $action === 'texts') {
        $G = require __DIR__ . '/texts_i18n.php'; $allowed = [];
        foreach ($G as $g) foreach ($g['keys'] as $it) $allowed[$it['k']] = true;
        $out = [];
        foreach ((array)($_POST['t'] ?? []) as $k => $v) {
            if (!isset($allowed[$k]) || !is_array($v)) continue;
            foreach (['ru', 'en'] as $l) { $x = trim(str_replace("\r", '', mb_substr((string)($v[$l] ?? ''), 0, 2000))); if ($x !== '') $out[$k][$l] = $x; }
        }
        write_json(TEXTS_FILE, $out); log_event('Изменены тексты сайта'); flash('Тексты сохранены.'); redirect('?texts=1');
    } elseif ($logged && $action === 'settings') {
        $st = load_settings(); $sec = (string)($_POST['section'] ?? '');
        if ($sec === 'contacts') {
            $ph = [];
            for ($i = 0; $i < 2; $i++) {
                $v = clean_header(mb_substr((string)($_POST["ph$i"] ?? ''), 0, 40));
                if ($v !== '') $ph[] = ['view' => $v, 'tel' => '+' . ltrim(preg_replace('/[^\d]/', '', $v), '+')];
            }
            $st['phones'] = $ph;
            $wa = preg_replace('/\D/', '', (string)($_POST['wa'] ?? ''));
            if ($wa !== '' && (strlen($wa) < 10 || strlen($wa) > 15)) $error = 'Номер WhatsApp: от 10 до 15 цифр, с кодом страны (7...).';
            elseif ($wa !== '') $st['wa'] = $wa;
            foreach (['ru', 'en'] as $l) $st['address'][$l] = mb_substr(trim((string)($_POST["addr_$l"] ?? '')), 0, 200);
            foreach (['ru', 'en'] as $l) $st['hours'][$l] = mb_substr(trim((string)($_POST["hours_$l"] ?? '')), 0, 120);
            $em = trim((string)($_POST['email'] ?? '')); if ($em !== '' && !filter_var($em, FILTER_VALIDATE_EMAIL)) $error = 'Неверный e-mail для сайта.'; else $st['email'] = $em;
            $lat = (float)str_replace(',', '.', (string)($_POST['lat'] ?? '')); $lon = (float)str_replace(',', '.', (string)($_POST['lon'] ?? ''));
            if ($lat < 40 || $lat > 56 || $lon < 46 || $lon > 88) $error = 'Координаты должны быть в пределах Казахстана (например 47.1069 и 51.9146).';
            else $st['map'] = ['lat' => round($lat, 6), 'lon' => round($lon, 6)];
        } elseif ($sec === 'req') {
            $q = fn($k, $n = 200) => mb_substr(trim((string)($_POST["r_$k"] ?? '')), 0, $n);
            foreach (['name', 'dir', 'legal'] as $k) foreach (['ru', 'en'] as $l) $st['req'][$k][$l] = $q("{$k}_$l");
            foreach (['bin', 'bank', 'iik', 'bik', 'kbe'] as $k) $st['req'][$k] = $q($k);
            
        } elseif ($sec === 'notify') {
            $email = trim((string)($_POST['lead_email'] ?? ''));
            if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) $error = 'Неверный адрес почты для заявок.';
            $st['lead_email'] = $email;
            $m = mail_from_post(); if ($m['pass'] === '') $m['pass'] = (string)$st['mail']['pass'];
            $st['mail'] = $m;
            $tok = trim((string)($_POST['tg_token'] ?? '')); if ($tok === '') $tok = (string)$st['tg']['token'];
            if (!empty($_POST['tg_clear'])) $tok = '';
            $st['tg'] = ['token' => $tok, 'chat' => trim((string)($_POST['tg_chat'] ?? ''))];
        } elseif ($sec === 'blocks') {
            $st['hide'] = array_values(array_diff(array_keys(SECTIONS), array_map('strval', (array)($_POST['show'] ?? []))));
        } elseif ($sec === 'services') {
            $mk = trim((string)($_POST['metrika'] ?? ''));
            if ($mk !== '' && !preg_match('/^\d{5,12}$/', $mk)) $error = 'Номер счётчика Метрики — только цифры.';
            else $st['metrika'] = $mk;
            $ts = trim((string)($_POST['ts_site'] ?? '')); $tsec = trim((string)($_POST['ts_secret'] ?? '')); if ($tsec === '') $tsec = (string)$st['turnstile']['secret'];
            if (!empty($_POST['ts_clear'])) { $ts = ''; $tsec = ''; }
            if ($ts !== '' && !preg_match('/^[\w-]{10,100}$/', $ts)) $error = 'Неверный ключ сайта Turnstile.';
            else $st['turnstile'] = ['site' => $ts, 'secret' => $tsec];
        }
        if (!$error) { write_json(SETTINGS_FILE, $st); log_event('Изменены настройки: ' . $sec); flash('Настройки сохранены.'); redirect('?settings=1'); }
        $view = 'settings';
    } elseif ($logged && ($action === 'test_mail' || $action === 'test_tg')) {
        $st = load_settings();
        try {
            if ($action === 'test_mail') { if ($st['lead_email'] === '') throw new RuntimeException('Сначала укажите почту для заявок и сохраните.'); send_mail($st['mail'], $st['lead_email'], 'Проверка отправки с сайта', "Это проверочное письмо. Если вы его видите — заявки будут приходить на эту почту."); }
            else tg_send((string)$st['tg']['token'], (string)$st['tg']['chat'], 'Проверка: уведомления о заявках с сайта работают.');
            flash($action === 'test_mail' ? 'Проверочное письмо отправлено на ' . $st['lead_email'] . '.' : 'Проверочное сообщение отправлено в Telegram.');
            redirect('?settings=1');
        } catch (RuntimeException $e) { $error = 'Не отправилось: ' . $e->getMessage(); $view = 'settings'; }
    } elseif ($logged && $action === 'lead_del') {
        $id = (int)($_POST['id'] ?? 0); $leads = array_values(array_filter(read_json(LEADS_FILE), fn($l) => (int)$l['id'] !== $id));
        write_json(LEADS_FILE, $leads); flash('Заявка удалена.'); redirect('?leads=1');
    } elseif ($logged && $action === 'lead_read') {
        $leads = read_json(LEADS_FILE); foreach ($leads as $i => $l) $leads[$i]['new'] = false;
        write_json(LEADS_FILE, $leads); redirect('?leads=1');
    } elseif ($logged && $action === 'newcodes' && EMAIL_2FA) {
        $codes = []; $hashes = [];
        for ($i = 0; $i < 8; $i++) { $c = strtoupper(bin2hex(random_bytes(5))); $c = substr($c, 0, 5) . '-' . substr($c, 5); $codes[] = $c; $hashes[] = password_hash($c, PASSWORD_DEFAULT); }
        $config['recovery'] = $hashes; save_config($config); log_event('Выпущены новые резервные коды');
        $_SESSION['codes'] = $codes; redirect('?codes=1');
    }
}

if ($_SERVER['REQUEST_METHOD'] === 'GET') {
    if ($logged && isset($_GET['new'])) { $view = 'form'; $edit = ['id' => 0, 'date' => date('Y-m-d'), 'published' => true]; }
    if ($logged && isset($_GET['edit'])) foreach (read_json(TYPES[$type]['file']) as $n) if ((int)$n['id'] === (int)$_GET['edit']) { $view = 'form'; $edit = $n; }
    if ($logged && isset($_GET['security'])) $view = 'security';
    if ($logged && isset($_GET['settings'])) $view = 'settings';
    if ($logged && isset($_GET['texts'])) $view = 'texts';
    if ($logged && isset($_GET['leads'])) $view = 'leads';
    if (isset($_GET['codes']) && !empty($_SESSION['codes'])) $view = 'codes';
}
if ($view === 'setup' && !is_file(SETUP_FILE)) $view = 'nosetup';
?><!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Панель управления</title>
__STYLE__
<style>
.otp{font:600 28px/1 ui-monospace,Consolas,monospace;letter-spacing:.3em;text-align:center}
.mf{border:1px solid var(--line);border-radius:8px;padding:16px 16px 4px;margin:4px 0 18px}.mf legend{font-weight:700;padding:0 6px}select{display:block;width:100%;margin-top:6px;font:16px system-ui,sans-serif;border:1px solid #cfd4d9;border-radius:6px;padding:10px 12px;min-height:44px;background:#fff}input[type=email]{display:block;width:100%;margin-top:6px;font:16px system-ui,sans-serif;border:1px solid #cfd4d9;border-radius:6px;padding:10px 12px;min-height:44px}details summary{list-style:none}details summary::-webkit-details-marker{display:none}
.qr{display:flex;gap:20px;align-items:center;flex-wrap:wrap;margin:8px 0 20px}
.qr #qr{background:#fff;padding:8px;border:1px solid var(--line);border-radius:8px;width:196px;height:196px}
.qr #qr svg,.qr #qr img{width:100%;height:100%}
.key{font:600 15px ui-monospace,Consolas,monospace;background:var(--card);padding:8px 10px;border-radius:6px;word-break:break-all}
.codes{display:grid;grid-template-columns:repeat(2,max-content);gap:8px 28px;font:600 18px ui-monospace,Consolas,monospace;margin:16px 0 20px}
.steps{padding-left:20px;margin:0 0 16px}.steps li{margin-bottom:6px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:8px 6px;border-top:1px solid var(--line)}th{color:var(--muted);font-weight:600}
.tabs{display:flex;gap:8px;flex-wrap:wrap}
.lead{grid-template-columns:minmax(0,1fr) auto}.ltxt{margin:8px 0 0;white-space:normal}
header{flex-wrap:wrap}
</style>
</head>
<body>
<header>
 <b><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><polygon points="23,12 17.5,21.5 6.5,21.5 1,12 6.5,2.5 17.5,2.5" fill="#006d3b"/><circle cx="12" cy="12" r="4.2" fill="#0b2e1e"/></svg>Панель управления</b>
 <?php if ($logged): ?>
 <?php foreach (TYPES as $k => $t): ?><a href="<?= SELF ?>?type=<?= $k ?>"><?= $t['label'] ?></a><?php endforeach; ?><?php $newLeads = count(array_filter(read_json(LEADS_FILE), fn($l) => !empty($l['new']))); ?><a href="<?= SELF ?>?leads=1">Заявки<?= $newLeads ? ' (' . $newLeads . ')' : '' ?></a><a href="<?= SELF ?>?texts=1">Тексты</a><a href="<?= SELF ?>?settings=1">Настройки</a><a href="<?= SELF ?>?security=1">Безопасность</a><a href="ru/" target="_blank" rel="noopener">Сайт</a>
 <form method="post"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><button class="btn dark" name="action" value="logout">Выйти</button></form>
 <?php endif; ?>
</header>
<main>
<?php if ($view === 'nosetup'): ?>
 <div class="box narrow"><h1>Установка недоступна</h1><p class="hint">Нет файла установки. Обратитесь к разработчику сайта.</p></div>

<?php elseif ($view === 'setup'): $MV = ['email' => $_POST['email'] ?? '', 'mode' => $_POST['m_mode'] ?? 'smtp', 'host' => $_POST['m_host'] ?? '', 'port' => $_POST['m_port'] ?? '465', 'secure' => $_POST['m_secure'] ?? 'ssl', 'user' => $_POST['m_user'] ?? '', 'from' => $_POST['m_from'] ?? '']; ?>
 <div class="box narrow" style="max-width:560px">
  <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
  <h1>Создание администратора</h1>
  <p class="hint"><?= EMAIL_2FA ? 'Шаг 1 из 2. Код установки вам передал разработчик. На указанную почту придёт код подтверждения.' : 'Код установки вам передал разработчик.' ?></p>
  <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <label>Код установки<input type="text" name="code" required></label>
   <label>Логин <span class="hint">не admin — придумайте свой</span><input type="text" name="user" required maxlength="32" value="<?= h($_POST['user'] ?? '') ?>"></label>
   <label>Пароль <span class="hint">от 12 символов, буквы и цифры</span><input type="password" name="pass" required minlength="12" autocomplete="new-password"></label>
   <label>Повторите пароль<input type="password" name="pass2" required minlength="12" autocomplete="new-password"></label>
   <?php if (EMAIL_2FA): ?>
   <fieldset class="mf">
    <legend>Почта для кодов входа</legend>
    <label>Куда присылать коды<input type="email" name="email" required value="<?= h($MV['email']) ?>"></label>
    <label>Способ отправки<select name="m_mode" id="m_mode"><option value="smtp"<?= $MV['mode'] === 'smtp' ? ' selected' : '' ?>>Через почтовый ящик (SMTP) — надёжно</option><option value="mail"<?= $MV['mode'] === 'mail' ? ' selected' : '' ?>>Встроенная почта хостинга — проще, может попадать в спам</option></select></label>
    <div id="smtp">
     <div class="grid"><label>Сервер SMTP<input type="text" name="m_host" placeholder="smtp.example.com" value="<?= h($MV['host']) ?>"></label>
     <label>Порт и шифрование<span style="display:flex;gap:8px"><input type="text" name="m_port" inputmode="numeric" style="max-width:90px" value="<?= h((string)$MV['port']) ?>"><select name="m_secure"><option value="ssl"<?= $MV['secure'] === 'ssl' ? ' selected' : '' ?>>SSL (465)</option><option value="tls"<?= $MV['secure'] === 'tls' ? ' selected' : '' ?>>STARTTLS (587)</option><option value="none"<?= $MV['secure'] === 'none' ? ' selected' : '' ?>>Без шифрования</option></select></span></label></div>
     <div class="grid"><label>Логин ящика<input type="text" name="m_user" placeholder="noreply@example.com" value="<?= h($MV['user']) ?>" autocomplete="off"></label>
     <label>Пароль ящика <span class="hint"><?= !empty($MV['keep']) ? 'пусто — оставить прежний' : 'лучше пароль приложения' ?></span><input type="password" name="m_pass" autocomplete="new-password"></label></div>
    </div>
    <label>Адрес отправителя <span class="hint">обычно совпадает с логином ящика</span><input type="email" name="m_from" value="<?= h($MV['from']) ?>"></label>
   </fieldset>
   <script>{const s=document.getElementById('m_mode'),b=document.getElementById('smtp');const f=()=>{b.hidden=s.value==='mail'};s.addEventListener('change',f);f();}</script>
   <?php endif; ?>
   <button class="btn" name="action" value="setup"><?= EMAIL_2FA ? 'Отправить код на почту' : 'Создать администратора' ?></button>
  </form>
 </div>

<?php elseif ($view === 'setup2'): ?>
 <div class="box narrow">
  <h1>Подтверждение почты</h1>
  <p class="hint">Шаг 2 из 2. Мы отправили 6-значный код на <b><?= h(mask($_SESSION['setup']['email'])) ?></b>. Если письма нет — проверьте «Спам».</p>
  <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <label>Код из письма<input class="otp" type="text" name="otp" inputmode="numeric" pattern="\d{6}" maxlength="6" required autofocus autocomplete="one-time-code"></label>
   <div class="tabs"><button class="btn" name="action" value="setup2">Завершить</button><button class="btn sec" name="action" value="setup2" formnovalidate onclick="this.form.insertAdjacentHTML('beforeend','<input type=hidden name=back value=1>')">Назад, исправить почту</button></div>
  </form>
 </div>

<?php elseif ($view === 'codes'): $codes = $_SESSION['codes']; unset($_SESSION['codes']); ?>
 <div class="box narrow" style="max-width:520px">
  <h1>Резервные коды</h1>
  <div class="msg err">Сохраните их сейчас — больше они показаны не будут.</div>
  <p class="hint">Если телефон потерян, войдите с паролем и одним из этих кодов вместо кода из приложения. Каждый код работает один раз. Храните отдельно от пароля.</p>
  <div class="codes"><?php foreach ($codes as $c): ?><span><?= h($c) ?></span><?php endforeach; ?></div>
  <a class="btn" href="<?= SELF ?>"><?= $config && $logged ? 'Готово' : 'Я сохранил, перейти ко входу' ?></a>
 </div>

<?php elseif ($view === 'login'): ?>
 <div class="box narrow">
  <h1>Вход</h1>
  <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
  <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
  <form method="post">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <label>Логин<input type="text" name="user" required autocomplete="username"></label>
   <label>Пароль<input type="password" name="pass" required autocomplete="current-password"></label>
   <button class="btn" name="action" value="login">Далее</button>
  </form>
 </div>

<?php elseif ($view === 'code'): ?>
 <div class="box narrow">
  <h1>Код подтверждения</h1>
  <p class="hint">Мы отправили 6-значный код на <b><?= h(mask($config['email'])) ?></b>. Код действует 10 минут. Если письма нет — проверьте «Спам» или введите резервный код вида XXXXX-XXXXX.</p>
  <?php if (!empty($_SESSION['mailerr'])): ?><div class="msg err"><?= h($_SESSION['mailerr']) ?></div><?php unset($_SESSION['mailerr']); endif; ?>
  <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
  <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <label>Код<input class="otp" type="text" name="otp" maxlength="11" required autofocus autocomplete="one-time-code"></label>
   <button class="btn" name="action" value="code">Войти</button>
  </form>
  <form method="post" style="margin-top:12px"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><button class="btn sec" name="action" value="resend">Отправить код ещё раз</button></form>
 </div>

<?php elseif ($view === 'leads'): $leads = read_json(LEADS_FILE); ?>
 <div class="top"><h1>Заявки с сайта</h1><?php if ($leads): ?><form method="post"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><button class="btn sec" name="action" value="lead_read">Отметить все прочитанными</button></form><?php endif; ?></div>
 <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
 <p class="hint">Заявки из формы обратной связи. По политике обработки данных удаляйте заявки, когда работа по ним завершена.</p>
 <div class="box">
  <?php if (!$leads): ?><p class="empty">Заявок пока нет.</p><?php endif; ?>
  <?php foreach ($leads as $l): ?>
   <div class="item lead">
    <div><h3><?= h($l['name'] ?: 'Без имени') ?> <?php if (!empty($l['new'])): ?><span class="tag on">Новая</span><?php endif; ?></h3>
     <div class="meta"><?= h(date('d.m.Y H:i', (int)$l['t'])) ?> · <?= h(strtoupper((string)$l['lang'])) ?> · <a href="tel:<?= h(preg_replace('/[^\d+]/', '', (string)$l['phone'])) ?>"><?= h($l['phone']) ?></a></div>
     <?php if (!empty($l['company']) || !empty($l['email'])): ?><p class="hint" style="margin:4px 0"><?= h(trim(($l['company'] ?? '') . ((!empty($l['company']) && !empty($l['email'])) ? ' · ' : '') . ($l['email'] ?? ''))) ?></p><?php endif; ?>
     <?php if ($l['comment'] !== ''): ?><p class="ltxt"><?= nl2br(h($l['comment'])) ?></p><?php endif; ?>
     <?php if (!empty($l['notify_error'])): ?><div class="meta" style="color:var(--bad)">Уведомление не ушло: <?= h($l['notify_error']) ?></div><?php endif; ?></div>
    <div class="acts">
     <a class="btn sec" href="https://wa.me/<?= h(preg_replace('/\D/', '', (string)$l['phone'])) ?>" target="_blank" rel="noopener">WhatsApp</a>
     <form method="post" onsubmit="return confirm('Удалить заявку?')"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="id" value="<?= (int)$l['id'] ?>"><button class="btn del" name="action" value="lead_del">Удалить</button></form>
    </div>
   </div>
  <?php endforeach; ?>
 </div>

<?php elseif ($view === 'texts'): $G = require __DIR__ . '/texts_i18n.php'; $TX = read_json(TEXTS_FILE); ?>
 <h2>Тексты сайта</h2>
 <p class="hint">Пустое поле — на сайте останется текст по умолчанию (он виден серым внутри поля). Если не заполнить английский вариант, будет показан текст по умолчанию на этом языке.</p>
 <form method="post">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
  <?php foreach ($G as $g): ?>
  <details class="tr box" style="margin-bottom:12px"><summary><?= h($g['title']) ?></summary>
   <?php foreach ($g['keys'] as $it): $k = $it['k']; $long = $it['long']; ?>
    <div style="margin:10px 0 14px"><b style="display:block;margin-bottom:6px"><?= h($it['label']) ?></b>
    <div class="grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">
    <?php foreach (['ru' => 'РУС', 'en' => 'ENG'] as $l => $ln): $val = (string)($TX[$k][$l] ?? ''); ?>
     <label style="font-weight:400"><span class="hint"><?= $ln ?></span><?php if ($long): ?><textarea name="t[<?= h($k) ?>][<?= $l ?>]" rows="4" maxlength="2000" placeholder="<?= h($it['def'][$l]) ?>"><?= h($val) ?></textarea><?php else: ?><input type="text" name="t[<?= h($k) ?>][<?= $l ?>]" maxlength="2000" placeholder="<?= h($it['def'][$l]) ?>" value="<?= h($val) ?>"><?php endif; ?></label>
    <?php endforeach; ?>
    </div></div>
   <?php endforeach; ?>
  </details>
  <?php endforeach; ?>
  <button class="btn" name="action" value="texts">Сохранить тексты</button>
 </form>
<?php elseif ($view === 'settings'): $st = load_settings(); $MV = ['email' => '', 'mode' => $st['mail']['mode'], 'host' => $st['mail']['host'], 'port' => $st['mail']['port'], 'secure' => $st['mail']['secure'], 'user' => $st['mail']['user'], 'from' => $st['mail']['from'], 'keep' => true]; ?>
 <div class="top"><h1>Настройки сайта</h1></div>
 <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
 <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
 <form class="box" method="post" style="margin-bottom:20px">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="section" value="blocks">
  <h2 style="margin-top:0">Блоки на сайте</h2>
  <p class="hint" style="margin-top:0">Снимите галочку, чтобы скрыть блок. Блоки «Наши работы» и «Нам доверяют» и так не показываются, пока в них ничего не добавлено.</p>
  <?php $hid = (array)($st['hide'] ?? []); foreach (SECTIONS as $k => $v): ?>
   <label class="chk"><input type="checkbox" name="show[]" value="<?= $k ?>"<?= in_array($k, $hid, true) ? '' : ' checked' ?>><?= h($v) ?></label>
  <?php endforeach; ?>
  <button class="btn" name="action" value="settings">Сохранить</button>
 </form>
 <form class="box" method="post" style="margin-bottom:20px" autocomplete="off">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="section" value="contacts">
  <h3 style="margin-top:0">Контакты</h3>
  <div class="grid">
   <label>Номер WhatsApp <span class="hint">с кодом страны, например 77011234567 — на него ведут все кнопки WhatsApp</span><input type="text" inputmode="tel" name="wa" value="<?= h((string)$st['wa']) ?>"></label>
   <span></span>
   <label>Телефон 1 <span class="hint">как показывать, например +7 (000) 123-45-67</span><input type="text" name="ph0" value="<?= h($st['phones'][0]['view'] ?? '') ?>"></label>
   <label>Телефон 2 <span class="hint">можно оставить пустым</span><input type="text" name="ph1" value="<?= h($st['phones'][1]['view'] ?? '') ?>"></label>
   <label>E-mail на сайте <span class="hint">показывается в контактах</span><input type="email" name="email" maxlength="120" value="<?= h($st['email']) ?>"></label>
   <span></span>
   <label>Адрес офиса (РУС)<input type="text" name="addr_ru" maxlength="200" value="<?= h($st['address']['ru']) ?>"></label>
   <label>Адрес офиса (ENG)<input type="text" name="addr_en" maxlength="200" value="<?= h($st['address']['en']) ?>"></label>
   <label>Часы работы (РУС) <span class="hint">пусто — как сейчас на сайте</span><input type="text" name="hours_ru" maxlength="120" placeholder="Пн–Пт 9:00–18:00, Сб 9:00–14:00" value="<?= h($st['hours']['ru']) ?>"></label>
   <label>Часы работы (ENG)<input type="text" name="hours_en" maxlength="120" value="<?= h($st['hours']['en']) ?>"></label>
   <label>Координаты для карты <span class="hint">широта и долгота — правый клик по точке в Яндекс Картах</span><span style="display:flex;gap:8px"><input type="text" name="lat" value="<?= h((string)$st['map']['lat']) ?>"><input type="text" name="lon" value="<?= h((string)$st['map']['lon']) ?>"></span></label>
  </div>
  <button class="btn" name="action" value="settings">Сохранить</button>
 </form>
<?php $RQ = $st['req']; ?>
 <form class="box" method="post" style="margin-bottom:20px" autocomplete="off">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="section" value="req">
  <h3 style="margin-top:0">Реквизиты <span class="hint">страница «Контакты»</span></h3>
  <div class="grid">
   <?php foreach (['name' => 'Наименование', 'dir' => 'Генеральный директор', 'legal' => 'Юридический адрес'] as $k => $lab): foreach (['ru' => 'РУС', 'en' => 'ENG'] as $l => $ln): ?>
   <label><?= $lab ?> (<?= $ln ?>)<input type="text" name="r_<?= $k ?>_<?= $l ?>" maxlength="200" value="<?= h((string)($RQ[$k][$l] ?? '')) ?>"></label>
   <?php endforeach; endforeach; ?>
   <label>Рег. номер (ИНН, БИН и т. п.)<input type="text" name="r_bin" maxlength="30" value="<?= h((string)$RQ['bin']) ?>"></label>
   <label>Банк<input type="text" name="r_bank" maxlength="200" value="<?= h((string)$RQ['bank']) ?>"></label>
   <label>Счёт (IBAN)<input type="text" name="r_iik" maxlength="34" value="<?= h((string)$RQ['iik']) ?>"></label>
   <label>БИК / SWIFT<input type="text" name="r_bik" maxlength="20" value="<?= h((string)$RQ['bik']) ?>"></label>
   <label>Код получателя<input type="text" name="r_kbe" maxlength="10" value="<?= h((string)$RQ['kbe']) ?>"></label>
  </div>
  <button class="btn" name="action" value="settings">Сохранить</button>
 </form>

 <form class="box" method="post" style="margin-bottom:20px" autocomplete="off">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="section" value="notify">
  <h3 style="margin-top:0">Куда присылать заявки</h3>
  <p class="hint">Заявки всегда сохраняются в разделе «Заявки». Почта и Telegram — дополнительные уведомления.</p>
  <label>Почта для заявок<input type="email" name="lead_email" value="<?= h($st['lead_email']) ?>"></label>
  <fieldset class="mf"><legend>Отправка писем</legend>
   <label>Способ отправки<select name="m_mode" id="m_mode"><option value="smtp"<?= $MV['mode'] === 'smtp' ? ' selected' : '' ?>>Через почтовый ящик (SMTP) — надёжно</option><option value="mail"<?= $MV['mode'] === 'mail' ? ' selected' : '' ?>>Встроенная почта хостинга — проще, может попадать в спам</option></select></label>
   <div id="smtp">
    <div class="grid"><label>Сервер SMTP<input type="text" name="m_host" placeholder="smtp.yandex.ru" value="<?= h($MV['host']) ?>"></label>
    <label>Порт и шифрование<span style="display:flex;gap:8px"><input type="text" name="m_port" inputmode="numeric" style="max-width:90px" value="<?= h((string)$MV['port']) ?>"><select name="m_secure"><option value="ssl"<?= $MV['secure'] === 'ssl' ? ' selected' : '' ?>>SSL (465)</option><option value="tls"<?= $MV['secure'] === 'tls' ? ' selected' : '' ?>>STARTTLS (587)</option><option value="none"<?= $MV['secure'] === 'none' ? ' selected' : '' ?>>Без шифрования</option></select></span></label></div>
    <div class="grid"><label>Логин ящика<input type="text" name="m_user" placeholder="noreply@example.com" value="<?= h($MV['user']) ?>"></label>
    <label>Пароль ящика <span class="hint"><?= $st['mail']['pass'] !== '' ? 'сохранён; пусто — оставить прежний' : 'лучше пароль приложения' ?></span><input type="password" name="m_pass" autocomplete="new-password"></label></div>
   </div>
   <label>Адрес отправителя<input type="email" name="m_from" value="<?= h($MV['from']) ?>"></label>
  </fieldset>
  <fieldset class="mf"><legend>Telegram</legend>
   <p class="hint" style="margin-top:0">Создайте бота у @BotFather и получите токен. Напишите боту любое сообщение, затем узнайте свой ID чата у бота @userinfobot. Для группы добавьте бота в группу.</p>
   <div class="grid"><label>Токен бота <span class="hint"><?= $st['tg']['token'] !== '' ? 'сохранён; пусто — оставить прежний' : '' ?></span><input type="password" name="tg_token" autocomplete="new-password"></label>
   <label>ID чата<input type="text" name="tg_chat" value="<?= h($st['tg']['chat']) ?>"></label></div>
   <?php if ($st['tg']['token'] !== ''): ?><label class="chk"><input type="checkbox" name="tg_clear" value="1">Отключить Telegram</label><?php endif; ?>
  </fieldset>
  <div class="tabs"><button class="btn" name="action" value="settings">Сохранить</button><button class="btn sec" name="action" value="test_mail" formnovalidate>Проверить почту</button><button class="btn sec" name="action" value="test_tg" formnovalidate>Проверить Telegram</button></div>
 </form>
 <script>{const s=document.getElementById('m_mode'),b=document.getElementById('smtp');const f=()=>{b.hidden=s.value==='mail'};s.addEventListener('change',f);f();}</script>

 <form class="box" method="post" style="margin-bottom:20px" autocomplete="off">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="section" value="services">
  <h3 style="margin-top:0">Статистика и защита формы</h3>
  <label>Номер счётчика Яндекс Метрики <span class="hint">только цифры; пусто — выключено</span><input type="text" inputmode="numeric" name="metrika" value="<?= h($st['metrika']) ?>"></label>
  <div class="grid"><label>Cloudflare Turnstile: ключ сайта (Site Key)<input type="text" name="ts_site" value="<?= h($st['turnstile']['site']) ?>"></label>
  <label>Секретный ключ (Secret Key) <span class="hint"><?= $st['turnstile']['secret'] !== '' ? 'сохранён; пусто — оставить прежний' : '' ?></span><input type="password" name="ts_secret" autocomplete="new-password"></label></div>
  <?php if ($st['turnstile']['site'] !== ''): ?><label class="chk"><input type="checkbox" name="ts_clear" value="1">Отключить капчу</label><?php endif; ?>
  <button class="btn" name="action" value="settings">Сохранить</button>
 </form>

<?php elseif ($view === 'security'): $log = array_slice(read_json(LOG_FILE), 0, 40); ?>
 <div class="top"><h1>Безопасность</h1></div>
 <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
 <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
 <div class="grid">
  <form class="box" method="post" style="margin-bottom:20px">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <h3 style="margin-top:0">Сменить пароль</h3>
   <label>Текущий пароль<input type="password" name="old" required autocomplete="current-password"></label>
   <label>Новый пароль<input type="password" name="pass" required minlength="12" autocomplete="new-password"></label>
   <label>Повторите<input type="password" name="pass2" required minlength="12" autocomplete="new-password"></label>
   <button class="btn" name="action" value="password">Сменить</button>
  </form>
  <?php if (EMAIL_2FA): ?>
  <div class="box" style="margin-bottom:20px">
   <h3 style="margin-top:0">Почта для кодов</h3>
   <p class="hint">Сейчас коды приходят на <b><?= h(mask($config['email'])) ?></b>.</p>
   <?php if (!empty($_SESSION['newmail'])): ?>
    <form method="post" autocomplete="off"><input type="hidden" name="csrf" value="<?= h($csrf) ?>">
     <label>Код из письма на <?= h($_SESSION['newmail']['email']) ?><input class="otp" type="text" name="otp" inputmode="numeric" maxlength="6" required></label>
     <button class="btn" name="action" value="mailconfirm">Подтвердить</button></form>
   <?php else: $MV = ['email' => $config['email'], 'mode' => $config['mail']['mode'], 'host' => $config['mail']['host'], 'port' => $config['mail']['port'], 'secure' => $config['mail']['secure'], 'user' => $config['mail']['user'], 'from' => $config['mail']['from'], 'keep' => true]; ?>
    <details><summary class="btn sec" style="cursor:pointer">Изменить почту или настройки отправки</summary>
     <form method="post" autocomplete="off" style="margin-top:16px"><input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <?php if (EMAIL_2FA): ?>
   <fieldset class="mf">
    <legend>Почта для кодов входа</legend>
    <label>Куда присылать коды<input type="email" name="email" required value="<?= h($MV['email']) ?>"></label>
    <label>Способ отправки<select name="m_mode" id="m_mode"><option value="smtp"<?= $MV['mode'] === 'smtp' ? ' selected' : '' ?>>Через почтовый ящик (SMTP) — надёжно</option><option value="mail"<?= $MV['mode'] === 'mail' ? ' selected' : '' ?>>Встроенная почта хостинга — проще, может попадать в спам</option></select></label>
    <div id="smtp">
     <div class="grid"><label>Сервер SMTP<input type="text" name="m_host" placeholder="smtp.example.com" value="<?= h($MV['host']) ?>"></label>
     <label>Порт и шифрование<span style="display:flex;gap:8px"><input type="text" name="m_port" inputmode="numeric" style="max-width:90px" value="<?= h((string)$MV['port']) ?>"><select name="m_secure"><option value="ssl"<?= $MV['secure'] === 'ssl' ? ' selected' : '' ?>>SSL (465)</option><option value="tls"<?= $MV['secure'] === 'tls' ? ' selected' : '' ?>>STARTTLS (587)</option><option value="none"<?= $MV['secure'] === 'none' ? ' selected' : '' ?>>Без шифрования</option></select></span></label></div>
     <div class="grid"><label>Логин ящика<input type="text" name="m_user" placeholder="noreply@example.com" value="<?= h($MV['user']) ?>" autocomplete="off"></label>
     <label>Пароль ящика <span class="hint"><?= !empty($MV['keep']) ? 'пусто — оставить прежний' : 'лучше пароль приложения' ?></span><input type="password" name="m_pass" autocomplete="new-password"></label></div>
    </div>
    <label>Адрес отправителя <span class="hint">обычно совпадает с логином ящика</span><input type="email" name="m_from" value="<?= h($MV['from']) ?>"></label>
   </fieldset>
   <script>{const s=document.getElementById('m_mode'),b=document.getElementById('smtp');const f=()=>{b.hidden=s.value==='mail'};s.addEventListener('change',f);f();}</script>
   <?php endif; ?>
      <label>Текущий пароль панели<input type="password" name="old" required autocomplete="current-password"></label>
      <button class="btn" name="action" value="mail">Отправить код проверки</button></form></details>
   <?php endif; ?>
  </div>
  <form class="box" method="post" style="margin-bottom:20px" onsubmit="return confirm('Старые резервные коды перестанут работать. Продолжить?')">
   <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
   <h3 style="margin-top:0">Резервные коды</h3>
   <p class="hint">Осталось кодов: <?= count($config['recovery']) ?> из 8.</p>
   <button class="btn sec" name="action" value="newcodes">Выпустить новые</button>
  </form>
  <?php endif; ?>
 </div>
 <div class="box"><h3 style="margin-top:0">Журнал входов</h3>
  <table><tr><th>Время</th><th>IP</th><th>Событие</th></tr>
  <?php foreach ($log as $l): ?><tr><td><?= h(date('d.m.Y H:i', (int)$l['t'])) ?></td><td><?= h($l['ip']) ?></td><td><?= h($l['ev']) ?></td></tr><?php endforeach; ?>
  </table></div>

<?php elseif ($view === 'form'): $isNew = empty($edit['id']); $T = TYPES[$type]; $rv = $type === 'reviews'; ?>
 <div class="top"><h1><?= h($T['label']) ?>: <?= $isNew ? 'добавление' : 'редактирование' ?></h1><a class="btn sec" href="<?= SELF ?>?type=<?= $type ?>">Назад к списку</a></div>
 <?php if ($error): ?><div class="msg err"><?= h($error) ?></div><?php endif; ?>
 <form class="box" method="post" enctype="multipart/form-data">
  <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
  <input type="hidden" name="type" value="<?= $type ?>">
  <input type="hidden" name="id" value="<?= (int)($edit['id'] ?? 0) ?>">
  <div class="grid">
  <?php if ($type === 'docs'): ?>
   <label>Название (РУС)<input type="text" name="title_ru" required maxlength="200" value="<?= h($edit['title_ru'] ?? '') ?>"></label>
   <label>Название (ENG)<input type="text" name="title_en" maxlength="200" value="<?= h($edit['title_en'] ?? '') ?>"></label>
   <label>Дата<input type="date" name="date" value="<?= h($edit['date'] ?? date('Y-m-d')) ?>"></label>
   <label>Файл <span class="hint">PDF до 10 МБ или фото<?= !empty($edit['file']) ? '; пусто — оставить прежний' : '' ?></span><input type="file" name="file" accept="application/pdf,image/jpeg,image/png,image/webp" style="margin-top:10px"></label>
   <?php if (!empty($edit['file'])): ?><p class="hint" style="align-self:end">Текущий файл: <a href="<?= h($edit['file']) ?>" target="_blank" rel="noopener">открыть</a></p><?php endif; ?>
  <?php elseif ($rv): ?>
   <label>Автор <span class="hint">имя, должность, компания</span><input type="text" name="author" required maxlength="120" value="<?= h($edit['author'] ?? '') ?>"></label>
   <label>Дата<input type="date" name="date" value="<?= h($edit['date'] ?? date('Y-m-d')) ?>"></label>
   <label>Текст отзыва (РУС)<textarea name="text_ru" required maxlength="3000"><?= h($edit['text_ru'] ?? '') ?></textarea></label>
   <label>Текст отзыва (ENG) <span class="hint">необязательно</span><textarea name="text_en" maxlength="3000"><?= h($edit['text_en'] ?? '') ?></textarea></label>
  <?php else: $wk = $type === 'works'; $trOpen = ($edit['title_en'] ?? '') . ($edit['text_en'] ?? '') !== ''; ?>
   <?php if ($wk): ?>
   <label>Вид работ<select name="svc"><?php foreach (SVC_LIST as $k => $v): ?><option value="<?= $k ?>"<?= ($edit['svc'] ?? '') === $k ? ' selected' : '' ?>><?= h($v) ?></option><?php endforeach; ?></select></label>
   <?php endif; ?>
   <label<?= $wk ? '' : ' class="full"' ?>>Дата<input type="date" name="date" value="<?= h($edit['date'] ?? date('Y-m-d')) ?>"></label>
   <label class="full"><?= $wk ? 'Название проекта' : ($type === 'clients' ? 'Название компании' : 'Заголовок') ?><input type="text" name="title_ru" required maxlength="200" value="<?= h($edit['title_ru'] ?? '') ?>"></label>
   <label class="full"><?= $wk ? 'Описание' : 'Текст' ?> <span class="hint"><?= $type === 'clients' ? 'необязательно' : 'абзацы разделяйте пустой строкой' ?></span><textarea name="text_ru" rows="8" maxlength="10000"><?= h($edit['text_ru'] ?? '') ?></textarea></label>
   <label class="full"><?= $wk ? 'Обложка проекта' : ($type === 'clients' ? 'Логотип' : 'Фото') ?> <span class="hint">JPG, PNG или WEBP, до 15 МБ<?= $wk ? '; если не выбрать — обложкой станет первое фото альбома' : '' ?></span><input type="file" name="image" accept="image/jpeg,image/png,image/webp" class="js-pv" data-pv="pv1"><div class="alb" id="pv1"></div></label>
  </div>
  <?php if (!empty($edit['image'])): ?>
   <div class="cur"><img src="<?= h($edit['image']) ?>" alt=""><label class="chk" style="margin:0"><input type="checkbox" name="remove_image" value="1">Удалить <?= $wk ? 'обложку' : 'фото' ?></label></div>
  <?php endif; ?>
  <?php if ($wk): ?>
   <label>Фотографии проекта <span class="hint">можно выбрать сразу несколько; до 15 МБ каждое, всего до <?= MAX_PHOTOS ?></span><input type="file" name="photos[]" multiple accept="image/jpeg,image/png,image/webp" class="js-pv" data-pv="pv2"><div class="alb" id="pv2"></div></label>
   <?php if (!empty($edit['photos'])): ?>
    <p class="hint" style="margin:4px 0 6px">Уже в альбоме (<?= count((array)$edit['photos']) ?>). Отметьте, что удалить:</p>
    <div class="alb"><?php foreach ((array)$edit['photos'] as $ph): ?><label><img src="<?= h((string)$ph) ?>" alt=""><span><input type="checkbox" name="remove_photos[]" value="<?= h((string)$ph) ?>">удалить</span></label><?php endforeach; ?></div>
   <?php endif; ?>
  <?php endif; ?>
  <details class="tr"<?= $trOpen ? ' open' : '' ?>><summary>Английский текст <span class="hint">необязательно — если пусто, на английской версии покажется русский</span></summary>
   <div class="grid">
    <label>Заголовок (ENG)<input type="text" name="title_en" maxlength="200" value="<?= h($edit['title_en'] ?? '') ?>"></label>
    <label>Текст (ENG)<textarea name="text_en" rows="6" maxlength="10000"><?= h($edit['text_en'] ?? '') ?></textarea></label>
   </div>
  </details>
  <script>document.querySelectorAll('.js-pv').forEach(i=>i.addEventListener('change',()=>{const b=document.getElementById(i.dataset.pv);b.innerHTML='';[...i.files].slice(0,60).forEach(f=>{const d=document.createElement('div'),m=document.createElement('img');m.src=URL.createObjectURL(f);d.append(m,document.createTextNode((f.size/1048576).toFixed(1)+' МБ'));if(f.size>15728640)d.className='big';b.append(d)})}))</script>
  <?php endif; ?>
  <?php if ($type === 'docs' || $rv): ?></div><?php endif; ?>
  <label class="chk"><input type="checkbox" name="published" value="1" <?= (!empty($edit['published']) || $isNew) ? 'checked' : '' ?>>Опубликовать на сайте</label>
  <button class="btn" name="action" value="save">Сохранить</button>
 </form>

<?php else: $T = TYPES[$type]; $list = load_items($T['file']); ?>
 <div class="tabs" style="margin-bottom:18px"><?php foreach (TYPES as $k => $t): ?><a class="btn <?= $k === $type ? 'dark' : 'sec' ?>" href="<?= SELF ?>?type=<?= $k ?>"><?= $t['label'] ?></a><?php endforeach; ?></div>
 <div class="top"><h1><?= h($T['label']) ?></h1><a class="btn" href="<?= SELF ?>?type=<?= $type ?>&amp;new=1"><?= h($T['add']) ?></a></div>
 <?php if ($flash): ?><div class="msg ok"><?= h($flash) ?></div><?php endif; ?>
 <?php if (EMAIL_2FA && !empty($config['email']) && count($config['recovery']) <= 2): ?><div class="msg err">Осталось мало резервных кодов. Выпустите новые в разделе «Безопасность».</div><?php endif; ?>
 <?php if ($type === 'works'): ?><p class="hint">Пока здесь пусто, на сайте показываются примеры работ. Как только опубликуете первую работу, примеры заменятся вашими.</p><?php endif; ?>
 <div class="box">
  <?php if (!$list): ?><p class="empty">Пока пусто. Нажмите «<?= h($T['add']) ?>».</p><?php endif; ?>
  <?php foreach ($list as $n): $ttl = $type === 'reviews' ? ($n['author'] ?? '') : ($n['title_ru'] ?? ''); ?>
   <div class="item">
    <?php $pic = $n['image'] ?? ''; if ($type === 'docs' && !str_ends_with((string)($n['file'] ?? ''), '.pdf')) $pic = $n['file'] ?? ''; ?>
    <div class="thumb" <?= $pic ? 'style="background-image:url(\'' . h($pic) . '\')"' : '' ?>><?= $pic ? '' : ($type === 'reviews' ? 'отзыв' : ($type === 'docs' ? 'PDF' : 'нет фото')) ?></div>
    <div><h3><?= h($ttl) ?></h3>
     <div class="meta"><?= h(date('d.m.Y', strtotime($n['date']))) ?><?= $type === 'works' && !empty($n['svc']) ? ' · ' . h(SVC_LIST[$n['svc']] ?? '') : '' ?><span class="tag <?= !empty($n['published']) ? 'on">Опубликовано' : 'off">Черновик' ?></span></div></div>
    <div class="acts">
     <a class="btn sec" href="<?= SELF ?>?type=<?= $type ?>&amp;edit=<?= (int)$n['id'] ?>">Изменить</a>
     <?php if (($type === 'news' || $type === 'works') && !empty($n['published'])): ?><a class="btn sec" href="ru/<?= $type ?>/<?= (int)$n['id'] ?>" target="_blank" rel="noopener">На сайте</a><?php endif; ?>
     <form method="post"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="type" value="<?= $type ?>"><input type="hidden" name="id" value="<?= (int)$n['id'] ?>"><button class="btn sec" name="action" value="toggle"><?= !empty($n['published']) ? 'Скрыть' : 'Опубликовать' ?></button></form>
     <form method="post" onsubmit="return confirm('Удалить безвозвратно?')"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="type" value="<?= $type ?>"><input type="hidden" name="id" value="<?= (int)$n['id'] ?>"><button class="btn del" name="action" value="delete">Удалить</button></form>
    </div>
   </div>
  <?php endforeach; ?>
 </div>
<?php endif; ?>
</main>
</body>
</html>
