import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import preparar_midia as pm  # noqa: E402


class TestNomes(unittest.TestCase):
    def test_slugify_acentos_e_ordinais(self):
        self.assertEqual(pm.slugify("AVALIAÇÃO-FINAL-2º Ano-LP-MAT.pdf"),
                         "avaliacao-final-2o-ano-lp-mat")

    def test_slugify_remove_sufixo_flickr(self):
        self.assertEqual(pm.slugify("capa-moto-verde-ed35_5609566109_o.jpg"),
                         "capa-moto-verde-ed35")

    def test_slugify_espacos_e_underscores(self):
        self.assertEqual(pm.slugify("8º ANO - SIMULADO SAEB _ LP-MAT.pdf"),
                         "8o-ano-simulado-saeb-lp-mat")

    def test_slug_unico_em_colisao(self):
        usados = set()
        self.assertEqual(pm.slug_unico("turismo_3528537365_o.jpg", usados), "turismo")
        self.assertEqual(pm.slug_unico("turismo_4517526121_o.jpg", usados), "turismo-2")
        self.assertEqual(pm.slug_unico("turismo_3253659038_o.jpg", usados), "turismo-3")

    def test_grupo_do_pdf(self):
        self.assertEqual(pm.grupo_do_pdf("LabS-LP-2ANO.pdf"), "labs")
        self.assertEqual(pm.grupo_do_pdf("Atividade_06_LabS_EFAI2_LP_Leitura.pdf"), "labs")
        self.assertEqual(pm.grupo_do_pdf("3S_M1_HI_P01_STELLARE_EM.pdf"), "planos-de-aula")
        self.assertEqual(pm.grupo_do_pdf("8º ANO - SIMULADO SAEB _ LP-MAT.pdf"), "avaliacoes")
        self.assertEqual(pm.grupo_do_pdf("AVALIAÇÃO-FINAL-2º Ano-LP-MAT_Baixa Visão.pdf"), "avaliacoes")
        self.assertEqual(pm.grupo_do_pdf("Catalogo Literatura 24-25.pdf"), "catalogos")
        self.assertEqual(pm.grupo_do_pdf("Catálogo Acerta Mais ENEM 2025.pdf"), "catalogos")
        self.assertEqual(pm.grupo_do_pdf("Apresentacao editora.pdf"), "outros")

    def test_titulo_de(self):
        self.assertEqual(pm.titulo_de("capa-moto-verde-ed35_5609566109_o.jpg"),
                         "Capa moto verde ed35")


class TestDimensoes(unittest.TestCase):
    def test_dimensoes_de_imagem_real(self):
        img = os.path.join(pm.RAIZ, "revistas", "capa-moto-verde-ed35_5609566109_o.jpg")
        self.assertEqual(pm.dimensoes(img), (431, 567))

    def test_entrada_da_galeria_tem_largura_e_altura(self):
        with tempfile.TemporaryDirectory() as raiz:
            os.makedirs(os.path.join(raiz, "revistas"))
            shutil.copy2(os.path.join(pm.RAIZ, "revistas", "capa-moto-verde-ed35_5609566109_o.jpg"),
                         os.path.join(raiz, "revistas"))
            item = pm.preparar_galeria(raiz)[0]
        self.assertEqual((item["largura"], item["altura"]), (365, 480))  # tamanho da miniatura


class TestAtualizacao(unittest.TestCase):
    def test_recopia_quando_original_mudou(self):
        with tempfile.TemporaryDirectory() as d:
            origem, destino = os.path.join(d, "a.pdf"), os.path.join(d, "b.pdf")
            with open(destino, "w") as f:
                f.write("velho")
            with open(origem, "w") as f:
                f.write("novo")
            os.utime(destino, (1, 1))  # destino antigo
            self.assertTrue(pm.copiar_se_mudou(origem, destino))
            with open(destino) as f:
                self.assertEqual(f.read(), "novo")
            self.assertFalse(pm.copiar_se_mudou(origem, destino))  # já atualizado

    def test_estante_marca_pdfs_da_pasta_como_liberados(self):
        with tempfile.TemporaryDirectory() as raiz:
            pasta = os.path.join(raiz, "pdfs-flip")
            os.makedirs(pasta)
            shutil.copy2(os.path.join(pm.RAIZ, "assets", "curriculo-felipe-lamas.pdf"),
                         os.path.join(pasta, "Exemplo 1º ano.pdf"))
            estante = pm.preparar_estante(raiz)
            self.assertTrue(os.path.exists(os.path.join(raiz, estante[0]["capa"].split("?v=")[0])))
        self.assertEqual(len(estante), 1)
        self.assertTrue(estante[0]["liberado"])


