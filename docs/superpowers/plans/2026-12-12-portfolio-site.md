# Site de Portfólio Felipe Lamas: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Site estático de uma página (abertura com foto, portfólio filtrável, estante de PDFs em flipbook, trajetória, contato) alimentado por um arquivo de dados que Felipe edita sozinho.

**Architecture:** HTML/CSS/JS puro, sem build. `dados/portfolio.js` define `window.PORTFOLIO`; `js/galeria.js` e `js/estante.js` têm a lógica pura (filtrar, agrupar) exportada em `window.Portfolio`, testada por `tests/index.html` no navegador; `js/app.js` monta o DOM. Scripts Python (stdlib) + `sips`/`qlmanage` do macOS geram imagens web e capas de PDF.

**Tech Stack:** HTML5, CSS3, JavaScript ES2017 sem módulos, dFlip/DearFlip lite (jQuery), Python 3.9 (stdlib), `sips`, `qlmanage`.

**Spec:** `docs/superpowers/specs/2026-12-12-portfolio-design.md`

## Global Constraints

- Sem Node.js: nada de npm, bundler ou etapa de build.
- Cores: petróleo `#114e5f`, laranja `#e8873a`, creme `#f1efe9`, tinta `#1d2a30`. Fontes: Fraunces (títulos) + Inter (texto).
- Abertura segue a versão A de `.superpowers/mockups/abertura.html`.
- Originais em `revistas/`, `livros-didaticos/`, `diversos/`, `materiais-de-apoio-educacional/` nunca são alterados nem movidos.
- **Todo commit e todo push só com o "sim" explícito do Felipe** (mostrar os arquivos antes).
- **Baixar o dFlip só com permissão** (dizer arquivo, origem e tamanho).
- PDFs só entram na estante se Felipe liberar (campo `liberado: true`).
- Textos do site em português do Brasil.
- Servir localmente com `python3 -m http.server 8000` (o dFlip não funciona via `file://`).

## Review Focus

1. Categoria com zero itens: o filtro não aparece; "Todos" continua funcionando. (Task 2)
2. Entrada com imagem inexistente ou campo faltando: o item é ignorado com aviso no console, a página não quebra. (Task 2)
3. Nomes de arquivo com acentos, espaços e `º`/`ª` (PDFs de materiais): o script gera nomes limpos e o link funciona no servidor. (Task 1)
4. Celular (375px): a abertura empilha (foto em cima), a grade vira 2 colunas e o flipbook abre em tela cheia. (Task 5)
5. Página carregando 145 imagens: só as miniaturas carregam no início (`loading="lazy"`), a imagem grande só ao abrir o lightbox. (Task 3)

---

### Task 1: Preparar mídia e arquivo de dados

**Files:**
- Create: `scripts/preparar_midia.py`, `dados/portfolio.js` (gerado e depois editável), `COMO-ADICIONAR.md`
- Create (gerados): `assets/img/<categoria>/<slug>.jpg` (máx. 1600px), `assets/img/<categoria>/<slug>-mini.jpg` (máx. 480px), `assets/pdf/<slug>.pdf`, `assets/pdf/<slug>-capa.jpg`
- Test: `scripts/test_preparar_midia.py`

**Interfaces:**
- Produces: `slugify(nome: str) -> str`; `titulo_de(nome_arquivo: str) -> str`; entrada de galeria `{titulo, categoria, ano|null, imagem, mini}`; entrada de estante `{titulo, categoria, pdf, capa, liberado}`; `window.PORTFOLIO = { galeria: [...], estante: [...] }`.
- Categorias (chave → rótulo): `revistas` → "Revistas", `livros-didaticos` → "Livros didáticos", `avaliacoes` → "Avaliações", `diversos` → "Diversos", `materiais` → "Materiais educacionais".

- [ ] **Step 1: Testes** (`python3 -m unittest`): `slugify("AVALIAÇÃO-FINAL-2º Ano-LP-MAT.pdf") == "avaliacao-final-2o-ano-lp-mat"`; `slugify("capa-moto-verde-ed35_5609566109_o.jpg") == "capa-moto-verde-ed35"` (remove sufixo `_<números>_o`); `titulo_de("capa-moto-verde-ed35_5609566109_o.jpg") == "Capa moto verde ed35"`; gerar duas vezes produz o mesmo `portfolio.js` (idempotente) e não sobrescreve um `portfolio.js` já editado sem a flag `--sobrescrever`.
- [ ] **Step 2:** Rodar `python3 -m unittest scripts/test_preparar_midia.py`; esperado FAIL (módulo inexistente).
- [ ] **Step 3:** Implementar. Redimensionar com `sips -Z <px> --setProperty formatOptions 80`; capa de PDF com `qlmanage -t -s 600 -o <dir>`. PDFs entram com `liberado: false`. Escrever `COMO-ADICIONAR.md` (copiar arquivo, rodar script ou editar a lista, onde trocar a foto).
- [ ] **Step 4:** Testes passam; rodar o script de verdade, conferir que `assets/` tem 145 imagens + 145 miniaturas + 18 PDFs com capa, e o tamanho total das miniaturas < 15 MB.
- [ ] **Step 5:** Mostrar ao Felipe o que entraria e pedir o "sim" para commitar.

