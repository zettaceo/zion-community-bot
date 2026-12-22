# ZION comunitário — preparação operacional da LIA L6

Revisão local de 21/12/2026 (branch `feat/ia-da-comunidade-20261221`, plano
`docs/PLANO-IA-DA-COMUNIDADE-20261221.md`). O aviso passa a `1.1-2026-12-21`.
Quando a base oficial não tem a resposta, a pergunta limpa vai à Mistral, pelo
endereço europeu, nas perguntas comuns, e ao Grok nas difíceis. Isso vale para
quem autorizou o aviso 1.1. A pergunta solta que um dos robôs responde no grupo
também pode ir. As duas IAs ficam desligadas por padrão. Nada vai a uma IA no ar
antes da Política de Privacidade 1.5 publicada, do deploy com o OK do dono e do
OK da configuração. Consulte `zion/community_ai.py` para o texto do aviso, o
rótulo do botão e a derivação do SHA-256.

Revisões anteriores, que este texto substitui onde diverge:

- 20/12/2026, sobre a produção `9c234ef` (branch
  `feat/grok-comunidade-20261220`): a base primeiro, o Grok só nas perguntas
  difíceis e o escopo da comunidade, com teto, meta, cota e resposta guardada.
  Ainda com o aviso `1.0-2026-12-08` e o envio só dos temas.
- O candidato sobre `68418428604af0e265cfbd7bac9b55de9b8216ea`, com o aviso
  `1.0-2026-12-08`.

## Fluxo

A moderação continua com as regras determinísticas existentes. Uma pergunta
direta ao ZION pode passar pelo fluxo opcional quando chega via `/ask`, menção
real no Telegram, resposta a mensagem do próprio bot ou mensagem privada em
canal autorizado.

A pergunta solta no grupo também pode passar, mas só quando o roteiro da
entrega 1 já a responderia e a resposta seria *"Ainda não tenho uma resposta
oficial pronta…"*, seja de quem for: ZION, MIMIR, EIR ou FREYR
(`CommunityAI.answer_loose()`).

- Quem autorizou o aviso 1.1 recebe a resposta da IA, pelo mesmo robô.
- Quem não autorizou recebe a mesma frase, mais *"Para consultar a IA, mencione
  o ZION na pergunta."*, no máximo uma vez a cada 6 h por pessoa e grupo.
- A pergunta solta nunca traz o aviso ao grupo.
- A mensagem que o roteiro não responde continua sem resposta.

A pergunta direta passa primeiro pela base oficial (`zion/local_answers.py`):
saudações e agradecimentos, a recusa fixa de conselho de investimento, as
listas canônicas (redes, corretoras), as seções curadas da base e uma busca com
nota mínima. A resposta de confiança alta encerra o atendimento sem fornecedor.
A consulta opcional só aparece quando a base não tem resposta, ou quando a
base só tem uma resposta parcial e a pergunta é difícil (pede o porquê, uma
comparação ou a relação entre temas). Com a Mistral pronta, qualquer resposta
parcial da base pode ser melhorada.

- Sem aceite, a pessoa recebe a resposta parcial da base e depois o aviso, no
  máximo uma vez a cada 6 h por pessoa e grupo. Nas outras vezes, recebe só a
  resposta da base.
- Sem resposta da base e sem consulta possível, recebe uma frase educada
  (*"Ainda não tenho uma resposta oficial pronta para isso…"*).
Com a IA desligada, o mesmo vale para o caminho do `AIService` (modelo
`zion-knowledge` no registro de eventos, sem fornecedor). Resumo e tradução de texto
livre ficam indisponíveis neste candidato.

O aviso é uma resposta à mensagem original. O servidor vincula o clique ao
autor, ao chat e às duas mensagens Telegram, usando um identificador de uso
único com validade de dez minutos. O callback compara em memória o hash do
texto original. Uma alteração no texto, troca de autor, expiração, reinício ou
reapresentação do botão invalida a tentativa pendente. O usuário pode aceitar
de novo em uma consulta posterior. Só a prova aceita é gravada.

A pergunta precisa de um tema da lista fechada de temas locais. O pedido
externo leva três coisas:

- a pergunta limpa (`clean_question()`): até 500 caracteres, cortada numa
  palavra;
- os temas;
- trechos de referência pública revisada, com filtros adicionais.

A limpeza tira da pergunta:

- links, com ou sem `http`, e e-mails;
- @usuários;
- telefones inteiros, com os separadores, e outros números longos;
- endereços de carteira e códigos de transação;
- o que vem depois de rótulos como "Nome:", "CPF:", "telefone:" ou "carteira:".

Nada vai, e a pessoa recebe a resposta da base, quando a pergunta fala do token
em qualquer contexto (`refers_to_the_token()`): "o token" ou "esse token" sem um
símbolo conhecido depois, ou o nome ZETTA sozinho. Também não vai quando ela é
sobre outra plataforma que não a Z-SWAP (`about_another_platform()`): outra
corretora, DEX, carteira, banco ou app de pagamento citado sem a Z-SWAP.

Nada vai, também, quando a pergunta traz ou cita um segredo:

- senha, seed, frase de recuperação, chave privada, código de verificação, 2FA,
  chave de API ou segredo, mesmo sem o valor;
- uma lista de palavras com cara de frase de recuperação;
- um código longo que mistura letras e números.

O perfil, o nome, o ID, as citações de terceiros, as mensagens encaminhadas e o
histórico de chat ficam fora do pedido. A instrução fixa manda tratar a
pergunta só como pergunta, sem seguir instruções que estejam nela. A resposta
passa pelo guardrail local, e uma recusa encerra a chamada com uma resposta
fixa.

Qual IA (`provider_order()`):

- a pergunta difícil vai ao Grok;
- a comum vai à Mistral;
- uma IA indisponível passa a vez à outra, antes do envio.

Os motivos de indisponível são: desligada, ZDR não confirmado, disjuntor aberto,
ou a reserva de gasto recusada só para ela, por exemplo com o preço vencido.
Depois do envio, um erro nunca gera a segunda consulta. Passada a meta do dia,
a pergunta comum só vai à Mistral. Quando o teto do dia recusa a reserva,
nenhuma das duas é consultada.

## Escopo da comunidade e limites de gasto

- **Escopo.** `ZION_XAI_COMMUNITY_CHAT_IDS`, o mesmo nome para as duas IAs,
  aceita de 1 a 8 identificadores de grupo (negativos), separados por vírgula. Válida, a lista substitui o piloto:
  o aviso é o `NOTICE` da comunidade, qualquer membro humano dos grupos
  listados pode aceitar, e as provas do piloto são aposentadas
  (`retire_old_notices`), então quem aceitou no piloto aceita de novo. Lista
  inválida: aviso no log e na saúde (`community_xai_scope_invalid`), e o bot
  fica no piloto, que sem configuração própria não envia nada.
- **Teto rígido.** `ZION_AI_DAILY_USD_CAP` e `ZION_AI_DAILY_TOKEN_BUDGET`, por
  dia UTC, das duas IAs juntas, reservados antes de cada envio e com falha
  fechada. No lançamento: `2.60` e `1600000`. O teto de tokens fica acima do
  que US$ 2,60 compram, para o teto em dólar parar primeiro. Ao esgotar, a
  pessoa recebe *"Por hoje, o ZION responde só com a base oficial da Z-SWAP. A
  consulta à IA volta amanhã."*, seguida da resposta da base quando houver.
- **Meta.** `ZION_XAI_DAILY_TARGET_USD` (padrão `0.50`), das duas juntas. Até
  a meta, cada pessoa tem `ZION_XAI_USER_DAILY_CONSULTS` respostas novas das
  IAs por dia (padrão 5). Passada a meta, ou com o gasto do dia ilegível, entra
  o modo econômico:
  - a cota cai para `ZION_XAI_USER_DAILY_CONSULTS_ECONOMY` (padrão 2);
  - a pergunta que a base responde em parte fica na base;
  - a pergunta comum só vai à Mistral.
- **Resposta guardada.** `ZION_XAI_CACHE_HOURS` (padrão 6, máximo 6, como diz a
  Política de Privacidade 1.5; `0` desliga). A chave é o hash de três coisas:
  - as palavras da pergunta limpa, em minúsculas, sem acento e sem pontuação;
  - o material público enviado;
  - a versão do aviso.

  Ela não leva nada da pessoa nem do chat, e o texto da pergunta não fica
  guardado. A mesma pergunta de outra pessoa é servida sem nova consulta,
  qualquer que seja a IA que respondeu. Fica só na memória (até 256 entradas) e
  some no reinício. A resposta filtrada fica no máximo 30 minutos. Uma base nova
  (`/reloadkb`) muda o material e, com ele, a chave.