class TestPdfGrande(unittest.TestCase):
    def test_pdf_acima_do_limite_vira_versao_leve(self):
        import Quartz
        import comprimir_pdf
        with tempfile.TemporaryDirectory() as d:
            origem, destino = os.path.join(d, "grande.pdf"), os.path.join(d, "site.pdf")
            ret = Quartz.CGRectMake(0, 0, 300, 400)
            ctx = Quartz.CGPDFContextCreateWithURL(comprimir_pdf._url(origem), ret, None)
            for _ in range(2):
                Quartz.CGContextBeginPage(ctx, ret)
                Quartz.CGContextSetRGBFillColor(ctx, 0.9, 0.3, 0.2, 1)
                Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(20, 20, 100, 100))
                Quartz.CGContextEndPage(ctx)
            Quartz.CGPDFContextClose(ctx)
            limite = pm.LIMITE_PDF_MB
            pm.LIMITE_PDF_MB = 0  # qualquer PDF conta como "grande"
            try:
                self.assertTrue(pm.publicar_pdf(origem, destino))
            finally:
                pm.LIMITE_PDF_MB = limite
            doc = Quartz.CGPDFDocumentCreateWithURL(comprimir_pdf._url(destino))
            self.assertEqual(Quartz.CGPDFDocumentGetNumberOfPages(doc), 2)
            caixa = Quartz.CGPDFPageGetBoxRect(Quartz.CGPDFDocumentGetPage(doc, 1), Quartz.kCGPDFMediaBox)
            self.assertEqual((caixa.size.width, caixa.size.height), (300, 400))
            # não regrava se o original não mudou
            self.assertFalse(pm.publicar_pdf(origem, destino))


class TestCobrir(unittest.TestCase):
    def test_area_coberta_some_e_paginas_sem_ajuste_ficam_em_vetor(self):
        import Quartz
        import comprimir_pdf as cp
        with tempfile.TemporaryDirectory() as d:
            origem, destino = os.path.join(d, "prova.pdf"), os.path.join(d, "site.pdf")
            ret = Quartz.CGRectMake(0, 0, 200, 300)
            ctx = Quartz.CGPDFContextCreateWithURL(cp._url(origem), ret, None)
            for _ in range(2):  # quadrado vermelho de 20x20 pt a 10 pt do canto de cima à esquerda
                Quartz.CGContextBeginPage(ctx, ret)
                Quartz.CGContextSetRGBFillColor(ctx, 1, 0, 0, 1)
                Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(10, 270, 20, 20))
                Quartz.CGContextEndPage(ctx)
            Quartz.CGPDFContextClose(ctx)
            cp.gerar(origem, destino, cobrir=[{"paginas": [1], "area": [8, 8, 32, 32]}])
            doc = Quartz.CGPDFDocumentCreateWithURL(cp._url(destino))
            for n, esperado in ((1, (1.0, 1.0, 1.0)), (2, (1.0, 0.0, 0.0))):
                im = cp._jpeg_da_pagina(Quartz.CGPDFDocumentGetPage(doc, n), 200, 300, qualidade=1.0)
                cor = cp._cor_do_pixel(im, 20, 20)
                for c, e in zip(cor, esperado):
                    self.assertAlmostEqual(c, e, delta=0.1)

    def test_paginas_de(self):
        import comprimir_pdf as cp
        self.assertEqual(cp.paginas_de("4-6", 10), [4, 5, 6])
        self.assertEqual(cp.paginas_de([1, 3], 10), [1, 3])
        self.assertEqual(cp.paginas_de("todas", 3), [1, 2, 3])
        self.assertEqual(cp.paginas_de("1,5-6", 9), [1, 5, 6])


VIDEO_DE_EXEMPLO = "/System/Library/CoreServices/NotificationCenter.app/Contents/Resources/mac_widgets-edu_full.mov"


