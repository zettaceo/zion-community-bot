# PLANO — A IA quando a base não souber: a Mistral (Europa) e o Grok (EUA), com o aviso 1.1

**Status: 🟡 pronto em commits locais (21/12/2026): o código no `2084c6a` e este registro, só docs, no branch
`feat/ia-da-comunidade-20261221`, sobre o `5dfc9a1` da entrega 1 (`docs/PLANO-BASE-PRIMEIRO-NOS-GRUPOS-20261221.md`),
sem push. Os resultados estão no §9. 🔴 Nada vai a uma IA no ar** antes de quatro coisas,
nesta ordem: a Política de Privacidade 1.5 publicada no site, o deploy deste código com o OK do dono, os passos do
dono na xAI e na Mistral (§8) e o OK da configuração.

## 1. O pedido

O dono, em 21/12/2026:

- *"beleza ja que vamos mudar o aviso, deixa mistral e grok trabalhando juntos e monta as respostas sem custos, porem o
  bot tem que entender a hora de mandar para IA quando ele não souber uma resposta"*. As respostas sem custo são a
  entrega 1 (a base primeiro). Esta é a entrega 2: a IA só quando a base não souber.
- *"mano vamos ligar o grok vamos religar o mistral pode fazer a politica versão 1.5 seguindo a mesma postura que vem
  sendo adotada"*. A mesma postura: o texto descreve o código, cada mudança tem versão nova e é publicada antes de
  entrar em uso, e nada vai a uma IA sem a autorização da pessoa.

## 2. O que existe hoje (no código, `5dfc9a1`)

- **Grok:** vai só o tema da pergunta (um catálogo de 12 assuntos), não o texto. É usado só nas perguntas diretas ao
  ZION (menção, `/ask` ou resposta ao bot), nos grupos aprovados, depois da autorização do aviso `1.0-2026-12-08`. O
  ZDR é conferido antes de cada envio (`GET /v1/me` e o cabeçalho `x-zero-data-retention`), e a ausência dele abre o
  disjuntor. Só perguntas em português, nunca sobre o token. Teto de US$ 2,60 por dia, meta de US$ 0,50, cota de 5
  consultas por pessoa (2 depois da meta), resposta guardada 6 h. **Desligado em produção** (nenhuma `ZION_XAI_*`).
- **Mistral:** o cliente existe (`zion/mistral.py`), do caminho antigo do `AIService`, que roda com `ai_enabled=False`
  desde o `f7c2965` (10/12). Ele usa `api.mistral.ai`, o endereço global. Nenhum caminho com autorização.
- **A Política 1.4 publicada** (4.8 e 8.3): as mensagens espontâneas não vão a provedores de IA; nas consultas vai só o
  tema; só a xAI, com ZDR.

## 3. Os fatos da Mistral (páginas oficiais, lidas em 21/12/2026)

| Fato | Fonte |
|---|---|
| `api.mistral.ai` é o endereço **global**: a Mistral não se compromete com o lugar do processamento. `api.eu.mistral.ai` usa centros de dados na União Europeia e em países da EFTA; `api.us.mistral.ai`, nos EUA. O regional custa 1,1 vez o preço de tabela | docs.mistral.ai/inference/regional-inference |
| ZDR (retenção zero) só por pedido, aprovado ou não a critério da Mistral, só no plano pago por uso. Cobre `/v1/chat/completions` nos modelos GA (não os Labs nem os Public Preview). Não há prova pela API (nenhum cabeçalho): aparece no painel, em Admin → Privacy | docs.mistral.ai (Zero Data Retention); help.mistral.ai, artigo 347612 |
| Treino: a Mistral só treina com dados de quem não desligou; o botão é *"Anonymous improvement data"*, em Admin → Privacy | legal.mistral.ai (Commercial Terms, 4.2); help.mistral.ai, artigos 323757 e 455207 |
| No DPA (em vigor desde 27/07/2026), a Mistral é **operadora**. Ela vira controladora só para treino (se não foi desligado) e para o monitoramento de abuso, que não acontece com o ZDR ligado (2.1 e 2.3) | legal.mistral.ai/terms/data-processing-addendum |
| Prazo de guarda sem ZDR: **não informado** em dias | as mesmas páginas |
| Suboperadores: Microsoft (Suécia, Noruega), Google (Países Baixos, Bélgica; EUA só para o endereço dos EUA), Mistral Compute (França), CoreWeave (EEE) | trust.mistral.ai |
| Modelo: `mistral-small-2603` (Mistral Small 4, GA, sem data de aposentadoria). US$ 0,15 por milhão de tokens de entrada e US$ 0,60 de saída; no endereço europeu, 0,165 e 0,66. Outros nomes do mesmo modelo: `mistral-small-4-0-26-03` e `mistral-small-latest` | docs.mistral.ai/models/mistral-small-4-0-26-03; docs.mistral.ai/inference/pricing |

