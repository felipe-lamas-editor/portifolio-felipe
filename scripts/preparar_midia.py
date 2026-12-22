#!/usr/bin/env python3
"""Prepara imagens e PDFs do portfólio para a web e gera dados/portfolio.js.

Uso (na pasta do portfólio):
    python3 scripts/preparar_midia.py                 # gera mídia; não mexe num portfolio.js já existente
    python3 scripts/preparar_midia.py --sobrescrever  # regenera também o portfolio.js
    python3 scripts/preparar_midia.py --so-estante    # só atualiza a estante de PDFs

Os arquivos originais nunca são alterados.
"""
import glob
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
# vídeos: pasta de origem e formatos aceitos
PASTA_VIDEOS = "videos"
VIDEOS = (".mp4", ".mov", ".m4v")
# só sem o swiftc: o avconvert não controla a taxa de bits; acima disto tenta o tamanho menor
LIMITE_VIDEO_MB = 40
# predefinições do avconvert (Apple), da maior para a menor
PRESETS_VIDEO = ("Preset1280x720", "Preset960x540", "Preset640x480")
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


# versão do site: lado menor com até 720 px e cerca de 2,2 Mbit/s (um vídeo de 1 min fica com ~17 MB)
VIDEO_LADO = 720
VIDEO_BITS = 2200000
CONVERSOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comprimir_video.swift")


def _conversor_compilado():
    """Compila scripts/comprimir_video.swift uma vez (fica em ~/Library/Caches). None se não houver swiftc."""
    destino = os.path.expanduser("~/Library/Caches/portfolio-felipe/comprimir_video")
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(CONVERSOR):
        return destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    try:
        subprocess.run(["swiftc", "-O", CONVERSOR, "-o", destino], capture_output=True, check=True)
        return destino
    except (OSError, subprocess.CalledProcessError):
        return None


def comprimir_video(origem, destino):
    """Grava a versão do site (MP4 H.264, 720p). Devolve o tamanho em MB, ou None se passou de 95 MB."""
    if os.path.exists(destino) and os.path.getmtime(destino) >= max(os.path.getmtime(origem),
                                                                    os.path.getmtime(CONVERSOR)):
        return os.path.getsize(destino) / 1048576
    print("Convertendo %s..." % os.path.basename(origem))
    conversor = _conversor_compilado()
    if conversor:
        subprocess.run([conversor, origem, destino, str(VIDEO_LADO), str(VIDEO_BITS)],
                       capture_output=True, check=True)
    else:  # sem as ferramentas de desenvolvedor: usa o avconvert da Apple (arquivos maiores)
        for preset in PRESETS_VIDEO:
            subprocess.run(["avconvert", "-s", origem, "-p", preset, "-o", destino, "--replace"],
                           capture_output=True, check=True)
            if os.path.getsize(destino) / 1048576 <= LIMITE_VIDEO_MB:
                break
    mb = os.path.getsize(destino) / 1048576
    if mb > 95:
        os.remove(destino)
        return None
    return mb


