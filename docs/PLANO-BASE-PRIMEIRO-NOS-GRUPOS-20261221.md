# PLANO — Base primeiro nos grupos: o que a base já sabe é respondido, sem custo

**Status: 🟢 código pronto e testado (21/12/2026), no branch local `feat/base-primeiro-nos-grupos-20261221`, sem push;
🔴 no ar nada muda até o OK do deploy.** O que foi feito está no §6. O branch sai da `zion-v1.1-dev` `9b392d4`, que tem a
mesma árvore da produção `9e8e7d1` (`e03c2ef`).

## 1. O pedido

Em 21/12, o dono mandou dois prints:
- no grupo da Z-SWAP, "como faço um swap?" recebeu do MÍMIR "Ainda não tenho uma resposta oficial pronta…";
- no BIFRÖST, "como funciona ?" ficou sem resposta.

O dono lembrou que antes o Kimi e o Mistral respondiam, e que isso está documentado. Depois aprovou, no chat: "beleza ja
que vamos mudar o aviso, deixa mistral e grok trabalhando juntos e monta as respostas sem custos, porem o bot tem que
entender a hora de mandar para IA quando ele não souber uma resposta".

Lido assim:
- **Entrega 1 (esta):** as respostas sem custo, da base aprovada, nos dois grupos.
- **Entrega 2 (a próxima, §8):** o Mistral no dia a dia e o Grok nas perguntas difíceis, só quando a base não souber. Ela
  depende do aviso novo do bot e de uma versão nova da Política, publicados antes de ligar.

## 2. Por que as respostas pioraram

O que está no `PLANO-GROK-NA-COMUNIDADE-20261220.md` e no código:
- Até dezembro, o AIService rodava com o Mistral, e o Kimi entrava de reforço. Ele fazia três coisas:
  - lia a mensagem do grupo que o roteador não decidia sozinho;
  - desempatava o roteamento;
  - escrevia a resposta a partir da base.
- Em 08/12 o Kimi foi aposentado.
- Em 10/12 (`f7c2965`) o AIService passou a ser criado com `ai_enabled=False`. O Mistral saiu de linha no código, e as
  três coisas pararam.
- O Grok entrou só para a consulta direta (menção, /ask, resposta ao bot ou privado). Ele pede consentimento por botão,
  recebe só o tema da pergunta e está desligado: não há `ZION_XAI_*` no `.env` da produção.
- Sobrou a base local, com dois buracos:
  - no grupo, ela só respondia quando a pergunta citava o bot ou um nome de produto;
  - ela não tinha resposta para o swap nem para "já lançou?".

## 3. O que muda

1. **Respostas novas da base.** Nenhum texto novo foi escrito: são as seções aprovadas e as traduções revisadas que já
   estão em `knowledge/i18n`, nos 4 idiomas.

   | Pergunta | Resposta |
   |---|---|
   | "já lançou?", "está no ar?", "já posso usar?", "tem data?" | "Quando a Z-SWAP lança" |
   | "como faço um swap?", "como funciona a ponte?" | "Quando a Z-SWAP lança" e depois "Swaps e pontes" |
   | "como funciona a z-swap?", "como faço para usar a plataforma?" | "O que é a Z-SWAP?" e depois "Quando a Z-SWAP lança" |

   Se faltar uma das duas partes, ou se a resposta passar de 900 caracteres, ela não sai.

2. **A pergunta solta é lida pelo grupo onde foi feita.**

   | Pergunta | No BIFRÖST | No grupo da Z-SWAP |
   |---|---|---|
   | "como funciona?" | "Como funciona o Early Access" | o que é a Z-SWAP, mais o lançamento |
   | "como participo?" | "Como funciona o Early Access" | "Como entrar na whitelist" |
   | "e agora, o que eu faço?" | "Quando abre a venda do Founder Pass" | "Como entrar na whitelist" |

   Só vale para a mensagem inteira. "o que é isso?" e "e agora?" sozinhos continuam sem resposta.

3. **No grupo, a pergunta que a base responde com confiança alta passa a ser respondida, mesmo sem citar o bot.**
   - Só valem as respostas curadas: as intenções, as listas oficiais e a resposta do grupo. Não entram a busca, a conta
     das taxas, a recusa de conselho, a resposta do token nem as regras; esses continuam como estavam.
   - Ficam sem resposta:
     - a resposta a outro membro;
     - a conversa solta;
     - a pergunta sobre outra plataforma (Binance, Uniswap, Phantom, Pix, banco…);
     - a pergunta longa que a base só responde em parte (confiança média).
   - A frase sem pergunta só conta quando relata um problema que a base resolve e diz do que é: "não recebi o e-mail",
     "o link do Telegram não funciona" ou "não consigo entrar no grupo". "o link não abre", sozinho, fica sem resposta.
   - Quem responde é o agente que o roteador escolher. O ZION responde em dois casos: quando ninguém pega a pergunta, ou
     quando o agente escolhido não lê aquela seção da base (o MÍMIR e o FREYR não leem todas).

