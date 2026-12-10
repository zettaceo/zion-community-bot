# ZION comunitário — preparação operacional da LIA L6

Candidato local sobre `68418428604af0e265cfbd7bac9b55de9b8216ea`. Consulte
`zion/community_ai.py` para o aviso `1.0-2026-12-08`, o rótulo do botão e a
derivação de seu SHA-256.

## Fluxo

A moderação continua com as regras determinísticas existentes. Uma pergunta
direta ao ZION pode passar pelo fluxo opcional quando chega via `/ask`, menção
real no Telegram, resposta a mensagem do próprio bot ou mensagem privada em
canal autorizado. Uma resposta local disponível pode encerrar o atendimento.
Mensagens espontâneas continuam no caminho local. Resumo e tradução de texto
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
