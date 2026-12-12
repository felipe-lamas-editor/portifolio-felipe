import os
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

    def test_titulo_de(self):
        self.assertEqual(pm.titulo_de("capa-moto-verde-ed35_5609566109_o.jpg"),
                         "Capa moto verde ed35")


class TestDimensoes(unittest.TestCase):
    def test_dimensoes_de_imagem_real(self):
        img = os.path.join(pm.RAIZ, "revistas", "capa-moto-verde-ed35_5609566109_o.jpg")
        self.assertEqual(pm.dimensoes(img), (431, 567))

    def test_entrada_da_galeria_tem_largura_e_altura(self):
        dados = pm.preparar()
        item = next(i for i in dados["galeria"] if i["mini"].endswith("capa-moto-verde-ed35-mini.jpg"))
        self.assertEqual((item["largura"], item["altura"]), (365, 480))  # tamanho da miniatura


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
