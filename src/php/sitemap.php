<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
$https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https';
$base = ($https ? 'https://' : 'http://') . preg_replace('/[^a-z0-9.\-:]/i', '', (string)($_SERVER['HTTP_HOST'] ?? 'localhost'));
$xml = (string)@file_get_contents(__DIR__ . '/sitemap-static.xml');
$xml = preg_replace('#(<loc>|href=")https?://[^/<"]+#', '$1' . $base, $xml);
$add = '';
foreach (['news' => NEWS_FILE, 'works' => WORKS_FILE] as $t => $f) {
    foreach (load_items($f) as $n) {
        if (empty($n['published'])) continue;
        $id = (int)$n['id'];
        foreach (['ru', 'en'] as $L) {
            $add .= '  <url><loc>' . $base . "/$L/$t/$id</loc>";
            foreach (['ru' => 'ru', 'en' => 'en'] as $x => $hl) $add .= '<xhtml:link rel="alternate" hreflang="' . $hl . '" href="' . $base . "/$x/$t/$id" . '"/>';
            $add .= "<lastmod>" . htmlspecialchars((string)$n['date']) . "</lastmod></url>\n";
        }
    }
}
header('Content-Type: application/xml; charset=utf-8');
echo str_replace('</urlset>', $add . '</urlset>', $xml);
