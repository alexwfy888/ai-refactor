import { existsSync, readFileSync, rmSync, unlinkSync, statSync } from 'fs';
import { join, resolve } from 'path';
import { checkExistingInstallation } from '../installer/validator.js';
import { loadManifest, fileStatus } from '../installer/manifest.js';

export default async function uninstall(args) {
  const { default: chalk } = await import('chalk');
  const { default: inquirer } = await import('inquirer');

  const projectRoot = resolve(process.cwd());

  console.log(chalk.bold('\n  YQN-Refactor：卸载\n'));

  const existing = checkExistingInstallation(projectRoot);
  if (!existing.installed) {
    console.log(chalk.yellow('  当前目录未安装 YQN-Refactor.\n'));
    return;
  }

  const state = existing.state;
  const createdFiles = state.created_files ?? [];
  const outputFolder = state.output_folder ?? '_yqn_refactor_sdd';

  // 通过 manifest 对文件分类
  const manifest = loadManifest(projectRoot);
  const toRemove = [];
  const modifiedFiles = [];

  for (const relPath of createdFiles) {
    const hash = manifest[relPath];
    if (hash) {
      const status = fileStatus(projectRoot, relPath, hash);
      if (status === 'modified') {
        modifiedFiles.push(relPath);
        continue; // 单独处理
      }
    }
    const absPath = join(projectRoot, relPath);
    if (existsSync(absPath)) toRemove.push(relPath);
  }

  // 分类用于展示
  const skillEntries = toRemove.filter(f => f.replace(/\\/g, '/').includes('skills'));
  const entryFiles   = toRemove.filter(f =>
    ['CLAUDE.md', 'AGENTS.md', 'GEMINI.md', '.cursorrules', '.windsurfrules', '.gitignore']
      .some(name => f.endsWith(name))
  );
  const otherFiles   = toRemove.filter(f => !skillEntries.includes(f) && !entryFiles.includes(f));

  console.log('  即将删除的文件：\n');

  if (entryFiles.length > 0) {
    console.log(chalk.bold('  入口文件：'));
    entryFiles.forEach(f => console.log(chalk.red(`    ✗  ${f}`)));
  }
  if (skillEntries.length > 0) {
    const skillDirs = [...new Set(skillEntries.map(f =>
      f.replace(/\\/g, '/').split('/').slice(0, 3).join('/')
    ))];
    console.log(chalk.bold(`\n  Skills：`));
    skillDirs.forEach(d => console.log(chalk.red(`    ✗  ${d}/`)));
  }
  if (otherFiles.length > 0) {
    console.log(chalk.bold('\n  其他：'));
    otherFiles.forEach(f => console.log(chalk.red(`    ✗  ${f}`)));
  }

  console.log(chalk.bold('\n  目录：'));
  console.log(chalk.red('    ✗  .yqn-refactor/'));

  const outputDir = join(projectRoot, outputFolder);
  const hasOutputDir = existsSync(outputDir);
  if (hasOutputDir) {
    console.log(chalk.yellow(`    ?  ${outputFolder}/  （单独询问）`));
  }

  // 提示已修改的文件
  if (modifiedFiles.length > 0) {
    console.log(chalk.yellow(`\n  你修改过的 ${modifiedFiles.length} 个文件将被保留：`));
    modifiedFiles.forEach(f => console.log(chalk.gray(`    ✎  ${f}`)));
  }

  console.log('');

  // 显式确认
  const { confirmed } = await inquirer.prompt([{
    prefix: '',
    type: 'input',
    name: 'confirmed',
    message: `\n请输入 ${chalk.red('"remove"')} 以确认卸载：`,
    validate: (v) => v === 'remove' || '请精确输入 "remove" 以确认.',
  }]);

  if (confirmed !== 'remove') {
    console.log(chalk.gray('\n  卸载已取消.\n'));
    return;
  }

  let removed = 0;
  let errors = 0;

  for (const relPath of toRemove) {
    const absPath = join(projectRoot, relPath);
    try {
      if (existsSync(absPath)) {
        if (statSync(absPath).isDirectory()) {
          rmSync(absPath, { recursive: true, force: true });
        } else {
          unlinkSync(absPath);
        }
        removed++;
      }
    } catch {
      console.error(chalk.red(`    删除失败：${relPath}`));
      errors++;
    }
  }

  // 整体删除 .yqn-refactor/
  const yqnRefactorDir = join(projectRoot, '.yqn-refactor');
  try {
    if (existsSync(yqnRefactorDir)) {
      rmSync(yqnRefactorDir, { recursive: true, force: true });
      removed++;
    }
  } catch {
    console.error(chalk.red('    删除 .yqn-refactor/ 失败'));
    errors++;
  }

  // 输出目录——单独询问
  if (hasOutputDir) {
    console.log('');
    const { removeOutput } = await inquirer.prompt([{
      prefix: '',
      type: 'confirm',
      name: 'removeOutput',
      message: `\n是否同时删除规约目录 ${chalk.cyan(outputFolder + '/')}？`,
      default: false,
    }]);
    if (removeOutput) {
      try {
        rmSync(outputDir, { recursive: true, force: true });
        console.log(chalk.red(`  ✗  ${outputFolder}/ 已删除.`));
      } catch {
        console.error(chalk.red(`  删除 ${outputFolder}/ 失败`));
      }
    } else {
      console.log(chalk.gray(`  → ${outputFolder}/ 已保留.`));
    }
  }

  console.log('');
  if (errors === 0) {
    console.log(chalk.hex('#ffa203')('  YQN-Refactor 已成功卸载.\n'));
  } else {
    console.log(chalk.yellow(`  完成时出现 ${errors} 个错误,请检查上述文件.\n`));
  }
}
