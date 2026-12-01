"""
AutonoMe - servidor compartilhado (Flask + SQLite)

Todos os celulares com o app AutonoMe conversam com ESTE servidor, por isso os usuarios se enxergam,
contratam uns aos outros e trocam mensagens. Os dados ficam no arquivo autonome.db (SQLite), ao lado deste arquivo.

Como rodar no seu computador (para testar ou apresentar na mesma rede Wi-Fi):
    pip install flask
    python app.py                 # http://127.0.0.1:8000
    python app.py --host 0.0.0.0  # aceita celulares da mesma rede: use http://IP-DO-PC:8000 no app

Hospedagem gratuita (PythonAnywhere): veja o arquivo LEIA-ME.txt.
"""
import base64
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import smtplib
import sqlite3
import time
from email.message import EmailMessage

from flask import Flask, Response, g, jsonify, request, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

VERSAO = "2.3.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("AUTONOME_DB", os.path.join(BASE_DIR, "autonome.db"))


def carregar_env():
    """Carrega as variáveis AUTONOME_* de env.json, ao lado deste arquivo.

    Assim as credenciais de e-mail (SMTP) ficam num arquivo próprio e NÃO se perdem
    quando o arquivo WSGI do PythonAnywhere é reescrito em uma atualização.
    Variáveis já definidas no ambiente continuam vencendo.
    """
    caminho = os.environ.get("AUTONOME_ENV_FILE", os.path.join(BASE_DIR, "env.json"))
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except FileNotFoundError:
        return
    except (OSError, ValueError) as erro:
        print(f"Aviso: env.json ilegível ({caminho}): {erro}")
        return
    if not isinstance(dados, dict):
        return
    for chave, valor in dados.items():
        if chave.startswith("AUTONOME_") and chave not in os.environ and valor not in (None, ""):
            os.environ[chave] = str(valor)


carregar_env()

CATEGORIAS = [
    "Construção Civil", "Trabalho Doméstico", "Entregas e Logística", "Beleza e Bem-estar", "Alimentação",
    "Reparos e Assistência", "Transporte", "Entretenimento e Eventos", "Aulas e Serviços Digitais",
    "Pets e Animais", "Serviços Pessoais", "Outros serviços",
]
AGUARDANDO, CONFIRMADO, CANCELADA, NEGADO, CONCLUIDO = "Aguardando confirmação", "Confirmado", "Cancelada", "Pedido negado", "Concluído"
ATIVOS = (AGUARDANDO, CONFIRMADO)
ENCERRADOS = (CANCELADA, NEGADO)
DDDS = set("11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 91 92 93 94 95 96 97 98 99".split())
HORA_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FOTO_RE = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$")

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
app.json.ensure_ascii = False


# ------------------------------------------------------------------ utilidades
class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def fail(status, message):
    raise ApiError(status, message)


def agora():
    return int(time.time())


def texto(valor):
    return str(valor if valor is not None else "").strip()


def novo_id(prefixo):
    return f"{prefixo}_{secrets.token_hex(8)}"


def so_digitos(valor):
    return re.sub(r"\D", "", str(valor or ""))


def cpf_valido(valor):
    cpf = so_digitos(valor)
    if len(cpf) != 11 or len(set(cpf)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(d) * (tamanho + 1 - i) for i, d in enumerate(cpf[:tamanho]))
        resto = (soma * 10) % 11
        if (0 if resto == 10 else resto) != int(cpf[tamanho]):
            return False
    return True


def celular_valido(valor):
    tel = so_digitos(valor)
    return len(tel) == 11 and tel[:2] in DDDS and tel[2] == "9"


