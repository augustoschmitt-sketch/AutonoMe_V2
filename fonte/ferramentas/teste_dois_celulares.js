const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const APP = 'file:///home/claude/apk/dist/index.html', SERVER = 'http://127.0.0.1:8000';
const sleep = ms => new Promise(r => setTimeout(r, ms));
function cpf(){const n=Array.from({length:9},()=>Math.floor(Math.random()*9));for(const i of [9,10]){let s=0;for(let j=0;j<i;j++)s+=n[j]*(i+1-j);const d=(s*10)%11;n.push(d>=10?0:d);}return n.join('');}
const problems = []; let step = ''; globalThis.__step = () => step;
async function phone(browser, nome) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  page.on('pageerror', e => problems.push(`[${nome}/${step}] PAGEERROR ${String(e).slice(0, 160)}`));
  page.on('console', m => { if (m.type() === 'error') problems.push(`[${nome}/${step}] console: ${m.text().slice(0, 160)}`); });
  page.on('dialog', d => d.accept());
  const p = { nome, page, ctx };
  p.tap = s => page.locator(s).first().dispatchEvent('click');
  p.see = (s, t = 8000) => page.waitForSelector(s, { timeout: t });
  p.txt = async s => ((await page.locator(s).first().textContent()) || '').replace(/\s+/g, ' ').trim();
  p.toast = async () => { try { await page.waitForSelector('.toast', { timeout: 3000 }); return (await page.locator('.toast').first().textContent()).trim(); } catch { return '(sem aviso)'; } };
  p.drawer = async act => { await p.tap('[data-action=open-drawer]'); await p.see('.drawer'); await p.tap(`.drawer [data-action=${act}]`); };
  p.conectar = async (url) => { await page.goto(APP); await p.see('.auth-panel'); await p.tap('[data-action=open-server-settings]'); await p.see('#server-url'); await page.fill('#server-url', url); await page.click('form[data-form=server] button[type=submit]'); };
  p.register = async (nome2, email, papel) => {
    await p.see('#auth-email'); await p.tap('[data-action=toggle-auth]'); await p.see('#auth-name');
    await page.fill('#auth-name', nome2); await page.fill('#auth-email', email); await page.fill('#auth-cpf', cpf()); await page.fill('#auth-phone', '51999998888');
    await page.selectOption('#auth-role', papel); await page.fill('#auth-password', 'Senha@1234'); await page.fill('#auth-confirm', 'Senha@1234');
    await page.click('form[data-form=auth] button[type=submit]'); await p.see('#auth-code');
    await page.click('form[data-form=auth-verify] button[type=submit]');
  };
  return p;
}
(async () => {
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const ok = m => console.log('OK   ', m), info = m => console.log('     ', m);
  const A = await phone(browser, 'celular-Paulo'), B = await phone(browser, 'celular-Carla');

  step = 'modo local x servidor'; await A.page.goto(APP); await A.see('.auth-panel'); ok('sem servidor configurado, o app avisa: "' + (await A.txt('.auth-panel .code-note')).slice(0, 70) + '…"');
  await A.conectar('http://127.0.0.1:9'); await A.see('.code-note'); await sleep(2500);
  ok('endereço errado é recusado com mensagem clara: ' + await A.txt('.auth-panel .code-note'));
  await A.page.fill('#server-url', SERVER); await A.page.click('form[data-form=server] button[type=submit]'); await A.see('.auth-panel h2'); await sleep(1200);
  await A.see('.auth-panel'); ok('depois de conectar: "' + (await A.txt('.auth-panel .field-note')).slice(0, 60) + '"');

  step = 'Paulo cadastra'; await A.register('Paulo Prestador', 'paulo@amigos.com', 'provider'); await A.see('form[data-form=offer]'); ok('Paulo se cadastrou (código veio do servidor)');
  await A.page.selectOption('#offer-category', 'Reparos e Assistência'); await A.page.selectOption('#offer-service', 'Chaveiro'); await A.page.fill('#offer-location', 'Picada Café, RS');
  await A.page.fill('#offer-price', 'R$ 80 por visita'); await A.page.fill('#offer-about', 'Abro portas e troco fechaduras.'); await A.page.click('form[data-form=offer] button[type=submit]'); await A.see('.availability-card');
  const amanha = new Date(Date.now() + 86400000).getDay(); await A.page.selectOption('#availability-day', String(amanha)); await A.page.fill('#availability-time', '10:00'); await A.tap('[data-action=add-availability-slot]');
  await A.see('.availability-row'); await A.page.click('form[data-form=availability] button[type=submit]'); await sleep(500); ok('Paulo publicou o serviço Chaveiro com horário de amanhã às 10:00');

  step = 'Carla (outro celular) encontra Paulo'; await B.conectar(SERVER); await B.see('.auth-panel'); await sleep(1300);
  await B.register('Carla Cliente', 'carla@amigos.com', 'client'); await B.see('.hero-card'); ok('Carla se cadastrou em OUTRO aparelho');
  await B.tap('[data-action=categories]'); await B.see('.category-card'); await B.page.locator('.category-card', { hasText: 'Reparos e Assistência' }).first().dispatchEvent('click'); await B.see('#provider-search');
  await B.page.locator('[data-action=select-service][data-service=Chaveiro]').first().dispatchEvent('click'); await B.see('.listing-card');
  ok('Carla ENCONTROU o Paulo: ' + await B.txt('.listing-card h3') + ' — ' + await B.txt('.listing-card p'));
  await B.tap('[data-action=open-provider]'); await B.see('.profile-hero'); await B.tap('[data-action=calendar]'); await B.see('.day-picker'); await B.tap('[data-action=select-day][data-day="1"]'); await B.see('.time-option');
  await B.tap('.time-option'); await B.page.fill('#booking-address', 'Rua das Flores, 10'); await B.page.fill('#booking-details', 'Perdi a chave.'); await B.tap('[data-action=submit-booking]'); await B.see('.contract-card');
  ok('Carla contratou o Paulo: ' + await B.txt('.contract-card .status'));

  step = 'Paulo recebe e aceita'; await A.tap('[data-action=contracts]'); await A.see('.tabs'); await A.tap('[data-action=contract-tab][data-tab=hired]'); await A.see('.contract-card');
  ok('Paulo (outro celular) recebeu o pedido de: ' + await A.txt('.contract-card h3') + ' | ' + await A.txt('.contract-card .status'));
  await A.tap('[data-action=respond-contract][data-status=confirm]'); await sleep(500); ok('Paulo aceitou: ' + await A.txt('.contract-card .status'));
  await B.drawer('notifications'); await B.see('.notification-card'); ok('Carla recebeu a notificação: ' + (await B.page.locator('.notification-card h3').allTextContents()).join(' | '));

  step = 'chat ao vivo entre os dois celulares'; await A.tap('[data-action=messages]'); await A.see('.conversation-card'); await A.tap('.conversation-card'); await A.see('form[data-form=chat]');
  await B.tap('[data-action=messages]'); await B.see('.conversation-card'); await B.tap('.conversation-card'); await B.see('form[data-form=chat]');
  await B.page.fill('form[data-form=chat] input', 'Oi Paulo, tudo certo para amanhã?'); await B.page.click('form[data-form=chat] button'); await B.see('.chat-bubble');
  const t0 = Date.now(); await A.page.waitForSelector('.chat-bubble', { timeout: 14000 }); ok(`mensagem da Carla apareceu na tela do Paulo em ${((Date.now() - t0) / 1000).toFixed(1)} s (sem ele tocar em nada): "${await A.txt('.chat-bubble')}"`);
  await A.page.fill('form[data-form=chat] input', 'Tudo certo! Chego às 10h.'); await A.page.click('form[data-form=chat] button'); await B.page.waitForFunction(() => document.querySelectorAll('.chat-bubble').length >= 2, null, { timeout: 14000 }); ok('resposta do Paulo chegou na Carla');

  step = 'foto'; await B.tap('[data-action=profile]'); await B.see('.my-profile-hero'); await B.tap('[data-action=edit-profile]'); await B.page.waitForSelector('#profile-photo', { state: 'attached' });
  await B.page.setInputFiles('#profile-photo', '/home/claude/foto_teste.jpg'); await sleep(800); await B.page.click('form[data-form=profile] button[type=submit]'); await B.see('.my-profile-hero img'); ok('Carla enviou foto: ' + await B.toast());
  await A.tap('[data-action=contracts]'); await A.see('.tabs'); await A.tap('[data-action=contract-tab][data-tab=hired]'); await A.see('.contract-card img', 8000);
  const src = await A.page.locator('.contract-card img').first().getAttribute('src'); await sleep(500);
  const carregou = await A.page.locator('.contract-card img').first().evaluate(i => i.complete && i.naturalWidth > 0);
  ok(`Paulo vê a foto da Carla (imagem carregada=${carregou}): ${src.slice(0, 48)}…`);

  step = 'sessão e troca de modo'; await B.page.reload(); await sleep(3000); info('após recarregar: tela="' + (await B.page.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ').slice(0, 90) + '" | token=' + await B.page.evaluate(() => (localStorage.getItem('autonome-token') || '').slice(0, 8)) + ' | servidor=' + await B.page.evaluate(() => localStorage.getItem('autonome-server-url'))); await B.see('.hero-card', 8000); ok('Carla fecha e abre o app e continua logada (token guardado)');
  await B.drawer('settings'); await B.see('.danger-zone'); ok('Configurações mostra: ' + (await B.page.locator('.profile-block', { hasText: 'Servidor' }).first().textContent()).replace(/\s+/g, ' ').slice(0, 70));
  await B.tap('[data-action=open-server-settings]'); await B.see('#server-url'); await B.tap('[data-action=use-local-server]'); await B.see('.auth-panel'); await sleep(800);
  ok('"Usar somente neste aparelho": volta ao modo local, deslogada -> "' + (await B.txt('.auth-panel .code-note')).slice(0, 40) + '…"');

  step = 'servidor fora do ar'; const C = await phone(browser, 'celular-sem-servidor'); await C.page.addInitScript(() => localStorage.setItem('autonome-server-url', 'http://127.0.0.1:9'));
  await C.page.goto(APP); await C.see('#auth-email'); await C.page.fill('#auth-email', 'x@y.com'); await C.page.fill('#auth-password', 'Senha@1234'); await C.page.click('form[data-form=auth] button[type=submit]');
  ok('com o servidor desligado o app avisa: ' + await C.toast());
  console.log('\n=== PROBLEMAS (' + problems.filter(p => !/ERR_CONNECTION_REFUSED|Failed to load resource/.test(p)).length + ') ===\n' + problems.filter(p => !/ERR_CONNECTION_REFUSED|Failed to load resource/.test(p)).join('\n'));
  await browser.close();
})().catch(async e => { console.log('FALHA na etapa', globalThis.__step(), ':', e.message.split('\n')[0]); process.exit(1); });