def _quadro_do_video(video, destino):
    """Imagem de um quadro do vídeo (Quick Look), em JPEG."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["qlmanage", "-t", "-s", str(TAM_GRANDE), "-o", tmp, video],
                       capture_output=True, check=True)
        png = os.path.join(tmp, os.path.basename(video) + ".png")
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82",
                        png, "--out", destino], capture_output=True, check=True)
    # o Quick Look deixa uma cópia de trabalho ("video.mp4.sb-...") ao lado do vídeo
    for sobra in glob.glob(glob.escape(video) + ".sb-*"):
        os.remove(sobra)


def preparar_videos(raiz=RAIZ):
    """Vídeos da pasta `videos/` entram na galeria na categoria Vídeos.
    Uma imagem com o mesmo nome do vídeo (nome.jpg ou nome.png) vira a capa; sem ela, usa um quadro do vídeo."""
    itens, usados = [], set()
    # aceita "videos" ou "Vídeos" (com ou sem acento, maiúscula ou minúscula)
    pastas = [n for n in sorted(os.listdir(raiz))
              if slugify(n) == PASTA_VIDEOS and os.path.isdir(os.path.join(raiz, n))]
    if not pastas:
        return itens
    origem_dir = os.path.join(raiz, pastas[0])
    nomes = sorted(os.listdir(origem_dir))
    for nome in nomes:
        base, ext = os.path.splitext(nome)
        if ext.lower() not in VIDEOS:
            continue
        origem = os.path.join(origem_dir, nome)
        rel = "assets/video/%s" % slug_unico(nome, usados)
        os.makedirs(os.path.join(raiz, "assets/video"), exist_ok=True)
        mp4 = os.path.join(raiz, rel + ".mp4")
        if comprimir_video(origem, mp4) is None:
            print("AVISO: %s ficou grande demais para o site mesmo reduzido. Corte o vídeo e rode de novo." % nome)
            continue
        capa = [os.path.join(origem_dir, n) for n in nomes
                if os.path.splitext(n)[0] == base and os.path.splitext(n)[1].lower() in IMAGENS]
        grande = os.path.join(raiz, rel + ".jpg")
        if capa:
            _redimensionar(capa[0], grande, TAM_GRANDE)
        elif not (os.path.exists(grande) and os.path.getmtime(grande) >= os.path.getmtime(mp4)):
            _quadro_do_video(mp4, grande)
        mini = os.path.join(raiz, rel + "-mini.jpg")
        _redimensionar(grande, mini, TAM_MINI)
        largura, altura = dimensoes(mini)
        itens.append({"titulo": titulo_de(nome), "categoria": "videos", "ano": None,
                      "imagem": _versionado(raiz, rel + ".jpg"), "mini": _versionado(raiz, rel + "-mini.jpg"),
                      "video": _versionado(raiz, rel + ".mp4"),
                      "largura": largura, "altura": altura,
                      "_chave": chave_de_versoes(nome), "_versao": numero_da_versao(nome), "_rel": rel})
    return _juntar_versoes(raiz, itens)


def chave_de_versoes(nome):
    """"41 Criativo v2.mp4" e "41 Criativo.mp4" têm a mesma chave: são versões do mesmo vídeo."""
    base = os.path.splitext(os.path.basename(nome))[0]
    return slugify(re.sub(r"[\s_-]*v\d+$", "", base, flags=re.I))


def numero_da_versao(nome):
    m = re.search(r"v(\d+)$", os.path.splitext(os.path.basename(nome))[0], flags=re.I)
    return int(m.group(1)) if m else 1


def _lado_a_lado(imagens, destino, espaco=12):
    """Junta as imagens lado a lado (mesma altura), num JPEG."""
    import Quartz  # só no macOS
    fontes = [Quartz.CGImageSourceCreateImageAtIndex(
        Quartz.CGImageSourceCreateWithURL(Quartz.CFURLCreateFromFileSystemRepresentation(
            None, i.encode(), len(i.encode()), False), None), 0, None) for i in imagens]
    altura = min(Quartz.CGImageGetHeight(f) for f in fontes)
    larguras = [int(Quartz.CGImageGetWidth(f) * altura / Quartz.CGImageGetHeight(f)) for f in fontes]
    total = sum(larguras) + espaco * (len(fontes) - 1)
    ctx = Quartz.CGBitmapContextCreate(None, total, altura, 8, 0, Quartz.CGColorSpaceCreateDeviceRGB(),
                                       Quartz.kCGImageAlphaNoneSkipLast)
    Quartz.CGContextSetRGBFillColor(ctx, 1, 1, 1, 1)
    Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(0, 0, total, altura))
    x = 0
    for f, w in zip(fontes, larguras):
        Quartz.CGContextDrawImage(ctx, Quartz.CGRectMake(x, 0, w, altura), f)
        x += w + espaco
    url = Quartz.CFURLCreateFromFileSystemRepresentation(None, destino.encode(), len(destino.encode()), False)
    d = Quartz.CGImageDestinationCreateWithURL(url, "public.jpeg", 1, None)
    Quartz.CGImageDestinationAddImage(d, Quartz.CGBitmapContextCreateImage(ctx),
                                      {Quartz.kCGImageDestinationLossyCompressionQuality: 0.85})
    Quartz.CGImageDestinationFinalize(d)


def _juntar_versoes(raiz, itens):
    """Vídeos com 2 ou mais versões viram um item só, de comparação (tocam lado a lado no site)."""
    grupos, ordem = {}, []
    for item in itens:
        if item["_chave"] not in grupos:
            grupos[item["_chave"]] = []
            ordem.append(item["_chave"])
        grupos[item["_chave"]].append(item)
    saida = []
    for chave in ordem:
        grupo = sorted(grupos[chave], key=lambda i: i["_versao"])
        if len(grupo) == 1:
            item = grupo[0]
        else:
            rel = "assets/video/%s-comparativo" % chave
            fontes = [os.path.join(raiz, g["_rel"] + ".jpg") for g in grupo]
            grande, mini = os.path.join(raiz, rel + ".jpg"), os.path.join(raiz, rel + "-mini.jpg")
            if not (os.path.exists(grande) and os.path.getmtime(grande) >= max(map(os.path.getmtime, fontes))):
                _lado_a_lado(fontes, grande)
            _redimensionar(grande, mini, TAM_MINI)
            largura, altura = dimensoes(mini)
            item = {"titulo": re.sub(r"\s*v\d+$", "", grupo[0]["titulo"], flags=re.I) + " (comparativo)",
                    "categoria": "videos", "ano": None,
                    "imagem": _versionado(raiz, rel + ".jpg"), "mini": _versionado(raiz, rel + "-mini.jpg"),
                    "video": grupo[0]["video"],
                    "comparar": [{"video": g["video"], "rotulo": "Versão %d" % g["_versao"]} for g in grupo],
                    "largura": largura, "altura": altura}
        saida.append({k: v for k, v in item.items() if not k.startswith("_")})
    return saida


def preparar(raiz=RAIZ):
    return {"galeria": preparar_galeria(raiz) + preparar_videos(raiz), "estante": preparar_estante(raiz)}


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
    if "--so-videos" in sys.argv and os.path.exists(caminho):
        dados = ler_dados(caminho)
        videos = preparar_videos()
        dados["galeria"] = [i for i in dados["galeria"] if i.get("categoria") != "videos"] + videos
        salvar_dados(dados, caminho, sobrescrever=True)
        print("Vídeos atualizados: %d. Resto da galeria e estante mantidos." % len(videos))
        sys.exit(0)
    dados = preparar()
    escreveu = salvar_dados(dados, caminho, sobrescrever="--sobrescrever" in sys.argv)
    print("%d imagens, %d PDFs." % (len(dados["galeria"]), len(dados["estante"])))
    print("portfolio.js " + ("gerado." if escreveu else "mantido (já existe; use --sobrescrever)."))
