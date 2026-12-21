# PLANO — O ZION responde no idioma da pergunta, com a base só da Z-SWAP e do Early Access

**Status: 🟢 código pronto e testado (21/12/2026), no branch local `feat/idioma-e-base-20261220`, sem push; 🔴 no ar
nada muda até o OK do deploy.** O que foi feito está no §7. O branch sai da `zion-v1.1-dev` `966c1b4`, que tem a mesma árvore da produção `2d66acf` (`c729f3e1`).

## 1. O pedido

Em 20/12, no chat, logo depois do deploy do `2d66acf`, o dono pediu:

> "antes de publicar o zion tem que indentificar o idioma e responder no mesmo indioma, temos que treinar o zion com
> conhecimento somente do early acess e swap-z nada sobre o token os 2 grupos vc ja sabe qual é o swapz e o early acess"

Lido assim:
- o ZION descobre o idioma de cada pergunta e responde nesse idioma;
- a base do ZION fala só da Z-SWAP e do Early Access (a whitelist, o BIFRÖST e o Founder Pass) e nada sobre o token;
- os dois grupos são o da Z-SWAP e o do Early Access (o BIFRÖST);
- nada vai ao ar sem o OK do deploy. A publicação dos documentos da Z-SWAP também espera.

## 2. O que existe hoje (lido no código da produção, `2d66acf`)

- **O idioma.**
  - `zion/idioma.py` detecta português, inglês e espanhol pelas palavras, mas só no privado.
  - `_guess_reply_language` (`zion/telegram_app.py`) olha os caracteres chineses, algumas palavras e o idioma do app do
    Telegram.
  - Os textos fixos do anfitrião (`_LOCALIZED_REPLIES`, `_FIXED_ANSWER_TRANSLATIONS`) já existem em pt, en, es e zh.
  - No grupo, o idioma vinha da triagem por IA, que está desligada.
- **A resposta pela base** (`zion/local_answers.py`) sai só em português. Medido no `2d66acf`: "what is z-swap?" e
  "¿cuáles son las comisiones?" recebem a resposta em português.
- **A língua da base.** Ela é em português, com duas exceções: o `community.md` é em inglês, e algumas seções do
  `zion-faq.md` são bilíngues (PT-BR e EN). Por isso, quem pergunta em português sobre as regras da comunidade pode
  receber o texto em inglês do `community.md`.
- **Os textos de quando não há resposta** (`NO_OFFICIAL_ANSWER`, `DAILY_LIMIT`, `LOCAL_ONLY`, `REVIEW_ONLY`) e a recusa
  de conselho de investimento só existem em português.
- **O token.** A base não tem seção sobre o token ZETTA (conferidos os 13 arquivos). Mas a consulta ao Grok reconhece
  "token ZETTA" como tema (`TOPICS` em `zion/community_ai.py`). Com o Grok ligado, uma pergunta sobre o token iria ao
  Grok.
- **Os dois grupos.** Foram lidos no banco do bot só os números e as contagens, sem nenhuma mensagem. O banco não guarda o
  nome dos grupos.
  - `-1004387103433`: visto desde 24/09/2026, com o histórico de moderação. É o grupo da Z-SWAP.
  - `-1006097564034`: visto desde 10/12/2026. É o grupo do Early Access, o BIFRÖST.
- **O que falta na base:** "como funciona o early access?" e "como conectar minha carteira?" ficam sem resposta.

## 3. O que muda

### 3.1 O idioma da pergunta

- Uma função só, `idioma.idioma_da_resposta(texto, codigo_do_app)`, devolve `pt`, `en`, `es` ou `zh`. A ordem:
  1. caracteres chineses dão chinês;
  2. outros alfabetos (russo, árabe, japonês, coreano e outros) dão inglês;
  3. depois vêm as palavras, com listas maiores: as palavras das perguntas comuns e os acentos de cada língua;
  4. num empate ou numa pergunta curta, vale o idioma do app do Telegram, se for pt, en, es ou zh;
  5. senão, português.