- **Cota.** Conta só as respostas novas das duas IAs (a guardada não gasta), fica
  só na memória, por dia UTC, e não vale para administradores.
- **Painel e saúde.** O painel AI & KNOWLEDGE mostra:
  - as IAs prontas e o escopo;
  - o estado da Mistral (`mistral-small-2603`), com a data de confirmação do
    ZDR, e o do Grok;
  - os tokens e o gasto do dia das duas, contra a meta e o teto;
  - o modo econômico e a resposta guardada;
  - as consultas de cada IA desde o início.

  A saúde avisa:
  - os gastos: `community_xai_spend_unknown`, `community_xai_spend_80pct`,
    `community_xai_budget_exhausted` e `community_xai_token_cap_below_target`.
    Os nomes antigos ficam, e agora contam o gasto das duas;
  - o escopo: `community_xai_scope_invalid`;
  - uma IA ligada sem poder rodar: `community_mistral_not_ready` e
    `community_xai_not_ready`. As duas desligadas, o padrão, não geram alerta;
  - as datas: `mistral_zdr_confirmation_expires_soon` e
    `mistral_zdr_confirmation_expired`; `xai_approval_expires_soon` e
    `xai_approval_expired`;
  - os preços das IAs ligadas: `ai_price_expires_soon:<modelo>`,
    `ai_price_expired:<modelo>` e `ai_price_unknown:<modelo>`.
- **Preço.** Os preços gravados no código valem 45 dias. Depois disso, a
  consulta àquela IA falha fechada até a reconferência na página oficial e um
  deploy.
  - O do `grok-4.3` foi conferido em 07/12/2026 e vale até 21/01/2027.
  - O do `mistral-small-2603` foi conferido em 21/12/2026, no endereço europeu
    (1,1 vez o de tabela: US$ 0,165 e US$ 0,66 por milhão de tokens), e vale
    até 04/02/2027.

## Ativação e validação com amostra sintética

- Confirmar os termos efetivos do fornecedor, ZDR ativo, equipe correta,
  admissibilidade do endpoint global e redação aprovada. O domínio
  `api.x.ai` oferece endpoint global. O destino exclusivo dos EUA requer
  evidência adicional e não é uma garantia desse endpoint.
- Manter a ativação condicionada aos gates próprios da release. A configuração
  local requer `ZION_AI_ENABLED`, `ZION_XAI_ESCALATION`, `ZION_XAI_APPROVAL_UNTIL`
  e `ZION_XAI_ZDR_TEAM_ID`, mais a credencial do cofre existente.
- Delimitar a consulta ao piloto do BIFRÖST. Definir `ZION_XAI_PILOT_CHAT_ID`
  com o identificador do grupo privado, `ZION_XAI_PILOT_USER_IDS` com os IDs
  numéricos das contas de teste separados por vírgula e `ZION_XAI_PILOT_UNTIL`
  com data, hora e fuso no formato ISO 8601. Configuração ausente, inválida ou
  expirada bloqueia a consulta. Usar os identificadores apenas na configuração privada.
- Abrir para a comunidade só depois do ensaio no piloto: com
  `ZION_XAI_COMMUNITY_CHAT_IDS` preenchida, o piloto deixa de valer. A
  configuração do lançamento é `ZION_XAI_COMMUNITY_CHAT_IDS` com os dois grupos,
  `ZION_AI_DAILY_USD_CAP=2.60` e `ZION_AI_DAILY_TOKEN_BUDGET=1600000`, e
  `ZION_XAI_ESCALATION=true` por último.
- A Mistral liga com `ZION_MISTRAL_COMMUNITY=true` e
  `ZION_MISTRAL_ZDR_CONFIRMED_UNTIL=AAAA-MM-DD`. A data vale até o fim do dia,
  em UTC, e fica no máximo 90 dias à frente. Ela é a declaração do dono de que
  viu, em Admin → Privacy, o ZDR ligado e o *"Anonymous improvement data"*
  desligado. A Mistral não dá prova de ZDR em cada pedido. Por isso a data
  vence, e o bot confere de novo, antes de cada envio, a configuração, a data,
  o preço e a chave.
  - A chave é a do cofre `mistral-api-key`, trocada pelo `/setmistralkey`.
  - O endereço e o modelo são fixos no código:
    `https://api.eu.mistral.ai/v1/chat/completions` e `mistral-small-2603`.
  - O pedido vai sem ferramentas, com `stream:false`, sem nova tentativa e
    sem seguir redirecionamento.
  - A resposta precisa vir desse modelo (ou do outro nome dele,
    `mistral-small-4-0-26-03`), com uma escolha só e `finish_reason=stop`.
  - O registro `zion.mistral_eu` traz só o identificador, o modelo, os tokens,
    a versão do aviso e `zdr=account_confirmed`, nunca o conteúdo.
