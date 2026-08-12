import { existsSync, readFileSync, writeFileSync, readdirSync } from 'fs';
import { join, resolve } from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';
import { checkExistingInstallation } from '../installer/validator.js';
import { Writer } from '../installer/writer.js';
import { loadManifest, saveManifest, buildManifest } from '../installer/manifest.js';
import { ENGINES } from '../installer/detector.js';
import { applyOrangeTheme, ORANGE_PREFIX } from '../installer/orange-prompts.js';
import { readJsonSafe } from '../utils/json-safe.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');
const AGENTS_DIR = join(REPO_ROOT, 'agents');

const AGENT_LABELS = {
  'yqn-refactor-scout':            'Scout：侦察',
  'yqn-refactor-archaeologist':    'Archaeologist：考古挖掘',
  'yqn-refactor-detective':        'Detective：解读',
  'yqn-refactor-architect':        'Architect：架构综合',
  'yqn-refactor-writer':           'Writer：规约生成',
  'yqn-refactor-reviewer':         'Reviewer：规约评审与校验',
  'yqn-refactor-visor':            'Visor：通过截图分析 UI',
  'yqn-refactor-tracer':           'Tracer：通过 Playwright 在真实运行时动态追踪页面与接口',
  'yqn-refactor-data-master':      'Data Master：数据库分析',
  'yqn-refactor-design-system':    'Design System：设计令牌与主题',
  'yqn-refactor-agents-help':      'Agents Help：用类比解释代理',
};

export default async function addAgent(args) {
  const { default: chalk } = await import('chalk');
  const { default: inquirer } = await import('inquirer');
  applyOrangeTheme();

  const projectRoot = resolve(process.cwd());

  console.log(chalk.bold('\n  YQN-Refactor：添加代理\n'));

  const existing = checkExistingInstallation(projectRoot);
  if (!existing.installed) {
    console.log(chalk.yellow('  当前目录未安装 YQN-Refactor.'));
    console.log('  请运行 ' + chalk.bold('npx yqn-refactor install') + ' 进行安装.\n');
    return;
  }

  const state = existing.state;

  // 校验必填字段
  if (!Array.isArray(state.engines) || state.engines.length === 0) {
    console.log(chalk.red('  state.json 中没有配置任何引擎.'));
    console.log('  请先运行 ' + chalk.bold('npx yqn-refactor install') + ' 或 ' + chalk.bold('npx yqn-refactor add-engine') + '.\n');
    return;
  }

  const installedAgents = new Set(state.agents ?? []);
  const installedEngines = ENGINES.filter(e => state.engines.includes(e.id));

  let availableAgents = [];
  try {
    availableAgents = readdirSync(AGENTS_DIR, { withFileTypes: true })
      .filter(d => d.isDirectory())
      .map(d => d.name)
      .filter(name => !installedAgents.has(name));
  } catch {
    console.log(chalk.red('  无法读取 agents 文件夹.\n'));
    return;
  }

  if (availableAgents.length === 0) {
    console.log(chalk.hex('#ffa203')('  所有可用代理均已安装.\n'));
    return;
  }

  const choices = availableAgents.map(id => ({
    name: AGENT_LABELS[id] ?? id,
    value: id,
    checked: true,
  }));

  const { selected } = await inquirer.prompt([{
    prefix: ORANGE_PREFIX,
    type: 'checkbox',
    name: 'selected',
    message: '\n请选择要添加的代理：\n\n',
    choices,
    validate: (v) => v.length > 0 || '请至少选择一个代理.',
  }]);

  const writer = new Writer(projectRoot);

  for (const agent of selected) {
    for (const engine of installedEngines) {
      await writer.installSkill(agent, engine.skillsDir);
      if (engine.universalSkillsDir && engine.universalSkillsDir !== engine.skillsDir) {
        await writer.installSkill(agent, engine.universalSkillsDir);
      }
    }
    console.log(chalk.hex('#ffa203')(`  ✓  ${AGENT_LABELS[agent] ?? agent}`));
  }

  // 更新 state.json
  const statePath = join(projectRoot, '.yqn-refactor', 'state.json');
  const s = readJsonSafe(statePath);
  s.agents = [...new Set([...(s.agents ?? []), ...selected])];
  writeFileSync(statePath, JSON.stringify(s, null, 2), 'utf8');

  writer.saveCreatedFiles();

  // 用相对路径更新清单
  const existingManifest = loadManifest(projectRoot);
  const newManifest = buildManifest(projectRoot, writer.manifestPaths);
  saveManifest(projectRoot, { ...existingManifest, ...newManifest });

  console.log(chalk.bold(`\n  已成功添加 ${selected.length} 个代理.\n`));
}
