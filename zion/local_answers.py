"""Free, deterministic answers from the approved public knowledge.

The community runtime has no general model: Mistral is off in code and the
optional Grok consultation needs consent and money. Before 2026-12-20 a direct
question got "A consulta ao Grok está indisponível" and a spontaneous one got
"Ainda não consigo responder por IA" for 23 of 25 common community questions
(measured offline on the production code 9c234ef). This module answers the
common ones from the reviewed sections themselves, so the paid consultation is
left for the questions the base cannot settle (CommunityAI.respond).

Nothing here touches the network, stores a question or writes a fact of its
own: every reply is an approved knowledge section, or a host-owned composer
over one, and it passes validate_public_response against that same section
before it is offered. A miss returns None; the caller decides what to say.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .agents import AgentId
from .response_guard import public_fallback_for, public_fee_overview_reply, validate_public_response

HIGH = 'high'
MEDIUM = 'medium'

# A curated section asked for by name is high confidence. Lexical retrieval
# needs a subject shared with the section heading and a score this high before
# it may answer at all, and the strong score before it counts as high
# (calibrated on the 2026-12-20 question set, tests/test_local_answers.py).
RETRIEVAL_MIN_SCORE = 1.6
RETRIEVAL_STRONG_SCORE = 5.0
MAX_REPLY_CHARS = 900

# Intents that name a whole subject. Asked inside a why/comparison, the
# section is only a partial answer, so it drops to medium (see respond()).
BROAD_INTENTS = frozenset({
    'whitelist_what', 'bifrost_what', 'zion_what', 'zswap_what', 'custody', 'safety',
    'official_channels', 'founder_pass', 'plans', 'bancada', 'launch_when',
})


@dataclass(frozen=True, slots=True)
class LocalAnswer:
    text: str
    confidence: str
    source: str
    headings: tuple[str, ...] = ()


def fold(text: str) -> str:
    folded = ''.join(
        character for character in unicodedata.normalize('NFKD', (text or '').casefold())
        if not unicodedata.combining(character)
    )
    return re.sub(r'\s+', ' ', folded).strip()


_LEAD = re.compile(r'^(?:/\w+(?:@\w+)?\s+|@\w+[\s,:;-]*|z[\s-]?ion\b[\s,:;-]*)+')
_GREETING = {'oi', 'ola', 'e ai', 'salve', 'hello', 'hi', 'hey', 'opa'}
_DAYTIME = {'bom dia', 'boa tarde', 'boa noite'}
_THANKS = {'obrigado', 'obrigada', 'valeu', 'agradecido', 'agradecida', 'thanks', 'thank you',
           'muito obrigado', 'muito obrigada', 'valeu demais', 'tmj'}


def _plain(question: str) -> str:
    return re.sub(r'[^a-z0-9\s]', '', _LEAD.sub('', fold(question))).strip()


def small_talk_reply(question: str) -> str | None:
    """Greeting or thanks addressed to the bot, after the mention is removed."""
    simple = _plain(question)
    if simple in _GREETING or not simple:
        return 'Olá! Como posso ajudar com a Z-SWAP?' if simple in _GREETING else None
    if simple in _DAYTIME:
        return f'{simple.capitalize()}! Como posso ajudar com a Z-SWAP?'
    if simple in _THANKS:
        return 'Por nada! Se precisar, estou por aqui.'
    return None


# Investment advice and price prediction never reach a model and never become
# a knowledge excerpt: the host-owned refusal answers them for free.
_ADVICE = re.compile(
    r'\b(?:vale a pena (?:comprar|investir|entrar|apostar)|devo (?:comprar|vender|investir|segurar)|'
    r'(?:vai|vao|ira) (?:subir|valorizar|bombar|explodir|cair|desvalorizar|pumpar)|'
    r'(?:recomenda|indica)\w* (?:comprar|investir|vender)|previsao de preco|'
    r'quanto (?:vai|ira) (?:valer|custar|render)|da (?:pra|para) ficar rico|'
    r'should i (?:buy|sell|invest)|price prediction|to the moon|will it pump)\b'
)

_FEE = re.compile(r'\b(?:taxa|taxas|fee|fees|comis\w*|comiss\w*|cobra\w*|tarifa\w*)\b')
_FEE_OTHER_TOPIC = re.compile(
    r'\b(?:whitelist|inscricao|founder|passe?|ponte|bridge|rede|redes|cex|corretora\w*|'
    r'bancada|laboratorio|dca|autopilot|assinatura|hird)\b'
)

# (name, pattern over the folded question, approved heading[, focus]). First
# match wins, so narrow intents come before broad ones. A focus keeps only the
# paragraphs of a shared section that talk about the asked thing.
INTENTS: tuple[tuple[str, re.Pattern[str], str, re.Pattern[str] | None], ...] = tuple(
    (spec[0], re.compile(spec[1]), spec[2], re.compile(spec[3]) if len(spec) > 3 else None)
    for spec in (
        ('whitelist_cost',
         r'\b(?:whitelist|inscricao|inscrever)\b.{0,40}\b(?:custa|custo|pag\w*|gratis|gratuit\w*|cobra\w*|preco)\b|'
         r'\b(?:custa|pagar|pago|gratis|gratuit\w*)\b.{0,40}\b(?:whitelist|inscricao)\b',
         'Quanto custa entrar na whitelist'),
        ('whitelist_guarantee',
         r'\b(?:garant\w*|vaga|prioridade)\b.{0,50}\b(?:venda|founder|whitelist|mint|passe?)\b|'
         r'\b(?:whitelist|bifrost)\b.{0,40}\bgarant\w*',
         'A whitelist garante vaga na venda do Founder Pass?'),
        ('sale_when',
         r'\bquando\b.{0,40}\b(?:venda|mint|vender)\b|\b(?:data|dia)\b.{0,20}\b(?:da venda|do mint)\b|'
         r'\bquando\b.{0,40}\bfounder ?pass\b|\bwhen\b.{0,30}\b(?:sale|mint)\b',
         'Quando abre a venda do Founder Pass'),
        ('launch_when',
         r'\bquando\b.{0,30}\b(?:lanca\w*|lancamento|abre|abrira|vai abrir|comeca|estreia|sai|vai sair)\b|'
         r'\bdata (?:de|do) lancamento\b|\bwhen\b.{0,20}\b(?:launch|open|release)\b',
         'Quando a Z-SWAP lança'),
        ('email_missing',
         r'\bnao (?:recebi|chegou|veio|achei|encontrei)\b.{0,40}\b(?:e-?mail|email|link|confirmacao)\b|'
         r'\b(?:e-?mail|email)\b.{0,30}\bnao (?:chegou|veio)\b|'
         r'\breenvi\w*\b.{0,30}\b(?:e-?mail|email|link|confirmacao)\b',
         'Não recebi o e-mail de confirmação da whitelist'),
        ('telegram_link',
         r'\b(?:link|botao)\b.{0,40}\b(?:expir\w*|venc\w*|nao funciona\w*|nao abre|invalid\w*|nao vale)\b',
         'O link do Telegram da whitelist não funciona'),
        ('bifrost_refused',
         r'\b(?:recus\w*|negad\w*|barrad\w*|nao (?:me )?(?:aceit\w*|aprov\w*|liber\w*|deix\w*))\b.{0,40}'
         r'\b(?:grupo|bifrost|entrada|pedido|comunidade)\b|\bnao (?:consigo|consegui) entrar\b|'
         r'\b(?:grupo|bifrost|entrada|pedido)\b.{0,40}\b(?:recus\w*|negad\w*|barrad\w*)',
         'Minha entrada no BIFRÖST foi recusada'),
        ('bifrost_rules', r'\bregras?\b.{0,30}\bbifrost\b', 'Regras do BIFRÖST'),
        ('bifrost_join',
         r'\b(?:como|onde|quero|posso|consigo|da pra|tem como)\b.{0,30}\b(?:entr\w*|acess\w*|particip\w*)\b'
         r'.{0,30}\b(?:bifrost|grupo privado|grupo da whitelist|comunidade da whitelist)\b|'
         r'\b(?:link|convite)\b.{0,30}\b(?:bifrost|grupo da whitelist|grupo privado)\b|'
         r'\b(?:como|onde|quando)\b.{0,30}\b(?:recebo|receber|consigo|ganho|pego|chega)\b.{0,20}\bconvite\b|'
         r'\bconvite\b.{0,30}\b(?:grupo|bifrost|telegram)\b',
         'Como entrar no BIFRÖST'),
        ('bifrost_what',
         r'\b(?:o que|que|qual|what)\b.{0,15}\bbifrost\b|^bifrost\W*$',
         'O que é o BIFRÖST'),
        ('after_signup',
         r'\b(?:ja )?me inscrevi\b|\bja (?:fiz|assinei)\b.{0,30}\b(?:inscricao|whitelist|cadastro)\b|'
         r'\b(?:proximo passo|o que falta)\b.{0,30}\b(?:whitelist|inscricao|cadastro)\b',
         'Já me inscrevi na whitelist: e agora?'),
        ('member_area', r'\barea do membro\b|\bmember area\b', 'Área do membro da whitelist'),
        ('delete_signup',
         r'\b(?:apag\w*|exclu\w*|delet\w*|cancel\w*|remov\w*|sair)\b.{0,40}\b(?:inscricao|whitelist|cadastro)\b',
         'Como apagar a minha inscrição na whitelist'),
        ('referral',
         r'\b(?:indicar|indicacao|indico|convidar)\b.{0,30}\b(?:amig\w*|pessoa\w*|alguem|whitelist)\b|'
         r'\b(?:link|codigo) de (?:indicacao|convite)\b',
         'Posso indicar amigos para a whitelist?'),
        ('wallet_choice',
         r'\b(?:qual|que|precisa|tem que|serve|aceita|usar|uso)\b.{0,40}\b(?:carteira|wallet)\b.{0,40}'
         r'\b(?:whitelist|inscricao|solana|evm)\b|'
         r'\b(?:carteira|wallet)\b.{0,20}\b(?:evm|solana)\b.{0,30}\b(?:whitelist|serve|funciona|aceita)\b',
         'Qual carteira usar na whitelist'),
        ('whitelist_join',
         r'\b(?:como|onde|quero|posso|consigo|da pra|tem como)\b.{0,40}'
         r'\b(?:entr\w*|particip\w*|inscrev\w*|cadastr\w*|faz\w*|funciona\w*)\b.{0,30}\bwhitelist\b|'
         r'\bwhitelist\b.{0,30}\b(?:como (?:entr\w*|faz\w*|funciona\w*)|onde)\b|'
         r'\b(?:join|unirme|unir)\b.{0,20}\bwhitelist\b',
         'Como entrar na whitelist'),
        ('whitelist_what',
         r'\b(?:o que|que|what)\b.{0,15}\bwhitelist\b|^whitelist\W*$|\bpra que serve\b.{0,20}\bwhitelist\b',
         'O que é a whitelist do Founder Pass'),
        ('zion_what', r'\b(?:quem|o que|que) (?:e|eh) (?:o )?zion\b|\b(?:who|what) is zion\b',
         'O que é o ZION? / What is ZION?'),
        ('custody',
         r'\b(?:guarda\w*|custod\w*|fica com|tem acesso)\b.{0,30}\b(?:meus? |minhas? |os |as )?'
         r'(?:fundos|dinheiro|cripto\w*|moedas|chaves?|seed|saldo)\b|\b(?:e|eh|nao) custodial\b',
         'O que é a Z-SWAP?'),
        ('zswap_what',
         r'\b(?:o que|que) (?:e|eh) (?:a )?z ?-?swap\b|\bwhat is (?:the )?z ?-?swap\b|\bque es z ?-?swap\b',
         'O que é a Z-SWAP?'),
        ('safety',
         r'\b(?:z ?-?swap|plataforma|site)\b.{0,15}\b(?:e |eh )?(?:segur\w*|confiavel|golpe|legit\w*)\b|'
         r'\b(?:e|eh) (?:seguro|segura|confiavel|golpe)\b|\bis (?:it|z ?-?swap) (?:safe|legit|a scam)\b',
         'Segurança e responsabilidade'),
        ('report', r'\b(?:denunci\w*|report\w*)\b', 'Como denunciar uma mensagem? / How do I report a message?'),
        ('official_channels',
         r'\b(?:site|endereco|link|pagina|dominio|canal|canais|perfil)\b.{0,20}\boficia\w*|'
         r'\bofficial (?:site|website|link|channel)s?\b',
         'Canais oficiais'),
        ('founder_pass', r'\bfounder\s*pass\b|\bpasses? founder\b', 'Hird e Founder Pass', r'(?i)founder|venda'),
        ('plan_price',
         r'\b(?:quanto|preco|valor|mensalidade)\w*\b.{0,30}\b(?:plano|planos|assinatura|pro|trader|pilot|hird)\b|'
         r'\b(?:plano|assinatura)\b.{0,30}\b(?:custa|preco|valor)\b|\bhow much\b.{0,30}\b(?:plan|subscription)\b',
         'Planos da Z-SWAP', r'(?i)planejad|futur'),
        ('plans', r'\b(?:quais|que|quantos)\b.{0,15}\bplanos\b|\bplanos (?:da|do|disponiveis|existem)\b|'
                  r'\bwhat plans\b',
         'Planos da Z-SWAP'),
        ('bancada', r'\b(?:bancada|laboratorio|workbench)\b', 'Laboratório / Bancada'),
    )
)


# Reasoning the reviewed sections do not hold ready-made: a why, a comparison,
# a relation between two subjects, a hypothetical. Paired with "no confident
# local answer", this is what "difícil" means for the paid consultation.
_REASONING = re.compile(
    r'\b(?:por ?que|pq|why|diferenca\w*|diferente\w*|compar\w*|vs|versus|explique|explica\w* melhor|'
    r'relaciona\w*|relacao|impact\w*|afeta\w*|vantage\w*|desvantage\w*|qual (?:e )?(?:o |a )?melhor|'
    r'vale mais|e se|what if|how does .{1,40} compare|which is better)\b'
)
_SPECIFIC_TOPICS = re.compile(
    r'\b(?:taxa\w*|fee\w*|rede\w*|ponte\w*|bridge\w*|plano\w*|founder|whitelist|bifrost|bancada|dca|'
    r'autopilot|corretora\w*|cex|carteira\w*|wallet\w*|token|zetta|swap|terminal)\b'
)


def question_is_complex(question: str) -> bool:
    folded = _LEAD.sub('', fold(question))
    words = re.findall(r'[a-z0-9]+', folded)
    if len(words) < 4:
        return False
    if _REASONING.search(folded):
        return True
    subjects = {match.group(0)[:5] for match in _SPECIFIC_TOPICS.finditer(folded)}
    return len(subjects) >= 3 and len(words) >= 10


def _english(folded: str) -> bool:
    return len(re.findall(r'\b(?:what|how|is|the|do|does|can|where|when|why|who|i|my|you)\b', folded)) >= 2


# Sentences the base addresses to ZION itself ("ZION não deve...") steer a
# model; read out to a member they sound like an internal note. A sentence
# that tells members what is never asked of them ("não devem pedir") stays.
_META = re.compile(
    r'\b(?:zion|esta base|a base)\b[^.]{0,40}\b(?:deve|devem|must|should)\b(?![^.]{0,25}\b(?:pedir|ask)\b)|'
    r'\bnao devem? ser (?:tratad|apresentad|afirmad|atribuid|transformad)\w*|'
    r'\bnao existe autorizacao\b|\bversao factual\b|\bnao publicar\b|\bbase do zion\b'
)
_LIST_ITEM = re.compile(r'^\s*(?:[-*\u2022]|\d+[.)])\s')


def _clean(block: str) -> str:
    """Unwrap hard-wrapped prose, keep list lines, drop sentences meant for ZION."""
    lines: list[str] = []
    for raw in block.split('\n'):
        line = raw.strip()
        if not line:
            continue
        if lines and not _LIST_ITEM.match(line) and not lines[-1].endswith(':'):
            lines[-1] = f'{lines[-1]} {line}'
        else:
            lines.append(line)
    kept_lines = []
    for line in lines:
        sentences = re.split(r'(?<=[.!?;])\s+', line)
        keep = [not _META.search(fold(sentence)) for sentence in sentences]
        kept = []
        for index, sentence in enumerate(sentences):
            if not keep[index]:
                continue
            if sentence.endswith(';') and index + 1 < len(sentences) and not keep[index + 1]:
                sentence = sentence[:-1] + '.'  # the clause after it was dropped
            kept.append(sentence)
        if kept:
            kept_lines.append(' '.join(kept))
    return '\n'.join(kept_lines).strip()


def _paragraphs(text: str, *, english: bool) -> list[str]:
    """Keep one language of a bilingual FAQ section; drop the PT-BR:/EN: labels."""
    blocks = [_clean(block) for block in re.split(r'\n\s*\n', text) if block.strip()]
    blocks = [block for block in blocks if block]
    labelled = [block for block in blocks if re.match(r'(?:PT-BR|EN):', block)]
    if labelled:
        wanted = 'EN:' if english else 'PT-BR:'
        chosen = [block for block in labelled if block.startswith(wanted)] or labelled[:1]
        return [re.sub(r'^(?:PT-BR|EN):\s*', '', block) for block in chosen]
    english_blocks = [
        block for block in blocks
        if len(re.findall(r'\b(?:the|and|is|are|to|of|it|when|with)\b', block.casefold()))
        > len(re.findall(r'\b(?:o|a|os|as|de|do|da|e|que|para|com|nao|não)\b', block.casefold()))
    ]
    if english_blocks and len(english_blocks) < len(blocks):
        return english_blocks if english else [block for block in blocks if block not in english_blocks]
    return blocks


def _compose(chunk, *, english: bool, focus: re.Pattern[str] | None = None) -> str:
    picked: list[str] = []
    size = 0
    blocks = _paragraphs(chunk.text, english=english)
    if focus is not None:
        blocks = [block for block in blocks if focus.search(block)] or blocks
    for block in blocks:
        if picked and size + len(block) + 2 > MAX_REPLY_CHARS:
            break
        picked.append(block)
        size += len(block) + 2
    return '\n\n'.join(picked).strip()


def _context(chunk) -> str:
    return f'[Contexto oficial: {chunk.heading}]\n{chunk.text}'


def _validated(text: str, chunks) -> bool:
    if not text:
        return False
    context = '\n\n'.join(_context(chunk) for chunk in chunks)
    return validate_public_response(text, official_context=context).allowed


def _by_heading(knowledge, agent_id: AgentId):
    found = {}
    for chunk in knowledge.chunks:
        if chunk.authority.allows(agent_id):
            found.setdefault(fold(chunk.heading), chunk)
    return found


def local_answer(knowledge, question: str, *, agent_id: AgentId | str = AgentId.ZION) -> LocalAnswer | None:
    """The best approved answer the bot can give for free, or None."""
    try:
        agent = agent_id if isinstance(agent_id, AgentId) else AgentId(str(agent_id).strip().lower())
    except ValueError:
        return None
    folded = _LEAD.sub('', fold(question))
    if not re.search(r'[a-z0-9]', folded):
        return None
    if _ADVICE.search(folded):
        return LocalAnswer(public_fallback_for('investment_advice'), HIGH, 'refusal')

    canonical = knowledge.canonical_finite_answer(question, agent_id=agent)
    if canonical:
        return LocalAnswer(canonical, HIGH, 'canonical')

    english = _english(folded)
    complex_question = question_is_complex(question)
    headings = _by_heading(knowledge, agent)
    for name, pattern, heading, focus in INTENTS:
        if not pattern.search(folded):
            continue
        chunk = headings.get(fold(heading))
        if chunk is None:
            continue
        text = _compose(chunk, english=english, focus=focus)
        if _validated(text, (chunk,)):
            confidence = MEDIUM if complex_question and name in BROAD_INTENTS else HIGH
            return LocalAnswer(text, confidence, f'intent:{name}', (chunk.heading,))

    if _FEE.search(folded) and not _FEE_OTHER_TOPIC.search(folded):
        # The host-owned composer always states the whole EVM + Solana ladder,
        # so a tier question gets its own line inside the complete schedule.
        context = knowledge.render_context('quais taxas pago platform fee por plano taxas solana jupiter',
                                           agent_id=agent)
        reply = public_fee_overview_reply(context, question) if context else None
        if reply:
            return LocalAnswer(reply, MEDIUM if complex_question else HIGH, 'fees')

    asked = _stems(folded)
    for score, chunk in knowledge.scored_search(question, 3, agent_id=agent):
        heading = fold(chunk.heading)
        shared = _stems(heading) & asked
        if score < RETRIEVAL_MIN_SCORE or not shared:
            continue
        strong = score >= RETRIEVAL_STRONG_SCORE and len(shared) >= 2
        if complex_question:
            # Only a section written for that very comparison answers a why.
            strong = strong and bool(_REASONING.search(heading))
        text = _compose(chunk, english=english)
        if _validated(text, (chunk,)):
            return LocalAnswer(text, HIGH if strong else MEDIUM, 'retrieval', (chunk.heading,))
    return None


# Words that never make two texts about the same subject.
_STOP_STEMS = frozenset({
    'qual', 'quais', 'como', 'onde', 'quand', 'quant', 'entre', 'sobre', 'para', 'isso', 'esse', 'essa',
    'este', 'esta', 'voces', 'voce', 'minha', 'meu', 'meus', 'minha', 'pode', 'posso', 'difer', 'compa',
    'porqu', 'what', 'which', 'with', 'from', 'that', 'this', 'does', 'have', 'pago', 'tenho', 'fazer',
    'publi', 'atual', 'z-swa', 'zswap', 'swap',
})


def _stems(folded: str) -> set[str]:
    stems = set()
    for token in re.findall(r'[a-z0-9]{3,}', folded):
        if len(token) > 3 and token.endswith('s'):
            token = token[:-1]
        stem = token[:5]
        if stem not in _STOP_STEMS:
            stems.add(stem)
    return stems
