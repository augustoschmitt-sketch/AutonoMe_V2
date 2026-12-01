/*
 * AutonoMe — conexão com a API compartilhada.
 *
 * Em páginas HTTP/HTTPS, usa o mesmo domínio onde a interface foi publicada.
 * Em execução local de desenvolvimento, usa o domínio oficial compartilhado.
 */
(() => {
  "use strict";

  const DB_KEY = "autonome-db-v1";
  const CATEGORIAS = [
    "Construção Civil", "Trabalho Doméstico", "Entregas e Logística", "Beleza e Bem-estar", "Alimentação",
    "Reparos e Assistência", "Transporte", "Entretenimento e Eventos", "Aulas e Serviços Digitais",
    "Pets e Animais", "Serviços Pessoais", "Outros serviços",
  ];
  const ESTADO = {
    AGUARDANDO: "Aguardando confirmação",
    CONFIRMADO: "Confirmado",
    CANCELADA: "Cancelada",
    NEGADO: "Pedido negado",
    CONCLUIDO: "Concluído",
  };
  const ESTADOS_ATIVOS = [ESTADO.AGUARDANDO, ESTADO.CONFIRMADO];
  const ESTADOS_ENCERRADOS = [ESTADO.CANCELADA, ESTADO.NEGADO];
  const DDDS_VALIDOS = new Set(
    "11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 91 92 93 94 95 96 97 98 99".split(" "),
  );

  // ---------------------------------------------------------------- utilitários
  class ApiError extends Error {
    constructor(status, message) {
      super(message);
      this.status = status;
    }
  }
  const fail = (status, message) => { throw new ApiError(status, message); };
  const agora = () => Math.floor(Date.now() / 1000);
  const texto = (valor) => String(valor ?? "").trim();

  function novoId(prefixo) {
    const bytes = new Uint8Array(8);
    crypto.getRandomValues(bytes);
    return `${prefixo}_${Array.from(bytes, (b) => b.toString(36).padStart(2, "0")).join("")}`;
  }

  function iniciais(nome) {
    return nome.trim().split(/\s+/).slice(0, 2).map((parte) => parte[0] || "").join("").toUpperCase();
  }

  function soDigitos(valor) {
    return String(valor ?? "").replace(/\D/g, "");
  }

  function cpfValido(valor) {
    const cpf = soDigitos(valor);
    if (cpf.length !== 11 || /^(\d)\1{10}$/.test(cpf)) return false;
    const digito = (tamanho) => {
      const soma = Array.from(cpf.slice(0, tamanho), (d, i) => Number(d) * (tamanho + 1 - i)).reduce((a, b) => a + b, 0);
      const resto = (soma * 10) % 11;
      return resto === 10 ? 0 : resto;
    };
    return digito(9) === Number(cpf[9]) && digito(10) === Number(cpf[10]);
  }

  function celularValido(valor) {
    const tel = soDigitos(valor);
    return tel.length === 11 && DDDS_VALIDOS.has(tel.slice(0, 2)) && tel[2] === "9";
  }

  function emailValido(valor) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(valor) && valor.length <= 254;
  }

  // SHA-256 em JavaScript puro (não depende do WebCrypto, que pode não existir em páginas locais).
  const K256 = new Uint32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ]);

  function sha256Hex(entrada) {
    const bytes = new TextEncoder().encode(entrada);
    const h = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
    const total = ((bytes.length + 9 + 63) >> 6) << 6;
    const bloco = new Uint8Array(total);
    bloco.set(bytes);
    bloco[bytes.length] = 0x80;
    const visao = new DataView(bloco.buffer);
    visao.setUint32(total - 4, (bytes.length * 8) >>> 0);
    visao.setUint32(total - 8, Math.floor(bytes.length / 0x20000000));
    const w = new Uint32Array(64);
    const ror = (x, n) => (x >>> n) | (x << (32 - n));
    for (let inicio = 0; inicio < total; inicio += 64) {
      for (let i = 0; i < 16; i += 1) w[i] = visao.getUint32(inicio + i * 4);
      for (let i = 16; i < 64; i += 1) {
        const s0 = ror(w[i - 15], 7) ^ ror(w[i - 15], 18) ^ (w[i - 15] >>> 3);
        const s1 = ror(w[i - 2], 17) ^ ror(w[i - 2], 19) ^ (w[i - 2] >>> 10);
        w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
      }
      let [a, b, c, d, e, f, g, hh] = h;
      for (let i = 0; i < 64; i += 1) {
        const t1 = (hh + (ror(e, 6) ^ ror(e, 11) ^ ror(e, 25)) + ((e & f) ^ (~e & g)) + K256[i] + w[i]) >>> 0;
        const t2 = ((ror(a, 2) ^ ror(a, 13) ^ ror(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) >>> 0;
        hh = g; g = f; f = e; e = (d + t1) >>> 0; d = c; c = b; b = a; a = (t1 + t2) >>> 0;
      }
      h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    return Array.from(h, (n) => n.toString(16).padStart(8, "0")).join("");
  }

  function hashSenha(senha, sal) {
    let valor = sal + senha;
    for (let i = 0; i < 4000; i += 1) valor = sha256Hex(valor + sal);
    return valor;
  }

  // ---------------------------------------------------------------- banco de dados
  const memoria = {};
  let usandoMemoria = false;

  function lerBruto() {
    try {
      return localStorage.getItem(DB_KEY);
    } catch (erro) {
      usandoMemoria = true;
      return memoria[DB_KEY] ?? null;
    }
  }

  function gravarBruto(conteudo) {
    if (!usandoMemoria) {
      try {
        localStorage.setItem(DB_KEY, conteudo);
        return;
      } catch (erro) {
        const cheio = erro && (erro.name === "QuotaExceededError" || erro.code === 22 || erro.code === 1014);
        if (cheio) fail(507, "O armazenamento do aparelho está cheio. Remova fotos ou dados antigos e tente de novo.");
        usandoMemoria = true;
      }
    }
    memoria[DB_KEY] = conteudo;
  }

  function bancoVazio() {
    return {
      v: 1, users: [], listings: [], contracts: [], notes: [], messages: [], notifications: [],
      favorites: [], availability: {}, pending: {}, session: null,
    };
  }

  function carregar() {
    try {
      const bruto = lerBruto();
      if (bruto) {
        const dados = JSON.parse(bruto);
        if (dados && dados.v === 1) return { ...bancoVazio(), ...dados };
      }
    } catch (erro) {
      console.error("Banco local ilegível, será recriado.", erro);
    }
    return bancoVazio();
  }

  let db = carregar();

  // Grava o banco inteiro. Se falhar (ex.: armazenamento cheio), volta ao último estado salvo.
  function salvar() {
    try {
      gravarBruto(JSON.stringify(db));
    } catch (erro) {
      db = carregar();
      throw erro;
    }
  }

  const usuarioPorId = (id) => db.users.find((u) => u.id === id);
  const anuncioPorId = (id) => db.listings.find((l) => l.id === id);
  const contratoPorId = (id) => db.contracts.find((c) => c.id === id);

  // ---------------------------------------------------------------- visões (o que o app recebe)
  function usuarioPublico(u) {
    return {
      id: u.id, name: u.name, email: u.email, phone: u.phone || "", role: u.role,
      profileBio: u.profileBio || "", profileLocation: u.profileLocation || "", profilePhoto: u.profilePhoto || "",
    };
  }

  function anuncioAtivo(l) {
    const dono = usuarioPorId(l.ownerId);
    return Boolean(dono && dono.active && dono.role !== "client");
  }

  function anuncioOcupado(listingId) {
    return db.contracts.some((c) => c.listingId === listingId && ESTADOS_ATIVOS.includes(c.state));
  }

  function visaoAnuncio(l) {
    const dono = usuarioPorId(l.ownerId);
    return {
      id: l.id, ownerId: l.ownerId, name: dono.name, initials: iniciais(dono.name),
      profilePhoto: dono.profilePhoto || "", profileBio: dono.profileBio || "",
      service: l.service, category: l.category, location: l.location, price: l.price, about: l.about,
      isBooked: anuncioOcupado(l.id),
      payments: Array.isArray(l.payments) ? l.payments : [],
    };
  }

  function formatarData(c) {
    const [ano, mes, dia] = c.serviceDate.split("-");
    return `${dia}/${mes}/${ano} às ${c.time}`;
  }

  function visaoContrato(c, euId) {
    const solicitado = c.clientId === euId;
    const outro = usuarioPorId(solicitado ? c.providerUserId : c.clientId) || { name: "Usuário removido", profilePhoto: "" };
    return {
      id: c.id, tab: solicitado ? "requested" : "hired", name: outro.name, profilePhoto: outro.profilePhoto || "",
      service: c.service, date: formatarData(c), state: c.state, listingId: c.listingId, providerId: c.listingId,
      details: c.details || "", serviceAddress: c.address || "", contactPhone: c.contactPhone || "", createdAt: c.createdAt,
    };
  }

  // Confirmados cujo horário já passou viram "Concluído" automaticamente.
  function concluirContratosVencidos() {
    const limite = Date.now() - 60 * 60 * 1000;
    let mudou = false;
    db.contracts.forEach((c) => {
      if (c.state !== ESTADO.CONFIRMADO) return;
      const [ano, mes, dia] = c.serviceDate.split("-").map(Number);
      const [hora, minuto] = c.time.split(":").map(Number);
      if (new Date(ano, mes - 1, dia, hora, minuto).getTime() < limite) {
        c.state = ESTADO.CONCLUIDO;
        mudou = true;
      }
    });
    if (mudou) salvar();
  }

  function notificar(usuarioId, titulo, mensagem, contratoId = "") {
    db.notifications.push({ id: novoId("n"), userId: usuarioId, title: titulo, text: mensagem, read: false, time: agora(), contractId: contratoId });
  }

  // ---------------------------------------------------------------- sessão e permissões
  function usuarioAtual() {
    const u = db.session && usuarioPorId(db.session);
    if (!u || !u.active) fail(401, "Entre na sua conta para continuar.");
    return u;
  }

  function contratoDoUsuario(id, eu) {
    const c = contratoPorId(id);
    if (!c || (c.clientId !== eu.id && c.providerUserId !== eu.id)) fail(404, "Contratação não encontrada.");
    return c;
  }

  // ---------------------------------------------------------------- códigos de verificação (sem e-mail)
  function gerarCodigo() {
    const alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    const bytes = new Uint8Array(6);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (b) => alfabeto[b % alfabeto.length]).join("");
  }

  // respeitarEspera: no reenvio, exige 1 minuto entre códigos (o primeiro código de um cadastro não espera).
  function emitirCodigo(chave, dados, respeitarEspera = false) {
    const anterior = db.pending[chave];
    if (respeitarEspera && anterior && Date.now() - anterior.sentAt < 60 * 1000) {
      const falta = Math.ceil((60 * 1000 - (Date.now() - anterior.sentAt)) / 1000);
      fail(429, `Aguarde ${falta} segundos para solicitar outro código.`);
    }
    const codigo = gerarCodigo();
    db.pending[chave] = { data: dados ?? anterior?.data, code: codigo, sentAt: Date.now(), expiresAt: Date.now() + 10 * 60 * 1000, attempts: 0 };
    return codigo;
  }

  function conferirCodigo(chave, informado) {
    const p = db.pending[chave];
    if (!p || p.expiresAt < Date.now()) {
      delete db.pending[chave];
      salvar();
      fail(400, "Código expirado. Solicite um novo código.");
    }
    if (p.attempts >= 5) fail(429, "Muitas tentativas. Solicite um novo código.");
    if (texto(informado).toUpperCase() !== p.code) {
      p.attempts += 1;
      salvar();
      fail(400, p.attempts >= 5 ? "Muitas tentativas. Solicite um novo código." : `Código incorreto. Tentativas restantes: ${5 - p.attempts}.`);
    }
    delete db.pending[chave];
    return p;
  }

  const MENSAGEM_CODIGO = "Sem internet no app: o código aparece aqui mesmo, na tela.";

  // ---------------------------------------------------------------- rotas
  const rotas = [];
  const rota = (metodo, padrao, tratador) => {
    const nomes = [];
    const regex = new RegExp(`^${padrao.replace(/:([a-zA-Z]+)/g, (_, nome) => { nomes.push(nome); return "([^/]+)"; })}$`);
    rotas.push({ metodo, regex, nomes, tratador });
  };

  // ----- autenticação
  rota("GET", "/api/auth/me", () => {
    const u = db.session && usuarioPorId(db.session);
    return { user: u && u.active ? usuarioPublico(u) : null };
  });

  rota("POST", "/api/auth/register/start", ({ corpo }) => {
    const nome = texto(corpo.name);
    const email = texto(corpo.email).toLowerCase();
    const papel = texto(corpo.role) || "client";
    const senha = String(corpo.password ?? "");
    if (nome.length < 2 || nome.length > 120) fail(400, "Informe seu nome completo.");
    if (!emailValido(email)) fail(400, "Informe um e-mail válido.");
    if (!cpfValido(corpo.cpf)) fail(400, "CPF inválido. Confira os números.");
    if (!celularValido(corpo.phone)) fail(400, "Celular inválido. Use DDD e 9 dígitos.");
    if (!["client", "provider", "both"].includes(papel)) fail(400, "Escolha como você quer usar o app.");
    if (senha.length < 8 || senha.length > 128) fail(400, "A senha precisa ter de 8 a 128 caracteres.");
    if (db.users.some((u) => u.email === email)) fail(409, "Este e-mail já está cadastrado.");
    const cpf = soDigitos(corpo.cpf);
    if (db.users.some((u) => u.cpf === cpf)) fail(409, "Este CPF já está cadastrado.");
    const sal = novoId("s");
    const codigo = emitirCodigo(`register:${email}`, {
      name: nome, email, cpf, phone: soDigitos(corpo.phone), role: papel, salt: sal, hash: hashSenha(senha, sal),
    });
    salvar();
    return { message: `Código enviado. ${MENSAGEM_CODIGO}`, devCode: codigo };
  });

  rota("POST", "/api/auth/register/verify", ({ corpo }) => {
    const email = texto(corpo.email).toLowerCase();
    const p = conferirCodigo(`register:${email}`, corpo.code);
    const d = p.data;
    if (db.users.some((u) => u.email === d.email || u.cpf === d.cpf)) {
      salvar();
      fail(409, "Este e-mail ou CPF já está cadastrado.");
    }
    const usuario = {
      id: novoId("u"), name: d.name, email: d.email, cpf: d.cpf, phone: d.phone, role: d.role, salt: d.salt, hash: d.hash,
      profileBio: "", profileLocation: "", profilePhoto: "", active: true, createdAt: agora(),
    };
    db.users.push(usuario);
    db.session = usuario.id;
    salvar();
    return { user: usuarioPublico(usuario) };
  });

  rota("POST", "/api/auth/verification/resend", ({ corpo }) => {
    const chave = corpo.purpose === "deactivate" ? `deactivate:${usuarioAtual().id}` : `register:${texto(corpo.email).toLowerCase()}`;
    const anterior = db.pending[chave];
    if (!anterior) fail(400, "Nenhuma verificação em andamento. Comece novamente.");
    const codigo = emitirCodigo(chave, anterior.data, true);
    salvar();
    return { message: `Novo código gerado. ${MENSAGEM_CODIGO}`, devCode: codigo };
  });

  rota("POST", "/api/auth/login", ({ corpo }) => {
    const email = texto(corpo.email).toLowerCase();
    const u = db.users.find((x) => x.email === email);
    if (!u || hashSenha(String(corpo.password ?? ""), u.salt) !== u.hash) fail(401, "E-mail ou senha incorretos.");
    if (!u.active) fail(403, "Esta conta foi desativada.");
    db.session = u.id;
    salvar();
    return { user: usuarioPublico(u) };
  });

  rota("POST", "/api/auth/logout", () => {
    db.session = null;
    salvar();
    return {};
  });

  rota("POST", "/api/auth/role", ({ corpo }) => {
    const u = usuarioAtual();
    if (!["client", "provider", "both"].includes(corpo.role)) fail(400, "Perfil inválido.");
    u.role = corpo.role;
    salvar();
    return { user: usuarioPublico(u) };
  });

  rota("POST", "/api/auth/profile", ({ corpo }) => {
    const u = usuarioAtual();
    const nome = texto(corpo.name);
    const foto = String(corpo.profilePhoto ?? "");
    if (nome.length < 2 || nome.length > 120) fail(400, "Informe um nome de exibição válido.");
    if (texto(corpo.profileBio).length > 500) fail(400, "O texto sobre você pode ter até 500 caracteres.");
    if (texto(corpo.profileLocation).length > 120) fail(400, "Cidade e estado podem ter até 120 caracteres.");
    if (foto && (!/^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(foto) || foto.length > 400 * 1024)) fail(400, "Foto inválida ou grande demais.");
    u.name = nome;
    u.profileBio = texto(corpo.profileBio);
    u.profileLocation = texto(corpo.profileLocation);
    u.profilePhoto = foto;
    salvar();
    return { user: usuarioPublico(u) };
  });

  rota("POST", "/api/auth/deactivate/start", () => {
    const u = usuarioAtual();
    const codigo = emitirCodigo(`deactivate:${u.id}`, null);
    salvar();
    return { message: `Código gerado. ${MENSAGEM_CODIGO}`, devCode: codigo };
  });

  rota("POST", "/api/auth/deactivate/verify", ({ corpo }) => {
    const u = usuarioAtual();
    conferirCodigo(`deactivate:${u.id}`, corpo.code);
    u.active = false;
    db.session = null;
    salvar();
    return {};
  });

  // ----- anúncios (serviços oferecidos)
  const PAGAMENTOS = ["Pix", "Dinheiro", "Cartão de crédito", "Cartão de débito", "Transferência bancária", "Vale-refeição", "Cheque"];

  function lerPagamentos(corpo) {
    const valor = corpo.payments;
    if (valor === undefined || valor === null) return [];
    const lista = typeof valor === "string" ? valor.split("|").filter(Boolean) : valor;
    if (!Array.isArray(lista)) fail(400, "Meios de pagamento inválidos.");
    const itens = [];
    lista.forEach((item) => {
      const nome = texto(item);
      if (!nome) return;
      if (!PAGAMENTOS.includes(nome)) fail(400, `Meio de pagamento inválido: ${nome}.`);
      if (!itens.includes(nome)) itens.push(nome);
    });
    return itens;
  }

  function lerAnuncio(corpo) {
    const dados = {
      category: texto(corpo.category), service: texto(corpo.service), location: texto(corpo.location),
      price: texto(corpo.price), about: texto(corpo.about), payments: lerPagamentos(corpo),
    };
    if (!CATEGORIAS.includes(dados.category)) fail(400, "Escolha uma área de atuação válida.");
    if (!dados.service || dados.service.length > 80) fail(400, "Informe o serviço oferecido (até 80 caracteres).");
    if (!dados.location || dados.location.length > 120) fail(400, "Informe cidade e estado.");
    if (!dados.price || dados.price.length > 80) fail(400, "Informe o valor ou a forma de cobrança.");
    if (!dados.about || dados.about.length > 500) fail(400, "Descreva seu serviço (até 500 caracteres).");
    return dados;
  }

  rota("GET", "/api/listings", () => {
    usuarioAtual();
    concluirContratosVencidos();
    return { listings: db.listings.filter(anuncioAtivo).map(visaoAnuncio) };
  });

  rota("POST", "/api/listings", ({ corpo }) => {
    const u = usuarioAtual();
    const dados = lerAnuncio(corpo);
    if (db.listings.filter((l) => l.ownerId === u.id).length >= 30) fail(400, "Limite de 30 anúncios atingido.");
    const anuncio = { id: novoId("l"), ownerId: u.id, ...dados, createdAt: agora() };
    db.listings.push(anuncio);
    if (u.role === "client") u.role = "both";
    salvar();
    return { listing: visaoAnuncio(anuncio), user: usuarioPublico(u) };
  });

  rota("POST", "/api/listings/:id", ({ corpo, params }) => {
    const u = usuarioAtual();
    const anuncio = anuncioPorId(params.id);
    if (!anuncio || anuncio.ownerId !== u.id) fail(404, "Anúncio não encontrado.");
    Object.assign(anuncio, lerAnuncio(corpo));
    salvar();
    return { listing: visaoAnuncio(anuncio), user: usuarioPublico(u) };
  });

  rota("DELETE", "/api/listings/:id", ({ params }) => {
    const u = usuarioAtual();
    const anuncio = anuncioPorId(params.id);
    if (!anuncio || anuncio.ownerId !== u.id) fail(404, "Anúncio não encontrado.");
    if (anuncioOcupado(anuncio.id)) fail(409, "Este anúncio tem uma contratação ativa. Aguarde ou recuse o pedido antes de excluir.");
    db.listings = db.listings.filter((l) => l.id !== anuncio.id);
    db.favorites = db.favorites.filter((f) => f.listingId !== anuncio.id);
    salvar();
    return {};
  });

  // ----- favoritos
  rota("GET", "/api/favorites", () => {
    const u = usuarioAtual();
    const favoritos = db.favorites
      .filter((f) => f.userId === u.id)
      .map((f) => anuncioPorId(f.listingId))
      .filter((l) => l && anuncioAtivo(l))
      .map(visaoAnuncio);
    return { favorites: favoritos };
  });

  rota("POST", "/api/favorites", ({ corpo }) => {
    const u = usuarioAtual();
    const anuncio = anuncioPorId(corpo.listingId);
    if (!anuncio || !anuncioAtivo(anuncio)) fail(404, "Profissional não encontrado.");
    if (anuncio.ownerId === u.id) fail(400, "Você não pode favoritar o seu próprio serviço.");
    if (!db.favorites.some((f) => f.userId === u.id && f.listingId === anuncio.id)) {
      db.favorites.push({ userId: u.id, listingId: anuncio.id });
      salvar();
    }
    return {};
  });

  rota("DELETE", "/api/favorites/:id", ({ params }) => {
    const u = usuarioAtual();
    db.favorites = db.favorites.filter((f) => !(f.userId === u.id && f.listingId === params.id));
    salvar();
    return {};
  });

  // ----- disponibilidade
  const HORA_VALIDA = /^([01]\d|2[0-3]):[0-5]\d$/;
  const DATA_VALIDA = /^\d{4}-\d{2}-\d{2}$/;

  function horariosDoDia(anuncio, dataTexto) {
    const [ano, mes, dia] = dataTexto.split("-").map(Number);
    const data = new Date(ano, mes - 1, dia, 12);
    if (data.getFullYear() !== ano || data.getMonth() !== mes - 1 || data.getDate() !== dia) fail(400, "Data inválida.");
    const todos = db.availability[anuncio.ownerId] || [];
    const hoje = new Date();
    const ehHoje = hoje.getFullYear() === ano && hoje.getMonth() === mes - 1 && hoje.getDate() === dia;
    const minutosAgora = hoje.getHours() * 60 + hoje.getMinutes();
    const ocupados = new Set(db.contracts
      .filter((c) => c.listingId === anuncio.id && c.serviceDate === dataTexto && ESTADOS_ATIVOS.includes(c.state))
      .map((c) => c.time));
    const doDia = todos.filter((s) => s.weekday === data.getDay());
    const passado = (s) => ehHoje && Number(s.time.slice(0, 2)) * 60 + Number(s.time.slice(3)) <= minutosAgora;
    const times = doDia
      .filter((s) => !ocupados.has(s.time) && !passado(s))
      .map((s) => s.time)
      .sort();
    // horários já pedidos continuam aparecendo, marcados como indisponíveis
    const busy = doDia.filter((s) => ocupados.has(s.time) && !passado(s)).map((s) => s.time).sort();
    return { configured: todos.length > 0, times, busy };
  }

  rota("GET", "/api/availability", ({ consulta }) => {
    const u = usuarioAtual();
    if (!consulta.get("listingId")) return { availability: db.availability[u.id] || [] };
    const anuncio = anuncioPorId(consulta.get("listingId"));
    if (!anuncio || !anuncioAtivo(anuncio)) fail(404, "Profissional não encontrado.");
    const data = consulta.get("date") || "";
    if (!DATA_VALIDA.test(data)) fail(400, "Data inválida.");
    return horariosDoDia(anuncio, data);
  });

  rota("POST", "/api/availability", ({ corpo }) => {
    const u = usuarioAtual();
    const lista = Array.isArray(corpo.availability) ? corpo.availability : fail(400, "Horários inválidos.");
    if (lista.length > 200) fail(400, "Horários demais.");
    const vistos = new Set();
    const limpa = [];
    lista.forEach((s) => {
      const weekday = Number(s?.weekday);
      const time = texto(s?.time);
      if (!Number.isInteger(weekday) || weekday < 0 || weekday > 6 || !HORA_VALIDA.test(time)) fail(400, "Horário inválido.");
      if (!vistos.has(`${weekday}|${time}`)) {
        vistos.add(`${weekday}|${time}`);
        limpa.push({ weekday, time });
      }
    });
    limpa.sort((a, b) => a.weekday - b.weekday || a.time.localeCompare(b.time));
    db.availability[u.id] = limpa;
    salvar();
    return { availability: limpa };
  });

  // ----- contratações
  rota("GET", "/api/contracts", () => {
    const u = usuarioAtual();
    concluirContratosVencidos();
    const meus = db.contracts.filter((c) => c.clientId === u.id || c.providerUserId === u.id);
    return { contracts: meus.sort((a, b) => b.createdAt - a.createdAt).map((c) => visaoContrato(c, u.id)) };
  });

  rota("POST", "/api/contracts", ({ corpo }) => {
    const u = usuarioAtual();
    const anuncio = anuncioPorId(corpo.listingId);
    if (!anuncio || !anuncioAtivo(anuncio)) fail(404, "Profissional não encontrado.");
    if (anuncio.ownerId === u.id) fail(400, "Você não pode contratar o seu próprio serviço.");
    const slots = Array.isArray(corpo.slots) ? corpo.slots : [{ serviceDate: corpo.serviceDate, time: corpo.time }];
    if (slots.length < 1 || slots.length > 20) fail(400, "Escolha de 1 a 20 turnos por pedido.");
    const endereco = texto(corpo.address);
    const detalhes = texto(corpo.details);
    const telefone = soDigitos(corpo.contactPhone);
    if (endereco.length > 250 || detalhes.length > 500) fail(400, "Endereço ou mensagem grandes demais.");
    if (telefone && !celularValido(telefone)) fail(400, "Informe um celular válido para contato.");
    const vistos = new Set();
    const contratos = slots.map((slot) => {
      const data = texto(slot?.serviceDate);
      const hora = texto(slot?.time);
      if (!DATA_VALIDA.test(data) || !HORA_VALIDA.test(hora)) fail(400, "Escolha uma data e horário válidos para cada turno.");
      if (vistos.has(`${data}|${hora}`)) fail(400, "Remova turnos repetidos antes de enviar.");
      vistos.add(`${data}|${hora}`);
      if (!horariosDoDia(anuncio, data).times.includes(hora)) fail(409, `O horário ${data} às ${hora} não está mais disponível. Atualize os horários e tente novamente.`);
      return {
        id: novoId("c"), listingId: anuncio.id, clientId: u.id, providerUserId: anuncio.ownerId, service: anuncio.service,
        serviceDate: data, time: hora, address: endereco, details: detalhes, contactPhone: telefone, state: ESTADO.AGUARDANDO, createdAt: agora(),
      };
    });
    contratos.forEach((contrato) => {
      db.contracts.push(contrato);
      notificar(anuncio.ownerId, "Novo pedido de contratação", `${u.name} solicitou ${anuncio.service} para ${formatarData(contrato)}.`, contrato.id);
    });
    salvar();
    const visoes = contratos.map((contrato) => visaoContrato(contrato, u.id));
    return { contract: visoes[0], contracts: visoes };
  });

  rota("POST", "/api/contracts/:id/status", ({ corpo, params }) => {
    const u = usuarioAtual();
    const c = contratoDoUsuario(params.id, u);
    const acao = corpo.status;
    if (acao === "cancel") {
      if (c.clientId !== u.id || !ESTADOS_ATIVOS.includes(c.state)) fail(409, "Este pedido não pode mais ser cancelado.");
      c.state = ESTADO.CANCELADA;
      notificar(c.providerUserId, "Pedido cancelado", `${u.name} cancelou o pedido de ${c.service}.`, c.id);
    } else if (acao === "confirm" || acao === "decline") {
      if (c.providerUserId !== u.id || c.state !== ESTADO.AGUARDANDO) fail(409, "Este pedido não está mais aguardando resposta.");
      c.state = acao === "confirm" ? ESTADO.CONFIRMADO : ESTADO.NEGADO;
      notificar(c.clientId, acao === "confirm" ? "Pedido aceito" : "Pedido recusado", `${u.name} ${acao === "confirm" ? "aceitou" : "recusou"} o pedido de ${c.service}.`, c.id);
    } else {
      fail(400, "Ação inválida.");
    }
    salvar();
    return { contract: visaoContrato(c, u.id) };
  });

  rota("GET", "/api/contracts/:id/notes", ({ params }) => {
    const u = usuarioAtual();
    const c = contratoDoUsuario(params.id, u);
    return { notes: db.notes.filter((n) => n.contractId === c.id && n.authorId === u.id).map((n) => ({ id: n.id, body: n.body, createdAt: n.createdAt })) };
  });

  rota("POST", "/api/contracts/:id/notes", ({ corpo, params }) => {
    const u = usuarioAtual();
    const c = contratoDoUsuario(params.id, u);
    const body = texto(corpo.body);
    if (!body || body.length > 2000) fail(400, "Escreva uma anotação de até 2000 caracteres.");
    const nota = { id: novoId("t"), contractId: c.id, authorId: u.id, body, createdAt: agora() };
    db.notes.push(nota);
    salvar();
    return { note: { id: nota.id, body: nota.body, createdAt: nota.createdAt } };
  });

  // ----- mensagens (uma conversa por contratação)
  function visaoConversa(c, u) {
    const outro = usuarioPorId(c.clientId === u.id ? c.providerUserId : c.clientId) || { name: "Usuário removido", profilePhoto: "" };
    return { contractId: c.id, name: outro.name, service: c.service, state: c.state, profilePhoto: outro.profilePhoto || "" };
  }

  rota("GET", "/api/messages", ({ consulta }) => {
    const u = usuarioAtual();
    concluirContratosVencidos();
    const contratoId = consulta.get("contractId");
    if (contratoId) {
      const c = contratoDoUsuario(contratoId, u);
      const mensagens = db.messages.filter((m) => m.contractId === c.id);
      let mudou = false;
      mensagens.forEach((m) => {
        if (m.senderId !== u.id && !m.readBy.includes(u.id)) { m.readBy.push(u.id); mudou = true; }
      });
      if (mudou) salvar();
      return {
        conversation: visaoConversa(c, u),
        messages: mensagens.map((m) => ({ id: m.id, body: m.body, mine: m.senderId === u.id, createdAt: m.createdAt })),
      };
    }
    const conversas = db.contracts
      .filter((c) => (c.clientId === u.id || c.providerUserId === u.id) && !ESTADOS_ENCERRADOS.includes(c.state))
      .map((c) => {
        const mensagens = db.messages.filter((m) => m.contractId === c.id);
        const ultima = mensagens[mensagens.length - 1];
        return {
          ...visaoConversa(c, u),
          preview: ultima ? ultima.body : "Toque para iniciar a conversa.",
          time: ultima ? ultima.createdAt : c.createdAt,
          unreadCount: mensagens.filter((m) => m.senderId !== u.id && !m.readBy.includes(u.id)).length,
        };
      })
      .sort((a, b) => b.time - a.time);
    return { conversations: conversas };
  });

  rota("POST", "/api/messages", ({ corpo }) => {
    const u = usuarioAtual();
    const c = contratoDoUsuario(corpo.contractId, u);
    if (ESTADOS_ENCERRADOS.includes(c.state)) fail(409, "Esta conversa foi encerrada.");
    const body = texto(corpo.body);
    if (!body || body.length > 2000) fail(400, "Escreva uma mensagem de até 2000 caracteres.");
    const mensagem = { id: novoId("m"), contractId: c.id, senderId: u.id, body, createdAt: agora(), readBy: [u.id] };
    db.messages.push(mensagem);
    const destinoId = c.clientId === u.id ? c.providerUserId : c.clientId;
    // Várias mensagens seguidas atualizam a mesma notificação em vez de criar uma por mensagem.
    const aberta = db.notifications.find((n) => n.userId === destinoId && n.contractId === c.id && !n.read && n.kind === "message");
    if (aberta) {
      aberta.text = body.slice(0, 120);
      aberta.time = agora();
    } else {
      notificar(destinoId, `Nova mensagem de ${u.name}`, body.slice(0, 120), c.id);
      db.notifications[db.notifications.length - 1].kind = "message";
    }
    salvar();
    return { message: { id: mensagem.id, body: mensagem.body, mine: true, createdAt: mensagem.createdAt } };
  });

  // ----- notificações
  rota("GET", "/api/notifications", () => {
    const u = usuarioAtual();
    const lista = db.notifications.filter((n) => n.userId === u.id).sort((a, b) => b.time - a.time);
    return { notifications: lista.map((n) => ({ id: n.id, title: n.title, text: n.text, read: n.read, time: n.time, contractId: n.contractId })) };
  });

  rota("POST", "/api/notifications", () => {
    const u = usuarioAtual();
    db.notifications.forEach((n) => { if (n.userId === u.id) n.read = true; });
    salvar();
    return {};
  });

  rota("DELETE", "/api/notifications", () => {
    const u = usuarioAtual();
    db.notifications = db.notifications.filter((n) => n.userId !== u.id);
    salvar();
    return {};
  });

  rota("POST", "/api/notifications/:id/read", ({ params }) => {
    const u = usuarioAtual();
    const n = db.notifications.find((x) => x.id === params.id && x.userId === u.id);
    if (!n) fail(404, "Notificação não encontrada.");
    n.read = true;
    salvar();
    return {};
  });

  // ---------------------------------------------------------------- ponte com o fetch do app
  async function atender(url, opcoes) {
    const alvo = new URL(url, "http://autonome.local");
    const metodo = String(opcoes.method || "GET").toUpperCase();
    const rotaEncontrada = rotas.find((r) => r.metodo === metodo && r.regex.test(alvo.pathname));
    if (!rotaEncontrada) fail(404, "Recurso não encontrado.");
    const partes = rotaEncontrada.regex.exec(alvo.pathname).slice(1);
    const params = Object.fromEntries(rotaEncontrada.nomes.map((nome, i) => [nome, decodeURIComponent(partes[i])]));
    let corpo = {};
    if (typeof opcoes.body === "string" && opcoes.body) {
      try { corpo = JSON.parse(opcoes.body); } catch (erro) { fail(400, "Requisição inválida."); }
    }
    return rotaEncontrada.tratador({ corpo, params, consulta: alvo.searchParams });
  }

  // ---------------------------------------------------------------- servidor compartilhado fixo para todos os usuários
  const CHAVE_TOKEN = "autonome-token";
  const SERVIDOR_PADRAO = ["http:", "https:"].includes(window.location.protocol)
    ? window.location.origin
    : "https://AugustoFS.pythonanywhere.com";
  const fetchOriginal = window.fetch ? window.fetch.bind(window) : null;

  function lerPreferencia(chave) {
    try { return localStorage.getItem(chave) || ""; } catch (erro) { return memoria[chave] || ""; }
  }

  function gravarPreferencia(chave, valor) {
    try {
      if (valor) localStorage.setItem(chave, valor); else localStorage.removeItem(chave);
    } catch (erro) {
      if (valor) memoria[chave] = valor; else delete memoria[chave];
    }
  }

  const enderecoServidor = () => SERVIDOR_PADRAO.replace(/\/+$/, "");
  const respostaJson = (status, corpo) => new Response(JSON.stringify(corpo), { status, headers: { "Content-Type": "application/json" } });

  // O servidor devolve fotos como "/api/photo/..."; aqui viram endereços completos para o <img> funcionar.
  function absolutizarFotos(valor, base) {
    if (typeof valor === "string") return valor.startsWith("/api/photo/") ? base + valor : valor;
    if (Array.isArray(valor)) return valor.map((item) => absolutizarFotos(item, base));
    if (valor && typeof valor === "object") {
      Object.keys(valor).forEach((chave) => { valor[chave] = absolutizarFotos(valor[chave], base); });
    }
    return valor;
  }

  async function atenderRemoto(base, url, opcoes) {
    const cabecalhos = { "Content-Type": "application/json" };
    const token = lerPreferencia(CHAVE_TOKEN);
    if (token) cabecalhos.Authorization = `Bearer ${token}`;
    const controle = new AbortController();
    const limite = setTimeout(() => controle.abort(), 25000);
    let resposta;
    try {
      resposta = await fetchOriginal(base + url, { method: opcoes.method || "GET", headers: cabecalhos, body: opcoes.body, signal: controle.signal });
    } catch (erro) {
      const demorou = erro && erro.name === "AbortError";
      return respostaJson(503, { error: demorou ? "O servidor demorou para responder. Tente de novo." : "Sem conexão com o servidor. Confira a internet e o endereço do servidor." });
    } finally {
      clearTimeout(limite);
    }
    let dados;
    try { dados = await resposta.json(); } catch (erro) { dados = { error: "O endereço informado não parece ser um servidor do AutonoMe." }; }
    if (dados && dados.token) { gravarPreferencia(CHAVE_TOKEN, dados.token); delete dados.token; }
    if (url === "/api/auth/logout" || (resposta.status === 401 && token) || (url === "/api/auth/me" && dados && dados.user == null)) gravarPreferencia(CHAVE_TOKEN, "");
    return respostaJson(resposta.status, absolutizarFotos(dados, base));
  }

  window.AutonomeServidor = {
    endereco: enderecoServidor,
  };

  window.fetch = async (entrada, opcoes = {}) => {
    const url = typeof entrada === "string" ? entrada : entrada.url;
    if (!url.startsWith("/api/")) {
      if (fetchOriginal) return fetchOriginal(entrada, opcoes);
      throw new TypeError("Sem conexão");
    }
    const base = enderecoServidor();
    if (base) return atenderRemoto(base, url, opcoes);
    let status = 200;
    let resposta;
    try {
      resposta = await atender(url, opcoes);
    } catch (erro) {
      if (erro instanceof ApiError) {
        status = erro.status;
        resposta = { error: erro.message };
      } else {
        console.error("Erro interno no servidor local:", erro);
        status = 500;
        resposta = { error: "Erro interno no app. Feche e abra o AutonoMe novamente." };
      }
    }
    return respostaJson(status, resposta);
  };
})();
