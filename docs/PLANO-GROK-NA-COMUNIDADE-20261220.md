# PLANO — O Grok no ZION da comunidade, com teto de gasto, e os bots prontos nos dois grupos

**Status: 🟡 plano (20/12/2026).** Nada muda no ar antes do código, dos testes, da release e do OK do dono para o deploy
("pode fazer o deploy", com a confirmação da rede). Branch `feat/grok-comunidade-20261220`, a partir da `zion-v1.1-dev`
`c456643`, que tem a mesma árvore da produção `9c234ef` (`5d1c2da6`).

## 1. O pedido

Em 19/12, no chat, o dono pediu:

> "antes o zion funcionava com kimi e dava respostas inteligentes sabia todo sobre o projeto, então criamos o bot para o
> grupo de whitelist, uma coisa o zion e os demais bots tbm vão esta nesse grupo, e quero toda minha equipe robotica
> atuando em sua area de forma correta nos 2 grupos.... quero deixar os bots prontos para receber a comunidade, quando
> eu for abrir o lançamento vou por 100 doalres de creditos no grok e criar um teto de gasto que acredito ja ter criado
> com o kimi so temos qu estudar bem e isso vc faz melhor que eu"

No mesmo dia: *"pode ativar o glok"*. Em 20/12, sobre o teto:

> "eu acho que una 2,60 usd por dia esta otimo mias se pudermos gasta 0,50 usd por dia e ainda ter uma experiencia
> profissional grupo esta otimo"

Lido assim: a meta é gastar US$ 0,50 por dia com uma experiência profissional no grupo; US$ 2,60 por dia é o teto
aceitável; o crédito do lançamento é de US$ 100. Ligar o Grok de verdade é o último passo, no lançamento, depois do
ensaio.

## 2. O que já existe (lido no código da produção, `9c234ef`)

- **Onde o Grok entra.** Só na consulta da comunidade (`zion/community_ai.py`). O membro pergunta direto ao ZION (`/ask`,
  menção, resposta a uma mensagem do bot). O bot mostra o aviso e o botão *"Enviar minhas perguntas aos EUA e
  responder"*. Só depois do aceite a consulta sai.
  - Vai ao Grok a lista dos temas reconhecidos na pergunta e trechos da base pública aprovada (até 4.000 caracteres).
    O texto da pessoa, o nome e o histórico não vão.
  - A resposta passa pelo filtro local; se ele recusar, sai a resposta da base oficial.
  - O aviso é o `1.0-2026-12-08`; `/revogar` desfaz o aceite.
- **Hoje está desligado.** A produção não tem nenhuma das variáveis do Grok (`ZION_XAI_ESCALATION`,
  `ZION_XAI_APPROVAL_UNTIL`, `ZION_XAI_ZDR_TEAM_ID` e as do piloto): conferidos só os nomes, sem ler valores. A chave da
  xAI já está no cofre do bot desde 08/12 (o arquivo existe, com permissão só do dono; o conteúdo não foi lido), mas a
  chave sozinha não liga nada. O piloto, quando ligado, aceita um grupo, uma lista de contas de teste e uma data de fim.
  O resto da comunidade não alcança o Grok.
- **O teto em dólar já existe.** É o mesmo que foi criado no tempo do Kimi (aposentado em 08/12), agora para o Grok:
  - `ZION_AI_DAILY_USD_CAP`, por dia UTC, hoje com o padrão de US$ 2,00, conferido antes de cada envio e com falha
    fechada;
  - cada consulta reserva o pior caso antes de sair e acerta o custo real depois; um pedido não passa de US$ 0,75;
  - um teto de tokens por dia (`ZION_AI_DAILY_TOKEN_BUDGET`, padrão 50.000) vale junto com o de dólar.
- **O Mistral está desligado no código** (o `AIService` é montado com `ai_enabled=False`). Fora do Grok, todas as
  respostas do bot são locais e não custam nada.
- **A trava da xAI.** Antes de cada consulta, o bot confere na xAI a equipe certa, a chave funcionando e o ZDR (a
  retenção zero) ligado. Se faltar qualquer um, abre um disjuntor que segura o Grok até alguém investigar.
- **O preço gravado no bot:** o `grok-4.3` a US$ 1,25 por milhão de tokens de entrada e US$ 2,50 de saída, conferido em
  07/12/2026. Ele vale 45 dias (até 21/01/2027), e a saúde avisa 14 dias antes. Depois disso, o Grok para sozinho até o
  preço ser reconferido na página oficial.

## 3. A conta (medida sem internet, no código da produção)

