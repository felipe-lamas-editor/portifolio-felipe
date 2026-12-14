"""Gera uma versão leve de um PDF para folhear no site (usa o motor de PDF do macOS).

Cada página vira uma imagem JPEG nítida para tela, no tamanho original da página.
O texto deixa de ser selecionável, mas para folhear no site isso não importa.
O arquivo original nunca é alterado.

Uso direto:  python3 scripts/comprimir_pdf.py entrada.pdf saida.pdf
"""
import sys

import Quartz
from CoreFoundation import CFDataCreateMutable, CFURLCreateFromFileSystemRepresentation

ALTURA_PX = 1400      # altura de cada página em pixels (o livro ocupa ~670 px na tela; x2 para retina)
QUALIDADE = 0.62      # qualidade do JPEG (0 a 1)


def _url(caminho):
    b = caminho.encode("utf-8")
    return CFURLCreateFromFileSystemRepresentation(None, b, len(b), False)


def _jpeg_da_pagina(pagina, largura_px, altura_px):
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
    imagem = Quartz.CGBitmapContextCreateImage(ctx)

    dados = CFDataCreateMutable(None, 0)
    destino = Quartz.CGImageDestinationCreateWithData(dados, "public.jpeg", 1, None)
    Quartz.CGImageDestinationAddImage(destino, imagem,
                                      {Quartz.kCGImageDestinationLossyCompressionQuality: QUALIDADE})
    Quartz.CGImageDestinationFinalize(destino)
    fonte = Quartz.CGImageSourceCreateWithData(dados, None)
    return Quartz.CGImageSourceCreateImageAtIndex(fonte, 0, None)


def comprimir(entrada, saida, altura_px=ALTURA_PX):
    doc = Quartz.CGPDFDocumentCreateWithURL(_url(entrada))
    if doc is None:
        raise ValueError("Não consegui abrir o PDF: %s" % entrada)
    total = Quartz.CGPDFDocumentGetNumberOfPages(doc)
    ctx = None
    for n in range(1, total + 1):
        pagina = Quartz.CGPDFDocumentGetPage(doc, n)
        caixa = Quartz.CGPDFPageGetBoxRect(pagina, Quartz.kCGPDFCropBox)
        if Quartz.CGPDFPageGetRotationAngle(pagina) % 180:
            larg_pt, alt_pt = caixa.size.height, caixa.size.width
        else:
            larg_pt, alt_pt = caixa.size.width, caixa.size.height
        escala = altura_px / alt_pt
        imagem = _jpeg_da_pagina(pagina, int(round(larg_pt * escala)), int(altura_px))
        ret = Quartz.CGRectMake(0, 0, larg_pt, alt_pt)
        if ctx is None:
            ctx = Quartz.CGPDFContextCreateWithURL(_url(saida), ret, None)
        Quartz.CGContextBeginPage(ctx, ret)
        Quartz.CGContextDrawImage(ctx, ret, imagem)
        Quartz.CGContextEndPage(ctx)
    if ctx is not None:
        Quartz.CGPDFContextClose(ctx)
    return total


if __name__ == "__main__":
    print("%d páginas" % comprimir(sys.argv[1], sys.argv[2]))
