# PLANO — As regras de cada grupo, no /rules e na pergunta "quais são as regras?"

**Status: 🟢 código pronto e testado (21/12/2026), no branch local `feat/regras-dos-grupos-20261221`, sem push; 🔴 no ar
nada muda até o OK do deploy.** O que foi feito está no §7. O branch sai da `zion-v1.1-dev` `d8a29d3`, que tem a mesma
árvore da produção `11590c7` (`2a1485ac`).

## 1. O pedido

Em 21/12, no chat, o dono pediu: "vamos criar as regras do grupo". A proposta do texto foi mandada às 10:16 UTC.

**Aprovação:** o dono, em 21/12/2026, no chat: "pode usar esse texto, está aprovado".

Lido assim:
- o grupo da Z-SWAP passa a ter regras próprias, com o texto aprovado (§3);
- o BIFRÖST, o grupo do Early Access, continua com as Regras do BIFRÖST publicadas no site, sem mudar nada nelas;
- o /rules e a pergunta "quais são as regras?" mostram as regras do grupo certo, no idioma de quem pergunta (português,
  inglês, espanhol ou chinês);
- nada vai ao ar sem o OK do deploy.

## 2. O que existe hoje (lido no código da produção, `11590c7`)

- **O /rules** mostra o mesmo texto genérico nos dois grupos e no privado ("⚡ Z-SWAP COMMUNITY RULES"): 10 itens em
  português e um resumo em inglês. Ele fala de "regra determinística", "operadores" e "IA" com palavras de técnico.
- **A pergunta "quais são as regras?"** (medido no `d8a29d3`, a mesma árvore da produção):
  - no grupo, sem chamar o bot, ninguém responde;
  - chamando o bot, "quais são as regras?" e "群规是什么？" ficam sem resposta da base, e "what are the rules?" recebe
    um trecho em inglês da política interna da comunidade;
  - "quais são as regras do bifrost?" já recebe o resumo das Regras do BIFRÖST, pela base.
- **Os dois grupos:** o da Z-SWAP (`-1004387103433`) e o BIFRÖST (`-1006097564034`). O número do BIFRÖST estava em
  `EARLY_ACCESS_GROUP_IDS`, no `zion/telegram_app.py`; qualquer outro grupo conta como o da Z-SWAP.
- **As Regras do BIFRÖST** (versão 1.1, de 13/12/2026) são texto jurídico do site, com hash, em
  `src/lib/legal/textos/regras-do-bifrost.ts` do outro repositório. A base do bot tem o resumo delas em
  `knowledge/whitelist-bifrost.md` e as traduções em `knowledge/i18n/`.
- **A moderação** é a mesma nos dois grupos: apaga link não autorizado, silencia no flood (por 1, 5, 15 e 60 minutos,
  subindo a cada repetição, pelo padrão do código) e remove nos casos graves.

## 3. O texto aprovado

O texto vai no bot palavra por palavra. O negrito da proposta sai, porque o bot manda texto puro ao Telegram. O hash
SHA-256 do texto abaixo é `8129f02a5e587146a713946b7e1c239f4c22ed56d8385e87d882ad56fcc7735e`, e um teste confere.

