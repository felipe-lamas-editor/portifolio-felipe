"""Prepara PDFs para folhear no site (usa o motor de PDF do macOS). O original nunca é alterado.

- comprimir(): versão leve. Cada página vira uma imagem JPEG nítida para tela.
- gerar(..., cobrir=...): tira elementos (um logo, por exemplo). A página é copiada como está, com o
  texto em vetor, mas nada é desenhado dentro das áreas, que ganham a cor do fundo ao lado.

Uso direto:  python3 scripts/comprimir_pdf.py entrada.pdf saida.pdf
"""
import sys

import Quartz
from CoreFoundation import CFDataCreateMutable, CFURLCreateFromFileSystemRepresentation

ALTURA_PX = 1400          # versão leve: altura de cada página em pixels (o livro ocupa ~670 px; x2 retina)
QUALIDADE = 0.62          # versão leve: qualidade do JPEG (0 a 1)


def _url(caminho):
    b = caminho.encode("utf-8")
    return CFURLCreateFromFileSystemRepresentation(None, b, len(b), False)


def _cor_do_pixel(imagem, x, y_topo):
    """Cor (r, g, b de 0 a 1) do pixel x, y contado a partir do topo."""
    dados = bytes(Quartz.CGDataProviderCopyData(Quartz.CGImageGetDataProvider(imagem)))
    bpr = Quartz.CGImageGetBytesPerRow(imagem)
    x = max(0, min(int(x), Quartz.CGImageGetWidth(imagem) - 1))
    y = max(0, min(int(y_topo), Quartz.CGImageGetHeight(imagem) - 1))
    i = y * bpr + x * 4
    return dados[i] / 255.0, dados[i + 1] / 255.0, dados[i + 2] / 255.0


def _jpeg(imagem, qualidade):
    dados = CFDataCreateMutable(None, 0)
    destino = Quartz.CGImageDestinationCreateWithData(dados, "public.jpeg", 1, None)
    Quartz.CGImageDestinationAddImage(destino, imagem,
                                      {Quartz.kCGImageDestinationLossyCompressionQuality: qualidade})
    Quartz.CGImageDestinationFinalize(destino)
    fonte = Quartz.CGImageSourceCreateWithData(dados, None)
    return Quartz.CGImageSourceCreateImageAtIndex(fonte, 0, None)


def _jpeg_da_pagina(pagina, largura_px, altura_px, areas=(), qualidade=None):
    """Desenha a página numa imagem. `areas` são retângulos [x0, y0, x1, y1] em pontos, contados do
    canto de cima à esquerda da página, pintados com a cor que está logo à esquerda de cada um."""
    cor = Quartz.CGColorSpaceCreateDeviceRGB()
    ctx = Quartz.CGBitmapContextCreate(None, largura_px, altura_px, 8, 0, cor,
                                       Quartz.kCGImageAlphaNoneSkipLast)
    Quartz.CGContextSetRGBFillColor(ctx, 1, 1, 1, 1)
    Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(0, 0, largura_px, altura_px))
    Quartz.CGContextSetInterpolationQuality(ctx, Quartz.kCGInterpolationHigh)
    caixa = Quartz.CGPDFPageGetBoxRect(pagina, Quartz.kCGPDFCropBox)
    if Quartz.CGPDFPageGetRotationAngle(pagina) % 360:
        # página girada: o macOS ajusta (só reduz, por isso não é usado no caso comum)
        t = Quartz.CGPDFPageGetDrawingTransform(pagina, Quartz.kCGPDFCropBox,
                                                Quartz.CGRectMake(0, 0, largura_px, altura_px), 0, True)
        Quartz.CGContextConcatCTM(ctx, t)
    else:
        Quartz.CGContextScaleCTM(ctx, largura_px / caixa.size.width, altura_px / caixa.size.height)
        Quartz.CGContextTranslateCTM(ctx, -caixa.origin.x, -caixa.origin.y)
    Quartz.CGContextClipToRect(ctx, caixa)
    Quartz.CGContextDrawPDFPage(ctx, pagina)

    if areas:
        antes = Quartz.CGBitmapContextCreateImage(ctx)
        sx, sy = largura_px / caixa.size.width, altura_px / caixa.size.height
        for x0, y0, x1, y1 in areas:
            r, g, b = _cor_do_pixel(antes, (x0 - 2) * sx, (y0 + y1) / 2 * sy)
            Quartz.CGContextSetRGBFillColor(ctx, r, g, b, 1)
            Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(
                caixa.origin.x + x0, caixa.origin.y + caixa.size.height - y1, x1 - x0, y1 - y0))

    return _jpeg(Quartz.CGBitmapContextCreateImage(ctx), qualidade or QUALIDADE)


def _escrever(ctx, texto, cx, cy, tamanho, fonte):
    """Escreve `texto` em preto, centrado no ponto (cx, cy) do espaço da página."""
    dados = texto.encode("mac_roman")
    Quartz.CGContextSelectFont(ctx, fonte.encode("ascii"), tamanho, Quartz.kCGEncodingMacRoman)
    Quartz.CGContextSetTextMatrix(ctx, Quartz.CGAffineTransformIdentity)
    Quartz.CGContextSetTextDrawingMode(ctx, Quartz.kCGTextInvisible)
    Quartz.CGContextShowTextAtPoint(ctx, 0, 0, dados, len(dados))
    largura = Quartz.CGContextGetTextPosition(ctx).x
    Quartz.CGContextSetTextDrawingMode(ctx, Quartz.kCGTextFill)
    Quartz.CGContextSetRGBFillColor(ctx, 0.1, 0.1, 0.1, 1)
    Quartz.CGContextShowTextAtPoint(ctx, cx - largura / 2, cy - tamanho * 0.36, dados, len(dados))


