#!/usr/bin/env node

import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import chalk from 'chalk';
import { clearTerminalForLogo, renderLogo } from '../lib/utils/banner.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const pkg = JSON.parse(readFileSync(join(__dirname, '../package.json'), 'utf8'));

const [,, command, ...args] = process.argv;

const commands = {
  install:            () => import('../lib/commands/install.js'),
  update:             () => import('../lib/commands/update.js'),
  status:             () => import('../lib/commands/status.js'),
  uninstall:          () => import('../lib/commands/uninstall.js'),
  'add-agent':        () => import('../lib/commands/add-agent.js'),
  'add-engine':       () => import('../lib/commands/add-engine.js'),
  'export-diagrams':  () => import('../lib/commands/export-diagrams.js'),
};

if (!command || command === '--help' || command === '-h') {
  clearTerminalForLogo();
  console.log(renderLogo(chalk) + `

  yqn-refactor v${pkg.version}

  用法: npx yqn-refactor <命令>

  命令:
    install            在当前项目中安装 YQN-Refactor
    update             更新代理到最新版本
    status             显示当前分析状态
    uninstall          从项目中移除 YQN-Refactor
    add-agent          添加一个代理到项目
    add-engine         添加对一个引擎的支持
    export-diagrams    导出 Mermaid 图表为 SVG/PNG 图片
                       选项: --format=svg|png  --output=<目录>
                       依赖: npm install -g @mermaid-js/mermaid-cli

  主要工作流（安装后在聊天中使用）:
    /yqn-refactor          分析并文档化现有遗留系统

  文档: https://github.com/yqn/yqn-ai-refactor
  `);
  process.exit(0);
}

if (command === '--version' || command === '-v') {
  console.log(pkg.version);
  process.exit(0);
}

if (!commands[command]) {
  console.error(`\n  未知命令: "${command}"`);
  console.error('  执行 "npx yqn-refactor --help" 查看可用命令。\n');
  process.exit(1);
}

const mod = await commands[command]();
await mod.default(args);