- Vale para a pergunta direta ao ZION (`CommunityAI.respond`), para a pergunta do grupo que o ZION responde sozinho
  (`AIService.answer`) e para o privado.
- Fora desses 4 idiomas, o ZION responde em inglês. Sem IA não há como responder em francês, por exemplo. Com o Grok
  ligado no futuro, a resposta dele já segue o idioma da pessoa.

### 3.2 A base em 4 idiomas

- As traduções ficam em `knowledge/i18n/` (`en.md`, `es.md`, `zh.md`, e `pt.md` para o `community.md` e o `product.md`,
  que são em inglês).
  - Cada seção traduzida aponta o arquivo e o título da seção original.
  - Ela também guarda uma impressão (sha256, 12 caracteres) do texto original que traduz.
  - A pasta não entra no contexto que vai para a IA: só a resposta pela base lê as traduções.
- **Falha fechada.** Se a seção original mudar, a tradução velha é recusada, ninguém a recebe e a carga da base registra
  o erro. Assim o deploy para no portão "knowledge load errors" até a tradução ser refeita.
- **Testes:**
  - toda seção que o ZION lê para os membros existe nos 4 idiomas, com as traduções em dia;
  - números, endereços (swap-z.com, e-mails) e nomes próprios aparecem iguais em cada tradução;
  - cada tradução passa pelo mesmo filtro (`validate_public_response`) que a original (feito de outro jeito: o filtro
    lê o original, ver §7).
- **As palavras do site.** As traduções seguem os textos oficiais do site da Z-SWAP (`src/lib/i18n/messages.ts`, 4
  idiomas): whitelist, BIFRÖST, área do membro, 白名单 e assim por diante.
- **Instruções para o ZION** (por exemplo, "Limites das respostas") não são lidas para os membros em outro idioma. A lista
  fica no código.

### 3.3 Só a Z-SWAP e o Early Access, nada sobre o token

- **Pergunta sobre o token** (token ZETTA, $ZETTA, preço, compra, lançamento, airdrop, tokenomics, nos 4 idiomas):
  resposta fixa, sem nada sobre o token, dizendo que aqui o ZION responde sobre a Z-SWAP e o Early Access.
  - Ela nunca vai ao Grok.
  - O tema "token ZETTA" sai da lista de temas do Grok.
- **A recusa de conselho de investimento** continua antes dela (por exemplo, "vale a pena comprar zetta?").
- **Tokens em geral não caem na resposta do token:** trocar tokens e analisar um token no Explorer são assuntos da
  Z-SWAP.
- **Duas seções novas**, tiradas dos textos do site: "Como funciona o Early Access" (`whitelist-bifrost.md`) e "Como
  conectar a carteira" (`wallet-guide.md`).
- **Carteira drenada** (a prova pediu, §7.3): "minha carteira foi drenada" e "como revogo uma aprovação?" vão para a
  seção "Carteira drenada ou aprovação maliciosa", antes de qualquer outra.
- **O Founder Pass continua.** Pelos textos do site, a whitelist do Early Access é a da venda do Founder Pass.

### 3.4 Os textos fixos

- Ficam nos 4 idiomas:
  - `NO_OFFICIAL_ANSWER`, `DAILY_LIMIT`, `LOCAL_ONLY` e `REVIEW_ONLY` (os três últimos ficaram em português, ver §7);
  - as saudações e os agradecimentos;
  - a recusa de conselho;
  - a resposta sobre o token.
- **O aviso do Grok e o botão não mudam.** São texto jurídico (`NOTICE`, `BUTTON`, versão `1.0-2026-12-08`) e
  continuam em português. Mostrar o aviso em outros idiomas pede uma versão nova com o advogado (fora deste plano). Com o
  Grok desligado, o aviso não aparece.

## 4. Testes e certificação

