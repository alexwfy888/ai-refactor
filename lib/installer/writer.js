import {
  existsSync, mkdirSync, writeFileSync,
  readFileSync, cpSync, appendFileSync,
  readdirSync, statSync,
} from 'fs';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';
import { askMergeStrategy } from './prompts.js';
import { readJsonSafe } from '../utils/json-safe.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');
const AGENTS_DIR = join(REPO_ROOT, 'agents');
const TEMPLATES_DIR = join(REPO_ROOT, 'templates');

export class Writer {
  constructor(projectRoot) {
    this.projectRoot = projectRoot;
    this.createdFiles = [];   // 目录 + 文件 —— 通过 state.json 用于卸载
    this.manifestPaths = [];  // 仅文件 —— 用于构建 SHA-256 清单
  }

  // 把绝对路径归一化为项目相对路径
  _rel(absPath) {
    return absPath
      .replace(this.projectRoot + '\\', '')
      .replace(this.projectRoot + '/', '');
  }

  // 注册路径以便卸载时跟踪（目录或文件）
  _register(absPath) {
    const rel = this._rel(absPath);
    if (!this.createdFiles.includes(rel)) this.createdFiles.push(rel);
    // 若为常规文件,也加入 manifest 跟踪
    try {
      if (!statSync(absPath).isDirectory()) {
        if (!this.manifestPaths.includes(rel)) this.manifestPaths.push(rel);
      }
    } catch { /* 忽略 */ }
  }

  // 递归地把目录中的单独文件注册到 manifest
  _registerFilesInDir(dirPath) {
    try {
      const entries = readdirSync(dirPath, { withFileTypes: true });
      for (const entry of entries) {
        const full = join(dirPath, entry.name);
        if (entry.isDirectory()) {
          this._registerFilesInDir(full);
        } else {
          const rel = this._rel(full);
          if (!this.manifestPaths.includes(rel)) this.manifestPaths.push(rel);
        }
      }
    } catch { /* 忽略 */ }
  }

  // 安全创建目录
  _mkdir(dir) {
    mkdirSync(dir, { recursive: true });
  }

  // 仅当文件不存在时写入
  _writeNew(filePath, content) {
    if (existsSync(filePath)) return false;
    this._mkdir(dirname(filePath));
    writeFileSync(filePath, content, 'utf8');
    this._register(filePath);
    return true;
  }

  // 为指定引擎安装某代理的 skills
  async installSkill(agentId, skillsDir) {
    const src = join(AGENTS_DIR, agentId);
    const dest = join(this.projectRoot, skillsDir, agentId);

    if (!existsSync(src)) {
      console.warn(`  代理未找到: ${agentId}`);
      return;
    }

    if (existsSync(dest)) return; // 已安装

    this._mkdir(dirname(dest));
    cpSync(src, dest, { recursive: true });
    this._register(dest);              // 目录 → 卸载跟踪
    this._registerFilesInDir(dest);    // 单独文件 → manifest 跟踪
  }

  // 安装某引擎的入口文件（CLAUDE.md、AGENTS.md 等）
  // force=true：静默覆盖（更新流程对完整文件使用）
  async installEntryFile(engine, { force = false } = {}) {
    if (!engine.entryFile || !engine.entryTemplate) return;

    const templatePath = join(TEMPLATES_DIR, 'engines', engine.entryTemplate);
    const destPath = join(this.projectRoot, engine.entryFile);

    if (!existsSync(templatePath)) return;

    const content = readFileSync(templatePath, 'utf8');

    if (!existsSync(destPath)) {
      this._mkdir(dirname(destPath));
      writeFileSync(destPath, content, 'utf8');
      this._register(destPath);
      return;
    }

    if (force) {
      this._mkdir(dirname(destPath));
      writeFileSync(destPath, content, 'utf8');
      this._register(destPath);
      return;
    }

    // 文件已存在 —— 询问用户（仅 merge 或 skip）
    const strategy = await askMergeStrategy(engine.entryFile);

    if (strategy === 'merge') {
      appendFileSync(destPath, '\n\n---\n\n' + content, 'utf8');
      // 不写入 createdFiles —— 文件原本已存在
    }
    // 'skip' → 什么也不做
  }

