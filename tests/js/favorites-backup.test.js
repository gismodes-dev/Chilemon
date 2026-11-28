/**
 * Favorites backup: the export must produce a versioned JSON file and the
 * import must post that file as multipart FormData with CSRF handled by the
 * shared helper. Both buttons must be wired from setupFavoritesModal().
 *
 * Run with plain Node, no dependencies:
 *   node tests/js/favorites-backup.test.js
 */

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const DASHBOARD_JS = path.join(
  __dirname, '..', '..', 'public', 'assets', 'js', 'dashboard.js'
);

function makeContext(calls) {
  const listeners = {};
  const blobs = [];

  const button = (id) => ({
    id,
    addEventListener(type, handler) { listeners[`${id}:${type}`] = handler; },
  });

  const modal = {
    addEventListener(type, handler) { listeners[`modal:${type}`] = handler; },
  };

  const status = { textContent: '' };
  const fileInput = {
    files: [],
    value: '',
    addEventListener(type, handler) { listeners[`fav_import_file:${type}`] = handler; },
    click() { calls.push(['fileInputClick']); },
  };

  const document = {
    addEventListener() {},
    querySelector() { return null; },
    documentElement: { getAttribute() { return 'light'; } },
    body: { appendChild() {} },
    getElementById(id) {
      if (id === 'favoritesModal') return modal;
      if (id === 'fav_export') return button(id);
      if (id === 'fav_import_btn') return button(id);
      if (id === 'fav_import_file') return fileInput;
      if (id === 'fav-backup-status') return status;
      return null;
    },
    createElement(tag) {
      assert.equal(tag, 'a');
      return {
        click() { calls.push(['download', this.download]); },
        remove() {},
      };
    },
  };

  class FormDataStub {
    constructor() { this.entries = []; }
    append(name, value, filename) { this.entries.push([name, value, filename]); }
    has(name) { return this.entries.some((entry) => entry[0] === name); }
  }

  class BlobStub {
    constructor(parts, options) {
      this.text = parts.join('');
      this.type = options && options.type;
      blobs.push(this);
    }
  }

  const context = vm.createContext({
    window: { CHILEMON_BASE: './', pttWidget: { connected: false } },
    document,
    FormData: FormDataStub,
    Blob: BlobStub,
    URL: {
      createObjectURL() { return 'blob:test'; },
      revokeObjectURL() { calls.push(['revokeObjectURL']); },
    },
    console: { log() {}, warn() {}, error() {}, debug() {} },
    alert() {},
    confirm() { return false; },
    setTimeout() {},
    clearTimeout() {},
    setInterval() {},
    clearInterval() {},
    location: { href: '' },
  });

  context.__listeners = listeners;
  context.__blobs = blobs;
  context.__status = status;
  context.__fileInput = fileInput;
  return context;
}

function loadDashboard(calls) {
  const ctx = makeContext(calls);
  vm.runInContext(fs.readFileSync(DASHBOARD_JS, 'utf8'), ctx, {
    filename: 'dashboard.js',
  });

  ctx.getJson = async (url) => {
    calls.push(['getJson', url]);
    return {
      success: true,
      items: [{ node_id: '2002', alias: 'Serena', description: 'Link' }],
    };
  };
  ctx.postFormData = async (url, formData) => {
    calls.push(['postFormData', url, formData]);
    return { success: true, imported: 1, skipped: 0, received: 1 };
  };
  ctx.favoritesReload = async () => { calls.push(['favoritesReload']); };
  ctx.getCsrfToken = () => 'test-csrf';

  return ctx;
}

async function main() {
  const calls = [];
  const ctx = loadDashboard(calls);
  const event = { preventDefault() {} };

  ctx.setupFavoritesModal();
  assert.equal(typeof ctx.__listeners['fav_export:click'], 'function');
  assert.equal(typeof ctx.__listeners['fav_import_btn:click'], 'function');
  assert.equal(typeof ctx.__listeners['fav_import_file:change'], 'function');

  await ctx.__listeners['fav_export:click'](event);
  assert.equal(ctx.__blobs.length, 1, 'export did not create a file');
  assert.equal(ctx.__blobs[0].type, 'application/json');

  const payload = JSON.parse(ctx.__blobs[0].text);
  assert.equal(payload.format, 'chilemon-favorites');
  assert.equal(payload.version, 1);
  assert.deepEqual(payload.items, [
    { node_id: '2002', alias: 'Serena', description: 'Link' },
  ]);

  const download = calls.find((call) => call[0] === 'download');
  assert.ok(download, 'no download was triggered');
  assert.match(download[1], /^chilemon-favorites-\d{4}-\d{2}-\d{2}\.json$/);

  await ctx.__listeners['fav_import_btn:click'](event);
  assert.ok(calls.some((call) => call[0] === 'fileInputClick'));

  ctx.__fileInput.files = [{ name: 'backup.json' }];
  await ctx.__listeners['fav_import_file:change'](event);
  assert.equal(ctx.__fileInput.value, '', 'file input was not reset');

  const upload = calls.find((call) => call[0] === 'postFormData');
  assert.ok(upload, 'import did not post the file');
  assert.equal(upload[1], 'api/favorites/import.php');
  assert.equal(upload[2].entries[0][0], 'file');
  assert.equal(upload[2].entries[0][2], 'backup.json');

  assert.match(ctx.__status.textContent, /Importados 1 nodos/);
  assert.ok(calls.some((call) => call[0] === 'favoritesReload'));

  console.log('favorites backup: export JSON, import FormData and button wiring — passed');
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