**Consequência:** o bot só usa `api.eu.mistral.ai` na comunidade, e só depois que o dono conferir no painel da Mistral
que o ZDR está ligado e o treino desligado (a data de confirmação, §4.5). Sem isso, nada vai para a Mistral.

## 4. O desenho

### 4.1 Quando a pergunta vai a uma IA

| Situação | Hoje (`5dfc9a1`) | Com esta entrega |
|---|---|---|
| A base tem a resposta (alta confiança) | responde pela base | igual: responde pela base, sem custo |
| Pergunta direta ao ZION, a base não sabe, a pessoa autorizou o aviso 1.1 | Grok com o tema | Mistral ou Grok com a pergunta limpa (§4.2 e §4.3) |
| Pergunta direta, a pessoa não autorizou | a melhor resposta da base (ou "ainda não tenho resposta") e o aviso com o botão | igual, com o aviso 1.1, no máximo uma vez a cada 6 h por pessoa em cada grupo; nas outras vezes, só a resposta da base |
| Pergunta solta no grupo que um dos robôs responde (ZION, MIMIR, EIR ou FREYR), a base não sabe, a pessoa autorizou | "ainda não tenho resposta" | Mistral ou Grok com a pergunta limpa; a resposta sai pelo mesmo robô |
| Pergunta solta, a pessoa não autorizou | "ainda não tenho resposta" | igual; em português, com a IA ligada, mais uma frase, no máximo uma vez a cada 6 h por pessoa em cada grupo: *"Para consultar a IA, mencione o ZION na pergunta."* A pergunta solta nunca traz o aviso ao grupo |

**Nunca vão a uma IA:** a mensagem que não é pergunta ao bot (o grupo continua decidindo isso como na entrega 1); a
resposta a outro membro; a mensagem encaminhada ou citada; a pergunta em outro idioma (o aviso existe só em português);
a pergunta sem um tema reconhecido da Z-SWAP; o privado; e o grupo fora da lista aprovada. Também nunca vão:

- a pergunta que fala do token, em qualquer contexto. Isso inclui "o token" ou "esse token" sem um símbolo conhecido
  depois, como USDC, e o nome ZETTA sozinho (Zetta World não conta). É mais estrito que a resposta fixa do token;
- a pergunta sobre outra plataforma (outra corretora, DEX, carteira, banco ou app de pagamento) que não cita a
  Z-SWAP: "como faço swap na phantom?" não vai, e "a z-swap aceita phantom?" pode ir;
- a pergunta que traz ou cita um segredo, mesmo sem o valor: basta falar de senha, seed, semente, frase de recuperação,
  chave privada, código de verificação, 2FA, chave de API ou segredo. Também vale para uma lista de palavras que pareça
  uma frase de recuperação e para um código longo que misture letras e números.

Nesses casos vai a resposta da base, como hoje.

### 4.2 Qual IA