def email_valido(valor):
    return bool(re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$", valor)) and len(valor) <= 254


def iniciais(nome):
    return "".join(p[0] for p in nome.split()[:2]).upper()


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


# ------------------------------------------------------------------ banco de dados
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, cpf TEXT NOT NULL UNIQUE, phone TEXT NOT NULL,
  role TEXT NOT NULL, pw_hash TEXT NOT NULL, bio TEXT NOT NULL DEFAULT '', location TEXT NOT NULL DEFAULT '',
  photo BLOB, photo_mime TEXT, photo_ver INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS listings(
  id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, category TEXT NOT NULL, service TEXT NOT NULL, location TEXT NOT NULL,
  price TEXT NOT NULL, about TEXT NOT NULL, payments TEXT NOT NULL DEFAULT '', created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS contracts(
  id TEXT PRIMARY KEY, listing_id TEXT NOT NULL, client_id TEXT NOT NULL, provider_user_id TEXT NOT NULL, service TEXT NOT NULL,
  service_date TEXT NOT NULL, time TEXT NOT NULL, address TEXT NOT NULL DEFAULT '', details TEXT NOT NULL DEFAULT '', contact_phone TEXT NOT NULL DEFAULT '',
  state TEXT NOT NULL, created INTEGER NOT NULL, starts_at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS idx_contracts_listing ON contracts(listing_id, state);
CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, contract_id TEXT NOT NULL, author_id TEXT NOT NULL, body TEXT NOT NULL, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS messages(
  id TEXT PRIMARY KEY, contract_id TEXT NOT NULL, sender_id TEXT NOT NULL, body TEXT NOT NULL, created INTEGER NOT NULL,
  read_by_recipient INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_messages_contract ON messages(contract_id, created);
CREATE TABLE IF NOT EXISTS notifications(
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL, text TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0,
  time INTEGER NOT NULL, contract_id TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, time);
CREATE TABLE IF NOT EXISTS favorites(user_id TEXT NOT NULL, listing_id TEXT NOT NULL, PRIMARY KEY(user_id, listing_id));
CREATE TABLE IF NOT EXISTS availability(user_id TEXT NOT NULL, weekday INTEGER NOT NULL, time TEXT NOT NULL, PRIMARY KEY(user_id, weekday, time));
CREATE TABLE IF NOT EXISTS pending(key TEXT PRIMARY KEY, data TEXT, code TEXT NOT NULL, sent_at REAL NOT NULL, expires_at REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, created INTEGER NOT NULL);
"""


def db():
    if "db" not in g:
        conexao = sqlite3.connect(DB_PATH, timeout=15)
        conexao.row_factory = sqlite3.Row
        g.db = conexao
    return g.db


def consulta(sql, args=()):
    return db().execute(sql, args).fetchall()


def um(sql, args=()):
    return db().execute(sql, args).fetchone()


def executar(sql, args=()):
    return db().execute(sql, args)


@app.teardown_appcontext
def fechar_db(_erro):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def iniciar_banco():
    conexao = sqlite3.connect(DB_PATH, timeout=15)
    conexao.executescript(SCHEMA)
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(contracts)")}
    if "contact_phone" not in colunas:
        conexao.execute("ALTER TABLE contracts ADD COLUMN contact_phone TEXT NOT NULL DEFAULT ''")
    colunas_anuncios = {linha[1] for linha in conexao.execute("PRAGMA table_info(listings)")}
    if "payments" not in colunas_anuncios:
        conexao.execute("ALTER TABLE listings ADD COLUMN payments TEXT NOT NULL DEFAULT ''")
    conexao.commit()
    conexao.close()


iniciar_banco()


# ------------------------------------------------------------------ CORS (o app abre de um arquivo local)
@app.after_request
def cors(resposta):
    resposta.headers["Access-Control-Allow-Origin"] = "*"
    resposta.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resposta.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    resposta.headers["Access-Control-Max-Age"] = "86400"
    return resposta


@app.errorhandler(ApiError)
def erro_api(erro):
    return jsonify({"error": erro.message}), erro.status


@app.errorhandler(404)
def nao_encontrado(_erro):
    return jsonify({"error": "Recurso não encontrado."}), 404


@app.errorhandler(405)
def metodo_invalido(_erro):
    return jsonify({"error": "Método não permitido."}), 405


@app.errorhandler(Exception)
def erro_interno(erro):
    app.logger.exception("Erro interno: %s", erro)
    return jsonify({"error": "Erro interno no servidor. Tente de novo em instantes."}), 500


@app.route("/api/<path:_resto>", methods=["OPTIONS"])
def preflight(_resto):
    return Response(status=204)


def corpo_json():
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


# ------------------------------------------------------------------ sessao
def token_da_requisicao():
    cabecalho = request.headers.get("Authorization", "")
    return cabecalho[7:].strip() if cabecalho.lower().startswith("bearer ") else ""


def usuario_opcional():
    token = token_da_requisicao()
    if not token:
        return None
    linha = um("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?", (hash_token(token),))
    return linha if linha and linha["active"] else None


def usuario_atual():
    usuario = usuario_opcional()
    if not usuario:
        fail(401, "Entre na sua conta para continuar.")
    return usuario


def criar_sessao(usuario_id):
    token = secrets.token_urlsafe(32)
    executar("INSERT INTO sessions(token_hash, user_id, created) VALUES (?,?,?)", (hash_token(token), usuario_id, agora()))
    return token


# ------------------------------------------------------------------ visoes
def foto_url(u):
    return f"/api/photo/{u['id']}?v={u['photo_ver']}" if u["photo"] else ""


def usuario_publico(u):
    return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"],
            "phone": u["phone"], "profileBio": u["bio"], "profileLocation": u["location"], "profilePhoto": foto_url(u)}


def anuncios_visiveis_sql():
    return "FROM listings l JOIN users o ON o.id = l.owner_id WHERE o.active = 1 AND o.role != 'client'"


def ocupados():
    return {r["listing_id"] for r in consulta("SELECT DISTINCT listing_id FROM contracts WHERE state IN (?,?)", ATIVOS)}


def visao_anuncio(l, dono, ocupado):
    return {"id": l["id"], "ownerId": l["owner_id"], "name": dono["name"], "initials": iniciais(dono["name"]),
            "profilePhoto": foto_url(dono), "profileBio": dono["bio"], "service": l["service"], "category": l["category"],
            "location": l["location"], "price": l["price"], "about": l["about"], "isBooked": l["id"] in ocupado,
            "hasAvailability": bool(dono.get("has_availability", True)),
            "payments": listar_pagamentos(l["payments"] if "payments" in l.keys() else "")}


def lista_anuncios(linhas_sql, args=()):
    ocup = ocupados()
    saida = []
    for r in consulta(f"SELECT l.*, o.id AS o_id, o.name AS o_name, o.bio AS o_bio, o.photo IS NOT NULL AS o_has_photo, o.photo_ver AS o_ver, EXISTS(SELECT 1 FROM availability a WHERE a.user_id = o.id) AS o_has_availability {linhas_sql}", args):
        dono = {"id": r["o_id"], "name": r["o_name"], "bio": r["o_bio"], "photo": r["o_has_photo"], "photo_ver": r["o_ver"], "has_availability": r["o_has_availability"]}
        saida.append(visao_anuncio(r, dono, ocup))
    return saida


def formatar_data(c):
    ano, mes, dia = c["service_date"].split("-")
    return f"{dia}/{mes}/{ano} às {c['time']}"


def visao_contrato(c, eu_id):
    solicitado = c["client_id"] == eu_id
    outro = um("SELECT * FROM users WHERE id = ?", (c["provider_user_id"] if solicitado else c["client_id"],))
    return {"id": c["id"], "tab": "requested" if solicitado else "hired", "name": outro["name"] if outro else "Usuário removido",
            "profilePhoto": foto_url(outro) if outro else "", "service": c["service"], "date": formatar_data(c), "state": c["state"],
            "listingId": c["listing_id"], "providerId": c["listing_id"], "details": c["details"], "serviceAddress": c["address"],
            "contactPhone": c["contact_phone"] if "contact_phone" in c.keys() else "", "createdAt": c["created"]}


def concluir_vencidos():
    executar("UPDATE contracts SET state = ? WHERE state = ? AND starts_at < ?", (CONCLUIDO, CONFIRMADO, agora() - 3600))
    db().commit()


def notificar(usuario_id, titulo, mensagem, contrato_id="", tipo=""):
    executar("INSERT INTO notifications(id,user_id,title,text,read,time,contract_id,kind) VALUES (?,?,?,?,0,?,?,?)",
             (novo_id("n"), usuario_id, titulo, mensagem, agora(), contrato_id, tipo))


def deslocamento():
    """minutos entre UTC e o horario do celular (Date.getTimezoneOffset); o app envia em timezoneOffsetMinutes"""
    try:
        valor = int(request.args.get("timezoneOffsetMinutes") or corpo_cache().get("timezoneOffsetMinutes") or 0)
    except (TypeError, ValueError):
        valor = 0
    return max(-840, min(840, valor))


def corpo_cache():
    if not hasattr(g, "corpo"):
        g.corpo = corpo_json() if request.method in ("POST", "DELETE") else {}
    return g.corpo


def contrato_do_usuario(contrato_id, eu):
    c = um("SELECT * FROM contracts WHERE id = ?", (contrato_id,))
    if not c or eu["id"] not in (c["client_id"], c["provider_user_id"]):
        fail(404, "Contratação não encontrada.")
    return c


# ------------------------------------------------------------------ codigos de verificacao
def enviar_email(destino, assunto, corpo):
    host = os.environ.get("AUTONOME_SMTP_HOST", "")
    usuario = os.environ.get("AUTONOME_SMTP_USER", "")
    senha = os.environ.get("AUTONOME_SMTP_PASSWORD", "")
    if not (host and usuario and senha):
        return False
    mensagem = EmailMessage()
    mensagem["Subject"], mensagem["From"], mensagem["To"] = assunto, os.environ.get("AUTONOME_SMTP_FROM", usuario), destino
    mensagem.set_content(corpo)
    with smtplib.SMTP(host, int(os.environ.get("AUTONOME_SMTP_PORT", "587")), timeout=15) as smtp:
        smtp.starttls()
        smtp.login(usuario, senha)
        smtp.send_message(mensagem)
    return True


def emitir_codigo(chave, dados, email_destino, respeitar_espera=False):
    anterior = um("SELECT * FROM pending WHERE key = ?", (chave,))
    if respeitar_espera and anterior and time.time() - anterior["sent_at"] < 60:
        fail(429, f"Aguarde {int(60 - (time.time() - anterior['sent_at'])) + 1} segundos para solicitar outro código.")
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    codigo = "".join(secrets.choice(alfabeto) for _ in range(6))
    conteudo = dados if dados is not None else (anterior["data"] if anterior else None)
    if not isinstance(conteudo, (str, type(None))):
        conteudo = json.dumps(conteudo)
    executar("INSERT OR REPLACE INTO pending(key,data,code,sent_at,expires_at,attempts) VALUES (?,?,?,?,?,0)",
             (chave, conteudo, codigo, time.time(), time.time() + 600))
    db().commit()
    try:
        enviado = enviar_email(email_destino, "Seu código do AutonoMe", f"Seu código de verificação do AutonoMe é: {codigo}\nEle vale por 10 minutos.")
    except Exception:  # noqa: BLE001
        app.logger.exception("Falha ao enviar e-mail")
        fail(503, "Não foi possível enviar o e-mail com o código agora. Tente de novo em instantes.")
    if not enviado:
        fail(503, "O envio de e-mail não está configurado neste servidor. Verifique o env.json e tente novamente.")
    return {"message": "Código enviado para o seu e-mail."}


def conferir_codigo(chave, informado):
    p = um("SELECT * FROM pending WHERE key = ?", (chave,))
    if not p or p["expires_at"] < time.time():
        executar("DELETE FROM pending WHERE key = ?", (chave,))
        db().commit()
        fail(400, "Código expirado. Solicite um novo código.")
    if p["attempts"] >= 5:
        fail(429, "Muitas tentativas. Solicite um novo código.")
    if texto(informado).upper() != p["code"]:
        executar("UPDATE pending SET attempts = attempts + 1 WHERE key = ?", (chave,))
        db().commit()
        restantes = 5 - (p["attempts"] + 1)
        fail(400, "Muitas tentativas. Solicite um novo código." if restantes <= 0 else f"Código incorreto. Tentativas restantes: {restantes}.")
    executar("DELETE FROM pending WHERE key = ?", (chave,))
    return json.loads(p["data"]) if p["data"] else None


# limite simples de tentativas de login (em memoria): 8 erros em 10 minutos por e-mail
FALHAS_LOGIN = {}


def checar_limite_login(email):
    agora_ts = time.time()
    FALHAS_LOGIN[email] = [t for t in FALHAS_LOGIN.get(email, []) if agora_ts - t < 600]
    if len(FALHAS_LOGIN[email]) >= 8:
        fail(429, "Muitas tentativas de login. Aguarde alguns minutos.")


# ------------------------------------------------------------------ rotas: geral
@app.route("/")
def raiz():
    interface_dir = os.path.join(BASE_DIR, "site")
    if not os.path.isfile(os.path.join(interface_dir, "index.html")):
        interface_dir = os.path.abspath(os.path.join(BASE_DIR, "..", "fonte", "web"))
    interface = os.path.join(interface_dir, "index.html")
    if os.path.isfile(interface):
        return send_from_directory(interface_dir, "index.html")
    return Response("<h1>AutonoMe — servidor no ar ✅</h1><p>A interface web não está instalada neste servidor.</p>", mimetype="text/html")


@app.route("/site/<path:arquivo>")
def arquivos_interface(arquivo):
    interface_dir = os.path.join(BASE_DIR, "site")
    if not os.path.isdir(interface_dir):
        interface_dir = os.path.abspath(os.path.join(BASE_DIR, "..", "fonte", "web"))
    return send_from_directory(interface_dir, arquivo)


@app.route("/logo.png")
def logo_interface():
    interface_dir = os.path.join(BASE_DIR, "site")
    if not os.path.isfile(os.path.join(interface_dir, "logo.png")):
        interface_dir = os.path.abspath(os.path.join(BASE_DIR, "..", "fonte", "web"))
    return send_from_directory(interface_dir, "logo.png")


@app.route("/api/health")
def saude():
    return jsonify({"ok": True, "app": "AutonoMe", "version": VERSAO, "time": agora()})


@app.route("/api/photo/<usuario_id>")
def foto(usuario_id):
    u = um("SELECT photo, photo_mime FROM users WHERE id = ? AND active = 1", (usuario_id,))
    if not u or not u["photo"]:
        return Response(status=404)
    resposta = Response(u["photo"], mimetype=u["photo_mime"] or "image/jpeg")
    resposta.headers["Cache-Control"] = "private, no-cache, must-revalidate"
    return resposta


# ------------------------------------------------------------------ rotas: conta
@app.route("/api/auth/me")
def auth_me():
    u = usuario_opcional()
    return jsonify({"user": usuario_publico(u) if u else None})


@app.route("/api/auth/register/start", methods=["POST"])
def registrar_inicio():
    c = corpo_json()
    nome, email, papel, senha = texto(c.get("name")), texto(c.get("email")).lower(), texto(c.get("role")) or "client", str(c.get("password") or "")
    if not 2 <= len(nome) <= 120:
        fail(400, "Informe seu nome completo.")
    if not email_valido(email):
        fail(400, "Informe um e-mail válido.")
    if not cpf_valido(c.get("cpf")):
        fail(400, "CPF inválido. Confira os números.")
    if not celular_valido(c.get("phone")):
        fail(400, "Celular inválido. Use DDD e 9 dígitos.")
    if papel not in ("client", "provider", "both"):
        fail(400, "Escolha como você quer usar o app.")
    if not 8 <= len(senha) <= 128:
        fail(400, "A senha precisa ter de 8 a 128 caracteres.")
    if um("SELECT 1 FROM users WHERE email = ?", (email,)):
        fail(409, "Este e-mail já está cadastrado.")
    cpf = so_digitos(c.get("cpf"))
    if um("SELECT 1 FROM users WHERE cpf = ?", (cpf,)):
        fail(409, "Este CPF já está cadastrado.")
    dados = {"name": nome, "email": email, "cpf": cpf, "phone": so_digitos(c.get("phone")), "role": papel,
             "pw_hash": generate_password_hash(senha, method="pbkdf2:sha256:100000")}
    return jsonify(emitir_codigo(f"register:{email}", json.dumps(dados), email))


@app.route("/api/auth/register/verify", methods=["POST"])
def registrar_verificar():
    c = corpo_json()
    email = texto(c.get("email")).lower()
    d = conferir_codigo(f"register:{email}", c.get("code"))
    if um("SELECT 1 FROM users WHERE email = ? OR cpf = ?", (d["email"], d["cpf"])):
        db().commit()
        fail(409, "Este e-mail ou CPF já está cadastrado.")
    uid = novo_id("u")
    executar("INSERT INTO users(id,name,email,cpf,phone,role,pw_hash,created) VALUES (?,?,?,?,?,?,?,?)",
             (uid, d["name"], d["email"], d["cpf"], d["phone"], d["role"], d["pw_hash"], agora()))
    token = criar_sessao(uid)
    db().commit()
    return jsonify({"user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (uid,))), "token": token})


@app.route("/api/auth/verification/resend", methods=["POST"])
def reenviar_codigo():
    c = corpo_json()
    if c.get("purpose") == "deactivate":
        u = usuario_atual()
        chave, destino = f"deactivate:{u['id']}", u["email"]
    elif c.get("purpose") in ("reactivate", "password-reset"):
        destino = texto(c.get("email")).lower()
        chave = f"{c['purpose']}:{destino}"
    else:
        destino = texto(c.get("email")).lower()
        chave = f"register:{destino}"
    if not um("SELECT 1 FROM pending WHERE key = ?", (chave,)):
        fail(400, "Nenhuma verificação em andamento. Comece novamente.")
    return jsonify(emitir_codigo(chave, None, destino, respeitar_espera=True))


@app.route("/api/auth/login", methods=["POST"])
def login():
    c = corpo_json()
    email = texto(c.get("email")).lower()
    checar_limite_login(email)
    u = um("SELECT * FROM users WHERE email = ?", (email,))
    if not u or not check_password_hash(u["pw_hash"], str(c.get("password") or "")):
        FALHAS_LOGIN.setdefault(email, []).append(time.time())
        fail(401, "E-mail ou senha incorretos.")
    if not u["active"]:
        FALHAS_LOGIN.pop(email, None)
        resposta = emitir_codigo(f"reactivate:{email}", None, email, respeitar_espera=True)
        return jsonify({"reactivationRequired": True, "email": email, **resposta})
    FALHAS_LOGIN.pop(email, None)
    token = criar_sessao(u["id"])
    db().commit()
    return jsonify({"user": usuario_publico(u), "token": token})


@app.route("/api/auth/reactivate/verify", methods=["POST"])
def reativar_confirmar():
    c = corpo_json()
    email = texto(c.get("email")).lower()
    conferir_codigo(f"reactivate:{email}", c.get("code"))
    u = um("SELECT * FROM users WHERE email = ?", (email,))
    if not u:
        fail(400, "Conta não encontrada. Tente entrar novamente.")
    executar("UPDATE users SET active = 1 WHERE id = ?", (u["id"],))
    token = criar_sessao(u["id"])
    db().commit()
    return jsonify({"user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (u["id"],))), "token": token})


@app.route("/api/auth/password/reset/start", methods=["POST"])
def redefinir_senha_inicio():
    email = texto(corpo_json().get("email")).lower()
    if not email_valido(email):
        fail(400, "Informe um e-mail válido.")
    if um("SELECT 1 FROM users WHERE email = ?", (email,)):
        emitir_codigo(f"password-reset:{email}", None, email, respeitar_espera=True)
    return jsonify({"message": "Se houver uma conta com esse e-mail, enviaremos um código de recuperação."})


@app.route("/api/auth/password/reset/verify", methods=["POST"])
def redefinir_senha_confirmar():
    c = corpo_json()
    email = texto(c.get("email")).lower()
    senha = str(c.get("password") or "")
    if not 8 <= len(senha) <= 128:
        fail(400, "A nova senha precisa ter de 8 a 128 caracteres.")
    conferir_codigo(f"password-reset:{email}", c.get("code"))
    u = um("SELECT * FROM users WHERE email = ?", (email,))
    if not u:
        fail(400, "Não foi possível localizar essa conta. Confira o e-mail e tente novamente.")
    executar("UPDATE users SET pw_hash = ? WHERE id = ?", (generate_password_hash(senha, method="pbkdf2:sha256:100000"), u["id"]))
    executar("DELETE FROM sessions WHERE user_id = ?", (u["id"],))
    db().commit()
    return jsonify({"message": "Senha redefinida. Entre com sua nova senha."})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    token = token_da_requisicao()
    if token:
        executar("DELETE FROM sessions WHERE token_hash = ?", (hash_token(token),))
        db().commit()
    return jsonify({})


@app.route("/api/auth/role", methods=["POST"])
def mudar_papel():
    u = usuario_atual()
    papel = corpo_json().get("role")
    if papel not in ("client", "provider", "both"):
        fail(400, "Perfil inválido.")
    executar("UPDATE users SET role = ? WHERE id = ?", (papel, u["id"]))
    db().commit()
    return jsonify({"user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (u["id"],)))})


@app.route("/api/auth/profile", methods=["POST"])
def atualizar_perfil():
    u = usuario_atual()
    c = corpo_json()
    nome, bio, local, foto_nova = texto(c.get("name")), texto(c.get("profileBio")), texto(c.get("profileLocation")), str(c.get("profilePhoto") or "")
    if not 2 <= len(nome) <= 120:
        fail(400, "Informe um nome de exibição válido.")
    if len(bio) > 500:
        fail(400, "O texto sobre você pode ter até 500 caracteres.")
    if len(local) > 120:
        fail(400, "Cidade e estado podem ter até 120 caracteres.")
    executar("UPDATE users SET name = ?, bio = ?, location = ? WHERE id = ?", (nome, bio, local, u["id"]))
    if not foto_nova:
        executar("UPDATE users SET photo = NULL, photo_mime = NULL, photo_ver = photo_ver + 1 WHERE id = ?", (u["id"],))
    elif foto_nova.startswith("data:"):
        m = FOTO_RE.match(foto_nova)
        if not m or len(foto_nova) > 400 * 1024:
            fail(400, "Foto inválida ou grande demais.")
        executar("UPDATE users SET photo = ?, photo_mime = ?, photo_ver = photo_ver + 1 WHERE id = ?", (base64.b64decode(m.group(2)), m.group(1), u["id"]))
    # qualquer outro valor (endereço da foto atual) significa "manter a foto"
    db().commit()
    return jsonify({"user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (u["id"],)))})


@app.route("/api/auth/deactivate/start", methods=["POST"])
def desativar_inicio():
    u = usuario_atual()
    return jsonify(emitir_codigo(f"deactivate:{u['id']}", None, u["email"]))


@app.route("/api/auth/deactivate/verify", methods=["POST"])
def desativar_confirmar():
    u = usuario_atual()
    conferir_codigo(f"deactivate:{u['id']}", corpo_json().get("code"))
    executar("UPDATE users SET active = 0 WHERE id = ?", (u["id"],))
    executar("DELETE FROM sessions WHERE user_id = ?", (u["id"],))
    db().commit()
    return jsonify({})


# ------------------------------------------------------------------ rotas: anuncios
PAGAMENTOS = ["Pix", "Dinheiro", "Cartão de crédito", "Cartão de débito", "Transferência bancária", "Vale-refeição", "Cheque"]


def listar_pagamentos(bruto):
    """payments é gravado separado por '|'; itens fora da lista predefinida são ignorados."""
    return [item for item in texto(bruto).split("|") if item in PAGAMENTOS]


def ler_pagamentos(c):
    valor = c.get("payments")
    if valor is None:
        return []
    if isinstance(valor, str):
        valor = [item for item in valor.split("|") if item]
    if not isinstance(valor, list):
        fail(400, "Meios de pagamento inválidos.")
    itens = []
    for item in valor:
        item = texto(item)
        if not item:
            continue
        if item not in PAGAMENTOS:
            fail(400, f"Meio de pagamento inválido: {item}.")
        if item not in itens:
            itens.append(item)
    if len(itens) > len(PAGAMENTOS):
        fail(400, "Meios de pagamento inválidos.")
    return itens


def ler_anuncio(c):
    d = {k: texto(c.get(k)) for k in ("category", "service", "location", "price", "about")}
    d["payments"] = ler_pagamentos(c)
    if d["category"] not in CATEGORIAS:
        fail(400, "Escolha uma área de atuação válida.")
    if not d["service"] or len(d["service"]) > 80:
        fail(400, "Informe o serviço oferecido (até 80 caracteres).")
    if not d["location"] or len(d["location"]) > 120:
        fail(400, "Informe cidade e estado.")
    if not d["price"] or len(d["price"]) > 80:
        fail(400, "Informe o valor ou a forma de cobrança.")
    if not d["about"] or len(d["about"]) > 500:
        fail(400, "Descreva seu serviço (até 500 caracteres).")
    return d


def anuncio_pronto(listing_id):
    return lista_anuncios(anuncios_visiveis_sql() + " AND l.id = ?", (listing_id,))[0]


@app.route("/api/listings")
def listar_anuncios():
    usuario_atual()
    concluir_vencidos()
    return jsonify({"listings": lista_anuncios(anuncios_visiveis_sql() + " ORDER BY l.created DESC")})


@app.route("/api/listings", methods=["POST"])
def criar_anuncio():
    u = usuario_atual()
    d = ler_anuncio(corpo_json())
    if um("SELECT COUNT(*) AS n FROM listings WHERE owner_id = ?", (u["id"],))["n"] >= 30:
        fail(400, "Limite de 30 anúncios atingido.")
    lid = novo_id("l")
    executar("INSERT INTO listings(id,owner_id,category,service,location,price,about,payments,created) VALUES (?,?,?,?,?,?,?,?,?)",
             (lid, u["id"], d["category"], d["service"], d["location"], d["price"], d["about"], "|".join(d["payments"]), agora()))
    if u["role"] == "client":
        executar("UPDATE users SET role = 'both' WHERE id = ?", (u["id"],))
    db().commit()
    return jsonify({"listing": anuncio_pronto(lid), "user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (u["id"],)))})


@app.route("/api/listings/<listing_id>", methods=["POST"])
def editar_anuncio(listing_id):
    u = usuario_atual()
    if not um("SELECT 1 FROM listings WHERE id = ? AND owner_id = ?", (listing_id, u["id"])):
        fail(404, "Anúncio não encontrado.")
    d = ler_anuncio(corpo_json())
    executar("UPDATE listings SET category=?, service=?, location=?, price=?, about=?, payments=? WHERE id = ?",
             (d["category"], d["service"], d["location"], d["price"], d["about"], "|".join(d["payments"]), listing_id))
    db().commit()
    return jsonify({"listing": anuncio_pronto(listing_id), "user": usuario_publico(um("SELECT * FROM users WHERE id = ?", (u["id"],)))})


@app.route("/api/listings/<listing_id>", methods=["DELETE"])
def excluir_anuncio(listing_id):
    u = usuario_atual()
    if not um("SELECT 1 FROM listings WHERE id = ? AND owner_id = ?", (listing_id, u["id"])):
        fail(404, "Anúncio não encontrado.")
    if listing_id in ocupados():
        fail(409, "Este anúncio tem uma contratação ativa. Aguarde ou recuse o pedido antes de excluir.")
    executar("DELETE FROM listings WHERE id = ?", (listing_id,))
    executar("DELETE FROM favorites WHERE listing_id = ?", (listing_id,))
    db().commit()
    return jsonify({})


# ------------------------------------------------------------------ rotas: favoritos
@app.route("/api/favorites")
def listar_favoritos():
    u = usuario_atual()
    return jsonify({"favorites": lista_anuncios(anuncios_visiveis_sql() + " AND l.id IN (SELECT listing_id FROM favorites WHERE user_id = ?)", (u["id"],))})


@app.route("/api/favorites", methods=["POST"])
def favoritar():
    u = usuario_atual()
    lid = corpo_json().get("listingId")
    linha = um("SELECT l.owner_id " + anuncios_visiveis_sql() + " AND l.id = ?", (lid,))
    if not linha:
        fail(404, "Profissional não encontrado.")
    if linha["owner_id"] == u["id"]:
        fail(400, "Você não pode favoritar o seu próprio serviço.")
    executar("INSERT OR IGNORE INTO favorites(user_id, listing_id) VALUES (?,?)", (u["id"], lid))
    db().commit()
    return jsonify({})


@app.route("/api/favorites/<listing_id>", methods=["DELETE"])
def desfavoritar(listing_id):
    u = usuario_atual()
    executar("DELETE FROM favorites WHERE user_id = ? AND listing_id = ?", (u["id"], listing_id))
    db().commit()
    return jsonify({})


# ------------------------------------------------------------------ rotas: horarios
def horarios_do_dia(anuncio, data_texto):
    try:
        data = dt.date.fromisoformat(data_texto)
    except ValueError:
        fail(400, "Data inválida.")
    dia_js = (data.weekday() + 1) % 7  # 0 = domingo, igual ao JavaScript
    todos = consulta("SELECT weekday, time FROM availability WHERE user_id = ?", (anuncio["owner_id"],))
    agora_local = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(minutes=deslocamento())
    eh_hoje = agora_local.date() == data
    minutos_agora = agora_local.hour * 60 + agora_local.minute
    tomados = {r["time"] for r in consulta("SELECT time FROM contracts WHERE listing_id = ? AND service_date = ? AND state IN (?,?)", (anuncio["id"], data_texto, *ATIVOS))}
    do_dia = [s for s in todos if s["weekday"] == dia_js]

    def passou(s):
        return eh_hoje and int(s["time"][:2]) * 60 + int(s["time"][3:]) <= minutos_agora

    livres = sorted(s["time"] for s in do_dia if s["time"] not in tomados and not passou(s))
    # horarios ja pedidos continuam aparecendo, marcados como indisponiveis
    ocupados_hoje = sorted(s["time"] for s in do_dia if s["time"] in tomados and not passou(s))
    return {"configured": len(todos) > 0, "times": livres, "busy": ocupados_hoje}


@app.route("/api/availability")
def ver_disponibilidade():
    u = usuario_atual()
    lid = request.args.get("listingId")
    if not lid:
        linhas = consulta("SELECT weekday, time FROM availability WHERE user_id = ? ORDER BY weekday, time", (u["id"],))
        return jsonify({"availability": [{"weekday": r["weekday"], "time": r["time"]} for r in linhas]})
    anuncio = um("SELECT l.* " + anuncios_visiveis_sql() + " AND l.id = ?", (lid,))
    if not anuncio:
        fail(404, "Profissional não encontrado.")
    data = request.args.get("date") or ""
    if not DATA_RE.match(data):
        fail(400, "Data inválida.")
    return jsonify(horarios_do_dia(anuncio, data))


@app.route("/api/availability", methods=["POST"])
def salvar_disponibilidade():
    u = usuario_atual()
    lista = corpo_json().get("availability")
    if not isinstance(lista, list):
        fail(400, "Horários inválidos.")
    if len(lista) > 200:
        fail(400, "Horários demais.")
    unicos = {}
    for s in lista:
        try:
            dia, hora = int(s.get("weekday")), texto(s.get("time"))
        except (AttributeError, TypeError, ValueError):
            fail(400, "Horário inválido.")
        if not 0 <= dia <= 6 or not HORA_RE.match(hora):
            fail(400, "Horário inválido.")
        unicos[(dia, hora)] = True
    ordenados = sorted(unicos)
    executar("DELETE FROM availability WHERE user_id = ?", (u["id"],))
    db().executemany("INSERT INTO availability(user_id, weekday, time) VALUES (?,?,?)", [(u["id"], d, h) for d, h in ordenados])
    db().commit()
    return jsonify({"availability": [{"weekday": d, "time": h} for d, h in ordenados]})


# ------------------------------------------------------------------ rotas: contratacoes
@app.route("/api/contracts")
def listar_contratos():
    u = usuario_atual()
    concluir_vencidos()
    linhas = consulta("SELECT * FROM contracts WHERE client_id = ? OR provider_user_id = ? ORDER BY created DESC, rowid DESC", (u["id"], u["id"]))
    return jsonify({"contracts": [visao_contrato(c, u["id"]) for c in linhas]})


@app.route("/api/contracts", methods=["POST"])
def criar_contrato():
    u = usuario_atual()
    c = corpo_json()
    anuncio = um("SELECT l.* " + anuncios_visiveis_sql() + " AND l.id = ?", (c.get("listingId"),))
    if not anuncio:
        fail(404, "Profissional não encontrado.")
    if anuncio["owner_id"] == u["id"]:
        fail(400, "Você não pode contratar o seu próprio serviço.")
    slots = c.get("slots")
    if not isinstance(slots, list):
        slots = [{"serviceDate": c.get("serviceDate"), "time": c.get("time")}]
    if not 1 <= len(slots) <= 20:
        fail(400, "Escolha de 1 a 20 turnos por pedido.")
    telefone = so_digitos(c.get("contactPhone"))
    if telefone and not celular_valido(telefone):
        fail(400, "Informe um celular válido para contato.")
    endereco, detalhes = texto(c.get("address")), texto(c.get("details"))
    if len(endereco) > 250 or len(detalhes) > 500:
        fail(400, "Endereço ou mensagem grandes demais.")
    selecionados = set()
    criados = []
    for slot in slots:
        try:
            data, hora = texto(slot.get("serviceDate")), texto(slot.get("time"))
        except AttributeError:
            fail(400, "Turno inválido.")
        if not DATA_RE.match(data) or not HORA_RE.match(hora):
            fail(400, "Escolha uma data e horário válidos para cada turno.")
        if (data, hora) in selecionados:
            fail(400, "Remova turnos repetidos antes de enviar.")
        selecionados.add((data, hora))
        if hora not in horarios_do_dia(anuncio, data)["times"]:
            fail(409, f"O horário {data} às {hora} não está mais disponível. Atualize os horários e tente novamente.")
        local = dt.datetime.fromisoformat(f"{data}T{hora}:00")
        inicio_utc = int((local + dt.timedelta(minutes=deslocamento())).replace(tzinfo=dt.timezone.utc).timestamp())
        cid = novo_id("c")
        executar("INSERT INTO contracts(id,listing_id,client_id,provider_user_id,service,service_date,time,address,details,contact_phone,state,created,starts_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (cid, anuncio["id"], u["id"], anuncio["owner_id"], anuncio["service"], data, hora, endereco, detalhes, telefone, AGUARDANDO, agora(), inicio_utc))
        contrato = um("SELECT * FROM contracts WHERE id = ?", (cid,))
        criados.append(contrato)
        notificar(anuncio["owner_id"], "Novo pedido de contratação", f"{u['name']} solicitou {anuncio['service']} para {formatar_data(contrato)}.", cid)
    db().commit()
    contratos = [visao_contrato(contrato, u["id"]) for contrato in criados]
    return jsonify({"contract": contratos[0], "contracts": contratos})


@app.route("/api/contracts/<contract_id>/status", methods=["POST"])
def mudar_status(contract_id):
    u = usuario_atual()
    c = contrato_do_usuario(contract_id, u)
    acao = corpo_json().get("status")
    if acao == "cancel":
        if c["client_id"] != u["id"] or c["state"] not in ATIVOS:
            fail(409, "Este pedido não pode mais ser cancelado.")
        novo = CANCELADA
        notificar(c["provider_user_id"], "Pedido cancelado", f"{u['name']} cancelou o pedido de {c['service']}.", c["id"])
    elif acao in ("confirm", "decline"):
        if c["provider_user_id"] != u["id"] or c["state"] != AGUARDANDO:
            fail(409, "Este pedido não está mais aguardando resposta.")
        novo = CONFIRMADO if acao == "confirm" else NEGADO
        notificar(c["client_id"], "Pedido aceito" if acao == "confirm" else "Pedido recusado",
                  f"{u['name']} {'aceitou' if acao == 'confirm' else 'recusou'} o pedido de {c['service']}.", c["id"])
    else:
        fail(400, "Ação inválida.")
    executar("UPDATE contracts SET state = ? WHERE id = ?", (novo, c["id"]))
    db().commit()
    return jsonify({"contract": visao_contrato(um("SELECT * FROM contracts WHERE id = ?", (c["id"],)), u["id"])})


@app.route("/api/contracts/<contract_id>/notes")
def listar_notas(contract_id):
    u = usuario_atual()
    contrato_do_usuario(contract_id, u)
    linhas = consulta("SELECT id, body, created FROM notes WHERE contract_id = ? AND author_id = ? ORDER BY created, rowid", (contract_id, u["id"]))
    return jsonify({"notes": [{"id": r["id"], "body": r["body"], "createdAt": r["created"]} for r in linhas]})


@app.route("/api/contracts/<contract_id>/notes", methods=["POST"])
def criar_nota(contract_id):
    u = usuario_atual()
    contrato_do_usuario(contract_id, u)
    corpo = texto(corpo_json().get("body"))
    if not corpo or len(corpo) > 2000:
        fail(400, "Escreva uma anotação de até 2000 caracteres.")
    nid, criado = novo_id("t"), agora()
    executar("INSERT INTO notes(id,contract_id,author_id,body,created) VALUES (?,?,?,?,?)", (nid, contract_id, u["id"], corpo, criado))
    db().commit()
    return jsonify({"note": {"id": nid, "body": corpo, "createdAt": criado}})


# ------------------------------------------------------------------ rotas: mensagens agrupadas por pessoa
def contratos_da_pessoa(eu_id, outra_id):
    return consulta(
        "SELECT * FROM contracts WHERE (client_id = ? AND provider_user_id = ?) OR (client_id = ? AND provider_user_id = ?) ORDER BY created DESC, rowid DESC",
        (eu_id, outra_id, outra_id, eu_id),
    )


def mensagens_dos_contratos(contratos):
    if not contratos:
        return []
    ids = [c["id"] for c in contratos]
    marcadores = ",".join("?" for _ in ids)
    return consulta(f"SELECT * FROM messages WHERE contract_id IN ({marcadores}) ORDER BY created, rowid", ids)


def visao_conversa_pessoa(outra_id, eu_id, contratos, mensagens):
    outro = um("SELECT * FROM users WHERE id = ?", (outra_id,))
    ativos = [c for c in contratos if c["state"] in ATIVOS]
    referencia = ativos[0] if ativos else contratos[0]
    nao_lidas = sum(1 for m in mensagens if m["sender_id"] != eu_id and not m["read_by_recipient"])
    ultima = mensagens[-1] if mensagens else None
    return {
        "userId": outra_id,
        "contractId": referencia["id"],
        "name": outro["name"] if outro else "Usuário removido",
        "profilePhoto": foto_url(outro) if outro else "",
        "serviceCount": len({c["service"] for c in contratos}),
        "state": "Contratação em andamento" if ativos else "Histórico",
        "canSend": bool(ativos and outro and outro["active"]),
        "preview": ultima["body"] if ultima else "Toque para iniciar a conversa.",
        "time": ultima["created"] if ultima else referencia["created"],
        "unreadCount": nao_lidas,
    }


@app.route("/api/messages")
def ver_mensagens():
    u = usuario_atual()
    concluir_vencidos()
    contrato_id = request.args.get("contractId")
    outra_id = request.args.get("userId")
    if contrato_id:
        c = contrato_do_usuario(contrato_id, u)
        outra_id = c["provider_user_id"] if c["client_id"] == u["id"] else c["client_id"]
    if outra_id:
        outra_id = texto(outra_id)
        contratos = contratos_da_pessoa(u["id"], outra_id)
        if not contratos:
            fail(404, "Conversa não encontrada.")
        mensagens = mensagens_dos_contratos(contratos)
        ids = [c["id"] for c in contratos]
        marcadores = ",".join("?" for _ in ids)
        executar(f"UPDATE messages SET read_by_recipient = 1 WHERE contract_id IN ({marcadores}) AND sender_id != ? AND read_by_recipient = 0", [*ids, u["id"]])
        db().commit()
        return jsonify({
            "conversation": visao_conversa_pessoa(outra_id, u["id"], contratos, mensagens),
            "messages": [{"id": m["id"], "body": m["body"], "mine": m["sender_id"] == u["id"], "createdAt": m["created"]} for m in mensagens],
        })

    agrupados = {}
    contratos = consulta("SELECT * FROM contracts WHERE client_id = ? OR provider_user_id = ? ORDER BY created DESC, rowid DESC", (u["id"], u["id"]))
    for c in contratos:
        outra = c["provider_user_id"] if c["client_id"] == u["id"] else c["client_id"]
        agrupados.setdefault(outra, []).append(c)
    conversas = []
    for outra, contratos_pessoa in agrupados.items():
        mensagens = mensagens_dos_contratos(contratos_pessoa)
        if not mensagens and not any(c["state"] in ATIVOS for c in contratos_pessoa):
            continue
        conversas.append(visao_conversa_pessoa(outra, u["id"], contratos_pessoa, mensagens))
    conversas.sort(key=lambda x: x["time"], reverse=True)
    return jsonify({"conversations": conversas})


@app.route("/api/messages", methods=["POST"])
def enviar_mensagem():
    u = usuario_atual()
    c = corpo_json()
    outra_id = texto(c.get("userId"))
    if not outra_id and c.get("contractId"):
        legado = contrato_do_usuario(c.get("contractId"), u)
        outra_id = legado["provider_user_id"] if legado["client_id"] == u["id"] else legado["client_id"]
    if not outra_id or outra_id == u["id"]:
        fail(400, "Escolha uma pessoa para enviar a mensagem.")
    destino_user = um("SELECT * FROM users WHERE id = ? AND active = 1", (outra_id,))
    if not destino_user:
        fail(404, "Este usuário não está disponível para conversa.")
    contrato = um(
        "SELECT * FROM contracts WHERE ((client_id = ? AND provider_user_id = ?) OR (client_id = ? AND provider_user_id = ?)) AND state IN (?,?) ORDER BY created DESC LIMIT 1",
        (u["id"], outra_id, outra_id, u["id"], *ATIVOS),
    )
    if not contrato:
        fail(409, "Não há uma contratação em andamento para continuar esta conversa.")
    corpo = texto(c.get("body"))
    if not corpo or len(corpo) > 2000:
        fail(400, "Escreva uma mensagem de até 2000 caracteres.")
    mid, criado = novo_id("m"), agora()
    executar("INSERT INTO messages(id,contract_id,sender_id,body,created,read_by_recipient) VALUES (?,?,?,?,?,0)", (mid, contrato["id"], u["id"], corpo, criado))
    aberta = um("SELECT id FROM notifications WHERE user_id = ? AND contract_id = ? AND read = 0 AND kind = 'message'", (outra_id, contrato["id"]))
    if aberta:
        executar("UPDATE notifications SET text = ?, time = ? WHERE id = ?", (corpo[:120], criado, aberta["id"]))
    else:
        notificar(outra_id, f"Nova mensagem de {u['name']}", corpo[:120], contrato["id"], "message")
    db().commit()
    return jsonify({"message": {"id": mid, "body": corpo, "mine": True, "createdAt": criado}})


# ------------------------------------------------------------------ rotas: notificacoes
@app.route("/api/notifications")
def listar_notificacoes():
    u = usuario_atual()
    linhas = consulta("SELECT * FROM notifications WHERE user_id = ? ORDER BY time DESC, rowid DESC", (u["id"],))
    return jsonify({"notifications": [{"id": n["id"], "title": n["title"], "text": n["text"], "read": bool(n["read"]), "time": n["time"], "contractId": n["contract_id"]} for n in linhas]})


@app.route("/api/notifications", methods=["POST"])
def marcar_todas():
    u = usuario_atual()
    executar("UPDATE notifications SET read = 1 WHERE user_id = ?", (u["id"],))
    db().commit()
    return jsonify({})


@app.route("/api/notifications", methods=["DELETE"])
def apagar_notificacoes():
    u = usuario_atual()
    executar("DELETE FROM notifications WHERE user_id = ?", (u["id"],))
    db().commit()
    return jsonify({})


@app.route("/api/notifications/<notificacao_id>/read", methods=["POST"])
def marcar_uma(notificacao_id):
    u = usuario_atual()
    if not um("SELECT 1 FROM notifications WHERE id = ? AND user_id = ?", (notificacao_id, u["id"])):
        fail(404, "Notificação não encontrada.")
    executar("UPDATE notifications SET read = 1 WHERE id = ?", (notificacao_id,))
    db().commit()
    return jsonify({})


if __name__ == "__main__":
    import argparse

    analisador = argparse.ArgumentParser(description="Servidor do AutonoMe")
    analisador.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 para aceitar celulares da mesma rede")
    analisador.add_argument("--port", type=int, default=8000)
    argumentos = analisador.parse_args()
    print(f"AutonoMe servidor {VERSAO} | banco: {DB_PATH}")
    app.run(host=argumentos.host, port=argumentos.port, threaded=True)
