import { existsSync } from 'fs';
import { join } from 'path';
import { readJsonSafe } from '../utils/json-safe.js';

export default async function status(args) {
  const { default: chalk } = await import('chalk');

  const statePath = join(process.cwd(), '.yqn-refactor', 'state.json');

  if (!existsSync(statePath)) {
    console.log(chalk.yellow('\n  当前目录未安装 YQN-Refactor.'));
    console.log('  请运行 ' + chalk.bold('npx yqn-refactor install') + ' 进行安装.\n');
    return;
  }

  const state = readJsonSafe(statePath);

  console.log(chalk.bold('\n  YQN-Refactor：状态\n'));
  console.log(`  项目：       ${chalk.cyan(state.project || '（未设置）')}`);
  console.log(`  用户：       ${chalk.cyan(state.user_name || '（未设置）')}`);
  console.log(`  版本：       ${chalk.cyan(state.version || '?')}`);
  console.log(`  当前阶段：   ${chalk.cyan(state.phase || '尚未开始')}`);
  console.log(`  对话语言：   ${chalk.cyan(state.chat_language || 'pt-br')}`);
  console.log(`  文档语言：   ${chalk.cyan(state.doc_language || 'pt-br')}`);

  if (state.completed?.length > 0) {
    console.log(`\n  已完成：${state.completed.map(f => chalk.hex('#ffa203')('✓ ' + f)).join('、')}`);
  }
  if (state.pending?.length > 0) {
    console.log(`  待办：  ${state.pending.map(f => chalk.gray('○ ' + f)).join('、')}`);
  }

  console.log();
}