```text
Regras do grupo da Z-SWAP

Aqui você pode tirar dúvidas, dar sugestões e fazer críticas, sempre com respeito. Os assuntos do grupo são a Z-SWAP e o ecossistema ZETTA WORLD.

🔐 Segurança
1. Ninguém da equipe pede frase de recuperação, chave privada, senha ou código de verificação. Quem pedir é golpista: não responda e avise a moderação.
2. A equipe não chama ninguém no privado para oferecer suporte, investimento ou venda. Desconfie de quem fizer isso, mesmo com nome e foto parecidos com os da equipe.
3. Nunca publique frase de recuperação, chave privada ou dados pessoais, seus ou de outra pessoa. Se acontecer por engano, a mensagem será apagada.
4. Não publique links encurtados, de "airdrop", de conexão de carteira ou de sites desconhecidos. A moderação pode apagar qualquer link.

🤝 Convivência
5. Respeito sempre: sem ofensas, assédio, discriminação ou ameaças.
6. Sem spam, flood, correntes ou propaganda de outros projetos.
7. Sem conteúdo adulto, violento ou ilegal.
8. Sem promessas de lucro, venda de "sinais" ou pedidos de dinheiro.

ℹ️ O que o grupo não é
9. Não é recomendação de investimento nem oferta de venda.
10. Não é canal formal de suporte. Para suporte, escreva para suporte@swap-z.com; para os seus dados, para privacidade@swap-z.com.

⚖️ Moderação
11. A moderação é feita pela equipe, com a ajuda de ferramentas automáticas. Em regra, primeiro vem um aviso ou um silêncio temporário. Em casos graves, como golpe, roubo de senhas ou chaves ou ameaça, a pessoa é removida na hora.
12. A inteligência artificial não pune ninguém sozinha, e as regras valem para todos, inclusive para a equipe.
13. Se você acha que houve erro, peça revisão em suporte@swap-z.com.

As regras podem mudar, e a versão em vigor fica sempre no /rules. O que você escreve aqui fica visível para todos os membros e para o Telegram (Política de Privacidade: swap-z.com/privacidade).
```

As versões em inglês, espanhol e chinês seguem o português, com a mesma forma: as mesmas 13 regras, as mesmas seções
e os mesmos e-mails, links e /rules. Onde a regra é a mesma das Regras do BIFRÖST (a 1, o começo da 2, a 5 e a 11),
a tradução usa as palavras que a base já usa.

## 4. O que muda

### 4.1 Os textos (`zion/regras.py`, arquivo novo)

- **Grupo da Z-SWAP:** o texto aprovado e as 3 traduções.
- **BIFRÖST:** o título e o resumo da base, palavra por palavra, nos 4 idiomas. O resumo já diz onde está o texto
  completo (swap-z.com/regras-do-bifrost). Nada nas Regras do BIFRÖST do site muda.
- **Privado:** uma linha diz que são as regras do grupo da Z-SWAP, depois vem o texto do grupo e, no fim, onde estão as
  Regras do BIFRÖST. A linha de abertura existe porque o "aqui" do texto do grupo não serve sozinho no privado. Essa
  linha e a do BIFRÖST são do bot, não do texto aprovado; o dono não decidiu nada sobre o privado, e esta é a escolha
  mais simples.
- **O número do BIFRÖST** passa a morar só no `zion/regras.py`; o `telegram_app.py` usa o mesmo.

### 4.2 Onde o bot mostra as regras

- **O /rules e o /regras** (o mesmo comando): as regras do grupo onde foi mandado. O idioma é o do app do Telegram de
  quem mandou; sem idioma no app, português. `/rules en`, `/rules es`, `/rules zh` e `/rules pt` escolhem o idioma, para
  o dono fixar uma mensagem em cada idioma, se quiser.
- **A pergunta no grupo, chamando o bot ou não:** "quais são as regras?" recebe as regras do grupo. É o mesmo caminho
  da resposta a "que grupo é esse?", que já responde sem chamarem o bot.
- **A pergunta no privado do ZION:** o texto do privado.
- **O /ask e a pergunta direta ao ZION** (`respond()`): as regras saem da resposta local, com confiança alta, e nunca
  chegam ao Grok.
- **O privado dos outros agentes e o `AIService.answer`:** as regras saem antes de qualquer consulta a modelo, e o
  evento fica registrado como `group_rules`, sem chamar provedor.

### 4.3 Qual grupo e qual idioma

- **O grupo:** o do chat. Se a pergunta diz o grupo ("regras do bifrost", "regras do grupo da Z-SWAP"), vale o que ela
  diz. No privado, "regras do grupo da Z-SWAP" recebe o texto do privado.
- **O idioma:** as palavras da pergunta decidem quando só um idioma as explica ("regras" é português, "rules" é inglês).
  Quando servem a dois idiomas ("normas?"), decide o idioma que o bot já usa para aquele membro.

### 4.4 Precisão: quando conta como pergunta das regras

- Só conta quando todas as palavras da mensagem são de pedir as regras: a palavra "regras" (ou "normas", "rules",
  "reglas", "规则", "群规"), palavras de pergunta, de pedido, de cortesia e as que dizem o grupo.