- **Pergunta comum** → a Mistral (Europa). Se a Mistral estiver indisponível e o dia estiver abaixo da meta de US$ 0,50,
  vai ao Grok.
- **Pergunta difícil** (a mesma régua de hoje, `question_is_complex`: porquê, comparação, três assuntos ou mais) → o
  Grok. Se o Grok estiver indisponível, vai à Mistral.
- **Depois da meta do dia:** igual a hoje, só vai a uma IA o que a base não sabe de jeito nenhum; a pergunta comum só
  vai à Mistral.
- A troca de uma IA para a outra só acontece **antes** do envio. Os motivos são: desligada, ZDR não confirmado,
  disjuntor aberto, ou a reserva de gasto recusada só para ela, por exemplo com o preço vencido. Depois de um envio,
  nunca há uma segunda consulta: um erro não paga duas vezes.
- O teto do dia vale para as duas juntas: quando ele recusa a reserva, nenhuma das duas é consultada, e a pessoa recebe
  a frase do limite do dia com a resposta da base.
- A cota da pessoa só conta quando uma IA aceita a pergunta. Se nenhuma reserva passar, a consulta volta para a cota.

### 4.3 O que vai e o que volta

- **Vai:**
  - um texto de instrução fixo;
  - a pergunta limpa: até 500 caracteres, cortada numa palavra, sem links (com ou sem `http`), e-mails, telefones
    (inteiros, com os separadores) e outros números longos, @usuários, endereços de carteira e códigos de transação.
    O que vem depois de um rótulo como "Nome:", "CPF:", "telefone:" ou "carteira:" também sai. Se a pergunta trouxer
    ou citar um segredo (§4.1), nada vai;
  - os trechos públicos da base oficial achados pela busca local (gratuita).
- **Não vai:** o nome, o ID, o perfil, o histórico do grupo, as mensagens encaminhadas ou citadas e as respostas
  anteriores do bot.
- **Volta:** a resposta passa pela mesma conferência de hoje (`validate_public_response`). Se for barrada, vai a
  resposta da base ou o aviso de revisão, como hoje.
- **Fica no servidor:** só os registros técnicos (data, provedor, modelo, tokens, versão do aviso), sem a pergunta e sem a
  resposta. A resposta guardada para reaproveitar fica só na memória, por até 6 h, sem quem perguntou. O código não
  deixa passar de 6 h: a configuração pode encurtar, nunca alongar (a Política 1.5 diz "até 6 horas"). A contagem da
  cota por pessoa também fica só na memória e recomeça a cada dia (UTC).

### 4.4 O aviso 1.1 (texto exato; o português é o que vale)

> Consulta opcional à IA
>
> A pessoa física identificada nos Termos da Z-SWAP é responsável pelo tratamento. Quando a base oficial não tiver a
> resposta pronta para uma pergunta sua sobre a Z-SWAP, o ZION pode consultar uma IA. Isso vale para as perguntas que
> você fizer a ele e para as que a equipe de robôs da Z-SWAP (ZION, MIMIR, EIR e FREYR) responder nos grupos oficiais.
> Ao aceitar, você autoriza o envio do texto dessas perguntas, sem links, e-mails, telefones e outros números longos,
> @usuários, endereços de carteira e códigos de transação, junto com trechos públicos da base oficial. Seu nome, seu
> ID, seu perfil e o histórico do grupo não são enviados. As perguntas comuns vão à Mistral AI, empresa francesa, por
> servidores na União Europeia e em países da EFTA. As mais difíceis vão à SpaceX Super Intelligence (xAI, modelos
> Grok), fornecedora nos Estados Unidos, pelo endpoint global. Quando uma delas estiver indisponível, a pergunta pode
> ir à outra. As duas processam a pergunta sob Zero Data Retention, sem manter o conteúdo após a resposta. Não
> escreva dados pessoais, dados de outras pessoas nem senhas na pergunta. Esse envio é opcional, e sua participação
> no grupo independe dele. A autorização vale para esta versão do aviso, até você revogá-la com /revogar. Canal:
> privacidade@swap-z.com.
>
> Termos: https://swap-z.com/termos
> Política de Privacidade: https://swap-z.com/privacidade

