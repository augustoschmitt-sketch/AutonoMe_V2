#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Monta o pacote da interface (index.html único) a partir de fonte/web.

Uso:
    python montar_interface.py

Gera, a partir dos mesmos arquivos:
    - autonome_servidor/interface.html   (servidor compartilhado / PythonAnywhere)
    - fonte/android/assets/index.html    (cópia usada dentro do APK)

Diferente do build_web.py antigo (que usava caminhos fixos de outra máquina),
este script usa caminhos relativos a este arquivo e não depende de Node.
"""
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
WEB = os.path.join(RAIZ, "fonte", "web")

DESTINOS = [
    os.path.join(RAIZ, "autonome_servidor", "interface.html"),
    os.path.join(RAIZ, "fonte", "android", "assets", "index.html"),
]

# Ordem importa: o servidor local define window.AutonomeServidor, depois as
# localidades (REGIOES_BR...) e por fim o app, que usa as duas.
ARQUIVOS_JS = ["server.js", "localidades.js", "app.js"]


def ler(nome, pasta=WEB):
    with open(os.path.join(pasta, nome), encoding="utf-8") as arquivo:
        return arquivo.read().replace("\r\n", "\n")


def principal():
    css = ler("style.css")
    partes_js = [ler(nome) for nome in ARQUIVOS_JS]

    for nome, conteudo in zip(ARQUIVOS_JS, partes_js):
        if "</script" in conteudo.lower():
            raise SystemExit(f"Erro: {nome} contém '</script' e quebraria o HTML embutido.")

    html = (
        '<!doctype html>\n'
        '<html lang="pt-BR"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        '<meta name="theme-color" content="#f6f7f5"><title>AutonoMe</title>\n'
        f"<style>\n{css}\n</style>\n"
        "</head><body>\n<div id=\"app\"></div>\n"
    )
    for conteudo in partes_js:
        html += f"<script>\n{conteudo}\n</script>\n"
    html += "</body>\n</html>\n"

    # O bundle não deve herdar referências a arquivos externos.
    for externo in re.findall(r'<(?:script|link)[^>]*(?:src|href)="(?!logo\.png)[^"]+"', html):
        raise SystemExit(f"Erro: referência externa inesperada no bundle: {externo}")

    for destino in DESTINOS:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(html)
        print(f"gerado {os.path.relpath(destino, RAIZ)}  ({os.path.getsize(destino) // 1024} KB)")


if __name__ == "__main__":
    principal()
