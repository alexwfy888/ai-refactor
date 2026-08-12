#!/usr/bin/env node
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import process from 'node:process';
import { pathToFileURL } from 'node:url';

const HELP = `Capture a DOM/computed-style/layout snapshot for a page main-content root.

Usage:
  node capture-main-snapshot.mjs --url <url-or-html-file> --out <snapshot.json> [options]

Options:
  --screenshot <png>          Save a screenshot.
  --screenshot-mode <mode>    root, viewport, or full-page. Default: root.
  --selector <css>            Main-content selector. If omitted, infer one.
  --storage-state <json>      Load Playwright storage state if the file exists.
  --save-state <json>         Save Playwright storage state after capture/login.
  --action <type:selector>    Run before capture. Repeatable. Types: hover, focus, click, fill, press, wait.
  --headed                    Run headed Chromium.
  --login                     Run headed and wait for Enter before capture.
  --viewport <WxH>            Viewport size. Default: 1440x900.
  --wait-ms <number>          Extra wait after page load. Default: 1000.
  --timeout-ms <number>       Navigation timeout. Default: 30000.
  --channel <name>            Browser channel, for example chrome or msedge.
  --executable-path <path>    Browser executable path.
  --help                      Show this help.
`;

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') args.help = true;
    else if (arg === '--headed') args.headed = true;
    else if (arg === '--login') args.login = true;
    else if (arg.startsWith('--')) {
      const key = arg.slice(2).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      const value = argv[i + 1];
      if (!value || value.startsWith('--')) throw new Error(`Missing value for ${arg}`);
      if (key === 'action') {
        if (!args.action) args.action = [];
        args.action.push(value);
      } else {
        args[key] = value;
      }
      i += 1;
    } else {
      throw new Error(`Unexpected argument: ${arg}`);
    }
  }
  return args;
}

function requireArg(args, key) {
  if (!args[key]) throw new Error(`Missing required --${key.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}`);
}

function ensureParent(filePath) {
  fs.mkdirSync(path.dirname(path.resolve(filePath)), { recursive: true });
}