- Botão: **"Enviar minhas perguntas à Europa e aos EUA"**.
- Versão `1.1-2026-12-21`. O hash é o SHA-256 do aviso e do botão, como na 1.0:
  `a526f6188ddcc694b25efb0511317137be64dae74d0b0828b933b1f0631445f2`. Um teste confere que o texto deste plano é
  igual ao do código, letra por letra. A prova guardada é a mesma de hoje: o ID, a data, a versão e o hash, por 5 anos,
  sem a pergunta.
- O aviso cita os quatro robôs porque a pergunta solta pode ser respondida por qualquer um deles (§4.1).
- Quem aceitou a 1.0 precisa aceitar de novo. Hoje ninguém aceitou: o Grok nunca foi ligado.

### 4.5 As travas da Mistral

- **Ligar:** `ZION_MISTRAL_COMMUNITY=true` e `ZION_MISTRAL_ZDR_CONFIRMED_UNTIL=AAAA-MM-DD`. A data é a declaração do dono
  de que viu no painel da Mistral o ZDR ligado e o treino desligado. Ela vale até o fim desse dia (UTC), no máximo 90
  dias à frente. Sem as duas, com a data vencida ou longe demais, a Mistral fica desligada.
- **Endereço fixo no código:** `https://api.eu.mistral.ai/v1/chat/completions`. **Modelo fixo:** `mistral-small-2603`.
  O modelo que responde precisa ser esse (ou o outro nome dele, `mistral-small-4-0-26-03`).
- Sem ferramentas, sem nova tentativa, entrada limitada, resposta de até 1 MiB.
- **Preço:** conferido em 21/12/2026 no endereço europeu (0,165 e 0,66 por milhão). Depois de 45 dias sem nova
  conferência, a consulta para (falha fechada), como no Grok.
- **Chave:** o mesmo cofre de hoje (`mistral-api-key`, de 23/09), trocada pelo `/setmistralkey` no privado do ZION.
- Saúde: o painel diz se a Mistral está ligada e, se não estiver, o motivo. Ele avisa 14 dias antes da data de
  confirmação e do preço vencerem (§4.7).

### 4.6 O custo

O teto (US$ 2,60 por dia), a meta (US$ 0,50), a cota por pessoa (5, ou 2 depois da meta) e a resposta guardada (6 h)
valem para as duas IAs juntas. A conta de uma consulta típica (2.000 tokens de entrada e 300 de saída):

| IA | Custo por consulta | Consultas na meta de US$ 0,50 |
|---|---|---|
| Mistral (Europa) | cerca de US$ 0,0005 | cerca de 1.000 |
| Grok | cerca de US$ 0,0033 | cerca de 150 |

A reserva conta uma margem de segurança sobre esses valores e devolve a sobra quando a resposta chega, como hoje no
Grok. O preço da Mistral gravado no código é o do endereço europeu, 1,1 vez o de tabela.

### 4.7 A saúde e o painel

- O painel AI & KNOWLEDGE mostra:
  - as IAs prontas;
  - o estado da Mistral, com a data de confirmação;
  - o estado do Grok;
  - os tokens e o gasto do dia das duas;
  - as consultas de cada uma desde o início.
- Os alertas só existem para o que o dono ligou:
  - `community_mistral_not_ready`: a Mistral ligada e sem poder rodar;
  - `community_xai_not_ready`: o Grok ligado e sem poder rodar;
  - `mistral_zdr_confirmation_expires_soon` e `mistral_zdr_confirmation_expired`;
  - `xai_approval_expires_soon` e `xai_approval_expired`;
  - `ai_price_expires_soon:<modelo>`, `ai_price_expired:<modelo>` e `ai_price_unknown:<modelo>`.
