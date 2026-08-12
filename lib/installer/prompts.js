import inquirer from 'inquirer';
import chalk from 'chalk';
import { applyOrangeTheme, ORANGE_PREFIX } from './orange-prompts.js';

applyOrangeTheme();

const DISCOVERY_CORE = [
  'yqn-refactor',
  'yqn-refactor-scout',
  'yqn-refactor-archaeologist',
  'yqn-refactor-detective',
  'yqn-refactor-architect',
  'yqn-refactor-writer',
  'yqn-refactor-reviewer',
  'yqn-refactor-visor',
  'yqn-refactor-tracer',
  'yqn-refactor-data-master',
  'yqn-refactor-design-system',
  'yqn-refactor-agents-help',
];

export const DISCOVERY_AGENT_IDS = DISCOVERY_CORE;

const P = { prefix: ORANGE_PREFIX };
const promptTitle = (number, message, suffix = 'none') => {
  const tail = suffix === 'checkbox' ? '\n\n' : suffix === 'list' ? '\n' : '';
  return `\n${number}. ${message}${tail}`;
};

export async function runInstallPrompts(detectedEngines) {
  const engineChoices = detectedEngines.map(e => ({
    name: `${e.name}${e.star ? '（推荐）' : ''}`,
    value: e.id,
    checked: e.detected,
  }));

  const answers = await inquirer.prompt([
    {
      ...P,
      type: 'checkbox',
      name: 'engines',
      message: promptTitle(1, '需要支持的引擎 Harness', 'checkbox'),
      choices: engineChoices,
      loop: false,
      pageSize: 12,
      validate: (selected) => selected.length > 0 || '请至少选择一个引擎.',
    },
    {
      ...P,
      type: 'input',
      name: 'project_name',
      message: promptTitle(2, '项目名称：'),
      default: process.cwd().split(/[\\/]/).pop(),
      validate: (v) => v.trim().length > 0 || '名称不能为空.',
    },
    {
      ...P,
      type: 'input',
      name: 'user_name',
      message: promptTitle(3, '代理应如何称呼你？'),
      validate: (v) => v.trim().length > 0 || '名称不能为空.',
    },
    {
      ...P,
      type: 'input',
      name: 'chat_language',
      message: promptTitle(4, '与代理交互所用语言：'),
      default: 'zh-cn',
    },
    {
      ...P,
      type: 'input',
      name: 'doc_language',
      message: promptTitle(5, '生成的文档与规约所用语言：'),
      default: '中文',
    },
    {
      ...P,
      type: 'input',
      name: 'output_folder',
      message: promptTitle(6, '规约输出目录：'),
      default: '_yqn_refactor_sdd',
    },
    {
      ...P,
      type: 'list',
      name: 'git_strategy',
      message: promptTitle(7, '如何处理 git 中的产物？', 'list'),
      loop: false,
      choices: [
        { name: '随项目提交（团队推荐）', value: 'commit' },
        { name: '加入 .gitignore（个人使用）', value: 'gitignore' },
      ],
    },
    {
      ...P,
      type: 'list',
      name: 'answer_mode',
      message: promptTitle(8, '你更倾向于如何回答代理的问题？', 'list'),
      loop: false,
      choices: [
        { name: '在聊天中回答（更快）', value: 'chat' },
        { name: '在 questions.md 文件中回答（更有条理）', value: 'file' },
      ],
    },
  ]);

  const agents = [...DISCOVERY_CORE];

  return {
    ...answers,
    teams: ['discovery'],
    agents,
  };
}

export async function askMergeStrategy(filePath) {
  const { strategy } = await inquirer.prompt([
    {
      ...P,
      type: 'list',
      name: 'strategy',
      message: `\n文件 "${filePath}" 已存在,如何处理？\n\n`,
      loop: false,
      choices: [
        { name: '合并：将 YQN-Refactor 内容追加到末尾', value: 'merge' },
        { name: '跳过：保留原文件不变', value: 'skip' },
      ],
    },
  ]);
  return strategy;
}
