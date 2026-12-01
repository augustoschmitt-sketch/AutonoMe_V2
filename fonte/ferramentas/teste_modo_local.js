const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const APP = process.env.APP || 'file:///home/claude/apk/dist/index.html';
const sleep = ms => new Promise(r => setTimeout(r, ms));
function cpf(){const n=Array.from({length:9},()=>Math.floor(Math.random()*9));for(const i of [9,10]){let s=0;for(let j=0;j<i;j++)s+=n[j]*(i+1-j);const d=(s*10)%11;n.push(d>=10?0:d);}return n.join('');}
(async () => {
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true });
  const page = await ctx.newPage(); globalThis.__pg = page;
  const problems = []; let step = ''; globalThis.__step = () => step;
  page.on('pageerror', e => problems.push(`[${step}] PAGEERROR ${String(e).slice(0, 200)}`));
  page.on('console', m => { if (m.type() === 'error') problems.push(`[${step}] console: ${m.text().slice(0, 200)}`); });
  page.on('requestfailed', r => problems.push(`[${step}] requestfailed ${r.url().slice(0, 80)}`));
  page.on('dialog', d => d.accept());
  const ok = m => console.log('OK   ', m), info = m => console.log('     ', m);
  const tap = s => page.locator(s).first().dispatchEvent('click');
  const see = (s, t = 6000) => page.waitForSelector(s, { timeout: t });
  const txt = async s => ((await page.locator(s).first().textContent()) || '').replace(/\s+/g, ' ').trim();
  const toast = async () => { try { await page.waitForSelector('.toast', { timeout: 2500 }); return (await page.locator('.toast').first().textContent()).trim(); } catch { return '(sem toast)'; } };
  const drawer = async act => { await tap('[data-action=open-drawer]'); await see('.drawer'); await tap(`.drawer [data-action=${act}]`); };
  async function register(nome, email, papel) {
    await see('#auth-email'); await tap('[data-action=toggle-auth]'); await see('#auth-name');
    await page.fill('#auth-name', nome); await page.fill('#auth-email', email); await page.fill('#auth-cpf', cpf());
    await page.fill('#auth-phone', '51999998888'); await page.selectOption('#auth-role', papel);
    await page.fill('#auth-password', 'Senha@1234'); await page.fill('#auth-confirm', 'Senha@1234');
    await page.click('form[data-form=auth] button[type=submit]'); await see('#auth-code');
    const noTela = await txt('.code-note strong'), noCampo = await page.inputValue('#auth-code');
    if (noTela !== noCampo || noCampo.length !== 6) throw new Error('código não apareceu/preencheu: ' + noTela + '/' + noCampo);
    info(`código mostrado na tela e já preenchido: ${noCampo}`);
    await page.click('form[data-form=auth-verify] button[type=submit]');
  }
  async function login(email, senha = 'Senha@1234') { await see('#auth-email'); await page.fill('#auth-email', email); await page.fill('#auth-password', senha); await page.click('form[data-form=auth] button[type=submit]'); }

  step = 'abrir'; await page.goto(APP); await see('.auth-panel');
  ok('app abre direto no login (sem servidor externo): ' + await txt('.auth-panel h2'));

  step = 'cadastro prestador'; await register('Paulo Prestador', 'paulo@teste.com', 'provider');
  await see('form[data-form=offer]'); ok('cadastro confirmado -> tela "' + await txt('h1') + '"');
  step = 'anúncio'; await page.selectOption('#offer-category', 'Reparos e Assistência'); await page.selectOption('#offer-service', 'Chaveiro');
  await page.fill('#offer-location', 'Picada Café, RS'); await page.fill('#offer-price', 'R$ 80 por visita'); await page.fill('#offer-about', 'Abro portas e troco fechaduras.');
  await page.click('form[data-form=offer] button[type=submit]'); await see('.availability-card'); ok('serviço publicado: ' + (await txt('.listing-card h3')) + ' | ' + await toast());
  step = 'horários'; const amanha = new Date(Date.now() + 86400000).getDay();
  await page.selectOption('#availability-day', String(amanha)); await page.fill('#availability-time', '10:00'); await tap('[data-action=add-availability-slot]');
  await see('.availability-row'); await page.click('form[data-form=availability] button[type=submit]'); ok('disponibilidade: ' + await toast());
  step = 'sair'; await drawer('logout'); await see('.auth-panel'); ok('logout -> volta ao login');

  step = 'cadastro cliente'; await register('Carla Cliente', 'carla@teste.com', 'client'); await see('.hero-card'); ok('cliente cai na home: ' + await txt('.hero-card h1'));
  step = 'buscar'; await tap('[data-action=categories]'); await see('.category-card');
  await page.locator('.category-card', { hasText: 'Reparos e Assistência' }).first().dispatchEvent('click'); await see('#provider-search');
  info('serviços da categoria: ' + await page.locator('.category-card').count());
  await page.fill('#provider-search', 'chaveiro'); await sleep(200);
  await page.locator('[data-action=select-service][data-service=Chaveiro]').first().dispatchEvent('click'); await see('.listing-card');
  ok('profissional aparece na busca: ' + await txt('.listing-card h3') + ' | ' + await txt('.listing-card p'));
  await tap('[data-action=open-provider]'); await see('.profile-hero'); ok('perfil do profissional: ' + await txt('.profile-hero h1'));
  step = 'favoritar'; await tap('[data-action=favorite-current]'); await sleep(300); ok('favoritar: ' + await toast());
  step = 'agendar'; await tap('[data-action=calendar]'); await see('.day-picker');
  await tap('[data-action=select-day][data-day="1"]'); await see('.time-option'); ok('horários de amanhã: ' + (await page.locator('.time-option').allTextContents()).join(', '));
  await tap('.time-option'); await page.fill('#booking-address', 'Rua das Flores, 10'); await page.fill('#booking-details', 'Perdi a chave de casa.');
  await tap('[data-action=submit-booking]'); await see('.contract-card'); ok('pedido enviado: ' + await txt('.contract-card .status') + ' | ' + await txt('.contract-card p'));
  step = 'chat cliente'; await tap('[data-action=contract-detail]'); await see('.contract-notes');
  await page.fill('#contract-note', 'Levar documento.'); await page.click('form[data-form=contract-note] button[type=submit]'); await see('.contract-note'); ok('anotação privada: ' + await txt('.contract-note'));
  await tap('[data-action=open-contract-chat]'); await see('form[data-form=chat]'); await page.fill('form[data-form=chat] input', 'Oi! Pode vir hoje à tarde?'); await page.click('form[data-form=chat] button'); await see('.chat-bubble'); ok('mensagem enviada: ' + await txt('.chat-bubble'));
  step = 'voltar (botão do Android)'; const antes = await txt('h1'); await page.goBack(); await sleep(400); ok(`botão voltar: "${antes}" -> "${await txt('h1')}"`);
  await drawer('logout'); await see('.auth-panel');

  step = 'prestador aceita'; await login('paulo@teste.com'); await see('.shell, .app-frame', 8000); await sleep(300);
  await drawer('notifications'); await see('.notification-card'); ok('notificações do prestador: ' + (await page.locator('.notification-card h3').allTextContents()).join(' | '));
  await tap('[data-action=contracts]'); await see('.tabs'); await tap('[data-action=contract-tab][data-tab=hired]'); await see('.contract-card');
  ok('pedido recebido: ' + await txt('.contract-card h3') + ' | ' + await txt('.contract-card .status')); await tap('[data-action=respond-contract][data-status=confirm]'); await sleep(400);
  ok('aceitou: ' + await toast() + ' -> ' + await txt('.contract-card .status'));
  step = 'chat prestador'; await tap('[data-action=messages]'); await see('.conversation-card'); ok('conversa na lista: ' + await txt('.conversation-card') );
  await tap('.conversation-card'); await see('.chat-bubble'); await page.fill('form[data-form=chat] input', 'Posso sim, chego às 15h.'); await page.click('form[data-form=chat] button'); await sleep(400);
  ok('chat do prestador vê ' + await page.locator('.chat-bubble').count() + ' mensagens'); await drawer('logout'); await see('.auth-panel');

  step = 'cliente vê resposta'; await login('carla@teste.com'); await sleep(400); await drawer('notifications'); await see('.notification-card');
  ok('notificações do cliente: ' + (await page.locator('.notification-card h3').allTextContents()).join(' | '));
  await tap('[data-action=mark-all-notifications-read]'); await sleep(300); ok('marcar todas como lidas: restam ' + await page.locator('.notification-unread').count() + ' não lidas');
  await tap('[data-action=favorites]').catch(() => {}); await drawer('favorites'); await sleep(200); ok('favoritos: ' + (await page.locator('.listing-card, .empty-state h2').first().textContent()).replace(/\s+/g,' ').slice(0, 50));
  step = 'cancelar'; await tap('[data-action=contracts]'); await see('.contract-card'); await tap('[data-action=cancel-contract]'); await sleep(500); ok('cancelou: ' + await txt('.contract-card .status'));
  step = 'perfil+foto'; await tap('[data-action=profile]'); await see('.my-profile-hero'); await tap('[data-action=edit-profile]'); await page.waitForSelector('#profile-photo', { state: 'attached' });
  await page.setInputFiles('#profile-photo', '/home/claude/foto_teste.jpg'); await sleep(700);
  await page.fill('#profile-bio', 'Cliente fiel.'); await page.fill('#profile-location', 'Picada Café, RS'); await page.click('form[data-form=profile] button[type=submit]'); const avisoPerfil = await toast(); await see('.my-profile-hero img'); ok('foto e perfil salvos: ' + avisoPerfil);
  step = 'persistência'; await page.reload(); await see('.app-frame', 8000); ok('depois de fechar/abrir continua logado como: ' + await txt('.user-chip span'));
  await tap('[data-action=profile]'); await see('.my-profile-hero img'); ok('foto continua depois de recarregar');
  step = 'desativar'; await drawer('settings'); await see('.danger-zone'); await tap('[data-action=delete-account]'); await see('#auth-code');
  ok('desativação pede código (na tela): ' + await txt('.code-note strong')); await page.click('form[data-form=auth-verify] button[type=submit]'); await see('.auth-panel'); ok('conta desativada: ' + await toast());
  await login('carla@teste.com'); ok('login da conta desativada é recusado: ' + await toast());
  step = 'login errado'; await page.fill('#auth-password', 'errada'); await page.click('form[data-form=auth] button[type=submit]'); ok('senha errada: ' + await toast());
  console.log('\n=== PROBLEMAS (' + problems.length + ') ===\n' + problems.join('\n'));
  await browser.close();
})().catch(async e => { let extra = ''; try { const pg = globalThis.__pg; extra = ' | tela: ' + (await pg.locator('h1').first().textContent()).trim() + ' | aviso: ' + ((await pg.locator('.toast').first().textContent({ timeout: 800 }).catch(() => '(nenhum)')) || '').trim(); } catch (_) {} console.log('FALHA na etapa', globalThis.__step(), ':', e.message.split('\n')[0], extra); process.exit(1); });
