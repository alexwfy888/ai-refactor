import { readFileSync } from 'fs';

// 容错地读取 UTF-8 JSON 文件：解析前剥离前导 BOM (U+FEFF).
// 部分 Windows 工具（Notepad、旧版 Out-File）保存 JSON 时会带 BOM,
// 而 Node 的 JSON.parse 会拒绝它. 在所有读取 state.json、
// 与 manifest.yaml 相邻的 JSON 或自身 JSON.stringify 路径之外的
// 用户可见 JSON 时,均使用本函数.
export function readJsonSafe(filePath) {
  return JSON.parse(readFileSync(filePath, 'utf8').replace(/^﻿/, ''));
}