4. **A frase "Ainda não tenho uma resposta oficial pronta…" sai no idioma da pergunta.** Antes ia sempre em português.

5. **Nada chama modelo.** O Grok segue desligado. O aviso do Grok e a Política não mudam.

## 4. O que não muda

- As regras dos grupos, a resposta do token, a recusa de conselho, o privado, o /ask e os textos jurídicos.
- Os textos da base (`knowledge/`).
- A área de cada agente: a pergunta de carteira continua com a EIR, e a técnica com o MÍMIR.

## 5. Arquivos

- `zion/local_answers.py`:
  - as intenções `live_status`, `swap_how` e `zswap_how`, nos 4 idiomas;
  - a resposta composta com o lançamento;
  - a pergunta solta lida pelo grupo;
  - o modo `strict` e a função `official_answer()`.
- `zion/ai_service.py`: passa o grupo para a base.
- `zion/telegram_app.py`:
  - `_official_group_answer()` na entrada do grupo;
  - `_base_voice_needed()` no roteamento;
  - a tradução da frase "sem resposta pronta".
- `tests/test_base_primeiro_nos_grupos.py`: os testes da entrega.

## 6. O que foi feito, e as provas

Medido no código deste branch antes do commit. A evidência está na pasta `base-primeiro-nos-grupos-20261221`. Tudo
roda sem rede e sem modelo.

- **Testes novos:** 18, em `tests/test_base_primeiro_nos_grupos.py`, todos OK.
- **validate.sh:** OK no código antes do commit, com 1.320 testes. O resultado no próprio commit fica registrado no
  commit seguinte, só de documentos.
- **Quebras deliberadas:** 26 quebras, e as 26 foram pegas pelos testes. Depois de restaurar, o código ficou igual ao de
  antes.
- **Antes e depois, pelo caminho real do grupo:** 284 perguntas nos dois grupos, 568 casos.
  - 298 ficaram iguais;
  - 244 ficavam sem resposta e agora têm resposta, todas de seções oficiais;
  - 26 mudaram:
    - as perguntas de swap, que antes recebiam "sem resposta pronta". "what tokens can I swap?" recebia um trecho sobre
      o GoPlus;
    - o "já lançou?" e a "como funciona a z-swap?";
    - a frase "sem resposta pronta", agora traduzida;
  - nenhuma pergunta passou a ficar sem resposta.
- **Mensagens que não são para o bot:** 36 mensagens nos dois grupos, 72 casos. Nenhuma ganhou resposta. Duas só mudaram
  de idioma na frase "sem resposta pronta".
- **O que continua sem resposta** (é trabalho da Entrega 2): "tem app?", "quais tokens posso trocar?", "qual o preço do
  sol?", "como faço swap na phantom?" e "o que é isso?".

## 7. Riscos conhecidos

- **O `knowledge/zswap-status.md` está velho.** É de 16/10 e diz "Disponíveis no escopo público certificado: Swap…". A
  resposta nova do swap usa antes a seção "Quando a Z-SWAP lança". Corrigir o arquivo fica para uma entrega da base, com
  o texto aprovado pelo dono.
- **O alerta `community_xai_not_ready` se repete.** Ele sai a cada 6 h enquanto o Grok está desligado com
  `ai_enabled=True`. Esta entrega não mexe nisso.
- **Na pergunta com várias partes,** a base responde só a parte que conhece (por exemplo, a lista de redes).

## 8. A próxima entrega: o Mistral e o Grok quando a base não souber

- **O que a Política 1.4 publicada diz** (§4.8 e §8.3):
  - as mensagens espontâneas do grupo não vão a provedores de IA;
  - só vai o tema da pergunta;
  - só para a xAI, com ZDR.
- **O que precisa existir antes de mandar o texto da pergunta ao Mistral ou ao Grok:**
  - o aviso 1.1 do bot;
  - a Política 1.5, com o §4.8, o §8.3 e a tabela de provedores com o Mistral no ZION da comunidade;
  - a revisão do advogado;
  - a publicação, antes de ligar.
- **O desenho:**
  1. a base responde primeiro (esta entrega);
  2. o Mistral responde a pergunta que a base não sabe;
  3. o Grok fica só com a difícil, dentro dos tetos que já estão no código (US$ 2,60 por dia, meta de US$ 0,50).
- **Os passos do dono:**
  - na xAI: ligar o ZDR, pôr o crédito e o limite de gasto;
  - conferir as chaves (a do Mistral é de 23/09 e a da xAI de 08/12);
  - escolher a data de aprovação;
  - pôr o ZION como admin nos 2 grupos;
  - fazer o ensaio;
  - dar o OK do deploy.

## 9. A publicação

- **O caminho:** como em 21/12.
  1. PR para a `zion-v1.1-dev`;
  2. PR para a `zion-v1`;
  3. step8a, preflight, verificação e troca.

  Tudo isso só depois do "pode fazer o deploy do bot ZION", com a confirmação da rede.
- **Volta atrás:** não há mudança de banco. Volta-se para o `9e8e7d1`.
- **Os documentos da Z-SWAP** registram a entrega depois, com OK próprio para publicar.
