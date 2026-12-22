# Como adicionar trabalhos ao portfólio

Tudo o que aparece no site vem da lista em `dados/portfolio.js`.

## Jeito rápido (recomendado)

1. Copie a imagem (JPG/PNG) ou o PDF para a pasta da categoria:
   `revistas/`, `livros-didaticos/`, `avaliacoes/`, `diversos/` ou `pdfs-flip/`.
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

- `ano` pode ficar `null` se não souber.
- Categorias: `revistas`, `livros-didaticos`, `avaliacoes`, `diversos`, `materiais`.
  Categoria sem nenhum item não aparece nos filtros.

## PDFs da estante (abrem como livro folheável)

1. Coloque o PDF em `pdfs-flip/`. **PDF na pasta = PDF no site.** PDFs acima de 20 MB ganham sozinhos uma versão leve para o site; o seu original não muda.
2. Rode:

   ```bash
   python3 scripts/preparar_midia.py --so-estante
   ```

   Isso copia o PDF, gera a capa (primeira página) e atualiza só a estante, sem mexer na galeria.
   Se você trocar um PDF por uma versão nova, rode de novo: ele é recopiado.
3. O grupo é escolhido pelo nome do arquivo:
   - tem **catálogo** → Catálogos
   - tem **LabS** → LabS
   - tem **Stellare** ou **plano** → Planos de aula
   - tem **simulado**, **avaliação**, **SAEB** ou **prova** → Avaliações
   - nenhum desses → Outros
   Para forçar outro grupo, edite o campo `"grupo"` em `dados/portfolio.js`.
4. Para tirar um PDF do site, apague da pasta e rode o comando de novo (ou mude `"liberado"` para `false`).

## Adicionar vídeos

1. Coloque os vídeos (.mp4, .mov ou .m4v) na pasta `Vídeos/`.
2. Rode `python3 scripts/preparar_midia.py --so-videos`.

Eles aparecem no filtro **Vídeos** do Portfólio. O script faz uma versão leve para o site
(720p, cerca de 17 MB por minuto) e tira a capa de um quadro do vídeo. Para escolher a capa,
ponha na pasta uma imagem com o mesmo nome do vídeo (`Meu vídeo.jpg` para `Meu vídeo.mp4`).

**Comparativo de edições:** duas versões com o mesmo nome, uma delas terminando em `v2`
(`Criativo.mp4` e `Criativo v2.mp4`), viram um item só, que toca as duas lado a lado e
sincronizadas. Uma `v3` entra como terceira versão.

Seus vídeos originais não vão para o site nem para o GitHub, só a versão leve.

## Tirar um elemento de um PDF (um logo, por exemplo)

As áreas a esconder ficam em `dados/ajustes-pdf.json`, por nome do arquivo da pasta `pdfs-flip/`.
O seu PDF original não muda: só a versão do site sai sem o elemento. Depois de editar o arquivo,
rode `python3 scripts/preparar_midia.py --so-estante` (a capa da estante também é refeita).
O mais fácil é pedir para o Claude: mande um print do elemento e diga em quais PDFs ele aparece.

## Trocar a foto

O site usa `assets/img/foto-felipe-rosto.jpg`: uma foto quadrada, recortada no rosto (336×336 px ou maior).
Substitua esse arquivo mantendo o mesmo nome (extensão `.jpg` em minúsculas).

## Ver o site no seu computador

```bash
python3 -m http.server 8000
```

Depois abra http://localhost:8000 no navegador.