- Conta: "quais são as regras?", "tem regras aqui?", "onde estão as regras do grupo?", "ZION, me manda as regras",
  "what are the rules?", "¿cuáles son las reglas del grupo?", "群规是什么？", "这个群有什么规则？".
- Não conta, e segue o caminho de hoje: "quais são as regras da whitelist?", "regras de negócio", "as regras do
  trading", "quais as regras do token?", "regras para entrar no bifrost", "leia as regras", "eu li as regras",
  "regras da conta", "交易规则是什么", "白名单的规则是什么？", e o comando "/rules" escrito sozinho, que é do comando.

## 5. O que não muda

- As Regras do BIFRÖST do site e todo texto jurídico (Termos, Política, aviso do Grok).
- A moderação: o bot apaga, silencia e remove como hoje. O texto aprovado promete só o que já existe.
- Nenhuma IA nas regras: os textos são fixos e nada vai ao Grok.
- A base de conhecimento (`knowledge/`) não muda.

## 6. Testes e quebras

- `tests/test_regras_dos_grupos.py`:
  - o texto em português é o aprovado (hash);
  - as 4 versões têm a mesma forma, os mesmos e-mails, links e /rules, e são lidas no idioma certo;
  - o texto do BIFRÖST é o da base, palavra por palavra, nos 4 idiomas;
  - cada texto cabe numa mensagem e passa pelo limpador de resposta sem mudar;
  - o grupo de cada chat; o /rules e o /regras em cada grupo e idioma;
  - as perguntas que contam e as que não contam;
  - os caminhos: a ajuda do grupo, a resposta local, o `respond()` sem Grok, o `AIService.answer` sem provedor, o
    grupo de verdade (com mensagem do Telegram) e o privado do ZION.
- **Quebras deliberadas:** cada uma tem de ser pega por um teste (§7).
- **`validate.sh`** no commit exato, com a árvore limpa.

## 7. O que foi feito

Em 21/12/2026, no branch local `feat/regras-dos-grupos-20261221`, sem push.

- **O commit do código:** `d2eb419`, com a árvore `744bcb12`. Ele traz o `zion/regras.py`, as ligações do §4.2, os
  testes, este plano e a linha do /regras no README.
- **`validate.sh` no `d2eb419`,** com a árvore limpa: OK. Foram 1.302 testes (eram 1.267, e 35 são novos), e a
  varredura de segredos deu OK.
- **As quebras deliberadas:** 24 de 24 pegas pelos testes. Entre elas: uma letra trocada no texto aprovado, um e-mail
  trocado no espanhol, o /rules some do chinês, o resumo do BIFRÖST diferente da base, o BIFRÖST tratado como o grupo
  da Z-SWAP, qualquer frase com "regras" virando pedido, o /regras fora dos comandos e cada caminho do §4.2 sem as
  regras. Com tudo restaurado, os 219 testes das suítes vizinhas passam.
- **Antes e depois, sem rede e sem modelo:** 242 perguntas, comparando a árvore da produção (`d8a29d3`, igual à do
  `11590c7`) com a entrega. São as 132 da entrega do idioma, as 150 da regressão em inglês, espanhol e chinês e as
  listas dos testes novos, sem repetidas.
  - 206 respostas ficaram iguais;
  - 36 mudaram, todas para os textos das regras;
  - nenhuma mudou em outra coisa, e nenhuma pergunta das regras ficou sem as regras.
- **As Regras do BIFRÖST:** antes, a pergunta "quais são as regras do bifrost?" só tinha resposta chamando o bot.
  Agora também tem sem chamar e no privado, com o mesmo resumo e o título.

## 8. A publicação

- **O caminho:** PR para a `zion-v1.1-dev`, PR para a `zion-v1` e depois step8a, preflight, verificação e troca, como em
  21/12. Tudo isso só depois do "pode fazer o deploy", com a confirmação da rede.
- **Volta atrás:** sem mudança de banco; volta para o `11590c7`.
- **Depois do deploy:** o dono pode mandar /rules em cada grupo e fixar a resposta do bot.
- **Os documentos da Z-SWAP** registram a entrega depois, com OK próprio para publicar.