- As duas desligadas, o padrão, não geram alerta.
- Os alertas de gasto mantêm o nome antigo, como `community_xai_spend_80pct` e `community_xai_budget_exhausted`, e agora
  contam o gasto das duas juntas.

## 5. O que não muda

A moderação do Guardian, as respostas da base, as regras de cada grupo, a resposta fixa do token, os quatro idiomas
das respostas da base, o privado, as travas de ZDR do Grok, os tetos e a revogação (`/revogar`).

## 6. Os arquivos

- `zion/providers.py`: o `MistralEuCompletionProvider`. O endereço e o modelo são fixos, sem ferramentas e sem nova
  tentativa. O registro guarda só o id da requisição, o modelo, os tokens, a versão do aviso e as marcas do ZDR.
- `zion/community_ai.py`:
  - o aviso 1.1;
  - a pergunta limpa (`clean_question`) e a escolha da IA (`provider_order`);
  - a cota devolvida quando nenhuma IA aceita;
  - a resposta guardada até 6 h, com o teto no código;
  - a pergunta solta de quem autorizou.
- `zion/local_answers.py`: `refers_to_the_token` e `about_another_platform`, duas regras do que nunca vai (§4.1).
- `zion/escalation.py`:
  - o estado do Grok sem depender do `MISTRAL_MODEL`;
  - o estado da Mistral da comunidade (`mistral_community_status`);
  - o orçamento das duas juntas (`build_community_cost_budget`).
- `zion/evaluation_budget.py`: o preço conferido do `mistral-small-2603` no endereço europeu.
- `zion/config.py`: as duas variáveis da Mistral e o teto de 6 h da resposta guardada.
- `zion/telegram_app.py`: a montagem, a pergunta solta, o painel e os alertas no ciclo operacional.
- `.env.example`: as variáveis novas, desligadas.
- Testes:
  - `tests/test_ia_da_comunidade.py`, novo, com 48 testes;
  - ajustes em `tests/test_community_ai.py`, `tests/test_control_center.py` e `tests/test_idioma_e_base.py`.
- `docs/COMMUNITY-AI-L6.md`: o aviso 1.1 e a Mistral.

## 7. A Política 1.5 (no site; o texto exato fica no plano do site)

- 1.6: a autorização é para "consultar IA", não só o Grok.
- 4.8: sem autorização, nenhuma mensagem vai a uma IA; a consulta vale para as perguntas diretas e para as que o bot
  responde no grupo; vai o texto limpo; a Mistral (Europa) nas comuns e o Grok (EUA) nas difíceis; o ZDR das duas; os
  registros técnicos "da consulta à IA"; a base legal (consentimento) para as duas.
- 7.1: a Mistral também nas consultas do ZION da comunidade, pelo endereço europeu.
- 8.2: o consentimento cobre o envio às duas.
- 8.3: o ZION da comunidade responde primeiro pela base e só consulta a Mistral e a xAI nas perguntas autorizadas.

## 8. O que só o dono pode fazer, na ordem

1. **xAI:**
   - a equipe com o ZDR;
   - os US$ 100 de crédito;
   - o limite de gasto no painel;
   - conferir a chave de 08/12, ou trocá-la com `scripts/provision-xai.py`;
   - o identificador da equipe;
   - a data da aprovação (sugestão: 90 dias).
2. **Mistral:**
   - a conta no plano pago por uso, com um limite de gasto;
   - o pedido de ZDR (artigo 347612 da central de ajuda);
   - depois de aprovado, em Admin → Privacy: ver o ZDR ligado e desligar *"Anonymous improvement data"*;
   - conferir se a chave do cofre (23/09) é dessa conta, ou mandar uma nova com `/setmistralkey` no privado do ZION;
   - me dizer a data da conferência.