def paginas_de(espec, total):
    """"4-34" -> [4..34]; [1, 3] -> [1, 3]; "todas" -> [1..total]."""
    if espec == "todas":
        return list(range(1, total + 1))
    if isinstance(espec, int):
        return [espec]
    if isinstance(espec, str):
        saida = []
        for parte in espec.split(","):
            if "-" in parte:
                a, b = parte.split("-")
                saida.extend(range(int(a), int(b) + 1))
            else:
                saida.append(int(parte))
        return saida
    return [int(p) for p in espec]


def gerar(entrada, saida, cobrir=(), rasterizar_tudo=False, altura_px=ALTURA_PX):
    """Grava `saida`. `cobrir`: lista de {"paginas": ..., "area": [x0, y0, x1, y1]}.
    Opcional em cada regra: "numero": {"desconto": 2, "centro": [x, y], "tamanho": 9, "fonte": "Lato-Light"}
    escreve de novo o número da página (página do PDF menos o desconto) no lugar coberto."""
    doc = Quartz.CGPDFDocumentCreateWithURL(_url(entrada))
    if doc is None:
        raise ValueError("Não consegui abrir o PDF: %s" % entrada)
    total = Quartz.CGPDFDocumentGetNumberOfPages(doc)
    areas_por_pagina, numeros_por_pagina = {}, {}
    for regra in cobrir:
        for n in paginas_de(regra["paginas"], total):
            areas_por_pagina.setdefault(n, []).append(regra["area"])
            if regra.get("numero"):
                numeros_por_pagina.setdefault(n, []).append((regra["area"], regra["numero"]))

    ctx = None
    for n in range(1, total + 1):
        pagina = Quartz.CGPDFDocumentGetPage(doc, n)
        caixa = Quartz.CGPDFPageGetBoxRect(pagina, Quartz.kCGPDFCropBox)
        if Quartz.CGPDFPageGetRotationAngle(pagina) % 180:
            larg_pt, alt_pt = caixa.size.height, caixa.size.width
        else:
            larg_pt, alt_pt = caixa.size.width, caixa.size.height
        ret = Quartz.CGRectMake(0, 0, larg_pt, alt_pt)
        if ctx is None:
            ctx = Quartz.CGPDFContextCreateWithURL(_url(saida), ret, None)
        Quartz.CGContextBeginPage(ctx, ret)
        areas = areas_por_pagina.get(n, [])
        if rasterizar_tudo:
            escala = altura_px / alt_pt
            imagem = _jpeg_da_pagina(pagina, int(round(larg_pt * escala)), int(altura_px), areas)
            Quartz.CGContextDrawImage(ctx, ret, imagem)
        else:
            # copia a página como está (texto continua em vetor), sem desenhar nada dentro das áreas
            cores = []
            if areas:
                previa = _jpeg_da_pagina(pagina, int(larg_pt * 2), int(alt_pt * 2), qualidade=1.0)
                cores = [_cor_do_pixel(previa, (a[0] - 2) * 2, (a[1] + a[3])) for a in areas]
            Quartz.CGContextTranslateCTM(ctx, -caixa.origin.x, -caixa.origin.y)
            retangulos = [Quartz.CGRectMake(caixa.origin.x + x0, caixa.origin.y + caixa.size.height - y1,
                                            x1 - x0, y1 - y0) for x0, y0, x1, y1 in areas]
            Quartz.CGContextSaveGState(ctx)
            if retangulos:
                Quartz.CGContextAddRect(ctx, caixa)
                for r in retangulos:
                    Quartz.CGContextAddRect(ctx, r)
                Quartz.CGContextEOClip(ctx)  # a página toda menos as áreas
            Quartz.CGContextDrawPDFPage(ctx, pagina)
            Quartz.CGContextRestoreGState(ctx)
            for r, (cr, cg, cb) in zip(retangulos, cores):
                Quartz.CGContextSetRGBFillColor(ctx, cr, cg, cb, 1)
                Quartz.CGContextFillRect(ctx, r)
            for area, num in numeros_por_pagina.get(n, []):
                x0, y0, x1, y1 = area
                cx, cy = num.get("centro", [(x0 + x1) / 2, (y0 + y1) / 2])
                _escrever(ctx, str(n - num.get("desconto", 0)), caixa.origin.x + cx,
                          caixa.origin.y + caixa.size.height - cy, num.get("tamanho", 9),
                          num.get("fonte", "Lato-Light"))
        Quartz.CGContextEndPage(ctx)
    if ctx is not None:
        Quartz.CGPDFContextClose(ctx)
    return total


def comprimir(entrada, saida, altura_px=ALTURA_PX, cobrir=()):
    return gerar(entrada, saida, cobrir=cobrir, rasterizar_tudo=True, altura_px=altura_px)


if __name__ == "__main__":
    print("%d páginas" % comprimir(sys.argv[1], sys.argv[2]))
