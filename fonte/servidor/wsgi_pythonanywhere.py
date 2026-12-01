# Conteúdo do arquivo WSGI do PythonAnywhere (aba Web > "WSGI configuration file").
# Apague tudo que estiver nele e cole só isto. Troque SEU_USUARIO pelo seu nome de usuário no PythonAnywhere.
import sys

caminho = "/home/SEU_USUARIO/autonome_servidor"
if caminho not in sys.path:
    sys.path.insert(0, caminho)

from app import app as application  # noqa: E402,F401
