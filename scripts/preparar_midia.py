#!/usr/bin/env python3
"""Prepara imagens e PDFs do portfólio para a web e gera dados/portfolio.js.

Uso (na pasta do portfólio):
    python3 scripts/preparar_midia.py                 # gera mídia; não mexe num portfolio.js já existente
    python3 scripts/preparar_midia.py --sobrescrever  # regenera também o portfolio.js
    python3 scripts/preparar_midia.py --so-estante    # só atualiza a estante de PDFs

Os arquivos originais nunca são alterados.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# pasta de origem -> chave da categoria
PASTAS = {
    "revistas": "revistas",
    "livros-didaticos": "livros-didaticos",
    "avaliacoes": "avaliacoes",
    "diversos": "diversos",
    "pdfs-flip": "materiais",
}
IMAGENS = (".jpg", ".jpeg", ".png")
TAM_GRANDE = 1600
TAM_MINI = 480


def _sem_extensao_e_sufixo(nome):
    base = os.path.splitext(os.path.basename(nome))[0]
    return re.sub(r"_\d+_o$", "", base)  # sufixo de exportação do Flickr


def slugify(nome):
    base = _sem_extensao_e_sufixo(nome)
    base = base.replace("º", "o").replace("ª", "a")
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "-", base.lower())
    return base.strip("-")


def slug_unico(nome, usados):
    base = slugify(nome)
    slug, n = base, 2
    while slug in usados:
        slug, n = "%s-%d" % (base, n), n + 1
    usados.add(slug)
    return slug


# grupo da estante pelo nome do arquivo (primeira regra que bater)
GRUPOS_PDF = [
    ("catalogos", ("catalogo",)),
    ("labs", ("labs",)),
    ("planos-de-aula", ("stellare", "plano")),
    ("avaliacoes", ("simulado", "avaliacao", "saeb", "prova")),
]


def grupo_do_pdf(nome):
    chave = slugify(nome)
    for grupo, palavras in GRUPOS_PDF:
        if any(p in chave for p in palavras):
            return grupo
    return "outros"


def titulo_de(nome):
    base = _sem_extensao_e_sufixo(nome)
    base = re.sub(r"[-_]+", " ", base)
    base = re.sub(r"\s+", " ", base).strip()
    return base[:1].upper() + base[1:]


def gerar_js(dados):
    corpo = json.dumps(dados, ensure_ascii=False, indent=2)
    return ("window.PORTFOLIO = " + corpo + ";\n")


def salvar_dados(dados, caminho, sobrescrever=False):
    if os.path.exists(caminho) and not sobrescrever:
        return False
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("// Lista do portfólio. Veja COMO-ADICIONAR.md para incluir itens.\n")
        f.write(gerar_js(dados))
    return True


def dimensoes(caminho):
    saida = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", caminho],
                           capture_output=True, text=True, check=True).stdout
    largura = int(re.search(r"pixelWidth: (\d+)", saida).group(1))
    altura = int(re.search(r"pixelHeight: (\d+)", saida).group(1))
    return largura, altura


def _maior_lado(caminho):
    return max(dimensoes(caminho))


def _redimensionar(origem, destino, maximo):
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(origem):
        return
    lado = min(maximo, _maior_lado(origem))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80",
                    "-Z", str(lado), origem, "--out", destino],
                   capture_output=True, check=True)


# PDFs maiores que isso ganham uma versão leve para o site (o GitHub recusa arquivos acima de 100 MB
# e um PDF enorme demora para abrir no celular). O original na pasta não é alterado.
LIMITE_PDF_MB = 20


# Elementos a tirar dos PDFs na versão do site (um logo, por exemplo). Veja o próprio arquivo.
AJUSTES_PDF = os.path.join(RAIZ, "dados", "ajustes-pdf.json")


def ajustes_do_pdf(nome, caminho=None):
    caminho = caminho or AJUSTES_PDF
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8") as f:
        ajustes = json.load(f)
    # o macOS grava acentos de nomes de arquivo de outro jeito (NFD): compara normalizado
    alvo = unicodedata.normalize("NFC", nome)
    for chave, valor in ajustes.items():
        if unicodedata.normalize("NFC", chave) == alvo and isinstance(valor, dict):
            return valor.get("cobrir", [])
    return []


def publicar_pdf(origem, destino, cobrir=()):
    """Grava o PDF do site: cópia do original, versão leve (se for grande) e/ou com áreas cobertas.
    Devolve True se gravou."""
    referencia = os.path.getmtime(origem)
    if cobrir and os.path.exists(AJUSTES_PDF):
        referencia = max(referencia, os.path.getmtime(AJUSTES_PDF))  # ajustes mudaram: refaz
    if os.path.exists(destino) and os.path.getmtime(destino) >= referencia:
        return False
    grande = os.path.getsize(origem) > LIMITE_PDF_MB * 1024 * 1024
    if grande or cobrir:
        import comprimir_pdf  # só no macOS; carregado apenas quando precisa
        print("Gerando versão do site de %s..." % os.path.basename(origem))
        comprimir_pdf.gerar(origem, destino, cobrir=cobrir, rasterizar_tudo=grande)
        return True
    shutil.copy2(origem, destino)
    return True


def copiar_se_mudou(origem, destino):
    """Copia se o destino não existe ou se o original é mais novo. Devolve True se copiou."""
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(origem):
        return False
    shutil.copy2(origem, destino)
    return True


def _versionado(raiz, rel):
    """`rel?v=xxxxxxxx`: o endereço muda quando o arquivo muda, e o navegador não mostra a versão velha."""
    with open(os.path.join(raiz, rel), "rb") as f:
        return "%s?v=%s" % (rel, hashlib.sha1(f.read()).hexdigest()[:8])


def _capa_pdf(pdf, destino):
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(pdf):
        return
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["qlmanage", "-t", "-s", "600", "-o", tmp, pdf],
                       capture_output=True, check=True)
        png = os.path.join(tmp, os.path.basename(pdf) + ".png")
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                        png, "--out", destino], capture_output=True, check=True)


def preparar_estante(raiz=RAIZ):
    """PDFs nas pastas de origem vão para a estante. Estar na pasta = liberado para o site."""
    estante, usados = [], set()
    for pasta, cat in PASTAS.items():
        origem_dir = os.path.join(raiz, pasta)
        if not os.path.isdir(origem_dir):
            continue
        for nome in sorted(os.listdir(origem_dir)):
            if os.path.splitext(nome)[1].lower() != ".pdf":
                continue
            origem = os.path.join(origem_dir, nome)
            rel = "assets/pdf/%s" % slug_unico(nome, usados)
            os.makedirs(os.path.join(raiz, "assets/pdf"), exist_ok=True)
            publicar_pdf(origem, os.path.join(raiz, rel + ".pdf"), ajustes_do_pdf(nome))
            _capa_pdf(os.path.join(raiz, rel + ".pdf"), os.path.join(raiz, rel + "-capa.jpg"))  # da versão do site
            estante.append({"titulo": titulo_de(nome), "categoria": cat,
                            "grupo": grupo_do_pdf(nome),
                            "pdf": _versionado(raiz, rel + ".pdf"),
                            "capa": _versionado(raiz, rel + "-capa.jpg"),
                            "liberado": True})
    return estante


def preparar_galeria(raiz=RAIZ):
    galeria, usados = [], set()
    for pasta, cat in PASTAS.items():
        origem_dir = os.path.join(raiz, pasta)
        if not os.path.isdir(origem_dir):
            continue
        for nome in sorted(os.listdir(origem_dir)):
            if os.path.splitext(nome)[1].lower() not in IMAGENS:
                continue
            origem = os.path.join(origem_dir, nome)
            rel = "assets/img/%s/%s" % (cat, slug_unico(nome, usados))
            os.makedirs(os.path.join(raiz, os.path.dirname(rel)), exist_ok=True)
            _redimensionar(origem, os.path.join(raiz, rel + ".jpg"), TAM_GRANDE)
            mini = os.path.join(raiz, rel + "-mini.jpg")
            _redimensionar(origem, mini, TAM_MINI)
            largura, altura = dimensoes(mini)
            galeria.append({"titulo": titulo_de(nome), "categoria": cat, "ano": None,
                            "imagem": rel + ".jpg", "mini": rel + "-mini.jpg",
                            "largura": largura, "altura": altura})
    return galeria


def preparar(raiz=RAIZ):
    return {"galeria": preparar_galeria(raiz), "estante": preparar_estante(raiz)}


def ler_dados(caminho):
    texto = open(caminho, encoding="utf-8").read()
    corpo = texto.split("window.PORTFOLIO = ", 1)[1].rstrip().rstrip(";")
    return json.loads(corpo)


if __name__ == "__main__":
    caminho = os.path.join(RAIZ, "dados", "portfolio.js")
    if "--so-estante" in sys.argv and os.path.exists(caminho):
        dados = ler_dados(caminho)
        dados["estante"] = preparar_estante()
        salvar_dados(dados, caminho, sobrescrever=True)
        print("Estante atualizada: %d PDFs. Galeria mantida." % len(dados["estante"]))
        sys.exit(0)
    dados = preparar()
    escreveu = salvar_dados(dados, caminho, sobrescrever="--sobrescrever" in sys.argv)
    print("%d imagens, %d PDFs." % (len(dados["galeria"]), len(dados["estante"])))
    print("portfolio.js " + ("gerado." if escreveu else "mantido (já existe; use --sobrescrever)."))
