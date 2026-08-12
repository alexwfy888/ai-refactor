import { readFileSync, existsSync, mkdirSync, writeFileSync, readdirSync, statSync, unlinkSync } from 'fs';
import { join, resolve, isAbsolute, relative } from 'path';
import { execFileSync } from 'child_process';
import { tmpdir } from 'os';
import { readJsonSafe } from '../utils/json-safe.js';

const MMDC_TIMEOUT_MS = 60_000;

export default async function exportDiagrams(args) {
  const { default: chalk } = await import('chalk');
  const { default: ora } = await import('ora');

  const format = args.find(a => a.startsWith('--format='))?.split('=')[1] || 'svg';
  const customOutput = args.find(a => a.startsWith('--output='))?.split('=')[1];

  if (!['svg', 'png'].includes(format)) {
    console.error(chalk.red(`\n  无效格式：“${format}”. 请使用 --format=svg 或 --format=png\n`));
    process.exit(1);
  }

  const mmdc = findMmdc();
  if (!mmdc) {
    console.log(chalk.yellow('\n  未找到 @mermaid-js/mermaid-cli.'));
    console.log('  安装命令：' + chalk.bold('npm install -g @mermaid-js/mermaid-cli'));
    console.log('  然后运行：' + chalk.bold('npx yqn-refactor export-diagrams\n'));
    process.exit(1);
  }

  const statePath = join(process.cwd(), '.yqn-refactor', 'state.json');
  if (!existsSync(statePath)) {
    console.log(chalk.yellow('\n  当前目录未安装 YQN-Refactor.'));
    console.log('  请运行 ' + chalk.bold('npx yqn-refactor install') + ' 进行安装.\n');
    return;
  }

  const state = readJsonSafe(statePath);
  const outputFolder = state.output_folder || '_yqn_refactor_sdd';
  const sddPath = join(process.cwd(), outputFolder);

  if (!existsSync(sddPath)) {
    console.log(chalk.yellow(`\n  未找到输出目录：${outputFolder}`));
    console.log('  请先运行代理以生成产物.\n');
    return;
  }

  let diagramsDir;
  try {
    diagramsDir = customOutput
      ? resolveOutputDir(customOutput)
      : join(sddPath, 'diagrams');
  } catch (err) {
    console.error(chalk.red(`\n  ${err.message}\n`));
    process.exit(1);
  }

  mkdirSync(diagramsDir, { recursive: true });

  const spinner = ora(`正在 ${outputFolder} 中查找图表...`).start();
  const mdFiles = findMdFiles(sddPath);
  const blocks = [];

  for (const file of mdFiles) {
    const content = readFileSync(file, 'utf8');
    const found = extractMermaidBlocks(content);
    if (found.length > 0) {
      const rel = file.replace(sddPath, '').replace(/\\/g, '/').replace(/^\//, '');
      found.forEach((diagram, i) => blocks.push({ diagram, source: rel, index: i }));
    }
  }

  if (blocks.length === 0) {
    spinner.warn('未找到 Mermaid 图表，请先运行代理.');
    console.log();
    return;
  }

  spinner.succeed(`已找到 ${blocks.length} 个图表.`);
  console.log();

  let success = 0;
  let failed = 0;

  for (const { diagram, source, index } of blocks) {
    const baseName = source
      .replace(/\.md$/, '')
      .replace(/\//g, '-')
      .replace(/[^a-zA-Z0-9-_]/g, '_');
    const countForSource = blocks.filter(b => b.source === source).length;
    const suffix = countForSource > 1 ? `-${index + 1}` : '';
    const outName = `${baseName}${suffix}.${format}`;
    const outPath = join(diagramsDir, outName);
    const tmpFile = join(tmpdir(), `yqn-refactor-${Date.now()}-${index}.mmd`);
    const spin = ora(`  正在导出 ${outName}...`).start();

    try {
      writeFileSync(tmpFile, diagram, 'utf8');
      runMmdc(mmdc, ['-i', tmpFile, '-o', outPath]);
      spin.succeed(chalk.hex('#ffa203')(`  ✓ ${outName}`));
      success++;
    } catch (err) {
      const detail = err.stderr?.toString().split('\n')[0] || err.message;
      spin.fail(chalk.red(`  ✗ ${outName}: ${detail}`));
      failed++;
    } finally {
      try { unlinkSync(tmpFile); } catch {}
    }
  }

  console.log();
  console.log(chalk.bold('  导出完成：'));
  console.log(`  ${chalk.hex('#ffa203')(success + ' 个已导出')}${failed > 0 ? '  ' + chalk.red(failed + ' 个错误') : ''}`);
  console.log(`  目录：${chalk.cyan(diagramsDir)}\n`);
}

function resolveOutputDir(customOutput) {
  if (/[\n\r\0]/.test(customOutput)) {
    throw new Error('--output 无效：包含控制字符');
  }

  const target = isAbsolute(customOutput)
    ? resolve(customOutput)
    : resolve(process.cwd(), customOutput);

  const rel = relative(process.cwd(), target);
  if (rel.startsWith('..') || isAbsolute(rel)) {
    throw new Error(`--output 无效：路径必须位于项目内（${target}）`);
  }

  return target;
}

function runMmdc(mmdc, extraArgs) {
  execFileSync(mmdc.command, [...mmdc.prefixArgs, ...extraArgs], {
    stdio: 'pipe',
    shell: mmdc.shell,
    timeout: MMDC_TIMEOUT_MS,
    cwd: process.cwd(),
    windowsHide: true,
  });
}

function findMmdc() {
  const localJs = join(process.cwd(), 'node_modules', '@mermaid-js', 'mermaid-cli', 'src', 'cli.js');
  if (existsSync(localJs)) {
    return { command: process.execPath, prefixArgs: [localJs], shell: false };
  }

  const localBin = join(process.cwd(), 'node_modules', '.bin', 'mmdc');
  if (process.platform === 'win32') {
    const localCmd = localBin + '.cmd';
    if (existsSync(localCmd)) {
      return { command: localCmd, prefixArgs: [], shell: true };
    }
  }
  if (existsSync(localBin)) {
    return { command: localBin, prefixArgs: [], shell: false };
  }

  try {
    const finder = process.platform === 'win32' ? 'where' : 'which';
    const out = execFileSync(finder, ['mmdc'], { stdio: ['ignore', 'pipe', 'ignore'] })
      .toString().trim().split(/\r?\n/)[0];
    if (out && existsSync(out)) {
      const isWinScript = process.platform === 'win32' && /\.(cmd|bat)$/i.test(out);
      return { command: out, prefixArgs: [], shell: isWinScript };
    }
  } catch {}

  return null;
}

function findMdFiles(dir) {
  const results = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) {
      results.push(...findMdFiles(full));
    } else if (entry.endsWith('.md')) {
      results.push(full);
    }
  }
  return results;
}

function extractMermaidBlocks(content) {
  const regex = /```mermaid\n([\s\S]*?)```/g;
  const blocks = [];
  let match;
  while ((match = regex.exec(content)) !== null) {
    blocks.push(match[1].trim());
  }
  return blocks;
}
