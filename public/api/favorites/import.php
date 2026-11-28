<?php
declare(strict_types=1);

/**
 * public/api/favorites/import.php
 * ---------------------------------------------------------------
 * Restores a favorites backup exported from another ChileMon install.
 *
 * - Requires an authenticated session and a valid CSRF token.
 * - Accepts a multipart JSON file with the chilemon-favorites envelope.
 * - Adds missing nodes only: existing favorites are never overwritten or
 *   deleted, so importing into a populated list is safe.
 * ---------------------------------------------------------------
 */

require_once __DIR__ . '/../../../config/app.php';
require_once ROOT_PATH . '/app/Auth/Auth.php';
require_once ROOT_PATH . '/app/Core/Database.php';
require_once ROOT_PATH . '/app/Core/RateLimiter.php';

use App\Auth\Auth;
use App\Core\Database;
use App\Core\RateLimiter;

header('Content-Type: application/json; charset=utf-8');

Auth::startSession();
if (!Auth::isLoggedIn()) {
    http_response_code(401);
    echo json_encode(['success' => false, 'error' => 'Unauthorized']);
    exit;
}

$token = (string)($_POST['csrf_token'] ?? '');
if (!Auth::validateCsrf($token)) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Bad Request']);
    exit;
}

try {
    RateLimiter::check('api-favorites-import', 10, 60);
} catch (\RuntimeException $e) {
    http_response_code(429);
    echo json_encode(['success' => false, 'error' => $e->getMessage()], JSON_UNESCAPED_UNICODE);
    exit;
}

$file = $_FILES['file'] ?? null;
if (
    !is_array($file)
    || ($file['error'] ?? UPLOAD_ERR_NO_FILE) !== UPLOAD_ERR_OK
    || !is_uploaded_file((string)($file['tmp_name'] ?? ''))
) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Archivo inválido'], JSON_UNESCAPED_UNICODE);
    exit;
}

if (($file['size'] ?? 0) > 1048576) {
    http_response_code(413);
    echo json_encode(['success' => false, 'error' => 'El archivo supera el límite de 1 MB'], JSON_UNESCAPED_UNICODE);
    exit;
}

$raw = file_get_contents((string)$file['tmp_name']);
if ($raw === false) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'No se pudo leer el archivo'], JSON_UNESCAPED_UNICODE);
    exit;
}

$data = json_decode($raw, true);
if (
    !is_array($data)
    || ($data['format'] ?? '') !== 'chilemon-favorites'
    || ($data['version'] ?? 0) !== 1
    || !is_array($data['items'] ?? null)
    || count($data['items']) > 500
) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Formato de respaldo no reconocido'], JSON_UNESCAPED_UNICODE);
    exit;
}

try {
    $db = Database::getConnection();
    $uid = Auth::getUserId();

    $stmt = $db->prepare("
        INSERT OR IGNORE INTO favorites (user_id, node_id, alias, description)
        VALUES (:uid, :node, :alias, :desc)
    ");

    $imported = 0;
    $skipped = 0;

    $db->beginTransaction();
    foreach ($data['items'] as $item) {
        if (!is_array($item)) {
            $skipped++;
            continue;
        }

        $node = trim((string)($item['node_id'] ?? ''));
        $node = preg_replace('/[^0-9A-Za-z_-]/', '', $node);
        if ($node === '' || strlen($node) < 3 || strlen($node) > 20) {
            $skipped++;
            continue;
        }

        $alias = substr(trim((string)($item['alias'] ?? '')), 0, 60);
        $desc = substr(trim((string)($item['description'] ?? '')), 0, 500);

        $stmt->execute([
            ':uid' => $uid,
            ':node' => $node,
            ':alias' => ($alias === '' ? null : $alias),
            ':desc' => ($desc === '' ? null : $desc),
        ]);
        $imported += $stmt->rowCount();
    }
    $db->commit();

    echo json_encode([
        'success'  => true,
        'imported' => $imported,
        'skipped'  => $skipped,
        'received' => count($data['items']),
    ], JSON_UNESCAPED_UNICODE);
} catch (Throwable $e) {
    if (isset($db) && $db->inTransaction()) {
        $db->rollBack();
    }
    http_response_code(500);
    echo json_encode(['success' => false, 'error' => $e->getMessage()]);
}
