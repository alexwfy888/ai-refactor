import { join, resolve } from 'path';
import { readFileSync, writeFileSync, existsSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname } from 'path';
import { detectEngines, ENGINES } from '../installer/detector.js';
import { checkExistingInstallation } from '../installer/validator.js';
import { runInstallPrompts } from '../installer/prompts.js';
import { Writer } from '../installer/writer.js';
import { buildManifest, saveManifest, loadManifest } from '../installer/manifest.js';
import { readJsonSafe } from '../utils/json-safe.js';
import { clearTerminalForLogo, renderYqnRefactorLogo } from '../utils/banner.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');

function getVersion() {
  try {
    const pkg = readJsonSafe(join(REPO_ROOT, 'package.json'));
    return pkg.version ?? '0.0.0';
  } catch {
    return '0.0.0';
  }
}

export default async function install(args) {
  const { default: chalk } = await import('chalk');
  const { default: ora } = await import('ora');

  const projectRoot = resolve(process.cwd());
  const version = getVersion();

  clearTerminalForLogo();
  console.log(renderYqnRefactorLogo(chalk));
  console.log('');
  console.log(chalk.gray('AI 驱动的逆向工程框架'));
  console.log('');
  console.log(chalk.bold('安装'));
  console.log('');

  // 检查是否已安装
  const existing = checkExistingInstallation(projectRoot);
  if (existing.installed) {
    console.log(chalk.yellow(`  YQN-Refactor 已安装 (v${existing.version}) 在此项目中.\n`));
    const { default: inquirer } = await import('inquirer');
    const { proceed } = await inquirer.prompt([{
      prefix: '',
      type: 'confirm',
      name: 'proceed',
      message: '\n是否要重新安装 / 更新配置?',
      default: false,
    }]);
    if (!proceed) {
      console.log(chalk.gray('\n  安装已取消.\n'));
      return;
    }
  }

  // 检测引擎
  const detectedEngines = detectEngines(projectRoot);
  const detected = detectedEngines.filter(e => e.detected).map(e => e.name).join(', ');
  if (detected) {
    console.log(chalk.gray(`检测到: ${detected}`));
    console.log('');
  }

  // 收集回答
  let answers;
  try {
    answers = await runInstallPrompts(detectedEngines);
  } catch (err) {
    if (err.isTtyError || err.message?.includes('cancel')) {
      console.log(chalk.gray('\n  安装已取消.\n'));
      return;
    }
    throw err;
  }

  const selectedEngines = ENGINES.filter(e => answers.engines.includes(e.id));
  const writer = new Writer(projectRoot);

  const spinner = ora({ text: '正在安装代理...', color: 'cyan' }).start();

  try {
    // 为每个 agent x engine 安装 skill
    for (const agent of answers.agents) {
      for (const engine of selectedEngines) {
        await writer.installSkill(agent, engine.skillsDir);
        if (engine.universalSkillsDir && engine.universalSkillsDir !== engine.skillsDir) {
          await writer.installSkill(agent, engine.universalSkillsDir);
        }
      }
    }

    // 在可能的交互式冲突提示前停止 spinner
    spinner.stop();

    // 安装每个 engine 的入口文件（去重共享文件）
    const seenEntryFiles = new Set();
    for (const engine of selectedEngines) {
      if (!engine.entryFile) continue;
      if (seenEntryFiles.has(engine.entryFile)) continue;
      seenEntryFiles.add(engine.entryFile);
      await writer.installEntryFile(engine);
    }

    spinner.start('正在创建 .yqn-refactor/ 结构...');

    // 创建 .yqn-refactor/ 结构
    writer.createYqnRefactorDir(answers, version);

    // 若为重装：更新现有 state.json 的 engines/agents/config
    if (existing.installed) {
      const statePath = join(projectRoot, '.yqn-refactor', 'state.json');
      if (existsSync(statePath)) {
        const s = readJsonSafe(statePath);
        s.engines = answers.engines;
        s.agents = answers.agents;
        s.answer_mode = answers.answer_mode;
        s.output_folder = answers.output_folder;
        writeFileSync(statePath, JSON.stringify(s, null, 2), 'utf8');
      }
    }

    // .gitignore
    if (answers.git_strategy === 'gitignore') {
      writer.updateGitignore(answers.output_folder);
    }

    writer.saveCreatedFiles();

    spinner.text = '正在生成清单...';

    // 清单使用相对路径，仅包含文件（不含目录）
    const existingManifest = existing.installed ? loadManifest(projectRoot) : {};
    const newManifest = buildManifest(projectRoot, writer.manifestPaths);
    saveManifest(projectRoot, { ...existingManifest, ...newManifest });

    spinner.succeed(chalk.hex('#ffa203')('安装完成!'));
  } catch (err) {
    spinner.fail(chalk.red('安装过程中出错.'));
    throw err;
  }

  // 摘要
  const engineNames = selectedEngines.map(e => e.name).join(', ');
  const discoveryInstalled = answers.agents;

  console.log('');
  console.log(chalk.bold('  摘要:'));
  console.log(`  ${chalk.cyan('项目:')}   ${answers.project_name}`);
  console.log(`  ${chalk.cyan('引擎:')}   ${engineNames}`);
  console.log(`  ${chalk.cyan('版本:')}   ${version}`);
  console.log('');
  console.log(chalk.bold('  已安装的代理:'));
  console.log(`  ${chalk.cyan('发现团队:')}      ${discoveryInstalled.length} 个代理`);
  console.log('');

  if (selectedEngines.length > 0) {
    const names = selectedEngines.map(e => e.name);
    const namesStr = names.length > 1
      ? names.slice(0, -1).join('、') + ' 或 ' + names.slice(-1)[0]
      : names[0];
    const hasSlashEngine = selectedEngines.some(e => e.id !== 'codex');
    const startCommand = hasSlashEngine ? '/yqn-refactor' : 'yqn-refactor';
    console.log(chalk.cyan(`  → 打开 ${namesStr} 并在聊天中输入: ${startCommand} 以开始发现`));
  }
  console.log('');
}