O roteiro monta, para 13 perguntas típicas, o mesmo pedido que o `_consult` montaria e calcula o custo com a tabela do
próprio bot, com a folga de 20% e a resposta inteira (400 tokens). Nenhum provedor foi chamado. Evidência:
`zswap-local/evidence/estudo-grok-comunidade-20261220/`.

| | por consulta | por dia, US$ 0,50 | por dia, US$ 2,60 |
|---|---|---|---|
| custo médio | US$ 0,0029 | ~171 consultas | ~889 consultas |
| pior caso | US$ 0,0032 | ~157 consultas | ~816 consultas |

- **Os US$ 100 de crédito:** 200 dias a US$ 0,50 por dia; 38 dias a US$ 2,60 por dia.
- **O teto de tokens morde antes.** No padrão de 50.000 por dia, ele pararia o Grok em umas 30 consultas (~US$ 0,09 por
  dia), bem antes da meta. A release tem de fixar os dois tetos juntos.

## 4. O que o estudo achou

1. **A base do bot não tem nada sobre a whitelist e o BIFRÖST.** Nenhum arquivo de `knowledge/` cita a whitelist. A busca
   de *"como funciona a whitelist?"* acha 0 caracteres de material, e o bot responde *"A consulta ao Grok está
   indisponível"*. No grupo da whitelist, é a pergunta mais comum.
2. **O piloto não serve para a comunidade:** só as contas de teste da lista alcançam o Grok.
3. **Quando o teto acaba, a resposta é seca** (*"A consulta ao Grok está indisponível. Você pode usar /help…"*).
4. **A resposta é por tema, não por pergunta.** Como só os temas saem, duas perguntas diferentes sobre taxas recebem a
   mesma base e respostas parecidas. Isso protege a pessoa e barateia (§5.2); o preço é uma resposta mais geral (§5.6).

## 5. O que muda (proposta)

### 5.1 A consulta aberta para a comunidade, nos grupos aprovados

Uma configuração nova com a lista dos grupos aprovados (os dois), sem lista de pessoas:
- o aviso é o da comunidade (`NOTICE`, `1.0-2026-12-08`), sem o prefixo *"Homologação privada"* do piloto;
- cada pessoa aceita uma vez e pode revogar com `/revogar`;
- quem já aceitou no piloto aceita de novo, porque a versão do aviso muda;
- fora dos grupos aprovados, nada muda;
- o piloto continua disponível para o ensaio.

Os identificadores dos grupos ficam só na configuração privada, nunca no repositório.

### 5.2 O gasto: o teto de US$ 2,60 e a meta de US$ 0,50

- **O teto rígido:** US$ 2,60 por dia UTC (`ZION_AI_DAILY_USD_CAP=2.60`), que nunca passa. O teto de tokens vai junto:
  1,6 milhão por dia, um pouco acima do que US$ 2,60 compram na mistura medida (cerca de 1,4 milhão), para o teto em
  dólar ser o que para primeiro.
- **A meta de US$ 0,50, com três economias:**
  1. **a base primeiro:** quando a base local responde, o Grok nem é chamado (já é assim);
  2. **a resposta guardada:** o pedido ao Grok só leva temas e material público, nada da pessoa. A mesma combinação de
     temas reaproveita a última resposta aprovada pelo filtro, por até 6 horas ou até a base mudar (`/reloadkb`). A
     resposta guardada fica só na memória, sem nome, conta ou grupo de ninguém, e some no reinício;
  3. **uma cota por pessoa:** até 5 respostas novas do Grok por dia. Depois de US$ 0,50 gastos no dia, a cota cai para 2.

  Com 13 temas, as combinações que aparecem num dia são poucas. Com a resposta guardada, o gasto típico deve ficar bem
  abaixo da meta, e o painel mostra o número real.

### 5.3 Quando o teto ou a cota acaba

