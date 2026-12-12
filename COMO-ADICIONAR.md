# Como adicionar trabalhos ao portfólio

Tudo o que aparece no site vem da lista em `dados/portfolio.js`.

## Jeito rápido (recomendado)

1. Copie a imagem (JPG/PNG) ou o PDF para a pasta da categoria:
   `revistas/`, `livros-didaticos/`, `avaliacoes/`, `diversos/` ou `materiais-de-apoio-educacional/`.
2. No Terminal, dentro da pasta do portfólio, rode:

   ```bash
   python3 scripts/preparar_midia.py
   ```

   Isso cria as versões para web em `assets/`. Seus originais não são alterados.
3. Abra `dados/portfolio.js` e acrescente a entrada nova (copie uma parecida e troque os dados).
   Se ainda não editou a lista à mão, pode regenerá-la inteira com
   `python3 scripts/preparar_midia.py --sobrescrever` (atenção: isso apaga ajustes manuais de títulos).

## Formato das entradas

Imagem na galeria:

```js
{ "titulo": "Capa Moto Verde ed. 35", "categoria": "revistas", "ano": 2011,
  "imagem": "assets/img/revistas/capa-moto-verde-ed35.jpg",
  "mini": "assets/img/revistas/capa-moto-verde-ed35-mini.jpg" },
```

PDF na estante (abre como livro folheável):

```js
{ "titulo": "Simulado SAEB 8º ano", "categoria": "materiais",
  "pdf": "assets/pdf/8o-ano-simulado-saeb-lp-mat.pdf",
  "capa": "assets/pdf/8o-ano-simulado-saeb-lp-mat-capa.jpg",
  "liberado": true },
```

- `liberado: false` esconde o PDF do site. Só mude para `true` o que o cliente autorizou.
- `ano` pode ficar `null` se não souber.
- Categorias: `revistas`, `livros-didaticos`, `avaliacoes`, `diversos`, `materiais`.
  Categoria sem nenhum item não aparece nos filtros.

## Trocar a foto

Substitua `assets/img/foto-felipe.jpg` por sua foto (vertical, de preferência 900×1100 px ou maior).

## Ver o site no seu computador

```bash
python3 -m http.server 8000
```

Depois abra http://localhost:8000 no navegador.