function toUrl(input) {
  if (/^https?:\/\//i.test(input) || /^file:\/\//i.test(input)) return input;
  return pathToFileURL(path.resolve(input)).href;
}

function parseViewport(raw) {
  const value = raw || '1440x900';
  const match = value.match(/^(\d+)x(\d+)$/i);
  if (!match) throw new Error(`Invalid --viewport '${value}', expected WxH such as 1440x900`);
  return { width: Number(match[1]), height: Number(match[2]) };
}

function safeJsonWrite(filePath, value) {
  ensureParent(filePath);
  fs.writeFileSync(filePath, `${JSON.stringify(value, null, 2)}\n`, 'utf8');
}

async function waitForEnter(message) {
  const readline = await import('node:readline/promises');
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  await rl.question(message);
  rl.close();
}

async function runAction(page, rawAction) {
  const [type, rest = ''] = rawAction.split(/:(.*)/s);
  const actionType = type.trim().toLowerCase();
  const value = rest.trim();
  if (!actionType) throw new Error(`Invalid --action '${rawAction}'`);

  if (actionType === 'wait') {
    await page.waitForTimeout(Number(value || 500));
    return;
  }

  if (actionType === 'press') {
    const [selector, key] = value.split(/=(.*)/s);
    if (!selector || !key) throw new Error(`Invalid press action '${rawAction}', expected press:selector=Key`);
    await page.locator(selector).first().press(key);
    return;
  }

  if (actionType === 'fill') {
    const [selector, text] = value.split(/=(.*)/s);
    if (!selector) throw new Error(`Invalid fill action '${rawAction}', expected fill:selector=value`);
    await page.locator(selector).first().fill(text || '');
    return;
  }

  if (!value) throw new Error(`Invalid ${actionType} action '${rawAction}', expected ${actionType}:selector`);
  const locator = page.locator(value).first();
  if (actionType === 'hover') await locator.hover();
  else if (actionType === 'focus') await locator.focus();
  else if (actionType === 'click') await locator.click();
  else throw new Error(`Unsupported action type '${actionType}' in '${rawAction}'`);
}

async function main() {
  let args;
  try {
    args = parseArgs(process.argv.slice(2));
  } catch (error) {
    console.error(error.message);
    console.error(HELP);
    process.exit(2);
  }

  if (args.help) {
    process.stdout.write(HELP);
    return;
  }

  try {
    requireArg(args, 'url');
    requireArg(args, 'out');
  } catch (error) {
    console.error(error.message);
    console.error(HELP);
    process.exit(2);
  }

  let chromium;
  try {
    const require = createRequire(import.meta.url);
    ({ chromium } = require('playwright'));
  } catch (error) {
    try {
      ({ chromium } = await import('playwright'));
    } catch (importError) {
      console.error('Cannot import the playwright package. Install it in the target repo, set NODE_PATH to a node_modules directory that contains Playwright, or use an existing Playwright runner.');
      console.error(`Original error: ${importError.message || error.message}`);
      process.exit(3);
    }
  }

  const viewport = parseViewport(args.viewport);
  const waitMs = Number(args.waitMs || 1000);
  const timeoutMs = Number(args.timeoutMs || 30000);
  const url = toUrl(args.url);
  const statePath = args.storageState || args.saveState;
  const contextOptions = { viewport };

  if (args.storageState && fs.existsSync(args.storageState)) {
    contextOptions.storageState = args.storageState;
  }

  const launchOptions = { headless: !(args.headed || args.login) };
  if (args.channel) launchOptions.channel = args.channel;
  if (args.executablePath) launchOptions.executablePath = args.executablePath;

  let browser;
  try {
    browser = await chromium.launch(launchOptions);
  } catch (error) {
    if (!args.channel && !args.executablePath && /Executable doesn't exist|executable/i.test(String(error.message || error))) {
      console.warn('Bundled Playwright browser is unavailable; retrying with the installed Chrome channel.');
      browser = await chromium.launch({ ...launchOptions, channel: 'chrome' });
    } else {
      throw error;
    }
  }
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();
  page.setDefaultTimeout(timeoutMs);

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: timeoutMs });
    await page.waitForTimeout(waitMs);
    await page.waitForLoadState('networkidle', { timeout: Math.min(timeoutMs, 5000) }).catch(() => {});

    if (args.login) {
      await waitForEnter('Complete login in the opened browser, navigate back to the target page if needed, then press Enter to capture... ');
      await page.waitForTimeout(waitMs);
    }

    for (const action of args.action || []) {
      await runAction(page, action);
      await page.waitForTimeout(waitMs);
    }
    await page.waitForLoadState('networkidle', { timeout: Math.min(timeoutMs, 3000) }).catch(() => {});

    const rootInfo = await page.evaluate(({ selector }) => {
      const candidates = [
        '[data-parity-root]',
        '[data-page-root]',
        '.prototype-main',
        '.page-root',
        '.page-content',
        '.main-content',
        '.content-main',
        'main',
        '[role="main"]',
        '.ant-pro-page-container',
        '.ant-layout-content',
        '.el-main',
        '.vben-page-wrapper',
        '#root main',
        '#app main',
      ];

      function visibleScore(el) {
        if (!el || !(el instanceof Element)) return -1;
        const rect = el.getBoundingClientRect();
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || rect.width < 20 || rect.height < 20) return -1;
        const area = rect.width * rect.height;
        const shellArea = Array.from(el.querySelectorAll('header, nav, aside, footer, [role="navigation"], .sidebar, .sider, .navbar, .header'))
          .reduce((sum, child) => {
            const r = child.getBoundingClientRect();
            return sum + Math.max(0, r.width * r.height);
          }, 0);
        const bodyArea = Math.max(1, document.documentElement.clientWidth * document.documentElement.clientHeight);
        const shellPenalty = shellArea / Math.max(1, area);
        const bodyPenalty = area > bodyArea * 0.94 ? bodyArea * 0.25 : 0;
        return area - shellArea * 1.5 - bodyPenalty - shellPenalty * 10000;
      }

      function cssPath(el) {
        if (el.id) return `#${CSS.escape(el.id)}`;
        const parts = [];
        let node = el;
        while (node && node.nodeType === Node.ELEMENT_NODE && node !== document.body) {
          let part = node.localName;
          if (node.classList.length) part += `.${Array.from(node.classList).slice(0, 2).map((c) => CSS.escape(c)).join('.')}`;
          const parent = node.parentElement;
          if (parent) {
            const same = Array.from(parent.children).filter((child) => child.localName === node.localName);
            if (same.length > 1) part += `:nth-of-type(${same.indexOf(node) + 1})`;
          }
          parts.unshift(part);
          node = parent;
        }
        return parts.length ? parts.join(' > ') : 'body';
      }

      let root = null;
      let source = 'selector';
      let warning = '';
      if (selector) {
        root = document.querySelector(selector);
        if (!root) throw new Error(`Selector not found: ${selector}`);
      } else {
        const scored = [];
        for (const candidate of candidates) {
          for (const el of document.querySelectorAll(candidate)) {
            scored.push({ el, selector: candidate, score: visibleScore(el) });
          }
        }
        scored.sort((a, b) => b.score - a.score);
        const best = scored.find((item) => item.score > 0);
        if (best) {
          root = best.el;
          source = best.selector;
        } else {
          root = document.body;
          source = 'body-fallback';
          warning = 'Could not infer a page content root; body was used and may include the outer shell.';
        }
      }

      document.querySelectorAll('[data-codex-main-root="1"]').forEach((el) => el.removeAttribute('data-codex-main-root'));
      root.setAttribute('data-codex-main-root', '1');
      const rect = root.getBoundingClientRect();
      return {
        selectorUsed: '[data-codex-main-root="1"]',
        selectorSource: selector || source,
        cssPath: cssPath(root),
        warning,
        bbox: {
          x: Math.round(rect.left * 100) / 100,
          y: Math.round(rect.top * 100) / 100,
          width: Math.round(rect.width * 100) / 100,
          height: Math.round(rect.height * 100) / 100,
        },
      };
    }, { selector: args.selector || '' });

    const snapshot = await page.evaluate(({ rootSelector, inputUrl, finalUrl, viewport, rootInfo }) => {
      const styleKeys = [
        'display', 'position', 'box-sizing', 'float', 'clear',
        'flex-direction', 'flex-wrap', 'justify-content', 'align-items', 'align-content', 'flex', 'flex-grow', 'flex-shrink', 'flex-basis', 'gap', 'row-gap', 'column-gap',
        'grid-template-columns', 'grid-template-rows', 'grid-auto-flow', 'grid-column', 'grid-row',
        'width', 'height', 'min-width', 'min-height', 'max-width', 'max-height',
        'margin-top', 'margin-right', 'margin-bottom', 'margin-left',
        'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
        'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width',
        'border-top-style', 'border-right-style', 'border-bottom-style', 'border-left-style',
        'border-top-color', 'border-right-color', 'border-bottom-color', 'border-left-color',
        'border-style', 'border-color', 'border-radius',
        'outline-width', 'outline-style', 'outline-color', 'outline-offset',
        'font-family', 'font-size', 'font-weight', 'line-height', 'letter-spacing', 'text-align', 'text-decoration-line', 'text-transform', 'white-space',
        'color', 'background-color', 'background-image', 'background-size', 'background-position', 'background-repeat', 'background-clip', 'background-origin', 'background-blend-mode',
        'mask-image', '-webkit-mask-image', 'box-shadow', 'text-shadow', 'opacity', 'filter', 'backdrop-filter', '-webkit-backdrop-filter', 'mix-blend-mode',
        'object-fit', 'object-position', 'fill', 'stroke', 'stroke-width',
        'overflow', 'overflow-x', 'overflow-y', 'overscroll-behavior', 'scroll-behavior', 'scrollbar-color', 'scrollbar-width', 'scrollbar-gutter',
        'z-index', 'transform', 'visibility', 'cursor',
      ];
      const root = document.querySelector(rootSelector);
      if (!root) throw new Error(`Root disappeared: ${rootSelector}`);
      const rootRect = root.getBoundingClientRect();
      const skipTags = new Set(['SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT']);
      const round = (n) => Math.round(n * 100) / 100;
      const compact = (value, max = 240) => String(value || '').replace(/\s+/g, ' ').trim().slice(0, max);

      function attrsFor(el) {
        const names = ['id', 'class', 'role', 'aria-label', 'aria-expanded', 'aria-selected', 'aria-disabled', 'title', 'type', 'name', 'placeholder', 'value', 'disabled', 'readonly', 'checked', 'selected', 'alt', 'href', 'src', 'srcset', 'data-testid', 'data-test', 'data-cy'];
        const attrs = {};
        for (const name of names) {
          if (el.hasAttribute(name)) attrs[name] = el.getAttribute(name);
        }
        return attrs;
      }

      function directText(el) {
        return compact(Array.from(el.childNodes)
          .filter((node) => node.nodeType === Node.TEXT_NODE)
          .map((node) => node.textContent)
          .join(' '));
      }

      function elementPath(el) {
        const parts = [];
        let node = el;
        while (node && node !== root && node.nodeType === Node.ELEMENT_NODE) {
          const parent = node.parentElement;
          const index = parent ? Array.from(parent.children).filter((child) => child.tagName === node.tagName).indexOf(node) + 1 : 1;
          parts.unshift(`${node.tagName.toLowerCase()}[${index}]`);
          node = parent;
        }
        return `/${parts.join('/')}` || '/';
      }

      function pxNumber(value) {
        const parsed = Number.parseFloat(String(value || '').replace('px', ''));
        return Number.isFinite(parsed) ? parsed : 0;
      }

      function pseudoStylesFor(el, pseudo) {
        const computed = window.getComputedStyle(el, pseudo);
        const keys = ['display', 'width', 'height', 'content', 'font-family', 'font-size', 'color', 'background-color', 'opacity', 'border-radius', 'border-color', 'border-width', 'box-shadow', 'text-shadow', 'filter'];
        const result = {};
        for (const key of keys) result[key] = computed.getPropertyValue(key);
        return result;
      }

      function normalizeAssetUrl(value) {
        const text = String(value || '').trim();
        if (!text || text === 'none') return '';
        return text.replace(/^url\(["']?/, '').replace(/["']?\)$/, '');
      }

      function svgSignature(el) {
        const parts = [];
        const viewBox = el.getAttribute('viewBox');
        if (viewBox) parts.push(`viewBox=${viewBox}`);
        for (const child of Array.from(el.querySelectorAll('use,path,circle,rect,line,polyline,polygon,ellipse')).slice(0, 60)) {
          const attrs = ['href', 'xlink:href', 'd', 'points', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height', 'fill', 'stroke', 'stroke-width', 'opacity', 'fill-opacity', 'stroke-opacity', 'filter'];
          const item = [child.tagName.toLowerCase()];
          for (const name of attrs) {
            const value = child.getAttribute(name);
            if (value) item.push(`${name}=${value}`);
          }
          parts.push(item.join('|'));
        }
        return compact(parts.join(';'), 2000);
      }

      function imageAlphaSignature(img) {
        const signature = {
          alphaAverage: null,
          alphaTransparentRatio: null,
          alphaSemiTransparentRatio: null,
          pixelSampleHash: '',
          alphaSampleError: '',
        };
        try {
          if (!img.complete || !img.naturalWidth || !img.naturalHeight) return signature;
          const size = 24;
          const canvas = document.createElement('canvas');
          canvas.width = size;
          canvas.height = size;
          const ctx = canvas.getContext('2d', { willReadFrequently: true });
          ctx.drawImage(img, 0, 0, size, size);
          const data = ctx.getImageData(0, 0, size, size).data;
          let alphaSum = 0;
          let transparent = 0;
          let semiTransparent = 0;
          let hash = 2166136261;
          for (let i = 0; i < data.length; i += 4) {
            const r = data[i];
            const g = data[i + 1];
            const b = data[i + 2];
            const a = data[i + 3];
            alphaSum += a;
            if (a === 0) transparent += 1;
            if (a > 0 && a < 255) semiTransparent += 1;
            hash ^= (r * 3 + g * 5 + b * 7 + a * 11) & 0xff;
            hash = Math.imul(hash, 16777619) >>> 0;
          }
          const pixels = data.length / 4;
          signature.alphaAverage = round(alphaSum / pixels);
          signature.alphaTransparentRatio = round(transparent / pixels);
          signature.alphaSemiTransparentRatio = round(semiTransparent / pixels);
          signature.pixelSampleHash = hash.toString(16).padStart(8, '0');
        } catch (error) {
          signature.alphaSampleError = compact(error.message || String(error), 160);
        }
        return signature;
      }

      function assetInfoFor(el, computed) {
        const tag = el.tagName.toLowerCase();
        const before = pseudoStylesFor(el, '::before');
        const after = pseudoStylesFor(el, '::after');
        const className = el.getAttribute('class') || '';
        const fontFamily = computed.getPropertyValue('font-family') || '';
        const backgroundImage = normalizeAssetUrl(computed.getPropertyValue('background-image'));
        const maskImage = normalizeAssetUrl(computed.getPropertyValue('mask-image') || computed.getPropertyValue('-webkit-mask-image'));
        const info = {
          kind: '',
          src: '',
          currentSrc: '',
          srcset: '',
          href: '',
          alt: el.getAttribute('alt') || '',
          naturalWidth: 0,
          naturalHeight: 0,
          complete: null,
          backgroundImage,
          maskImage,
          svgSignature: '',
          iconFontFamily: '',
          beforeContent: before.content || '',
          afterContent: after.content || '',
          alphaAverage: null,
          alphaTransparentRatio: null,
          alphaSemiTransparentRatio: null,
          pixelSampleHash: '',
          alphaSampleError: '',
        };

        if (tag === 'img') {
          info.kind = 'img';
          info.src = el.getAttribute('src') || '';
          info.currentSrc = el.currentSrc || '';
          info.srcset = el.getAttribute('srcset') || '';
          info.naturalWidth = el.naturalWidth || 0;
          info.naturalHeight = el.naturalHeight || 0;
          info.complete = Boolean(el.complete);
          Object.assign(info, imageAlphaSignature(el));
        } else if (tag === 'svg') {
          info.kind = 'svg';
          info.svgSignature = svgSignature(el);
        } else if (tag === 'use') {
          info.kind = 'svg-use';
          info.href = el.getAttribute('href') || el.getAttribute('xlink:href') || '';
        } else if (backgroundImage) {
          info.kind = 'background-image';
        } else if (maskImage) {
          info.kind = 'mask-image';
        } else if (/icon|svg|symbol/i.test(className) || /iconfont|fontawesome|material icons/i.test(fontFamily) || (before.content && before.content !== 'none') || (after.content && after.content !== 'none')) {
          info.kind = 'icon';
          info.iconFontFamily = fontFamily;
        }

        return info.kind ? info : null;
      }

      function scrollInfoFor(el, computed) {
        const borderX = pxNumber(computed.borderLeftWidth) + pxNumber(computed.borderRightWidth);
        const borderY = pxNumber(computed.borderTopWidth) + pxNumber(computed.borderBottomWidth);
        const verticalScrollbarSize = Math.max(0, el.offsetWidth - el.clientWidth - borderX);
        const horizontalScrollbarSize = Math.max(0, el.offsetHeight - el.clientHeight - borderY);
        return {
          scrollLeft: round(el.scrollLeft),
          scrollTop: round(el.scrollTop),
          scrollWidth: round(el.scrollWidth),
          scrollHeight: round(el.scrollHeight),
          clientWidth: round(el.clientWidth),
          clientHeight: round(el.clientHeight),
          offsetWidth: round(el.offsetWidth),
          offsetHeight: round(el.offsetHeight),
          hasHorizontalOverflow: el.scrollWidth > el.clientWidth + 1,
          hasVerticalOverflow: el.scrollHeight > el.clientHeight + 1,
          hasHorizontalScrollbar: horizontalScrollbarSize > 0,
          hasVerticalScrollbar: verticalScrollbarSize > 0,
          horizontalScrollbarSize: round(horizontalScrollbarSize),
          verticalScrollbarSize: round(verticalScrollbarSize),
        };
      }

      function collect(el) {
        const rect = el.getBoundingClientRect();
        const computed = window.getComputedStyle(el);
        const styles = {};
        for (const key of styleKeys) styles[key] = computed.getPropertyValue(key);
        const children = Array.from(el.children)
          .filter((child) => !skipTags.has(child.tagName))
          .map((child) => collect(child));
        return {
          path: el === root ? '/' : elementPath(el),
          tag: el.tagName.toLowerCase(),
          attrs: attrsFor(el),
          text: directText(el),
          leafText: children.length ? '' : compact(el.innerText || el.textContent || ''),
          bbox: {
            x: round(rect.left - rootRect.left),
            y: round(rect.top - rootRect.top),
            width: round(rect.width),
            height: round(rect.height),
          },
          styles,
          asset: assetInfoFor(el, computed),
          scroll: scrollInfoFor(el, computed),
          pseudoStyles: {
            scrollbar: pseudoStylesFor(el, '::-webkit-scrollbar'),
            scrollbarThumb: pseudoStylesFor(el, '::-webkit-scrollbar-thumb'),
            scrollbarTrack: pseudoStylesFor(el, '::-webkit-scrollbar-track'),
          },
          childCount: children.length,
          children,
        };
      }

      function visible(el) {
        const rect = el.getBoundingClientRect();
        const style = window.getComputedStyle(el);
        return rect.width > 1 && rect.height > 1 && style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
      }

      function collectPortals() {
        const portalSelectors = [
          '[role="dialog"]',
          '[aria-modal="true"]',
          '.ant-modal-root', '.ant-modal', '.ant-drawer', '.ant-drawer-content-wrapper',
          '.ant-dropdown', '.ant-select-dropdown', '.ant-picker-dropdown', '.ant-popover', '.ant-tooltip',
          '.el-dialog', '.el-overlay', '.el-drawer', '.el-popper', '.el-select-dropdown', '.el-picker-panel',
          '.modal', '.drawer', '.dropdown-menu', '.popover', '.tooltip',
          '[data-radix-popper-content-wrapper]', '[data-radix-dialog-content]',
        ];
        const candidates = Array.from(document.querySelectorAll(portalSelectors.join(',')))
          .filter((el) => !root.contains(el) && visible(el));
        return candidates
          .filter((el, index, all) => !all.some((other, otherIndex) => otherIndex !== index && other.contains(el)))
          .slice(0, 30)
          .map((el, index) => {
            const subtree = collect(el);
            subtree.path = `/__portal[${index + 1}]`;
            subtree.portal = true;
            return subtree;
          });
      }

      const rootTree = collect(root);
      const portals = collectPortals();
      rootTree.children.push(...portals);
      rootTree.childCount = rootTree.children.length;

      return {
        meta: {
          inputUrl,
          finalUrl,
          title: document.title,
          capturedAt: new Date().toISOString(),
          viewport,
          root: rootInfo,
          userAgent: navigator.userAgent,
        },
        root: rootTree,
      };
    }, { rootSelector: rootInfo.selectorUsed, inputUrl: args.url, finalUrl: page.url(), viewport, rootInfo });

    safeJsonWrite(args.out, snapshot);

    if (args.screenshot) {
      ensureParent(args.screenshot);
      const mode = args.screenshotMode || 'root';
      if (mode === 'viewport') {
        await page.screenshot({ path: args.screenshot, animations: 'disabled', fullPage: false });
      } else if (mode === 'full-page') {
        await page.screenshot({ path: args.screenshot, animations: 'disabled', fullPage: true });
      } else if (mode === 'root') {
        const locator = page.locator(rootInfo.selectorUsed).first();
        await locator.screenshot({ path: args.screenshot, animations: 'disabled' });
      } else {
        throw new Error(`Invalid --screenshot-mode '${mode}', expected root, viewport, or full-page`);
      }
    }

    if (statePath) {
      ensureParent(statePath);
      await context.storageState({ path: statePath });
    }

    if (rootInfo.warning) console.warn(rootInfo.warning);
    console.log(`Snapshot written: ${args.out}`);
    if (args.screenshot) console.log(`Screenshot written: ${args.screenshot}`);
    if (statePath) console.log(`Storage state written: ${statePath}`);
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error.stack || error.message);
  process.exit(1);
});