Sai a resposta da base oficial do tema, com uma frase educada (*"Por hoje, o ZION responde com a base oficial da
Z-SWAP. A consulta ao Grok volta amanhã."*), nunca o silêncio nem um erro.

### 5.4 A base da whitelist e do BIFRÖST

Um arquivo novo em `knowledge/`, público, tirado só das páginas publicadas (`swap-z.com/whitelist`,
`/regras-do-bifrost`, `/early-access`), com a fonte e a data. Ele entra no `MANIFEST.md` com testes de busca, e fala de
cada passo da whitelist, do e-mail confirmado, do código do Telegram, da área do membro e das regras do grupo. Nada do
que não está publicado entra.

### 5.5 O painel e os avisos

No canal privado do dono:
- o gasto do dia, a cota e o teto;
- um aviso a 80% do teto;
- o aviso de quando o preço gravado vence.

### 5.6 A resposta mais inteligente (decisão do dono, depois do lançamento)

Hoje vão ao Grok só os temas (§4.4). Uma versão nova poderia mandar a própria pergunta, limpa: sem nomes, links,
contatos nem números. A resposta fica mais certeira, perto do que o Kimi fazia. Cada consulta custa quase o mesmo (cerca
de US$ 0,003), mas a resposta guardada deixa de valer entre pessoas, e o gasto do dia passa a crescer com o número de
perguntas. Também exige um aviso novo (a versão 1.1, que a pessoa aceita de novo) e a conferência do advogado: a
Política, na 4.8, já fala em *"o envio da sua pergunta"*, mas o aviso de hoje fala em *"temas reconhecidos"*.

Proposta: lançar com os temas (mais barato, já revisado) e medir. Se as respostas parecerem gerais demais, a versão 1.1
vira uma entrega própria.

## 6. Os bots nos dois grupos

- **O ZION é a porta de entrada nos dois grupos:** recebe as mensagens, modera (o Guardian), escolhe quem responde e
  responde. Precisa ser administrador, para moderar e para ver quem sai.
- **MIMIR, EIR e FREYR** entram como membros comuns, com permissão de escrever. O modo de privacidade fica ligado: eles
  não leem o grupo, e o ZION escolhe quem fala (o MIMIR nas perguntas técnicas, a EIR no suporte, o FREYR em negócios e
  parcerias). No privado, o MIMIR fica fechado, a EIR e o FREYR atendem o público e o ZION, só o dono.
- **O bot do Early Access** (`ZSwapPanteaoBot`) continua no BIFRÖST com os convites e os pedidos de entrada.

## 7. O que só o dono pode fazer, na ordem

1. Na conta da xAI:
   - criar ou confirmar a equipe e ligar o ZDR (a retenção zero);
   - pôr os US$ 100 de crédito;
   - pôr um limite de gasto no próprio painel da xAI, a segunda rede de segurança.
2. Conferir no painel da xAI se a chave gravada no cofre em 08/12 continua ativa e pegar o identificador da equipe com o
   ZDR. Se for preciso trocar a chave, usar `scripts/provision-xai.py`, no ACER: a chave é digitada escondida, e ninguém
   mais a vê.
3. Escolher até quando vale a aprovação do Grok (a data de `ZION_XAI_APPROVAL_UNTIL`; sugestão: 90 dias).
4. No Telegram:
   - o ZION administrador nos dois grupos;
   - MIMIR, EIR e FREYR como membros com permissão de escrever.
5. O ensaio, com uma pergunta de teste, na janela autorizada.
6. *"pode fazer o deploy"*, com a confirmação da rede.

## 8. Testes e certificação

- **O alcance:**
  - os grupos aprovados e só eles;
  - autor bot, mensagem encaminhada e citação externa recusados;
  - o aviso da comunidade com a versão nova.
- **O gasto:**
  - a resposta guardada (os mesmos temas não chamam o Grok de novo; a base nova invalida; nada pessoal guardado);
  - a cota de 5 e de 2;
  - a faixa de US$ 0,50 e o teto de US$ 2,60;
  - o teto de tokens alinhado;
  - a frase educada no lugar do erro.
- **A base:** o arquivo novo no `MANIFEST.md`, a busca da whitelist achando material e os testes de retrieval.
- **A suíte inteira** e os roteiros de release (`scripts/validate.sh`, `scripts/verify-approved-release.sh`).
- **As quebras:** sem o teto, sem a cota, sem a lista de grupos ou com a resposta guardada carregando um identificador,
  um teste tem de reprovar.

## 9. A publicação

PR na `zion-v1.1-dev`, depois na produção, e o cutover com backup verificado, como no #97. Rollback: `9c234ef`.

A configuração do cutover:
- os grupos aprovados, a data da aprovação e a equipe da xAI;
- `ZION_AI_DAILY_USD_CAP=2.60` e o teto de tokens.

Ligar o Grok (`ZION_XAI_ESCALATION=true`) é o último passo, depois do ensaio.

## 10. Fora deste plano

- O Mistral continua desligado e o Kimi aposentado.
- O ZION da plataforma (`swap-z.com`) usa a xAI pelo repositório da Z-SWAP, com regras próprias.
- As respostas do Grok em outras línguas além do português.
