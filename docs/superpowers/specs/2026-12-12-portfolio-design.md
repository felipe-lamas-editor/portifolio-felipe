# Portfólio Felipe Lamas: design

Data: 2026-12-12 · Status: aprovado ("segue com sua proposta")

## Intenção

Site para Felipe apresentar o trabalho a **clientes de freela** e a **recrutadores** em entrevistas. Precisa mostrar, em poucos segundos, quem ele é (foto + minicurrículo + números) e, logo em seguida, as peças: revistas, livros didáticos, avaliações e materiais diversos. As publicações em PDF devem poder ser folheadas como livro (dFlip). Felipe precisa conseguir **acrescentar trabalhos sozinho**, sem mexer em código.

## Objetivos

- Abertura com foto de Felipe (ele escolhe o arquivo), minicurrículo, 4 números e botões "Ver portfólio" / "Baixar currículo".
- Galeria filtrável das imagens existentes, com ampliação ao clicar.
- Estante de publicações: capas de PDFs que abrem num flipbook (dFlip).
- Trajetória (linha do tempo) e contato.
- Adicionar item = copiar arquivo para a pasta + acrescentar uma entrada numa lista de dados.

## Não objetivos (por enquanto)

- Painel administrativo ou login para subir arquivos.
- Os painéis de nutricionista e de controle para editoras (ver `ROADMAP.md`).
- Blog, multi-idioma.

## Anti-objetivos

- Parecer um template genérico de portfólio. Deve ter a cara do currículo (mesma marca).
- Site lento: 87 MB de imagens de revistas não podem ser carregados de uma vez.
- Publicar material de cliente sem autorização.

## Restrições

- **Não há Node.js instalado** na máquina. O site é HTML/CSS/JS puro, sem etapa de build.
- Hospedagem prevista: GitHub Pages (exige repositório público no plano gratuito; decisão pendente no roadmap).
- Commits só com autorização explícita de Felipe.

## Abordagens consideradas

1. **HTML/CSS/JS estático + arquivo de dados (escolhida).** Funciona sem instalar nada, roda no GitHub Pages, e "acrescentar coisas" é editar uma lista. Contra: a lista é editada à mão (formato simples).
2. Gerador de site (Astro/Eleventy). Mais organizado para crescer, mas exige Node e um passo de build. Fica como evolução futura.
3. Plataforma pronta (Behance, Wix, WordPress). Zero código, mas menos controle visual, e o dFlip em WordPress é plugin pago.

Escolha do Claude (Felipe delegou o "como"): **abordagem 1**.

## Visual

- Mockup de referência: `.superpowers/mockups/abertura.html`, **versão A (Clássica)**.
- Cores do currículo: azul-petróleo `#114e5f`, laranja `#e8873a`, creme `#f1efe9`, tinta `#1d2a30`.
- Tipografia: Fraunces (títulos, serifa) + Inter (texto).
- Abertura: texto à esquerda (nome, cargo, minicurrículo, botões, números); à direita, faixa azul com a foto em arco e duas capas inclinadas.

## Estrutura da página (uma página, rolagem com menu âncora)

1. **Menu fixo:** Portfólio · Publicações · Trajetória · Contato.
2. **Abertura** (como acima).
3. **Portfólio:** filtros Revistas · Livros didáticos · Avaliações · Diversos (categoria sem itens fica oculta). Grade em mosaico, imagens com carregamento preguiçoso, clique abre lightbox com título e navegação.
4. **Publicações:** estante com capas (miniatura gerada da 1ª página do PDF ou imagem indicada). Clique abre o PDF no dFlip em tela cheia.
5. **Trajetória:** linha do tempo do currículo (Motorpress 1998–2012, Santillana 2012–2021, freela de vídeo 2021–2024, Multiverso 2024–hoje).
6. **Contato:** WhatsApp, e-mail, LinkedIn, botão de baixar o currículo em PDF.

## Como Felipe acrescenta conteúdo

- Arquivo de dados `dados/portfolio.js` (ou `.json`) com entradas do tipo:
  `{ titulo, categoria, ano, imagem }` para a galeria e `{ titulo, categoria, pdf, capa }` para a estante.
- Instruções passo a passo num `COMO-ADICIONAR.md`.
- Categoria nova aparece como filtro automaticamente.

## Conteúdo e mídia

- Imagens copiadas para `assets/` em versão otimizada para web (miniatura + tamanho grande), com nomes limpos. Os originais ficam onde estão.
- PDFs: só entram os que Felipe liberar. Até lá, a estante usa os que ele indicar.
- Foto: Felipe envia; até lá, um espaço reservado.
- Títulos das peças derivados dos nomes de arquivo, revisados com Felipe.

## Deixado para quem constrói

- Biblioteca de lightbox (ou implementação própria leve).
- Versão do dFlip (dFlip/DearFlip lite gratuita, jQuery) e como embutir.
- Ferramenta para otimizar imagens (ex.: `sips` do macOS, já disponível).
- Comportamento responsivo no celular (abertura empilha: foto em cima, texto embaixo).