@unittest.skipUnless(os.path.exists(VIDEO_DE_EXEMPLO), "vídeo de exemplo do macOS não encontrado")
class TestVideos(unittest.TestCase):
    def test_video_vira_item_da_galeria(self):
        with tempfile.TemporaryDirectory() as raiz:
            os.makedirs(os.path.join(raiz, "videos"))
            shutil.copy(VIDEO_DE_EXEMPLO, os.path.join(raiz, "videos", "Reels Cliente 1.mov"))
            itens = pm.preparar_videos(raiz)
            self.assertEqual(len(itens), 1)
            item = itens[0]
            self.assertEqual(item["categoria"], "videos")
            self.assertEqual(item["titulo"], "Reels Cliente 1")
            self.assertTrue(item["video"].startswith("assets/video/reels-cliente-1.mp4?v="))
            for chave in ("video", "imagem", "mini"):
                self.assertTrue(os.path.exists(os.path.join(raiz, item[chave].split("?v=")[0])), chave)
            self.assertGreater(item["largura"], 0)
            # rodar de novo não refaz o vídeo
            mp4 = os.path.join(raiz, "assets/video/reels-cliente-1.mp4")
            antes = os.path.getmtime(mp4)
            pm.preparar_videos(raiz)
            self.assertEqual(os.path.getmtime(mp4), antes)

    def test_imagem_com_mesmo_nome_vira_capa(self):
        with tempfile.TemporaryDirectory() as raiz:
            os.makedirs(os.path.join(raiz, "videos"))
            shutil.copy(VIDEO_DE_EXEMPLO, os.path.join(raiz, "videos", "abertura.mov"))
            subprocess.run(["sips", "-s", "format", "png", "-z", "300", "200",
                            "/System/Library/CoreServices/CoreTypes.bundle/Contents/Resources/GenericDocumentIcon.icns",
                            "--out", os.path.join(raiz, "videos", "abertura.png")], capture_output=True, check=True)
            item = pm.preparar_videos(raiz)[0]
            self.assertEqual((item["largura"], item["altura"]), pm.dimensoes(os.path.join(raiz, "assets/video/abertura-mini.jpg")))
            self.assertEqual(item["largura"] * 3, item["altura"] * 2)  # proporção da imagem (200x300), não do vídeo


class TestVersoes(unittest.TestCase):
    def test_chave_e_numero_da_versao(self):
        self.assertEqual(pm.chave_de_versoes("41-VOCE-SABE - Criativo v2.mp4"), pm.chave_de_versoes("41-VOCE-SABE - Criativo.mp4"))
        self.assertNotEqual(pm.chave_de_versoes("73-Sua-corrida.mp4"), pm.chave_de_versoes("74-Voce-acha.mp4"))
        self.assertEqual([pm.numero_da_versao(n) for n in ("a.mp4", "a v2.mp4", "a_V3.mov")], [1, 2, 3])

    @unittest.skipUnless(os.path.exists(VIDEO_DE_EXEMPLO), "vídeo de exemplo do macOS não encontrado")
    def test_duas_versoes_viram_um_comparativo(self):
        with tempfile.TemporaryDirectory() as raiz:
            os.makedirs(os.path.join(raiz, "Vídeos"))
            for n in ("Criativo v2.mov", "Criativo.mov", "Outro.mov"):
                shutil.copy(VIDEO_DE_EXEMPLO, os.path.join(raiz, "Vídeos", n))
            itens = pm.preparar_videos(raiz)
            self.assertEqual([i["titulo"] for i in itens], ["Criativo (comparativo)", "Outro"])
            cmp = itens[0]
            self.assertEqual([c["rotulo"] for c in cmp["comparar"]], ["Versão 1", "Versão 2"])
            self.assertTrue(cmp["comparar"][0]["video"].startswith("assets/video/criativo.mp4"))
            self.assertTrue(cmp["comparar"][1]["video"].startswith("assets/video/criativo-v2.mp4"))
            self.assertGreater(cmp["largura"], cmp["altura"])  # as duas capas lado a lado
            self.assertNotIn("comparar", itens[1])
            self.assertFalse(any(k.startswith("_") for i in itens for k in i))


class TestDados(unittest.TestCase):
    def setUp(self):
        self.dados = {"galeria": [{"titulo": "A", "categoria": "revistas",
                                   "ano": None, "imagem": "a.jpg", "mini": "a-mini.jpg"}],
                      "estante": []}

    def test_gera_js_idempotente(self):
        self.assertEqual(pm.gerar_js(self.dados), pm.gerar_js(self.dados))
        self.assertTrue(pm.gerar_js(self.dados).startswith("window.PORTFOLIO = "))

    def test_nao_sobrescreve_sem_flag(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, "portfolio.js")
            with open(caminho, "w") as f:
                f.write("// editado à mão")
            escreveu = pm.salvar_dados(self.dados, caminho, sobrescrever=False)
            self.assertFalse(escreveu)
            with open(caminho) as f:
                self.assertEqual(f.read(), "// editado à mão")
            self.assertTrue(pm.salvar_dados(self.dados, caminho, sobrescrever=True))


if __name__ == "__main__":
    unittest.main()
