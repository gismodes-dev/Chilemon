/**
 * The dashboard's existing Audio sliders call setRxGain/setTxGain. Those
 * methods must now exist on PTTWidget and send an additive `volume` message
 * over the companion WebSocket. No dashboard.js changes are required.
 *
 * Run with: node tests/js/ptt-volume.test.js
 */

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const WIDGET_JS = path.join(
  __dirname, '..', '..', 'public', 'assets', 'js', 'ptt-widget.js'
);

function makeWidget() {
  const sent = [];
  const store = {
    'chilemon_rx_gain': '0.4',
    'chilemon_tx_gain': '1.5',
  };

  const socket = {
    readyState: 1,
    send(payload) { sent.push(JSON.parse(payload)); },
  };

  const WsCtor = function () { return socket; };
  WsCtor.OPEN = 1;

  const ctx = vm.createContext({
    console: { log() {}, warn() {}, error() {}, debug() {} },
    WebSocket: WsCtor,
    localStorage: {
      getItem(key) { return store[key] ?? null; },
      setItem(key, value) { store[key] = value; },
    },
    setTimeout() {},
    clearTimeout() {},
    setInterval() {},
    clearInterval() {},
    location: { protocol: 'http:' },
    navigator: { userAgent: 'test' },
  });

  vm.runInContext(
    fs.readFileSync(WIDGET_JS, 'utf8') + '\n;globalThis.__widget = new PTTWidget();',
    ctx,
    { filename: 'ptt-widget.js' }
  );

  const widget = ctx.__widget;
  widget.ws = socket;
  widget.connected = true;
  return { widget, sent, store };
}

function main() {
  const { widget, sent, store } = makeWidget();

  assert.equal(typeof widget.setRxGain, 'function', 'setRxGain is missing');
  assert.equal(typeof widget.setTxGain, 'function', 'setTxGain is missing');

  widget.setRxGain(0.4);
  widget.setTxGain(1.5);

  const volume = sent.find((msg) => msg.type === 'volume');
  assert.ok(volume, 'no volume message was sent');
  assert.equal(volume.rx, 0.4);
  assert.equal(volume.tx, 1.5);

  assert.equal(store['chilemon_rx_gain'], '0.4');
  assert.equal(store['chilemon_tx_gain'], '1.5');

  // A disconnected widget must stay silent instead of throwing.
  const sentBefore = sent.filter((msg) => msg.type === 'volume').length;
  widget.connected = false;
  widget.setRxGain(1);
  assert.equal(sent.filter((msg) => msg.type === 'volume').length, sentBefore);

  console.log('ptt volume: setRxGain/setTxGain send volume messages — passed');
}

main();
