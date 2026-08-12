import { createHash } from 'crypto';
import { readFileSync, existsSync, writeFileSync, mkdirSync, statSync } from 'fs';
import { join, dirname } from 'path';
import { readJsonSafe } from '../utils/json-safe.js';

export function hashFile(filePath) {
  if (!existsSync(filePath)) return null;
  if (statSync(filePath).isDirectory()) return null;
  return createHash('sha256').update(readFileSync(filePath)).digest('hex');
}

// 接收相对路径；以相对 key 存入 manifest.
// 始终使用此签名 —— 切勿传入绝对路径.
export function buildManifest(projectRoot, relPaths) {
  const manifest = {};
  for (const relPath of relPaths) {
    const absPath = join(projectRoot, relPath);
    const hash = hashFile(absPath);
    if (hash) manifest[relPath] = hash;
  }
  return manifest;
}

export function saveManifest(projectRoot, manifest) {
  const manifestPath = join(projectRoot, '.yqn-refactor', '_config', 'files-manifest.json');
  mkdirSync(dirname(manifestPath), { recursive: true });
  writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf8');
}

export function loadManifest(projectRoot) {
  const manifestPath = join(projectRoot, '.yqn-refactor', '_config', 'files-manifest.json');
  if (!existsSync(manifestPath)) return {};
  try {
    return readJsonSafe(manifestPath);
  } catch {
    return {};
  }
}

// 返回 'intact' | 'modified' | 'missing'
export function fileStatus(projectRoot, relPath, originalHash) {
  const absPath = join(projectRoot, relPath);
  const current = hashFile(absPath);
  if (!current) return 'missing';
  return current === originalHash ? 'intact' : 'modified';
}

// 兼容保留
export function hasFileBeenModified(filePath, originalHash) {
  const current = hashFile(filePath);
  if (!current) return false;
  return current !== originalHash;
}