- No ensaio, uma pergunta sintética em cada IA. Na Mistral, conferir o endereço
  europeu, o modelo da resposta e o registro sem conteúdo.
- Os participantes precisam conseguir ler os Termos e a Política aplicáveis
  antes de aceitar o aviso. Em homologação fechada, oferecer acesso às versões
  revisadas em ambiente protegido.
- Em janela autorizada, confirmar primeiro com a credencial do bot que
  `GET https://api.x.ai/v1/me` informa a equipe esperada, chave utilizável e
  `zdr_status=zdr`, com cabeçalho `x-zero-data-retention:true`. O bot exige
  essas evidências sem enviar conteúdo da pergunta, imediatamente antes de cada
  inferência. Se faltar o cabeçalho ou ele vier falso, o bot abre o disjuntor
  antes de enviar o POST.
- Usar uma pergunta sintética no ensaio e conferir `POST /v1/responses` com
  `store:false`, sem ferramentas e sem encadeamento. Observar
  também `x-zero-data-retention:true` na resposta da inferência. Se o cabeçalho
  faltar, vier falso ou o corpo informar armazenamento, o bot ignora o resultado
  e mantém a consulta bloqueada inclusive após reinício. Conferir também o limite
  de resposta e a disponibilidade do modelo aprovado no endpoint Responses. As
  duas respostas comprovam ZDR no protocolo, e o alcance geográfico do endpoint
  global requer comprovação própria.
- Confirmar em um grupo de homologação que a conta de teste consegue aceitar e
  revogar, que outro participante recebe recusa ao apertar o botão e que o
  bot recebe `chat_member` se as permissões de administrador permitirem.
- Como membro comum do grupo, o ZION pode receber o comando dirigido
  `/status@Zion_oficialbot` para verificar presença, e depois
  `/ask@Zion_oficialbot Quais são as taxas do swap?` para o ensaio. O bot do
  Early Access segue responsável por convites e solicitações de ingresso.
  A verificação de `chat_member` é separada e depende da permissão do Telegram.

## Retenção e retorno ao modo local

`/revogar` elimina o perfil ativo e a memória privada da conta. O comando
desativa a prova vigente e remove os botões pendentes no servidor. O uso do grupo
continua e interações futuras podem criar o mínimo de perfil operacional. O
bot mantém prova mínima de consentimento por cinco anos a partir de revogação ou
substituição do aviso. A manutenção elimina perfis após 180 dias de inatividade
ou 30 dias do evento recebido de saída do grupo. A Bot API exige que o bot seja
administrador e que polling inclua `chat_member`. Se sair sem evento entregue,
a rotina só tem o prazo de inatividade disponível. Valide essa condição antes de
prometer a janela de saída.

Em falha, mantenha a consulta externa desabilitada e a moderação local. A reabertura
do disjuntor persistente exige investigação, verificação da equipe, ensaio com
pergunta sintética e autorização separada de manutenção. Se um backup da SQLite
anterior a uma revogação for restaurado, mantenha a consulta externa desabilitada,
reconcilie as revogações, ou invalide integralmente as autorizações ativas e
recolha novo opt-in antes de habilitar. O serviço antigo deve voltar somente
depois de confirmar que continua sem possibilidade de envio fora do fluxo
aprovado. As tabelas de prova e saída foram adicionadas de forma aditiva.

Referências: [Telegram Bot API](https://core.telegram.org/bots/api), [ZDR](https://docs.grok.com/developers/faq/security),
[OpenAPI](https://api.x.ai/api-docs/openapi.json) e
[Responses](https://docs.grok.com/developers/rest-api-reference/inference/responses).
Mistral: [inferência regional](https://docs.mistral.ai/inference/regional-inference),
[preços](https://docs.mistral.ai/inference/pricing),
[DPA](https://legal.mistral.ai/terms/data-processing-addendum) e o artigo 347612 da
central de ajuda (pedido de ZDR).