### Task 2: Lógica da galeria e da estante (testada no navegador)

**Files:**
- Create: `js/galeria.js`, `js/estante.js`, `tests/index.html`, `tests/testes.js`

**Interfaces:**
- Consumes: formato de `window.PORTFOLIO` da Task 1.
- Produces: `Portfolio.validar(itens) -> itensValidos` (descarta e avisa entradas sem `titulo`/`categoria`/`imagem`); `Portfolio.categoriasComItens(itens) -> [{chave, rotulo, total}]` na ordem da lista de categorias; `Portfolio.filtrar(itens, chave|"todos") -> itens`; `Portfolio.estanteVisivel(estante) -> itens com liberado === true`.

- [ ] **Step 1: Testes** em `tests/testes.js` com um `assert` mínimo que escreve PASS/FAIL na página: categoria sem itens não aparece em `categoriasComItens`; `filtrar(itens,"todos")` devolve tudo; `filtrar(itens,"revistas")` só revistas; `validar` descarta item sem `imagem` e mantém os outros; `estanteVisivel` esconde `liberado:false`.
- [ ] **Step 2:** Abrir `http://localhost:8000/tests/` (via `python3 -m http.server 8000`); esperado FAIL.
- [ ] **Step 3:** Implementar as quatro funções.
- [ ] **Step 4:** Recarregar; todos PASS.
- [ ] **Step 5:** Pedir o "sim" para commitar.

### Task 3: Página: menu, abertura, portfólio e lightbox

**Files:**
- Create: `index.html`, `css/site.css`, `js/app.js`, `assets/img/foto-felipe.jpg` (espaço reservado até Felipe mandar a foto), `assets/curriculo-felipe-lamas.pdf` (cópia de `../Curriculo Felipe Lamas 2026.pdf`)

**Interfaces:**
- Consumes: `Portfolio.*` da Task 2, `window.PORTFOLIO`.

- [ ] **Step 1:** Montar a abertura conforme a versão A do mockup (textos e números exatos de lá; "Baixar currículo" aponta para o PDF copiado).
- [ ] **Step 2:** Seção Portfólio: botões de filtro gerados por `categoriasComItens` + "Todos"; grade em mosaico (CSS `columns`) com `<img loading="lazy" src=mini>`.
- [ ] **Step 3:** Lightbox próprio (sem biblioteca): abre a imagem grande com título, setas ←/→, Esc fecha, clique fora fecha.
- [ ] **Step 4: Verificar no navegador:** filtro "Revistas" mostra só revistas; lightbox navega e fecha com Esc; na aba Rede, a carga inicial não baixa imagens grandes.
- [ ] **Step 5:** Pedir o "sim" para commitar.

### Task 4: Estante de publicações com dFlip

**Files:**
- Create: `vendor/dflip/` (dFlip lite, após permissão), `js/estante-ui.js`; Modify: `index.html`, `css/site.css`

- [ ] **Step 1:** Pedir permissão ao Felipe para baixar o dFlip lite (arquivo, origem, tamanho) e colocar em `vendor/dflip/`.
- [ ] **Step 2:** Estante: capas (`capa`) em prateleira com leve inclinação 3D no hover, só itens de `estanteVisivel`. Se a estante estiver vazia, a seção some.
- [ ] **Step 3:** Clique abre o PDF no dFlip em modo lightbox/tela cheia.
- [ ] **Step 4: Verificar:** marcar 2 PDFs como `liberado:true`, abrir cada um, folhear, fechar; sem erros no console.
- [ ] **Step 5:** Pedir o "sim" para commitar.

### Task 5: Trajetória, contato e celular

**Files:** Modify: `index.html`, `css/site.css`

- [ ] **Step 1:** Linha do tempo: Motorpress Brasil (1998–2012), Santillana Brasil (2012–2021), Editor de vídeo freelance (2021–2024), Multiverso das Letras (2024–hoje), com os cargos do currículo.
- [ ] **Step 2:** Contato: WhatsApp `(11) 99275-7107`, e-mail `editor.felipe.lamas@gmail.com`, LinkedIn `linkedin.com/in/felipelamas`, botão do currículo.
- [ ] **Step 3: Verificar em 375px e 1280px:** abertura empilha no celular, grade com 2 colunas, menu vira ícone, flipbook abre em tela cheia.
- [ ] **Step 4:** Pedir o "sim" para commitar e enviar.

### Task 6: Revisão final e publicação

- [ ] **Step 1:** Rodar os testes (Task 1 e Task 2) e percorrer o site inteiro no navegador.
- [ ] **Step 2:** Felipe decide sobre o repositório público + GitHub Pages; só então ativar o Pages.