- **O detector**, com perguntas de cada idioma: as comuns, as curtas e as que misturam idiomas.
- **As perguntas comuns** em pt, en, es e zh: a resposta sai no idioma certo e da seção certa.
- **As traduções:** completas, em dia, com os números e os links iguais aos do original, e aprovadas pelo filtro.
- **O token:** perguntas nos 4 idiomas recebem a resposta fixa e nunca chegam ao Grok. Perguntas sobre trocar tokens não
  caem na resposta do token.
- **Quebras deliberadas.** Cada uma tem de ser pega por um teste.
- **`validate.sh`** no commit exato, com a árvore limpa.

## 5. A publicação

- **O caminho:** PR para a `zion-v1.1-dev`, PR para a `zion-v1` e depois step8a, preflight, verificação e troca, como em
  20/12. Tudo isso só depois do "pode fazer o deploy", com a confirmação da rede.
- **Volta atrás:** sem mudança de banco; volta para o `2d66acf`.
- **Os documentos da Z-SWAP** (o fechamento do #580 e o registro do bot) esperam e vão depois, com OK próprio.

## 6. Fora deste plano

- O aviso do Grok em outros idiomas (pede o advogado).
- Responder sem IA em idiomas além de pt, en, es e zh.
- Ligar o Grok: os passos do dono, como no §7 do `PLANO-GROK-NA-COMUNIDADE-20261220.md`.

## 7. O que foi feito

Em 20 e 21/12/2026, no branch local `feat/idioma-e-base-20261220`, sem push.

### 7.1 O idioma

- `idioma.idioma_da_resposta` decide pt, en, es ou zh. Vale para:
  - a pergunta direta ao ZION no grupo (`respond()`);
  - a conversa que o ZION responde sozinho e o privado (`AIService.answer`);
  - a ajuda do grupo e a recusa de segurança no grupo;
  - a resposta pela base.
- O "ö" de BIFRÖST deixou de contar como alemão. Na primeira versão desta entrega, "BIFRÖST?" saía em inglês mesmo com
  o app do Telegram em espanhol.

### 7.2 A base em 4 idiomas

- **As traduções** (`knowledge/i18n/`): en 83 seções, es 100, zh 100. O `pt.md` tem 9 seções: as do `community.md` e do
  `product.md`, que são em inglês. A base carrega com 0 erros.
- **A impressão.** Cada tradução guarda a impressão do texto original. Se o original mudar, a tradução velha é recusada
  (falha fechada).
- **O filtro lê o original.** O filtro público (`validate_public_response`) entende português e inglês. Numa tradução,
  ele confere os mesmos parágrafos no original, e a tradução só sai se o original passar.
  - Uma tradução com algo que pareça credencial é recusada.
  - Por isso, em cada idioma respondem as mesmas seções que em português.
  - As 5 seções que o filtro já recusava em português seguem recusadas em todos os idiomas.
- **O ELEVATED.** A seção "O que significa ELEVATED?" ganhou os rótulos `PT-BR:` e `EN:`, para cada idioma ler só o seu
  parágrafo. O conteúdo não mudou, só entraram os rótulos. O `MANIFEST.md` registra a versão
  2026-12-21 do `zion-faq.md`.
- **Duas seções novas, tiradas do site:** "Como funciona o Early Access" e "Como conectar a carteira".
- **As palavras do site.** As traduções usam os termos dos textos oficiais do site. Números, endereços, e-mails e
  comandos são iguais aos do original (conferido por teste).

### 7.3 Respostas que a prova pediu

As perguntas de prova acharam lacunas, consertadas nos 4 idiomas:
- **Carteira drenada** e "como revogo uma aprovação?": a seção "Carteira drenada ou aprovação maliciosa" vem antes de
  qualquer outra. Em português, que é o que está no ar, ela não era achada.
- **"Como confirmo meu e-mail?"**: a seção do e-mail de confirmação. Em português, que é o que está no ar, também não
  era achada.
- **"¿qué exchanges…?"** (es), **"有哪些方案？"** (zh) e **"how do I check if a token is a scam?"** (en): agora acham a lista das
  corretoras, os planos e a segurança, como em português.
- **A busca em chinês** não conta mais palavras de pergunta como assunto ("是什么", "什么意思"). Na primeira versão
  desta entrega, "方案是什么？", "这是什么？" e "什么是 gas？" recebiam com confiança alta uma seção que não tinha nada a
  ver (o ELEVATED ou a apresentação da Z-SWAP).
- **A busca em inglês e espanhol** não conta mais "does", "this", "cuales" e "mean" como assunto. Com isso, "what does
  ELEVATED mean?" passou a ter resposta (no ar hoje, ela não tem).

### 7.4 O token

- **A resposta fixa**, nos 4 idiomas, vem antes de qualquer seção. Ela vale no grupo, no privado e no `/ask`.
- **Nunca vai ao Grok.** O tema "token ZETTA" saiu da lista de temas do Grok.
- **Tokens como parte do produto não caem nessa resposta.** "Como vejo se um token é golpe?" segue com a resposta de
  segurança. "Quais tokens posso trocar?" não tem resposta oficial na base, nem no ar hoje nem nesta entrega (§7.8).

### 7.5 O Grok só em português

- O aviso e o botão são texto jurídico em português. Por isso, só pergunta em português pode ir ao Grok.
  - O `respond()` já seguia essa regra.
  - O `ask()` antigo passou a seguir também. Ele não é chamado no código, mas agora tem o mesmo bloqueio.
- Uma pergunta difícil em outro idioma recebe a resposta da base ou "Ainda não tenho uma resposta oficial pronta para
  isso", no idioma dela.

### 7.6 Os textos fixos e os grupos

- **Nos 4 idiomas:** `NO_OFFICIAL_ANSWER`, as saudações, os agradecimentos, a recusa de conselho e a resposta do token.
- **Em português:** `DAILY_LIMIT`, `LOCAL_ONLY` e `REVIEW_ONLY`. Eles só aparecem no caminho do Grok, que agora só
  recebe perguntas em português.
- **Os grupos.** "Que grupo é esse?" é respondido nos 4 idiomas.
  - No grupo do Early Access (`-1006097564034`), a resposta fala do BIFRÖST.
  - No grupo da Z-SWAP (`-1004387103433`), não fala.

### 7.7 Testes e provas

- **46 testes novos:** 44 em `tests/test_idioma_e_base.py` e 2 em `tests/test_local_answers.py`. Os do arquivo novo
  cobrem o idioma, os textos fixos, o token, a base traduzida, o carregador das traduções, o filtro, os grupos, o
  privado e a comunidade.
- **A suíte inteira** passou com 1.267 testes. Antes desta entrega eram 1.221.
- **Perguntas de prova:** 33 assuntos, cada um perguntado nos 4 idiomas (132 perguntas). Os 33 acertaram.
- **Regressão da busca:** 150 perguntas em inglês, espanhol e chinês, rodadas antes e depois de cada conserto da busca.
  Só mudou o que o conserto queria mudar.
- **Quebras deliberadas:** 29 de 29 foram pegas pelos testes, e a árvore voltou idêntica (a mesma impressão).
- **`validate.sh`** foi rodado no commit exato do código e de novo no commit que corrige este documento, com a árvore
  limpa. Os resultados estão na evidência `idioma-e-base-20261221`.

### 7.8 Para depois (fora desta entrega)

- **"Quais são as regras do grupo?"** Hoje o `/rules` responde. Uma resposta em linguagem natural precisa saber em qual
  grupo foi a pergunta, porque no BIFRÖST as regras são as do BIFRÖST.
- **O aviso do Grok em outros idiomas** precisa do advogado.
- **"Quais tokens posso trocar?"** não tem resposta oficial. Ela pede um texto oficial sobre os tokens e as redes do
  swap.
- **A frase de limite do `/ask`** ("Limite temporário de perguntas atingido") segue em português.