  // 创建 .yqn-refactor/ 内部结构
  createYqnRefactorDir(answers, version) {
    const yqnRefactorDir = join(this.projectRoot, '.yqn-refactor');
    const configDir = join(yqnRefactorDir, '_config');

    this._mkdir(yqnRefactorDir);
    this._mkdir(configDir);
    this._mkdir(join(yqnRefactorDir, 'context'));

    // state.json
    const stateTemplate = readFileSync(join(TEMPLATES_DIR, 'state.json'), 'utf8');
    const state = JSON.parse(stateTemplate.replace('{{VERSION}}', version));
    state.project = answers.project_name;
    state.user_name = answers.user_name;
    state.chat_language = answers.chat_language;
    state.doc_language = answers.doc_language;
    state.answer_mode = answers.answer_mode;
    state.output_folder = answers.output_folder;
    state.engines = answers.engines;
    state.agents = answers.agents;

    const statePath = join(yqnRefactorDir, 'state.json');
    this._writeNew(statePath, JSON.stringify(state, null, 2));

    // config.toml —— 用实际选择渲染
    const configTemplate = readFileSync(join(TEMPLATES_DIR, 'config.toml'), 'utf8');
    const agentsList = answers.agents.map(a => `  "${a}"`).join(',\n');
    const enginesList = answers.engines.map(e => `  "${e}"`).join(',\n');
    const config = configTemplate
      .replace('name = ""', `name = "${answers.project_name}"`)
      .replace('name = ""', `name = "${answers.user_name}"`)
      .replace('chat_language = "pt-br"', `chat_language = "${answers.chat_language}"`)
      .replace('doc_language = "pt-br"', `doc_language = "${answers.doc_language}"`)
      .replace('folder = "_yqn_refactor_sdd"', `folder = "${answers.output_folder}"`)
      .replace(
        /\[agents\]\r?\ninstalled = \[[\s\S]*?\]/,
        `[agents]\ninstalled = [\n${agentsList}\n]`
      )
      .replace('installed = []', `installed = [\n${enginesList}\n]`)
      .replace('answer_mode = "chat"', `answer_mode = "${answers.answer_mode}"`);

    this._writeNew(join(yqnRefactorDir, 'config.toml'), config);
    this._writeNew(join(yqnRefactorDir, 'config.user.toml'),
      readFileSync(join(TEMPLATES_DIR, 'config.user.toml'), 'utf8'));

    // plan.md
    const planTemplate = readFileSync(join(TEMPLATES_DIR, 'plan.md'), 'utf8');
    const plan = planTemplate
      .replace('{{PROJECT}}', answers.project_name)
      .replace('{{DATE}}', new Date().toISOString().split('T')[0]);

    this._writeNew(join(yqnRefactorDir, 'plan.md'), plan);

    // version
    this._writeNew(join(yqnRefactorDir, 'version'), version);

    // manifest.yaml
    this._writeNew(join(configDir, 'manifest.yaml'),
      `installation:\n  version: ${version}\n  installDate: ${new Date().toISOString()}\n  lastUpdated: ${new Date().toISOString()}\n\nengines:\n${answers.engines.map(e => `  - ${e}`).join('\n')}\n\nagents:\n${answers.agents.map(a => `  - ${a}`).join('\n')}\n`
    );
  }

  // 把 _yqn_refactor_sdd/ 与 .yqn-refactor/config.user.toml 加入 .gitignore
  updateGitignore(outputFolder) {
    const gitignorePath = join(this.projectRoot, '.gitignore');
    const lines = [
      '',
      '# YQN-Refactor',
      '.yqn-refactor/config.user.toml',
      `${outputFolder}/`,
    ].join('\n');

    if (existsSync(gitignorePath)) {
      const existing = readFileSync(gitignorePath, 'utf8');
      if (!existing.includes('# YQN-Refactor')) {
        appendFileSync(gitignorePath, lines, 'utf8');
      }
    } else {
      writeFileSync(gitignorePath, lines.trimStart(), 'utf8');
      this._register(gitignorePath);
    }
  }

  // 把已创建文件列表保存到 state.json
  saveCreatedFiles() {
    const statePath = join(this.projectRoot, '.yqn-refactor', 'state.json');
    if (!existsSync(statePath)) return;
    const state = readJsonSafe(statePath);
    state.created_files = [...new Set([...(state.created_files ?? []), ...this.createdFiles])];
    writeFileSync(statePath, JSON.stringify(state, null, 2), 'utf8');
  }
}
