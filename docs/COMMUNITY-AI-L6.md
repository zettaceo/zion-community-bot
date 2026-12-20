# ZION comunitário — preparação operacional da LIA L6

Candidato local sobre `68418428604af0e265cfbd7bac9b55de9b8216ea`. Consulte
`zion/community_ai.py` para o aviso `1.0-2026-12-08`, o rótulo do botão e a
derivação de seu SHA-256.

Revisão local de 20/12/2026 sobre a produção `9c234ef` (branch
`feat/grok-comunidade-20261220`): a base oficial responde primeiro, o Grok fica
para as perguntas difíceis, e um escopo novo abre a consulta à comunidade nos
grupos aprovados, com teto, meta, cota e resposta guardada. O aviso, o botão,
a versão `1.0-2026-12-08` e o envio só de temas não mudam.

## Fluxo

A moderação continua com as regras determinísticas existentes. Uma pergunta
direta ao ZION pode passar pelo fluxo opcional quando chega via `/ask`, menção
real no Telegram, resposta a mensagem do próprio bot ou mensagem privada em
canal autorizado. Mensagens espontâneas continuam no caminho local.

A pergunta direta passa primeiro pela base oficial (`zion/local_answers.py`):
saudações e agradecimentos, a recusa fixa de conselho de investimento, as
listas canônicas (redes, corretoras), as seções curadas da base e uma busca com
nota mínima. A resposta de confiança alta encerra o atendimento sem fornecedor.
A consulta opcional só aparece quando a base não tem resposta, ou quando a
pergunta é difícil (pede o porquê, uma comparação ou a relação entre temas) e
a base só tem uma resposta parcial. Sem aceite, a pessoa recebe a resposta
parcial da base e depois o aviso; sem resposta da base e sem consulta possível,
uma frase educada (*"Ainda não tenho uma resposta oficial pronta para isso…"*).
Com a IA desligada, o mesmo vale para o caminho do `AIService` (modelo
`zion-knowledge` no registro de eventos, sem fornecedor). Resumo e tradução de texto
livre ficam indisponíveis neste candidato.

O aviso é uma resposta à mensagem original. O servidor vincula o clique ao
autor, ao chat e às duas mensagens Telegram, usando um identificador de uso
único com validade de dez minutos. O callback compara em memória o hash do
texto original. Uma alteração no texto, troca de autor, expiração, reinício ou
reapresentação do botão invalida a tentativa pendente. O usuário pode aceitar
de novo em uma consulta posterior. Só a prova aceita é gravada.

A pergunta alimenta uma lista fechada de temas locais. O pedido externo inclui
esses temas e trechos de referência pública revisada com filtros adicionais.
A aplicação mantém o texto original, o perfil, as citações de terceiros e o
histórico de chat fora do pedido. A resposta passa pelo guardrail local e uma
recusa encerra a chamada com uma resposta fixa.

## Escopo da comunidade e limites de gasto

- **Escopo.** `ZION_XAI_COMMUNITY_CHAT_IDS` aceita de 1 a 8 identificadores de
  grupo (negativos), separados por vírgula. Válida, a lista substitui o piloto:
  o aviso é o `NOTICE` da comunidade, qualquer membro humano dos grupos
  listados pode aceitar, e as provas do piloto são aposentadas
  (`retire_old_notices`), então quem aceitou no piloto aceita de novo. Lista
  inválida: aviso no log e na saúde (`community_xai_scope_invalid`), e o bot
  fica no piloto, que sem configuração própria não envia nada.
- **Teto rígido.** `ZION_AI_DAILY_USD_CAP` e `ZION_AI_DAILY_TOKEN_BUDGET`, por
  dia UTC, reservados antes de cada envio e com falha fechada. No lançamento:
  `2.60` e `1600000` (o teto de tokens fica acima do que US$ 2,60 compram, para
  o teto em dólar parar primeiro). Ao esgotar, a pessoa recebe *"Por hoje, o
  ZION responde só com a base oficial da Z-SWAP. A consulta ao Grok volta
  amanhã."*, seguida da resposta da base quando houver.
- **Meta.** `ZION_XAI_DAILY_TARGET_USD` (padrão `0.50`). Até a meta, cada
  pessoa tem `ZION_XAI_USER_DAILY_CONSULTS` respostas novas do Grok por dia
  (padrão 5). Passada a meta, ou com o gasto do dia ilegível, entra o modo
  econômico: a cota cai para `ZION_XAI_USER_DAILY_CONSULTS_ECONOMY` (padrão 2)
  e a pergunta que a base responde em parte fica na base.
- **Resposta guardada.** `ZION_XAI_CACHE_HOURS` (padrão 6, máximo 24, `0`
  desliga). A chave é o hash dos temas, do material público enviado, do modelo
  e da versão do aviso: nada da pessoa, do chat ou do texto da pergunta. Fica só
  na memória (até 256 entradas) e some no reinício. A resposta filtrada fica no
  máximo 30 minutos. Uma base nova (`/reloadkb`) muda o material e, com ele, a
  chave.
- **Cota.** Conta só as respostas novas do Grok (a guardada não gasta), fica só
  na memória, por dia UTC, e não vale para administradores.
- **Painel e saúde.** O painel AI & KNOWLEDGE mostra o escopo, o gasto do dia
  contra a meta e o teto, o modo econômico, a resposta guardada e os contadores
  desde o início. A saúde avisa `community_xai_spend_unknown`,
  `community_xai_spend_80pct`, `community_xai_budget_exhausted`,
  `community_xai_token_cap_below_target` e `community_xai_scope_invalid`, além
  do vencimento do preço (`ai_price_expires_soon:grok-4.3`).
- **Preço.** O preço do `grok-4.3` gravado no código foi conferido em
  07/12/2026 e vale 45 dias, até 21/01/2027. Depois disso a consulta falha
  fechada até a reconferência na página oficial e um deploy.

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