3. **Telegram:** o ZION administrador nos dois grupos; MIMIR, EIR e FREYR como membros que escrevem.
4. **O ensaio,** com uma pergunta de teste em cada IA.
5. **"pode fazer o deploy"**, com a confirmação da rede, e o OK da configuração.

## 9. Testes e certificação

- Testes:
  - o provedor: endereço europeu, modelo, conferência do modelo, sem ferramentas, limites, trava do ZDR e da autorização;
  - a limpeza da pergunta;
  - a escolha da IA: comum, difícil, indisponível, depois da meta;
  - a pergunta solta de quem autorizou;
  - os casos que nunca vão;
  - o aviso, a versão e o hash;
  - o painel.
- Quebras de propósito em cada trava.
- Os 568 casos e os 72 de silêncio da entrega 1, que não podem mudar com a IA desligada.
- `validate.sh` numa cópia limpa do commit.

**Resultados (21/12/2026):**

- **A suíte inteira:** 1.368 testes OK. A entrega 1 tinha 1.320.
- **`validate.sh` no `2084c6a`,** numa cópia limpa do commit: exit 0, 1.368 testes, `ZION VALIDATION: OK`.
- **As quebras de propósito:** 63, cada uma numa trava, em 7 arquivos do código.
  - Na primeira rodada, 55 de 60 reprovaram. As 5 que passavam ganharam testes, e na segunda rodada as 5 reprovaram:
    - a confirmação da Mistral valendo no último segundo do dia seguinte;
    - o corte da pergunta no meio da palavra;
    - a Mistral montada sempre pronta;
    - os alertas da consulta fora do ciclo;
    - a Mistral ligada por padrão.
  - Depois disso, o aviso passou a dizer que uma IA cobre a outra nos dois sentidos, e a resposta guardada ganhou o
    teto de 6 h no código. Entraram 3 quebras novas, e a do aviso com uma letra trocada foi refeita com o texto novo:
    4 de 4.
  - Na rodada final, com todas, 63 de 63. A árvore ficou igual antes e depois.
- **Com a IA desligada, como vai ao ar:** os 568 casos e os 72 de silêncio da entrega 1, nos dois grupos, saíram
  iguais aos da entrega 1, byte a byte, nos dois roteiros.
- **Com as duas IAs ligadas, numa simulação** (servidores falsos, chaves sintéticas, nada sai da máquina). Cada
  pergunta rodou 4 vezes: solta e direta, de quem autorizou e de quem não autorizou.
  - Nos 568 casos (2.272 rodadas), 2 envios, os dois à Mistral pelo endereço europeu: *"quais são as regras da
    whitelist?"*, direta, de quem autorizou, nos dois grupos.
  - Nos 72 de silêncio (288 rodadas), a primeira simulação mostrou 18 envios de 7 perguntas. Seis falavam de outra
    plataforma ou do token, como *"como faço swap na phantom?"* e *"quando o token lista?"*. Daí as duas regras do §4.1.
    Depois delas, 2 envios: *"quando posso usar meu cartão?"*, direta, de quem autorizou, nos dois grupos.
  - Nenhum envio ao Grok (nenhuma pergunta difícil sem resposta na base), nenhum de quem não autorizou e nenhum com
    link, @usuário ou número de 5 dígitos ou mais.
  - A segunda e a terceira simulação saíram iguais.
- **Observado, para depois:**
  - *"quais são as regras da whitelist?"* não cai nas regras fixas do grupo. Com a IA desligada, recebe a resposta da
    base, como na entrega 1;
  - *"quando o token lista?"* recebe a resposta de que a base não sabe, não a resposta fixa do token. Com a IA ligada,
    também não vai à IA.

## 10. A publicação

Na ordem:

1. A entrega 1 (base primeiro), com o OK próprio.
2. A Política 1.5 no site.
3. Esta entrega, com a IA ainda desligada pela configuração.
4. Os passos do dono (§8).
5. O OK da configuração: a IA liga.

Rollback: o commit anterior em produção, e a IA desliga só com a configuração.
