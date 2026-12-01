import os, sys, tempfile, base64, io, datetime as dt, random
os.environ["AUTONOME_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as srv
from PIL import Image
c = srv.app.test_client(); falhas = []
def cpf():
    n=[random.randint(0,9) for _ in range(9)]
    for i in (9,10):
        d=(sum(n[j]*(i+1-j) for j in range(i))*10)%11; n.append(0 if d>=10 else d)
    return "".join(map(str,n))
def call(m, p, body=None, tok=None, qs=""):
    h={"Authorization":"Bearer "+tok} if tok else {}
    r=c.open(p+qs, method=m, json=body, headers=h); return r.status_code, (r.get_json(silent=True) if r.mimetype=="application/json" else r.data)
def ok(nome, cond, extra=""):
    print(("OK  " if cond else "FAIL"), nome, "" if cond else extra)
    if not cond: falhas.append(nome)
def cadastrar(nome, email, papel):
    s,j=call("POST","/api/auth/register/start",{"name":nome,"email":email,"cpf":cpf(),"phone":"51999998888","role":papel,"password":"Senha@1234"})
    assert s==200 and j.get("devCode"),(s,j)
    s,j=call("POST","/api/auth/register/verify",{"email":email,"code":j["devCode"]}); assert s==200 and j["token"],(s,j); return j
# --- geral/CORS
s,j=call("GET","/api/health"); ok("health",s==200 and j["ok"])
r=c.open("/api/auth/login",method="OPTIONS"); ok("preflight CORS",r.status_code in (200,204) and r.headers.get("Access-Control-Allow-Origin")=="*" and "Authorization" in r.headers.get("Access-Control-Allow-Headers",""))
ok("me sem login = user null", call("GET","/api/auth/me")[1]=={"user":None})
ok("rota protegida sem login = 401", call("GET","/api/listings")[0]==401)
# --- validações de cadastro
base={"name":"Ana","email":"ana@x.com","cpf":cpf(),"phone":"51999998888","role":"client","password":"Senha@1234"}
for nome,mod,cod in [("cpf inválido",{"cpf":"11111111111"},400),("celular inválido",{"phone":"5133334444"},400),("email inválido",{"email":"ana@"},400),("senha curta",{"password":"123"},400),("papel inválido",{"role":"x"},400),("nome curto",{"name":"A"},400)]:
    ok("cadastro: "+nome, call("POST","/api/auth/register/start",{**base,**mod})[0]==cod)
# --- fluxo completo com 3 pessoas (cada uma = um "celular")
pa=cadastrar("Paulo Prestador","paulo@t.com","provider"); ca=cadastrar("Carla Cliente","carla@t.com","client"); ta,tc=pa["token"],ca["token"]
ok("e-mail repetido = 409", call("POST","/api/auth/register/start",{**base,"email":"paulo@t.com"})[0]==409)
s,j=call("POST","/api/auth/register/start",{**base,"cpf":cpf(),"email":"outro@t.com"}); ok("reenvio antes de 1 min é bloqueado", call("POST","/api/auth/verification/resend",{"email":"outro@t.com"})[0]==429)
ok("código errado", call("POST","/api/auth/register/verify",{"email":"outro@t.com","code":"AAAAAA"})[0]==400)
ok("login errado 401", call("POST","/api/auth/login",{"email":"paulo@t.com","password":"x"})[0]==401)
s,j=call("POST","/api/auth/login",{"email":"paulo@t.com","password":"Senha@1234"}); ok("login certo devolve token", s==200 and j["token"] and j["user"]["role"]=="provider")
# --- anúncio, horários
ok("categoria inválida", call("POST","/api/listings",{"category":"X","service":"a","location":"b","price":"c","about":"d"},ta)[0]==400)
s,j=call("POST","/api/listings",{"category":"Reparos e Assistência","service":"Chaveiro","location":"Picada Café, RS","price":"R$ 80","about":"Abro portas."},ta); lid=j["listing"]["id"]; ok("publicar serviço", s==200 and j["listing"]["name"]=="Paulo Prestador")
ok("cliente enxerga o serviço do prestador (outro celular)", any(l["id"]==lid for l in call("GET","/api/listings",None,tc)[1]["listings"]))
amanha=dt.date.today()+dt.timedelta(days=1); dow=(amanha.weekday()+1)%7
ok("salvar horários", call("POST","/api/availability",{"availability":[{"weekday":dow,"time":"10:00"},{"weekday":dow,"time":"15:30"},{"weekday":dow,"time":"10:00"}]},ta)[1]["availability"]==[{"weekday":dow,"time":"10:00"},{"weekday":dow,"time":"15:30"}])
s,j=call("GET","/api/availability",None,tc,f"?listingId={lid}&date={amanha}&timezoneOffsetMinutes=180"); ok("horários livres de amanhã", j=={"configured":True,"times":["10:00","15:30"]},str(j))
ok("data inválida", call("GET","/api/availability",None,tc,f"?listingId={lid}&date=2026-02-31")[0]==400)
# --- contratação
body={"listingId":lid,"serviceDate":str(amanha),"time":"10:00","address":"Rua A, 1","details":"Perdi a chave","timezoneOffsetMinutes":180}
ok("prestador não contrata a si mesmo", call("POST","/api/contracts",body,ta)[0] in (400,403))
ok("horário fora da agenda", call("POST","/api/contracts",{**body,"time":"11:00"},tc)[0]==409)
ok("data passada", call("POST","/api/contracts",{**body,"serviceDate":str(dt.date.today()-dt.timedelta(days=2))},tc)[0]==409)
s,j=call("POST","/api/contracts",body,tc); cid=j["contract"]["id"]; ok("contratar", s==200 and j["contract"]["state"]=="Aguardando confirmação" and j["contract"]["tab"]=="requested")
ok("profissional vira 'ocupado'", [l for l in call("GET","/api/listings",None,tc)[1]["listings"] if l["id"]==lid][0]["isBooked"] is True)
ok("segundo pedido bloqueado", call("POST","/api/contracts",body,tc)[0]==409)
cp=call("GET","/api/contracts",None,ta)[1]["contracts"]; ok("prestador recebe o pedido (outro celular)", len(cp)==1 and cp[0]["tab"]=="hired" and cp[0]["name"]=="Carla Cliente")
ok("notificação no prestador", call("GET","/api/notifications",None,ta)[1]["notifications"][0]["title"]=="Novo pedido de contratação")
ok("cliente não pode aceitar", call("POST",f"/api/contracts/{cid}/status",{"status":"confirm"},tc)[0]==409)
ok("terceiro não vê o pedido", call("POST",f"/api/contracts/{cid}/status",{"status":"confirm"},cadastrar("Zé","ze@t.com","client")["token"])[0]==404)
ok("prestador aceita", call("POST",f"/api/contracts/{cid}/status",{"status":"confirm"},ta)[1]["contract"]["state"]=="Confirmado")
ok("cliente é avisado", "aceitou" in call("GET","/api/notifications",None,tc)[1]["notifications"][0]["text"])
# --- chat entre dois "celulares"
call("POST","/api/messages",{"contractId":cid,"body":"Oi! Que horas chega?"},tc); call("POST","/api/messages",{"contractId":cid,"body":"Às 10h!"},ta)
conv=call("GET","/api/messages",None,tc)[1]["conversations"]; ok("conversa na lista com não lidas", conv[0]["unreadCount"]==1 and conv[0]["preview"]=="Às 10h!")
m=call("GET","/api/messages",None,tc,f"?contractId={cid}")[1]; ok("chat vê as 2 mensagens, 'mine' correto", [x["mine"] for x in m["messages"]]==[True,False])
ok("não lidas zeram ao abrir", call("GET","/api/messages",None,tc)[1]["conversations"][0]["unreadCount"]==0)
ok("terceiro não lê o chat", call("GET","/api/messages",None,cadastrar("Wil","wil@t.com","client")["token"],f"?contractId={cid}")[0]==404)
ok("notas privadas", call("POST",f"/api/contracts/{cid}/notes",{"body":"minha nota"},tc)[0]==200 and call("GET",f"/api/contracts/{cid}/notes",None,ta)[1]["notes"]==[])
# --- foto
buf=io.BytesIO(); Image.new("RGB",(64,64),(10,120,40)).save(buf,"JPEG"); uri="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
s,j=call("POST","/api/auth/profile",{"name":"Carla Cliente","profileBio":"Oi","profileLocation":"RS","profilePhoto":uri},tc); url=j["user"]["profilePhoto"]; ok("foto vira endereço", s==200 and url.startswith("/api/photo/"),url)
r=c.get(url); ok("foto servida como imagem com cache", r.status_code==200 and r.mimetype=="image/jpeg" and "max-age" in r.headers["Cache-Control"])
ok("reenviar o endereço da foto mantém a foto", call("POST","/api/auth/profile",{"name":"Carla C.","profileBio":"","profileLocation":"","profilePhoto":url},tc)[1]["user"]["profilePhoto"]!="")
ok("foto aparece no perfil visto pelo prestador", call("GET","/api/contracts",None,ta)[1]["contracts"][0]["profilePhoto"].startswith("/api/photo/"))
ok("foto inválida", call("POST","/api/auth/profile",{"name":"Carla","profilePhoto":"data:text/html;base64,AAAA"},tc)[0]==400)
# --- cancelar, favoritos, desativar
s,j=call("POST","/api/listings",{"category":"Pets e Animais","service":"Passeador","location":"RS","price":"R$ 20","about":"Passeios"},ta); l2=j["listing"]["id"]
ok("favoritar", call("POST","/api/favorites",{"listingId":l2},tc)[0]==200 and [f["id"] for f in call("GET","/api/favorites",None,tc)[1]["favorites"]]==[l2])
ok("não favorita o próprio", call("POST","/api/favorites",{"listingId":l2},ta)[0]==400)
ok("desfavoritar", call("DELETE","/api/favorites/"+l2,None,tc)[0]==200 and call("GET","/api/favorites",None,tc)[1]["favorites"]==[])
ok("cliente cancela pedido confirmado", call("POST",f"/api/contracts/{cid}/status",{"status":"cancel"},tc)[1]["contract"]["state"]=="Cancelada")
ok("prestador volta a aparecer livre", [l for l in call("GET","/api/listings",None,tc)[1]["listings"] if l["id"]==lid][0]["isBooked"] is False)
ok("chat encerrado após cancelar", call("POST","/api/messages",{"contractId":cid,"body":"x"},tc)[0]==409)
s,j=call("POST","/api/auth/deactivate/start",None,tc); ok("desativar: código", s==200 and j.get("devCode"))
ok("desativar: código errado", call("POST","/api/auth/deactivate/verify",{"code":"ZZZZZZ"},tc)[0]==400)
ok("desativar: confirma", call("POST","/api/auth/deactivate/verify",{"code":j["devCode"]},tc)[0]==200)
ok("token antigo deixa de valer", call("GET","/api/auth/me",None,tc)[1]=={"user":None})
ok("login da conta desativada recusado", call("POST","/api/auth/login",{"email":"carla@t.com","password":"Senha@1234"})[0]==403)
ok("logout invalida token", call("POST","/api/auth/logout",None,ta)[0]==200 and call("GET","/api/auth/me",None,ta)[1]=={"user":None})
for _ in range(9): call("POST","/api/auth/login",{"email":"paulo@t.com","password":"errada"})
ok("limite de tentativas de login", call("POST","/api/auth/login",{"email":"paulo@t.com","password":"Senha@1234"})[0]==429)
print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}")
