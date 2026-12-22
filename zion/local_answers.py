"""Free, deterministic answers from the approved public knowledge.

The community runtime has no general model: Mistral is off in code and the
optional Grok consultation needs consent and money. Before 2026-12-20 a direct
question got "A consulta ao Grok está indisponível" and a spontaneous one got
"Ainda não consigo responder por IA" for 23 of 25 common community questions
(measured offline on the production code 9c234ef). This module answers the
common ones from the reviewed sections themselves, so the paid consultation is
left for the questions the base cannot settle (CommunityAI.respond).

Since 2026-12-20 every answer comes in the language of the question
(Portuguese, English, Spanish or Chinese; zion/idioma.py decides). A section
is read out in another language only from its reviewed translation in
knowledge/i18n, checked against the current text of the original
(KnowledgeBase.section_in); a section without one does not answer in that
language. Questions about a token are outside what the bot covers (the owner,
2026-12-20): they get a fixed scope reply and never reach a model.

Nothing here touches the network, stores a question or writes a fact of its
own: every reply is an approved knowledge section, or a host-owned composer
over one, and it passes validate_public_response against that same section
before it is offered. A miss returns None; the caller decides what to say.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass

from . import idioma, regras
from .agents import AgentId
from .knowledge import GUIDANCE_SECTIONS, SUBJECT_GATED_SOURCES
from .logging_safe import contains_high_confidence_credential
from .response_guard import (
    _EVM_TIERS,
    _evm_plan_fees,
    _public_solana_fee_reply,
    public_fallback_for,
    public_fee_overview_reply,
    validate_public_response,
)

HIGH = 'high'
MEDIUM = 'medium'
LANGUAGES = idioma.IDIOMAS

# A curated section asked for by name is high confidence. Lexical retrieval
# needs a subject shared with the section heading and a score this high before
# it may answer at all, and the strong score before it counts as high
# (calibrated on the 2026-12-20 question set, tests/test_local_answers.py).
RETRIEVAL_MIN_SCORE = 1.6
RETRIEVAL_STRONG_SCORE = 5.0
# The same idea over the reviewed translations, where the score is a sum of
# inverse document frequencies (tests/test_idioma_e_base.py).
TRANSLATED_MIN_SCORE = 3.0
TRANSLATED_STRONG_SCORE = 7.0
TRANSLATED_MIN_COVERAGE = 0.8
MAX_REPLY_CHARS = 900

# Intents that name a whole subject. Asked inside a why/comparison, the
# section is only a partial answer, so it drops to medium (see respond()).
BROAD_INTENTS = frozenset({
    'whitelist_what', 'bifrost_what', 'zion_what', 'zswap_what', 'custody', 'safety',
    'official_channels', 'founder_pass', 'plans', 'bancada', 'launch_when', 'early_access_what',
    'live_status', 'swap_how', 'zswap_how',
})

# The platform has not opened to the public (2026-12-21): an answer about how
# the product works carries the reviewed launch answer with it, first (True)
# or after (False). Without that section the answer is not given at all.
LAUNCH_HEADING = 'Quando a Z-SWAP lança'
_WITH_STATUS = {'swap_how': True, 'zswap_how': False}

# A loose "como funciona?" in a community group is about that group
# (2026-12-21): the BIFRÖST is the Early Access group, the other is Z-SWAP's.
# Whole-message patterns only, so a longer question keeps its own reading.
_GENERIC_QUESTIONS: dict[str, dict[str, re.Pattern[str]]] = {
    # A leading "¿" or "..." does not change the question.
    kind: {language: re.compile(r'^[\W_]*' + pattern.removeprefix('^')) for language, pattern in patterns.items()}
    for kind, patterns in {
        'what': {
            'pt': r'^(?:e |mas |entao |gente,? |pessoal,? |galera,? |oi,? |ola,? |opa,? )?'
                  r'(?:como (?:e que |que )?(?:isso |isto |aqui |esse grupo |este grupo |o grupo |tudo )?funciona'
                  r'(?: isso| aqui| isso aqui| esse grupo| este grupo| o grupo| tudo)?|'
                  r'o que (?:e|eh) isso aqui|do que se trata(?: (?:esse|este) grupo| aqui)?|'
                  r'me explica como funciona)\W*$',
            'en': r'^(?:so |and |ok,? |hi,? |hey,? )?(?:how does (?:it|this|this group|the group|everything|this all) '
                  r"work|how (?:do|does) (?:this|it) work|how it works|what is this (?:group|place)|"
                  r"what'?s this (?:group|place|about))\W*$",
            'es': r'^(?:y |entonces |hola,? )?(?:como funciona(?: esto| esto aqui| aqui| el grupo| todo)?|'
                  r'de que se trata(?: esto| este grupo)?)\W*$',
            'zh': r'^(?:这个|这里|请问)?(?:怎么运作|如何运作|是怎么运作的|怎么用|怎么玩|这是干什么的)[？?！!。.]*$',
        },
        'join': {
            'pt': r'^(?:e |mas |entao |gente,? |pessoal,? |oi,? |ola,? )?(?:como (?:eu )?(?:participo|faco parte|'
                  r'faco (?:pra|para) participar|entro|comeco|posso participar)|por onde (?:eu )?comeco|'
                  r'quero participar)\W*$',
            'en': r'^(?:so |and |hi,? |hey,? )?(?:how (?:do|can) i (?:join|participate|take part|get started|start|'
                  r'get in)|where do i start|i want to (?:join|participate))\W*$',
            'es': r'^(?:y |hola,? )?(?:como (?:participo|me uno|empiezo|entro|puedo participar)|'
                  r'por donde empiezo|quiero participar)\W*$',
            'zh': r'^(?:请问)?(?:怎么参与|如何参与|怎么加入|如何加入|怎么开始|从哪开始)[？?！!。.]*$',
        },
        'next': {
            'pt': r'^(?:e |mas |entao |gente,? |pessoal,? |oi,? )?(?:e agora,? o que (?:eu )?(?:faco|tenho que fazer|'
                  r'preciso fazer|devo fazer)|o que (?:eu )?(?:faco|tenho que fazer|preciso fazer|devo fazer) agora|'
                  r'o que (?:eu )?(?:tenho|preciso) (?:que |de )?fazer|qual (?:e )?o proximo passo|proximo passo)\W*$',
            'en': r"^(?:so |and |ok,? )?(?:what now|what do i do now|what should i do(?: now| next)?|"
                  r"what'?s (?:the )?next step|what do i (?:have|need) to do)\W*$",
            'es': r'^(?:y |ok,? )?(?:y ahora,? que hago|que hago ahora|que tengo que hacer|'
                  r'cual es el (?:siguiente|proximo) paso|siguiente paso)\W*$',
            'zh': r'^(?:那)?(?:现在怎么办|接下来怎么办|下一步是什么|下一步怎么做|我该做什么|我要做什么)[？?！!。.]*$',
        },
    }.items()
}
_GROUP_GENERIC_INTENT = {
    regras.GRUPO_BIFROST: {'what': 'early_access_what', 'join': 'early_access_what', 'next': 'sale_when'},
    regras.GRUPO_ZSWAP: {'what': 'zswap_how', 'join': 'whitelist_join', 'next': 'whitelist_join'},
}
# A statement with no question in it ("não recebi o e-mail") is still asked
# for, in a group, when it reports one of these problems, and names what it
# is about: "o link não abre" alone may be any link.
_PROBLEM_INTENTS = frozenset({'email_missing', 'telegram_link', 'bifrost_refused'})
_PROBLEM_SUBJECT = re.compile(
    r'\b(?:whitelist|lista branca|bifrost|telegram|grupo|group|convite|invite|inscri\w*|cadastr\w*|sign ?up|'
    r'confirma\w*|e-?mail|email|correo|founder|early access|acesso antecipado|acceso anticipado|enlace)\b|'
    r'白名单|电报|群|邀请|报名|确认|邮件|邮箱')


@dataclass(frozen=True, slots=True)
class LocalAnswer:
    text: str
    confidence: str
    source: str
    headings: tuple[str, ...] = ()
    language: str = 'pt'


def fold(text: str) -> str:
    folded = ''.join(
        character for character in unicodedata.normalize('NFKD', (text or '').casefold())
        if not unicodedata.combining(character)
    )
    return re.sub(r'\s+', ' ', folded).strip()


def resolve_language(question: str, language: str | None = None) -> str:
    """The reply language: the one the caller already decided, else the text's."""
    return idioma.idioma_suportado(language) or idioma.idioma_da_resposta(question)


_LEAD = re.compile(r'^(?:/\w+(?:@\w+)?\s+|@\w+[\s,:;-]*|z[\s-]?ion(?![a-z0-9])(?!\s*是)[\s,:;-]*)+')
_GREETING = {'oi', 'ola', 'e ai', 'salve', 'hello', 'hi', 'hey', 'opa'}
_DAYTIME = {'bom dia', 'boa tarde', 'boa noite'}
_THANKS = {'obrigado', 'obrigada', 'valeu', 'agradecido', 'agradecida', 'thanks', 'thank you',
           'muito obrigado', 'muito obrigada', 'valeu demais', 'tmj'}
# The other languages (2026-12-20). Chinese is matched on the characters.
_GREETING_I18N = {'hello', 'hi', 'hey', 'hiya', 'gm', 'hola', 'buenas', 'que tal', 'hello zion', 'hi there',
                  'ni hao', '你好', '您好', '嗨', '哈喽', '哈啰', '大家好', '你好呀', '你好啊'}
_DAYTIME_I18N = {
    'good morning': 'Good morning', 'good afternoon': 'Good afternoon', 'good evening': 'Good evening',
    'buenos dias': 'Buenos días', 'buenas tardes': 'Buenas tardes', 'buenas noches': 'Buenas noches',
    '早上好': '早上好', '早安': '早安', '上午好': '上午好', '下午好': '下午好', '晚上好': '晚上好',
}
_THANKS_I18N = {'thanks', 'thank you', 'thx', 'ty', 'thanks a lot', 'thank you so much', 'many thanks',
                'gracias', 'muchas gracias', 'mil gracias', 'gracias zion',
                '谢谢', '谢谢你', '谢谢您', '多谢', '感谢', '谢啦', '非常感谢', '太感谢了'}
_SMALL_TALK = {
    'pt': ('Olá! Como posso ajudar com a Z-SWAP?', '{day}! Como posso ajudar com a Z-SWAP?',
           'Por nada! Se precisar, estou por aqui.'),
    'en': ('Hello! How can I help with Z-SWAP?', '{day}! How can I help with Z-SWAP?',
           "You're welcome! I'm here if you need anything."),
    'es': ('¡Hola! ¿Cómo puedo ayudarte con Z-SWAP?', '¡{day}! ¿Cómo puedo ayudarte con Z-SWAP?',
           '¡De nada! Si necesitas algo, aquí estoy.'),
    'zh': ('你好！关于 Z-SWAP，我可以帮你什么？', '{day}！关于 Z-SWAP，我可以帮你什么？',
           '不客气！有需要随时找我。'),
}
# A greeting written in Chinese gets the Chinese daytime word back; in another
# language the reply names no time of day it cannot translate.
_DAYTIME_WORD = {
    'en': {'bom dia': 'Good morning', 'boa tarde': 'Good afternoon', 'boa noite': 'Good evening',
           'buenos dias': 'Good morning', 'buenas tardes': 'Good afternoon', 'buenas noches': 'Good evening',
           '早上好': 'Good morning', '早安': 'Good morning', '上午好': 'Good morning',
           '下午好': 'Good afternoon', '晚上好': 'Good evening'},
    'es': {'bom dia': 'Buenos días', 'boa tarde': 'Buenas tardes', 'boa noite': 'Buenas noches',
           'good morning': 'Buenos días', 'good afternoon': 'Buenas tardes', 'good evening': 'Buenas noches',
           '早上好': 'Buenos días', '早安': 'Buenos días', '上午好': 'Buenos días',
           '下午好': 'Buenas tardes', '晚上好': 'Buenas noches'},
    'zh': {'bom dia': '早上好', 'boa tarde': '下午好', 'boa noite': '晚上好',
           'good morning': '早上好', 'good afternoon': '下午好', 'good evening': '晚上好',
           'buenos dias': '早上好', 'buenas tardes': '下午好', 'buenas noches': '晚上好'},
    'pt': {'good morning': 'Bom dia', 'good afternoon': 'Boa tarde', 'good evening': 'Boa noite',
           'buenos dias': 'Bom dia', 'buenas tardes': 'Boa tarde', 'buenas noches': 'Boa noite',
           '早上好': 'Bom dia', '早安': 'Bom dia', '上午好': 'Bom dia', '下午好': 'Boa tarde',
           '晚上好': 'Boa noite'},
}


def _plain(question: str) -> str:
    return re.sub(r'[^a-z0-9\s]', '', _LEAD.sub('', fold(question))).strip()


def _plain_any(question: str) -> str:
    """The words of a short message in any script, without punctuation."""
    text = _LEAD.sub('', fold(question))
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]|_', '', text)).strip()


def small_talk_reply(question: str, language: str | None = None) -> str | None:
    """Greeting or thanks addressed to the bot, after the mention is removed."""
    simple = _plain(question)
    words = _plain_any(question)
    lang = resolve_language(question, language)
    greet, daytime, thanks = _SMALL_TALK[lang]
    if not words:
        return None
    if lang == 'pt' and simple == words:
        # The Portuguese replies, exactly as before 2026-12-20.
        if simple in _GREETING:
            return greet
        if simple in _DAYTIME:
            return daytime.format(day=simple.capitalize())
        if simple in _THANKS:
            return thanks
    if words in _GREETING or words in _GREETING_I18N:
        return greet
    if words in _DAYTIME or words in _DAYTIME_I18N:
        if lang == 'pt' and words in _DAYTIME:
            day = words.capitalize()
        elif words in _DAYTIME_I18N and _language_of_daytime(words) == lang:
            day = _DAYTIME_I18N[words]
        else:
            day = _DAYTIME_WORD[lang].get(words)
        return daytime.format(day=day) if day else greet
    if words in _THANKS or words in _THANKS_I18N:
        return thanks
    return None


def _language_of_daytime(words: str) -> str:
    if re.search(r'[一-鿿]', words):
        return 'zh'
    return 'en' if words.startswith('good') else 'es'


# Investment advice and price prediction never reach a model and never become
# a knowledge excerpt: the host-owned refusal answers them for free.
_ADVICE = re.compile(
    r'\b(?:vale a pena (?:comprar|investir|entrar|apostar)|devo (?:comprar|vender|investir|segurar)|'
    r'(?:vai|vao|ira) (?:subir|valorizar|bombar|explodir|cair|desvalorizar|pumpar)|'
    r'(?:recomenda|indica)\w* (?:comprar|investir|vender)|previsao de preco|'
    r'quanto (?:vai|ira) (?:valer|custar|render)|da (?:pra|para) ficar rico|'
    r'should i (?:buy|sell|invest)|price prediction|to the moon|will it pump)\b'
)
_ADVICE_I18N = re.compile(
    r'\b(?:is it worth (?:buying|investing|it)|is (?:it|this) a good investment|good investment|'
    r'will (?:it|the price|price) (?:go up|go down|rise|fall|moon|pump|dump|crash)|price target|'
    r'(?:do you )?recommend (?:buying|selling|investing)|get rich|'
    r'vale la pena (?:comprar|invertir|entrar|apostar)|(?:debo|deberia) (?:comprar|vender|invertir|mantener|holdear)|'
    r'(?:va a|van a|ira a) (?:subir|bajar|valorizarse|explotar|caer|pumpear)|(?:subira|bajara|explotara)|'
    r'(?:recomiendas|recomienda|aconsejas|aconseja) (?:comprar|invertir|vender)|prediccion de(?:l)? precio|'
    r'cuanto (?:va a|ira a) valer|(?:hacerme|me hare|volverme) rico)\b|'
    r'值得(?:买|购买|投资|入手)|(?:该不该|应不应该|应该|要不要)(?:买|卖|投资|入手|抛)|'
    r'会(?:涨|跌|暴涨|暴跌|拉盘|砸盘)吗?|价格预测|能涨到|涨到多少|推荐(?:买|购买|投资)|能赚(?:钱|多少)|发财'
)
ADVICE_REFUSAL = {
    'pt': public_fallback_for('investment_advice'),
    'en': ("I don't give buy, sell or investment recommendations or price predictions. I can explain how "
           "the platform works and which costs and risks to consider before deciding."),
    'es': ("No hago recomendaciones de compra, venta o inversión ni predicciones de precio. Puedo explicar "
           "cómo funciona la plataforma y qué costos y riesgos considerar antes de decidir."),
    'zh': "我不提供买卖或投资建议，也不做价格预测。我可以说明平台如何运作，以及决定前需要考虑的费用和风险。",
}

# A token of the project (price, listing, sale, contract, airdrop...) is not a
# subject of this bot: the owner decided on 2026-12-20 that ZION answers only
# about Z-SWAP and the Early Access. Swapping tokens on the platform, the
# tokens a route supports and ZETTA Chain as a network stay normal questions.
_TOKEN_WORD = r'(?:tokens?|coins?|moedas?|monedas?|cripto(?:moedas?|monedas?)?|crypto(?:currency)?)'
_TOKEN_FINANCE = (
    r'(?:preco|precos|precio|precios|price|prices|cotacao|cotizacion|valor|valuation|market ?cap|'
    r'comprar|compro|compra|buy|buying|vender|vendo|sell|selling|listar|listagem|listad\w*|listing|listed|'
    r'supply|contrato|contract|holders?|staking|stake|whitepaper|grafico|chart|pump|dump|investir|invest\w*)'
)
_PRODUCT_CONTEXT = re.compile(r'\b(?:founder|pass|passe|pase|nft|whitelist|hird|planos?|plans?|planes)\b|'
                              r'白名单|通行证|套餐')
_KNOWN_SYMBOL = (r'(?:sol|eth|btc|usdc|usdt|bnb|matic|pol|avax|arb|op|wbtc|weth|dai|jup|bonk|wif|pepe|doge|'
                 r'shib|link|uni|ray|trx|ton|xrp|ada)')
_TOKEN_PATTERNS = (
    # "$ZETTA", "zetta coin", "o token da zetta", "zetta币"
    r'\$zetta\b',
    r'\bzetta\b.{0,30}\b' + _TOKEN_WORD + r'\b|\b' + _TOKEN_WORD + r'\b.{0,30}\bzetta\b',
    r'zetta\s*(?:币|代币|通证)|(?:币|代币|通证).{0,10}zetta',
    # the project's or the platform's own token
    r'\b' + _TOKEN_WORD + r'\s+(?:propri[oa]|nativ[oa]|oficial|propi[oa])\b',
    r'\b' + _TOKEN_WORD + r'\s+(?:da|do|de|del|de la|of(?: the)?)\s+(?:z ?-?swap|projeto|proyecto|project|'
    r'plataforma|platform|voces|vcs|ustedes|empresa|comunidade|comunidad)\b',
    r'\b(?:native|own|official|project|platform|governance|utility)\s+(?:token|coin)s?\b',
    r'\b(?:z ?-?swap|your|seu|vosso|nosso|su|vuestro)\s+(?:proprio\s+|propio\s+)?(?:token|coin|moeda|moneda)\b',
    r'\b(?:voces|vcs|ustedes)\s+(?:tem|terao|vao ter|vao lancar|lancam|lancaram|tienen|tendran|van a lanzar|'
    r'lanzan)\s+(?:um\s+|un\s+)?(?:token|moeda|moneda)\b',
    r'\b(?:tem|tera|vai ter|existe|havera|vai existir|possui|lanca|lancara|vai lancar|hay|habra|tiene|tendra|'
    r'lanzara|lanzaran|van a lanzar)\s+(?:um\s+|algum\s+|o\s+|un\s+|algun\s+)?(?:token|moeda|moneda|coin)'
    r'(?:\s+(?:proprio|propria|nativo|nativa|oficial|propio))?\s*[?!.]*$',
    r'\b(?:is there|will there be|do you have|do you guys have|does (?:z ?-?swap|it|the project|the platform) '
    r'have|are you (?:launching|releasing|going to launch|planning))\s+(?:a\s+|an\s+|any\s+)?(?:token|coin)\b',
    r'(?:平台|项目|官方|z ?-?swap)\s*的?\s*(?:代币|币|通证)|平台币|项目币|治理代币|原生代币|原生币|功能代币',
    r'发币|发行代币|发行币|推出代币|推出自己的代币|'
    r'(?:有没有|有无|会有|会不会有|有)\s*(?:自己的|官方的?)?\s*(?:代币|币|通证)\s*(?:吗|呢|\?|$)',
    r'代币(?:什么时候|何时)(?:上线|上市|发行|发售)|(?:什么时候|何时)(?:发币|发代币|发行代币)',
    # tokenomics, airdrop, TGE
    r'\btokenomi\w*|代币经济|代币模型|代币分配|\bairdrop\w*|空投|\btge\b',
    # "token?" on its own
    r'^(?:o |the |el )?(?:token|coin|moeda|moneda|代币|币)\s*[?!.]*$',
)
_TOKEN = re.compile('|'.join(f'(?:{pattern})' for pattern in _TOKEN_PATTERNS))
# Price, listing or sale of "zetta", unless the question is about the product.
_ZETTA_FINANCE = re.compile(
    r'\bzetta\b(?!\s*(?:chain|world|word|ecosystem|ecossistema|ecosistema))(?:.{0,30})\b' + _TOKEN_FINANCE + r'\b|'
    r'\b' + _TOKEN_FINANCE + r'\b.{0,30}\bzetta\b(?!\s*(?:chain|world|word|ecosystem|ecossistema|ecosistema))|'
    r'zetta(?!\s*(?:chain|world|word)).{0,12}(?:价格|价钱|购买|买|卖|上市|上所|市值|合约|白皮书|质押)'
)
# A sale of tokens (ICO, presale...), unless the Founder Pass is what is asked.
_TOKEN_SALE = re.compile(r'\bico\b|\bpre-?sale\b|\bpre ?-?venda\b|\bpre ?-?venta\b|\btoken sale\b|'
                         r'\bvenda de tokens?\b|\bventa de tokens?\b|预售|私募')
# "the token" with a launch, price or listing word: in this community it is
# the project's token, unless a known symbol follows.
_THE_TOKEN = re.compile(
    r'\b(?:o|do|no|ao|esse|este|desse|deste|the|el|del|al|ese|este)\s+token\b(?!\s+' + _KNOWN_SYMBOL + r'\b)'
    r'.{0,30}\b(?:preco|valor|cotacao|lanca\w*|lancamento|listad\w*|listagem|listar|supply|holders?|whitepaper|'
    r'airdrop|price|launch\w*|listing|listed|release\w*|precio|cotizacion|lanza\w*|lanzamiento)\b|'
    r'\b(?:preco|valor|cotacao|lancamento|listagem|supply|price|launch|listing|precio|cotizacion|lanzamiento)\b'
    r'.{0,12}\b(?:do|of the|del)\s+token\b(?!\s+' + _KNOWN_SYMBOL + r'\b)|'
    r'\bquando\b.{0,20}\b(?:sai|lanca|lancam|vai sair|vai lancar)\b.{0,10}\b(?:o )?token\b(?!\s+' + _KNOWN_SYMBOL
    + r'\b)|\bwhen\b.{0,25}\b(?:the )?token\b.{0,15}\b(?:launch\w*|out|live|release\w*)\b|'
    r'\bcuando\b.{0,20}\b(?:sale|lanzan|lanza|va a salir)\b.{0,10}\b(?:el )?token\b'
)
TOKEN_SCOPE_REPLY = {
    'pt': ('Aqui eu respondo só sobre a Z-SWAP e o Early Access (whitelist, BIFRÖST e Founder Pass). '
           'Sobre token, não falo por aqui. Posso ajudar com a plataforma ou com a whitelist?'),
    'en': ('Here I only answer about Z-SWAP and Early Access (the whitelist, BIFRÖST and the Founder Pass). '
           "I don't talk about tokens here. Can I help with the platform or the whitelist?"),
    'es': ('Aquí solo respondo sobre Z-SWAP y el Early Access (la whitelist, BIFRÖST y el Founder Pass). '
           'De tokens no hablo por aquí. ¿Te ayudo con la plataforma o con la whitelist?'),
    'zh': ('这里我只回答关于 Z-SWAP 和 Early Access（白名单、BIFRÖST 和 Founder Pass）的问题，'
           '不讨论代币相关话题。需要我帮你了解平台或白名单吗？'),
}


def asks_about_token(question: str) -> bool:
    """A question about a token of the project, which the bot does not cover."""
    folded = _LEAD.sub('', fold(question))
    if not folded:
        return False
    if _TOKEN.search(folded) or _THE_TOKEN.search(folded):
        return True
    product = bool(_PRODUCT_CONTEXT.search(folded))
    if not product and _ZETTA_FINANCE.search(folded):
        return True
    return not product and bool(_TOKEN_SALE.search(folded))


# Stricter than asks_about_token(), for what may go to an AI only (the
# community consultation, 2026-12-21): "the token" in any context, unless a
# known symbol follows, and the name ZETTA alone (not Zetta World).
_THE_TOKEN_ANY = re.compile(
    r'\b(?:o|do|no|ao|esse|este|desse|deste|nesse|neste|seu|teu|nosso|the|el|del|al|ese)\s+token\b'
    r'(?!\s+' + _KNOWN_SYMBOL + r'\b)|\$zetta\b|\bzetta\b(?!\s*(?:world|word))'
)
_ZSWAP_NAME = re.compile(r'\bz ?-?swap\b')


def refers_to_the_token(question: str) -> bool:
    """A mention of the project's token in any context: never for an AI."""
    return asks_about_token(question) or bool(_THE_TOKEN_ANY.search(fold(question)))


def about_another_platform(question: str) -> bool:
    """Another exchange, DEX, wallet, bank or payment app is named and Z-SWAP is not.

    "como faço swap na phantom?" is about Phantom; "a z-swap aceita phantom?"
    is about Z-SWAP. Only the second may go to an AI.
    """
    folded = fold(question)
    return bool(re.search(r'\b(?:' + _OTHER_PLATFORMS + r')\b', folded)) and not _ZSWAP_NAME.search(folded)


def token_scope_reply(language: str) -> str:
    return TOKEN_SCOPE_REPLY.get(language, TOKEN_SCOPE_REPLY['pt'])


def advice_refusal(language: str) -> str:
    return ADVICE_REFUSAL.get(language, ADVICE_REFUSAL['pt'])


def asks_for_advice(question: str) -> bool:
    folded = _LEAD.sub('', fold(question))
    return bool(_ADVICE.search(folded) or _ADVICE_I18N.search(folded))


_FEE = re.compile(r'\b(?:taxa|taxas|fee|fees|comis\w*|comiss\w*|cobra\w*|tarifa\w*)\b')
_FEE_OTHER_TOPIC = re.compile(
    r'\b(?:whitelist|inscricao|founder|passe?|ponte|bridge|rede|redes|cex|corretora\w*|'
    r'bancada|laboratorio|dca|autopilot|assinatura|hird)\b'
)
_FEE_I18N = re.compile(r'\b(?:charges?|charged|costs?|commissions?|comision\w*|cobran?\w*)\b|'
                       r'手续费|费率|平台费|收费|费用|抽成')
_FEE_OTHER_TOPIC_I18N = re.compile(
    r'\b(?:sign ?up|registration|inscripcion|pase|puente|network|networks|red|redes|exchange|exchanges|'
    r'subscription|suscripcion|lab|workbench|laboratorio|plan|plans|planes)\b|'
    r'白名单|报名|跨链|桥|网络|交易所|订阅|套餐|实验室|founder|通行证'
)
_FEE_COMPARISON = {
    'pt': re.compile(r'\b(?:mais|menos|barat\w*|car[oa]s?|outras?|concorr\w*|compar\w*)\b'),
    'en': re.compile(r'\b(?:more|less|cheap\w*|expensive|other|others|compet\w*|compar\w*|vs|versus)\b'),
    'es': re.compile(r'\b(?:mas|menos|barat\w*|car[oa]s?|otras?|competen\w*|compar\w*)\b'),
    'zh': re.compile(r'便宜|贵|其他|别的|竞争|对比|比较|相比'),
}

# Other platforms and services (2026-12-21): "a binance já funciona?" and
# "como faço swap na uniswap?" are not about Z-SWAP, so the launch and swap
# answers stay out of them.
_OTHER_PLATFORMS = (r'uniswap|pancake\w*|sushi\w*|jupiter|raydium|orca|1inch|binance|coinbase|metamask|phantom|'
                    r'okx|bybit|kucoin|curve|matcha|paraswap|trust ?wallet|rabby|solflare|backpack|pix|banco|'
                    r'nubank|mercado ?pago|mercado bitcoin|foxbit')
# A generic noun is Z-SWAP's unless another name follows it ("o app do banco").
_OURS = r'(?! d[aeo]s? (?!z ?-?swap\b))'
_LIVE_PT = (r'(?:lancou|lancaram|abriu|abriram|saiu|esta no ar|ta no ar|esta funcionando|ta funcionando|funciona|'
            r'da (?:pra|para) usar|posso usar|consigo usar|posso (?:fazer|testar)|esta disponivel|ta disponivel|'
            r'esta liberad\w*|ta liberad\w*|esta abert[oa]|ta abert[oa])')
_SUBJECT_PT = (r'\b(?:z ?-?swap|swap|ponte|bridge|(?:plataforma|site|app|aplicativo|sistema|projeto|terminal)'
               + _OURS + r')\b')
_WHEN_USE_PT = (r'quando (?:eu )?(?:posso|vou poder|da (?:pra|para)|consigo|poderei|podemos|poderemos) '
                r'(?:comecar a )?usar')
_OPEN_PT = r'^[\W_]*(?:e |mas |entao |gente,? |pessoal,? |galera,? )?'
_LIVE_ES = (r'(?:lanzo|lanzaron|abrio|abrieron|salio|esta (?:disponible|funcionando|en linea|abiert[oa])|funciona|'
            r'se puede usar|puedo usar)')
_SUBJECT_ES = (r'\b(?:z ?-?swap|swap|puente|bridge|(?:plataforma|app|aplicacion|sitio|proyecto)'
               r'(?! de (?!z ?-?swap\b)))\b')
_SUBJECT_EN = (r'\b(?:z ?-?swap|the platform|the app|the site|the website|the swap|swaps?|the bridge|the project|'
               r'the terminal)\b')

# (name, pattern over the folded question, approved heading[, focus]). First
# match wins, so narrow intents come before broad ones. A focus keeps only the
# paragraphs of a shared section that talk about the asked thing.
INTENTS: tuple[tuple[str, re.Pattern[str], str, re.Pattern[str] | None], ...] = tuple(
    (spec[0], re.compile(spec[1]), spec[2], re.compile(spec[3]) if len(spec) > 3 else None)
    for spec in (
        ('wallet_drained',
         r'\b(?:carteira|wallet|fundos|saldo)\b.{0,30}\b(?:drenad\w*|esvaziad\w*|roubad\w*|hackead\w*|'
         r'invadid\w*|sumi(?:u|ram)|zer(?:ou|ad\w*))\b|\b(?:tokens?|moedas|cripto\w*)\b.{0,30}'
         r'\b(?:drenad\w*|roubad\w*|hackead\w*)\b|\b(?:drenaram|esvaziaram|roubaram|hackearam|limparam)\b|'
         r'\b(?:revog\w*|remov\w*|tirar)\b.{0,25}\b(?:aprovac\w*|permiss\w*|autorizac\w*|allowance)\b|'
         r'\baprovac\w* maliciosa\b',
         'Carteira drenada ou aprovação maliciosa'),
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
        # "já lançou?", "está no ar?", "já posso usar?" (2026-12-21): the same
        # launch answer. Never about the whitelist or the group, which are
        # open, so those words keep their own answers.
        ('live_status',
         r'^(?!.*\b(?:whitelist|lista branca|early access|acesso antecipado|bifrost|founder|inscri\w*|'
         r'cadastr\w*|venda|mint|panteao|carteira|wallet|e-?mail|email|link|convite|telegram|grupo|'
         + _OTHER_PLATFORMS + r')\b)(?:'
         # the whole message: "já lançou?", "está no ar?", "quando posso usar?", "tem data?"
         + _OPEN_PT + r'(?:ja|ainda nao) ' + _LIVE_PT + r'(?: (?:ai|aqui|ja|ainda))?\W*$|'
         + _OPEN_PT + r'(?:ja )?(?:esta|ta) no ar\W*$|'
         + _OPEN_PT + _WHEN_USE_PT + r'\W*$|'
         + _OPEN_PT + r'(?:ja )?tem data(?: definida| marcada| prevista)?\W*$|'
         # or about Z-SWAP: "a plataforma já funciona?", "o swap já está disponível?"
         r'(?=.*' + _SUBJECT_PT + r').*(?:\bja ' + _LIVE_PT + r'\b|\b(?:esta|ta|estao) (?:disponive(?:l|is)|'
         r'liberad\w*|funcionando|no ar|abert[oa])\b|\b' + _WHEN_USE_PT + r'\b))',
         'Quando a Z-SWAP lança'),
        ('email_missing',
         r'\bnao (?:recebi|chegou|veio|achei|encontrei)\b.{0,40}\b(?:e-?mail|email|link|confirmacao)\b|'
         r'\b(?:e-?mail|email)\b.{0,30}\bnao (?:chegou|veio)\b|'
         r'\breenvi\w*\b.{0,30}\b(?:e-?mail|email|link|confirmacao)\b|'
         r'\bcomo (?:eu )?(?:confirmo|confirmar|confirma)\b.{0,20}\b(?:e-?mail|email|inscricao|cadastro)\b|'
         r'\bconfirmar (?:o |meu |minha )?(?:e-?mail|email)\b',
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
        ('wallet_connect',
         r'\b(?:como|onde|nao consigo|nao (?:da|deu) pra|ajuda)\b.{0,25}\b(?:conect\w*|ligar|vincular)\b.{0,25}'
         r'\b(?:carteira|wallet|phantom|metamask|rabby)\b|'
         r'\b(?:carteira|wallet|phantom|metamask|rabby)\b.{0,25}\bnao (?:conecta|conectou|liga|abre)\b',
         'Como conectar a carteira'),
        # "como faço um swap?" went to MÍMIR with "no answer ready" (2026-12-21):
        # how a swap or a bridge works, after the launch answer (_WITH_STATUS).
        # "z-swap" and "zswap" are the product, not a swap.
        ('swap_how',
         r'^(?!.*\b(?:' + _OTHER_PLATFORMS + r')\b).*?(?:'
         r'\b(?:como|onde|quero|posso|da (?:pra|para)|tem como|consigo|ensina\w*|explica\w*|me mostra)\b.{0,30}'
         r'(?:(?<!z-)(?<!z )\bswap(?:s|ar|par|pear|ear)?\b|\bbridges?\b|\bpontes?\b|'
         r'\btroc\w* (?:de |uma |um |as |os |minhas? |meus? )?(?:cripto\w*|moedas?|tokens?|ativos?|sol|eth|btc|'
         r'usdt|usdc|bnb|pol|matic|avax|arb)\b)|'
         r'(?<!z-)(?<!z )\b(?:swap|troca|ponte|bridge)\b.{0,15}\bfunciona\w*\b)',
         'Swaps e pontes'),
        ('early_access_what',
         r'\b(?:o que|que|como funciona\w*|pra que serve|para que serve|explica\w*)\b.{0,20}'
         r'\b(?:early access|acesso antecipado)\b|^(?:o )?(?:early access|acesso antecipado)\W*$',
         'Como funciona o Early Access'),
        ('whitelist_join',
         r'\b(?:como|onde|quero|posso|consigo|da pra|tem como)\b.{0,40}'
         r'\b(?:entr\w*|particip\w*|inscrev\w*|cadastr\w*|faz\w*|funciona\w*)\b.{0,30}\bwhitelist\b|'
         r'\bwhitelist\b.{0,30}\b(?:como (?:entr\w*|faz\w*|funciona\w*)|onde)\b|'
         r'\b(?:join|unirme|unir)\b.{0,20}\bwhitelist\b|'
         r'\b(?:como|onde|quero|posso|consigo)\b.{0,40}\b(?:entr\w*|particip\w*|inscrev\w*|cadastr\w*)\b.{0,30}'
         r'\b(?:early access|acesso antecipado)\b',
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
        # "como funciona a z-swap?": what it is, then the launch answer.
        ('zswap_how',
         r'\bcomo (?:e que |que )?funciona (?:a )?z ?-?swap\b|\bcomo (?:e que |que )?(?:a )?z ?-?swap funciona\b|'
         r'\bo que (?:a )?z ?-?swap faz\b|\b(?:pra|para) que serve (?:a )?z ?-?swap\b|'
         r'\bcomo (?:eu )?(?:faco|posso|consigo|vou) (?:pra |para )?usar (?:a |o )?'
         r'(?:z ?-?swap|(?:plataforma|site|app|aplicativo)' + _OURS + r')\b',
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
_INTENT_HEADINGS = {name: heading for name, _pattern, heading, _focus in INTENTS}

# The same intents asked in English, Spanish or Chinese (2026-12-20). A
# question first tries the patterns of its own language, then the others; the
# reply is always in the question's language.
_INTENTS_I18N: dict[str, dict[str, str]] = {
    'wallet_drained': {
        'en': r'\b(?:wallet|funds|balance)\b.{0,30}\b(?:drained|emptied|stolen|hacked|compromised|gone|'
              r'disappeared|vanished)\b|\b(?:tokens?|coins|crypto)\b.{0,30}\b(?:drained|stolen)\b|'
              r'\b(?:drained|emptied|hacked) my\b|\b(?:stole|drained) (?:my|all)\b|'
              r'\brevok\w*\b.{0,25}\b(?:approval|allowance|permission)s?\b|'
              r'\bmalicious (?:approval|signature|contract)s?\b',
        'es': r'\b(?:billetera|cartera|wallet|fondos|saldo)\b.{0,30}\b(?:vaciad\w*|drenad\w*|robad\w*|'
              r'hackead\w*|desaparec\w*|comprometid\w*)\b|\b(?:tokens?|monedas|cripto\w*)\b.{0,30}'
              r'\b(?:robad\w*|drenad\w*)\b|\bme (?:vaciaron|robaron|drenaron|hackearon)\b|'
              r'\brevoc\w*\b.{0,25}\b(?:aprobacion\w*|permiso\w*|autorizacion\w*)\b|'
              r'\baprobacion\w* maliciosa\w*\b',
        'zh': r'(?:钱包|资金|资产|余额).{0,8}(?:被盗|被清空|被掏空|被黑|被转走|不见了|没了|丢了|被偷)|'
              r'(?:代币|币).{0,6}(?:被盗|被转走|被偷)|被盗了|撤销.{0,4}授权|取消.{0,4}授权|恶意(?:授权|签名|合约)',
    },
    'whitelist_cost': {
        'en': r'\b(?:how much|cost|costs|price|fee|pay|paid|free|charge\w*)\b.{0,40}\bwhitelist\b|'
              r'\bwhitelist\b.{0,40}\b(?:cost|costs|free|pay|paid|price|fee|charge\w*)\b',
        'es': r'\b(?:cuanto cuesta|cuesta|costo|coste|precio|pagar|pago|gratis|gratuit\w*|cobra\w*)\b.{0,40}'
              r'\b(?:whitelist|inscripcion|lista blanca)\b|\b(?:whitelist|inscripcion|lista blanca)\b.{0,40}'
              r'\b(?:cuesta|costo|coste|precio|pagar|pago|gratis|gratuit\w*|cobra\w*)\b',
        'zh': r'(?:白名单|whitelist|报名|登记).{0,12}(?:多少钱|收费|费用|免费|付费|要钱|花钱|价格)|'
              r'(?:多少钱|收费|费用|免费|付费|要钱|花钱).{0,12}(?:白名单|whitelist|报名)',
    },
    'whitelist_guarantee': {
        'en': r'\b(?:guarantee\w*|spot|priority|assured)\b.{0,50}\b(?:sale|founder|whitelist|mint|pass)\b|'
              r'\b(?:whitelist|bifrost)\b.{0,40}\bguarantee\w*',
        'es': r'\b(?:garantiz\w*|garantia|cupo|plaza|prioridad)\b.{0,50}\b(?:venta|founder|whitelist|mint|pase)\b|'
              r'\b(?:whitelist|bifrost)\b.{0,40}\bgarantiz\w*',
        'zh': r'(?:保证|确保|一定能|优先|名额|资格).{0,20}(?:购买|销售|发售|founder|mint|白名单|whitelist)|'
              r'(?:白名单|whitelist).{0,20}(?:保证|确保|一定|优先|名额)',
    },
    'sale_when': {
        'en': r'\bwhen\b.{0,40}\b(?:sale|mint|sell|selling)\b|\b(?:sale|mint) date\b|\bwhen\b.{0,40}\bfounder ?pass\b',
        'es': r'\bcuando\b.{0,40}\b(?:venta|mint|vender|a la venta)\b|\b(?:fecha|dia)\b.{0,20}'
              r'\b(?:de la venta|del mint)\b|\bcuando\b.{0,40}\bfounder ?pass\b',
        'zh': r'(?:什么时候|何时|哪天|几号|多久).{0,20}(?:开售|发售|销售|开卖|开放购买|mint|铸造|founder)|'
              r'(?:开售|发售|销售|mint).{0,10}(?:时间|日期|什么时候)',
    },
    'launch_when': {
        'en': r'\bwhen\b.{0,30}\b(?:launch\w*|open\w*|release\w*|go live|going live|start\w*)\b|\blaunch date\b',
        'es': r'\bcuando\b.{0,30}\b(?:lanza\w*|lanzamiento|abre|abrira|va a abrir|empieza|comienza|sale|saldra|'
              r'estrena)\b|\bfecha de lanzamiento\b',
        'zh': r'(?:什么时候|何时|哪天|多久).{0,20}(?:上线|推出|发布|开放|启动|开始|正式)|(?:上线|发布|推出)(?:时间|日期)',
    },
    'live_status': {
        'en': r'^(?!.*\b(?:whitelist|early access|bifrost|founder|sale|mint|sign ?up|wallet|e-?mail|email|link|'
              r'invite|telegram|group|' + _OTHER_PLATFORMS + r')\b)(?:'
              r'[\W_]*(?:so |and |ok,? )?(?:is it|is this|are we|are you) (?:already )?(?:live|launched|out|online)'
              r'(?: yet| now| already)?\W*$|'
              r'[\W_]*(?:so |and )?(?:has|did) (?:it|this) (?:already )?(?:launch(?:ed)?|go live|gone live|'
              r'release[ds]?|open(?:ed)?)(?: yet)?\W*$|'
              r'[\W_]*(?:so |and )?can (?:i|we) (?:already )?use it(?: yet| now| already)?\W*$|'
              r'[\W_]*(?:so |and )?when can (?:i|we) (?:start )?us(?:e|ing) it\W*$|'
              r'[\W_]*(?:so |and )?is there a (?:launch )?date(?: yet)?\W*$|'
              r'.*\bis there a launch date\b|'
              r'(?=.*' + _SUBJECT_EN + r').*(?:\b(?:is|are|has|did)\b.{0,25}\b(?:live|launched|out|available|open|'
              r'working|online|released|up and running)\b|\bcan (?:i|we) (?:already )?(?:use|try)\b|'
              r'\bwhen can (?:i|we) (?:start )?us(?:e|ing)\b))',
        'es': r'^(?!.*\b(?:whitelist|lista blanca|early access|acceso anticipado|bifrost|founder|venta|mint|'
              r'inscrip\w*|registr\w*|billetera|cartera|wallet|correo|e-?mail|enlace|link|invitacion|telegram|'
              r'grupo|' + _OTHER_PLATFORMS + r')\b)(?:'
              r'[\W_]*(?:y |entonces |pues )?ya ' + _LIVE_ES + r'\W*$|'
              r'[\W_]*(?:y |entonces )?(?:ya )?hay fecha\W*$|'
              r'[\W_]*(?:y |entonces )?cuando (?:puedo|podre|podemos|se puede) usar(?:lo|la)?\W*$|'
              r'(?=.*' + _SUBJECT_ES + r').*(?:\bya ' + _LIVE_ES + r'\b|\b(?:esta|estan) (?:disponibles?|'
              r'funcionando|en linea|abiert[oa]s?)\b|\bcuando (?:puedo|podre|podemos|se puede) usar\b))',
        'zh': r'^(?!.*(?:白名单|抢先体验|早期访问|bifrost|founder|发售|开售|报名|钱包|邮件|链接|邀请|电报|群|币安|'
              r'binance|uniswap|okx))(?:z ?-?swap|平台|网站|这个平台|这个|app|应用|项目)?\s*(?:已经|现在)?'
              r'(?:上线了吗|上线了没有?|能用了吗|可以用了吗|现在能用吗|开放了吗|发布了吗|什么时候能用|什么时候可以用|'
              r'有日期吗)[？?！!。.\s]*$',
    },
    'email_missing': {
        'en': r"\b(?:didn'?t|did not|haven'?t|have not|never|no)\b.{0,20}\b(?:get|got|receive\w*|arriv\w*|find|"
              r"found|see|come)\b.{0,40}\b(?:e-?mail|email|link|confirmation)\b|\b(?:e-?mail|email|confirmation)\b"
              r".{0,40}\b(?:not|never|didn'?t)\b.{0,15}\b(?:arriv\w*|come|came|show\w*)\b|"
              r"\bresend\w*\b.{0,30}\b(?:e-?mail|email|link|confirmation)\b|"
              r"\bhow (?:do|can) i confirm\b.{0,25}\b(?:e-?mail|email|sign-?up|registration)\b|"
              r"\bconfirm (?:my |the )?(?:e-?mail|email)\b",
        'es': r'\bno (?:me )?(?:llego|llega|recibi|he recibido|encuentro|encontre|veo|aparece)\b.{0,40}'
              r'\b(?:e-?mail|email|correo|enlace|link|confirmacion)\b|\b(?:e-?mail|email|correo)\b.{0,30}'
              r'\bno (?:me )?(?:llego|llega|aparece)\b|\breenvi\w*\b.{0,30}\b(?:e-?mail|email|correo|enlace|link|'
              r'confirmacion)\b|\bcomo (?:confirmo|confirmar|puedo confirmar)\b.{0,25}\b(?:correo|e-?mail|email|'
              r'inscripcion)\b|\bconfirmar (?:mi |el )?(?:correo|e-?mail|email)\b',
        'zh': r'(?:没收到|没有收到|收不到|没看到|找不到|未收到).{0,15}(?:邮件|邮箱|确认|链接|email)|'
              r'(?:邮件|确认邮件|确认链接).{0,10}(?:没来|没到|收不到|没收到)|重新发送.{0,10}(?:邮件|链接)|'
              r'(?:怎么|如何|怎样).{0,4}确认.{0,6}(?:邮箱|邮件|email|e-?mail)|确认(?:我的)?(?:邮箱|邮件)',
    },
    'telegram_link': {
        'en': r"\b(?:link|button)\b.{0,40}\b(?:expired|expire\w*|not work\w*|doesn'?t work|does not work|"
              r"won'?t open|invalid|broken|isn'?t working)\b",
        'es': r'\b(?:enlace|link|boton)\b.{0,40}\b(?:expir\w*|vencid\w*|caduc\w*|no funciona\w*|no abre|'
              r'invalid\w*|no sirve)\b',
        'zh': r'(?:链接|按钮).{0,15}(?:过期|失效|打不开|无效|不能用|用不了|没反应)',
    },
    'bifrost_refused': {
        'en': r"\b(?:refus\w*|reject\w*|denied|declin\w*|not (?:accept\w*|approv\w*|let in|allowed))\b.{0,40}"
              r"\b(?:group|bifrost|entry|request|community)\b|\b(?:can'?t|cannot|couldn'?t|unable to) "
              r"(?:get in|join|enter)\b|\b(?:group|bifrost|request)\b.{0,40}\b(?:refus\w*|reject\w*|denied|declin\w*)",
        'es': r'\b(?:rechaz\w*|denegad\w*|negad\w*|no (?:me )?(?:aceptan|aceptaron|aprobaron|dejan|dejaron))\b'
              r'.{0,40}\b(?:grupo|bifrost|entrada|solicitud|comunidad)\b|\bno (?:puedo|pude|consigo) entrar\b|'
              r'\b(?:grupo|bifrost|solicitud)\b.{0,40}\b(?:rechaz\w*|denegad\w*)',
        'zh': r'(?:被拒|拒绝|没通过|不通过).{0,20}(?:群|bifrost|申请|加入|入群)|'
              r'(?:进不去|无法加入|加不进|加不了)(?:群|bifrost|社区|telegram)|'
              r'(?:群|bifrost|入群申请).{0,15}(?:被拒|拒绝|没通过|进不去|加不了|加不进)',
    },
    'bifrost_rules': {
        'en': r'\brules?\b.{0,30}\bbifrost\b|\bbifrost\b.{0,20}\brules?\b',
        'es': r'\b(?:reglas?|normas?)\b.{0,30}\bbifrost\b',
        'zh': r'bifrost.{0,10}(?:规则|群规)|(?:规则|群规).{0,10}bifrost',
    },
    'bifrost_join': {
        'en': r'\b(?:how|where|can i|want to)\b.{0,30}\b(?:join|enter|get into|access|get in)\b.{0,30}'
              r'\b(?:bifrost|private group|whitelist group)\b|\b(?:link|invite|invitation)\b.{0,30}'
              r'\b(?:bifrost|whitelist group|private group)\b|\b(?:how|where|when)\b.{0,30}\b(?:get|receive)\b'
              r'.{0,20}\binvit\w*',
        'es': r'\b(?:como|donde|quiero|puedo)\b.{0,30}\b(?:entr\w*|acced\w*|unirme|unir|particip\w*)\b.{0,30}'
              r'\b(?:bifrost|grupo privado|grupo de la whitelist)\b|\b(?:enlace|link|invitacion)\b.{0,30}'
              r'\b(?:bifrost|grupo de la whitelist|grupo privado)\b|\b(?:como|donde|cuando)\b.{0,30}'
              r'\b(?:recibo|recibir|consigo|obtengo|llega)\b.{0,20}\binvitacion\b',
        'zh': r'(?:怎么|如何|怎样|在哪).{0,10}(?:加入|进入|进|申请).{0,10}(?:bifrost|私人群|私密群|群组)|'
              r'bifrost.{0,10}(?:怎么进|怎么加入|链接|邀请)|邀请链接|入群链接',
    },
    'bifrost_what': {
        'en': r'\bwhat\b.{0,15}\bbifrost\b|^bifrost\W*$',
        'es': r'\bque\b.{0,15}\bbifrost\b|^bifrost\W*$',
        'zh': r'bifrost.{0,6}(?:是什么|是啥|什么意思|是干嘛的)|什么是\s*bifrost',
    },
    'after_signup': {
        'en': r'\bi (?:already |just )?(?:signed up|registered|applied|subscribed)\b|'
              r'\b(?:already|just) (?:signed up|registered|applied)\b|'
              r"\b(?:next step|what now|what'?s next)\b.{0,30}\b(?:whitelist|sign ?up|registration)\b|"
              r'\b(?:whitelist|signed up)\b.{0,30}\b(?:what now|what next|next step)',
        'es': r'\b(?:ya )?me inscribi\b|\bya (?:hice|firme|complete)\b.{0,30}\b(?:inscripcion|whitelist|registro)\b|'
              r'\b(?:siguiente paso|proximo paso|que sigue|y ahora que)\b.{0,30}\b(?:whitelist|inscripcion|registro)\b',
        'zh': r'(?:已经|刚刚|刚|我)(?:报名|登记|注册|加入白名单|进白名单|申请)了?.{0,15}(?:然后|接下来|下一步|现在|怎么办|呢)|'
              r'(?:报名|登记|注册)(?:之后|以后|完)(?:呢|怎么办|做什么|下一步)?',
    },
    'member_area': {
        'en': r"\bmembers?'? area\b",
        'es': r'\barea (?:de|del) miembros?\b',
        'zh': r'会员区|会员专区|成员区',
    },
    'delete_signup': {
        'en': r'\b(?:delete|remove|cancel|erase|withdraw)\b.{0,40}\b(?:sign[ -]?up|registration|whitelist|application|'
              r'my data)\b',
        'es': r'\b(?:borr\w*|elimin\w*|cancel\w*|quit\w*|retir\w*)\b.{0,40}\b(?:inscripcion|whitelist|registro|'
              r'mis datos)\b',
        'zh': r'(?:删除|取消|注销|撤销|退出).{0,10}(?:报名|登记|白名单|注册|whitelist|我的数据)',
    },
    'referral': {
        'en': r'\b(?:refer|referral|invite)\b.{0,30}\b(?:friends?|people|someone|whitelist|others)\b|'
              r'\breferral (?:link|code)\b',
        'es': r'\b(?:invitar|referir|recomendar|referido\w*)\b.{0,30}\b(?:amig\w*|personas?|alguien|whitelist)\b|'
              r'\b(?:enlace|codigo|link) de (?:referido|invitacion)\b',
        'zh': r'(?:邀请|推荐)(?:朋友|好友|别人)|邀请码|推荐码|推荐链接',
    },
    'wallet_choice': {
        'en': r'\b(?:which|what|need|must|use|accept\w*|support\w*)\b.{0,40}\bwallet\b.{0,40}'
              r'\b(?:whitelist|sign ?up|solana|evm)\b|\bwallet\b.{0,20}\b(?:evm|solana)\b.{0,30}'
              r'\b(?:whitelist|work|accepted|supported)\b',
        'es': r'\b(?:cual|que|necesito|tengo que|sirve|acepta\w*|usar|uso)\b.{0,40}\b(?:billetera|cartera|wallet)\b'
              r'.{0,40}\b(?:whitelist|inscripcion|solana|evm)\b|\b(?:billetera|cartera|wallet)\b.{0,20}'
              r'\b(?:evm|solana)\b.{0,30}\b(?:whitelist|sirve|funciona|acepta)\b',
        'zh': r'(?:哪个|什么|哪种|用什么|需要).{0,10}钱包.{0,15}(?:白名单|报名|solana|evm|whitelist)|'
              r'(?:白名单|报名|whitelist).{0,15}(?:哪个|什么|哪种|用什么)钱包',
    },
    'wallet_connect': {
        'en': r"\b(?:connect\w*|link)\b.{0,30}\b(?:wallet|phantom|metamask|rabby)\b|\b(?:wallet|phantom|metamask)\b"
              r".{0,30}\b(?:won'?t connect|not connect\w*|doesn'?t connect|can'?t connect|connection)\b",
        'es': r'\b(?:conect\w*|vincular)\b.{0,30}\b(?:billetera|cartera|wallet|phantom|metamask)\b|'
              r'\b(?:billetera|cartera|wallet)\b.{0,30}\b(?:no conecta|no se conecta|conexion)\b',
        'zh': r'(?:连接|连不上|无法连接|连接不上|绑定).{0,10}(?:钱包|phantom|metamask)|'
              r'钱包.{0,10}(?:连接|连不上|无法连接|连接不上)',
    },
    'swap_how': {
        'en': r'^(?!.*\b(?:' + _OTHER_PLATFORMS + r')\b).*?(?:'
              r'\b(?:how|where|can i|want to|show me|explain)\b.{0,30}(?:(?<!z-)(?<!z )\bswap(?:s|ping|ped)?\b|'
              r'\bbridg\w*\b|\b(?:exchange|convert|trade) (?:my )?(?:crypto\w*|coins?|tokens?|assets?)\b)|'
              r'(?<!z-)(?<!z )\b(?:swaps?|swapping|bridg\w*)\b.{0,20}\bwork\w*\b)',
        'es': r'^(?!.*\b(?:' + _OTHER_PLATFORMS + r')\b).*?(?:'
              r'\b(?:como|donde|puedo|quiero|explica\w*)\b.{0,30}(?:(?<!z-)(?<!z )\bswap\w*\b|\bpuentes?\b|'
              r'\bbridge\b|\b(?:cambi\w*|intercambi\w*|convert\w*) (?:mis |de )?(?:cripto\w*|monedas?|tokens?|'
              r'activos?)\b)|(?<!z-)(?<!z )\b(?:swap|intercambio|puente)\b.{0,15}\bfunciona\w*\b)',
        'zh': r'^(?!.*(?:uniswap|币安|binance|okx|欧易|pancake|metamask|phantom)).*?(?:'
              r'(?:怎么|如何|怎样|在哪).{0,10}(?:兑换|换币|交换代币|swap|跨链|桥接)|'
              r'(?:兑换|换币|swap|跨链|桥接).{0,8}(?:怎么|如何|怎样|运作|操作))',
    },
    'early_access_what': {
        'en': r'\b(?:what|how does|how do|explain)\b.{0,20}\bearly access\b|\bearly access\b.{0,20}'
              r'\b(?:work|works|mean|about)\b|^(?:the )?early access\W*$',
        'es': r'\b(?:que|como funciona|explica\w*|para que sirve)\b.{0,20}\b(?:early access|acceso anticipado)\b|'
              r'^(?:el )?(?:early access|acceso anticipado)\W*$',
        'zh': r'(?:抢先体验|早期访问|提前体验|early access).{0,8}(?:是什么|是啥|怎么运作|怎么回事|是干嘛的|如何运作)|'
              r'(?:什么是|介绍一下)\s*(?:抢先体验|早期访问|提前体验|early access)',
    },
    'whitelist_join': {
        'en': r'\b(?:how|where|can i|want to)\b.{0,40}\b(?:join|enter|get on|get into|sign up|signup|register|'
              r'apply|participate)\b.{0,30}\b(?:whitelist|early access)\b|\bwhitelist\b.{0,30}'
              r'\b(?:how (?:to|do i|does it)|sign ?up|register|apply|where)\b|\bjoin\b.{0,20}\bwhitelist\b',
        'es': r'\b(?:como|donde|quiero|puedo)\b.{0,40}\b(?:entr\w*|particip\w*|inscrib\w*|registr\w*|unirme|unir|'
              r'apunt\w*)\b.{0,30}\b(?:whitelist|lista blanca|early access|acceso anticipado)\b|'
              r'\b(?:whitelist|lista blanca)\b.{0,30}\b(?:como (?:entro|me inscribo|funciona)|donde)\b',
        'zh': r'(?:怎么|如何|怎样|在哪|想).{0,10}(?:加入|进入|报名|登记|申请|参加|注册).{0,10}'
              r'(?:白名单|whitelist|抢先体验|早期访问|early access)|(?:白名单|whitelist).{0,10}(?:怎么|如何|在哪)',
    },
    'whitelist_what': {
        'en': r"\bwhat\b.{0,15}\bwhitelist\b|^whitelist\W*$|\bwhat'?s the (?:point|purpose) of the whitelist\b",
        'es': r'\bque\b.{0,15}\b(?:whitelist|lista blanca)\b|\bpara que sirve\b.{0,20}\b(?:whitelist|lista blanca)\b|'
              r'^whitelist\W*$',
        'zh': r'(?:白名单|whitelist).{0,8}(?:是什么|是啥|有什么用|干嘛的|什么意思)|什么是\s*(?:白名单|whitelist)',
    },
    'zion_what': {
        'en': r'\b(?:who|what) is zion\b|\bwho are you\b|\bwhat are you\b',
        'es': r'\b(?:quien|que) es (?:el )?zion\b|\bquien eres\b',
        'zh': r'zion.{0,6}(?:是谁|是什么|是啥)|你是谁|什么是\s*zion',
    },
    'custody': {
        'en': r'\b(?:hold|holds|custod\w*|keep|keeps|store|stores|access to)\b.{0,30}\b(?:my )?(?:funds|money|'
              r'crypto\w*|coins|keys?|seed|balance)\b|\bnon-?custodial\b|\b(?:is|isn.?t) (?:it|z ?-?swap|the platform|this) (?:a )?(?:non-?)?custodial\b',
        'es': r'\b(?:guarda\w*|custodi\w*|se queda con|tiene acceso)\b.{0,30}\b(?:mis )?(?:fondos|dinero|cripto\w*|'
              r'monedas|claves?|llaves?|seed|saldo)\b|\b(?:es|no es) custodi\w*\b|\bno custodi\w*\b',
        'zh': r'(?:托管|保管|掌控|控制|拿着|接触).{0,10}(?:资金|钱|资产|私钥|助记词)|非托管|是否托管|托管吗|'
              r'是托管的|托管的吗|托管式|托管型|托管平台',
    },
    'zswap_how': {
        'en': r'\bhow does z ?-?swap work\b|\bhow z ?-?swap works\b|'
              r'\bhow (?:do|can) i use (?:the )?(?:platform|z ?-?swap|site|app)\b',
        'es': r'\bcomo funciona z ?-?swap\b|'
              r'\bcomo (?:uso|puedo usar|se usa) (?:la )?(?:z ?-?swap|(?:plataforma|app)(?! de (?!z ?-?swap\b)))\b',
        'zh': r'z ?-?swap.{0,6}(?:怎么运作|如何运作|是怎么运作的|怎么用)',
    },
    'zswap_what': {
        'en': r'\bwhat is (?:the )?z ?-?swap\b|\bwhat does z ?-?swap do\b|\btell me about z ?-?swap\b',
        'es': r'\bque es z ?-?swap\b|\bque hace z ?-?swap\b',
        'zh': r'z ?-?swap.{0,6}(?:是什么|是啥|是干嘛的|做什么)|什么是\s*z ?-?swap|介绍一下\s*z ?-?swap',
    },
    'safety': {
        'en': r'\bis (?:it|z ?-?swap|the platform|this) (?:safe|secure|legit|a scam|trustworthy)\b|\bis a scam\b|'
              r'\b(?:z ?-?swap|platform|site)\b.{0,15}\b(?:safe|secure|legit|scam|trustworthy)\b',
        'es': r'\b(?:es|son) (?:segur[oa]|confiable|fiable|legit\w*|una estafa|estafa)\b|'
              r'\b(?:z ?-?swap|plataforma|sitio)\b.{0,15}\b(?:segur\w*|confiable|estafa|legit\w*)\b',
        'zh': r'安全吗|靠谱吗|可靠吗|是骗局|是不是骗|正规吗|可信吗|合法吗',
    },
    'report': {
        'en': r'\breport\w*\b',
        'es': r'\b(?:denunci\w*|report\w*)\b',
        'zh': r'举报|报告.{0,4}消息|投诉.{0,4}消息',
    },
    'official_channels': {
        'en': r'\bofficial (?:site|website|link|channel|page|domain|profile|account)s?\b|'
              r'\b(?:site|website|link|channel|domain)\b.{0,20}\bofficial\b',
        'es': r'\b(?:sitio|pagina|web|enlace|link|canal|canales|dominio|perfil|cuenta)\b.{0,20}\boficia\w*',
        'zh': r'官方(?:网站|网址|链接|渠道|频道|账号|推特|群)|官网',
    },
    'founder_pass': {
        'en': r'\bfounder\s*pass\b',
        'es': r'\bfounder\s*pass\b',
        'zh': r'founder\s*pass|创始人通行证|创始通行证',
    },
    'plan_price': {
        'en': r'\b(?:how much|price|cost|monthly)\b.{0,30}\b(?:plan|plans|subscription|pro|trader|pilot|hird)\b|'
              r'\b(?:plan|subscription)\b.{0,30}\b(?:cost|price|how much)\b',
        'es': r'\b(?:cuanto|precio|valor|mensualidad|cuesta)\w*\b.{0,30}\b(?:plan|planes|suscripcion|pro|trader|'
              r'pilot|hird)\b|\b(?:plan|suscripcion)\b.{0,30}\b(?:cuesta|precio|valor)\b',
        'zh': r'(?:套餐|计划|订阅|plan|pro|trader|pilot|hird).{0,10}(?:多少钱|价格|费用|月费|收费)|'
              r'(?:多少钱|价格|月费).{0,10}(?:套餐|订阅|plan)',
    },
    'plans': {
        'en': r'\b(?:what|which|how many)\b.{0,15}\bplans\b|\bplans (?:available|are there)\b',
        'es': r'\b(?:cuales|que|cuantos)\b.{0,15}\bplanes\b|\bplanes (?:de|disponibles|existen)\b',
        'zh': r'(?:有哪些|哪些|几种|什么)(?:套餐|计划|订阅方案|方案|plan)',
    },
    'bancada': {
        'en': r'\b(?:workbench|lab|laboratory)\b',
        'es': r'\b(?:laboratorio|banco de pruebas)\b',
        'zh': r'实验室|工作台',
    },
}
_INTENT_PATTERNS: dict[str, dict[str, re.Pattern[str]]] = {
    name: {language: re.compile(pattern) for language, pattern in patterns.items()}
    for name, patterns in _INTENTS_I18N.items()
}
# The paragraphs a focused intent keeps, in each language of the section.
_FOCUS_I18N: dict[str, dict[str, re.Pattern[str]]] = {
    'founder_pass': {'en': re.compile(r'(?i)founder|sale'), 'es': re.compile(r'(?i)founder|venta'),
                     'zh': re.compile(r'founder|销售|发售')},
    'plan_price': {'en': re.compile(r'(?i)planned|future'), 'es': re.compile(r'(?i)planead|planificad|futur|previst'),
                   'zh': re.compile(r'计划|未来|规划')},
}


# Reasoning the reviewed sections do not hold ready-made: a why, a comparison,
# a relation between two subjects, a hypothetical. Paired with "no confident
# local answer", this is what "difícil" means for the paid consultation.
_REASONING = re.compile(
    r'\b(?:por ?que|pq|why|diferenca\w*|diferente\w*|compar\w*|vs|versus|explique|explica\w* melhor|'
    r'relaciona\w*|relacao|impact\w*|afeta\w*|vantage\w*|desventage\w*|qual (?:e )?(?:o |a )?melhor|'
    r'vale mais|e se|what if|how does .{1,40} compare|which is better)\b'
)
_REASONING_I18N = re.compile(
    r'\b(?:difference\w*|different|better|advantage\w*|disadvantage\w*|pros and cons|affect\w*|relation\w*|'
    r'diferencia\w*|ventaja\w*|desventaja\w*|cual es (?:el |la )?mejor|que pasa si|y si|afecta\w*|relacion\w*)\b|'
    r'为什么|区别|不同|差别|比较|对比|哪个好|哪个更好|优缺点|优势|劣势|如果|影响|关系'
)
_SPECIFIC_TOPICS = re.compile(
    r'\b(?:taxa\w*|fee\w*|rede\w*|ponte\w*|bridge\w*|plano\w*|founder|whitelist|bifrost|bancada|dca|'
    r'autopilot|corretora\w*|cex|carteira\w*|wallet\w*|token|zetta|swap|terminal)\b'
)
_SPECIFIC_TOPICS_I18N = re.compile(
    r'\b(?:comision\w*|network\w*|red|redes|puente\w*|plan|plans|planes|billetera\w*|cartera\w*|exchange\w*)\b|'
    r'手续费|费用|网络|跨链|桥|套餐|白名单|钱包|交易所|代币|兑换'
)


def _word_count(folded: str) -> int:
    return len(re.findall(r'[a-z0-9]+', folded)) + len(re.findall(r'[一-鿿]', folded)) // 2


def question_is_complex(question: str, language: str | None = None) -> bool:
    folded = _LEAD.sub('', fold(question))
    lang = idioma.idioma_suportado(language) or 'pt'
    if lang == 'pt' and language is None:
        lang = idioma.idioma_da_resposta(question)
    if lang == 'pt':
        words = re.findall(r'[a-z0-9]+', folded)
        if len(words) < 4:
            return False
        if _REASONING.search(folded):
            return True
        subjects = {match.group(0)[:5] for match in _SPECIFIC_TOPICS.finditer(folded)}
        return len(subjects) >= 3 and len(words) >= 10
    words = _word_count(folded)
    if words < 4:
        return False
    if _REASONING.search(folded) or _REASONING_I18N.search(folded):
        return True
    subjects = {match.group(0)[:5] for match in _SPECIFIC_TOPICS.finditer(folded)}
    subjects |= {match.group(0)[:5] for match in _SPECIFIC_TOPICS_I18N.finditer(folded)}
    return len(subjects) >= 3 and words >= 10


# Sentences the base addresses to ZION itself ("ZION não deve...") steer a
# model; read out to a member they sound like an internal note. A sentence
# that tells members what is never asked of them ("não devem pedir") stays.
_META = re.compile(
    r'\b(?:zion|esta base|a base)\b[^.]{0,40}\b(?:deve|devem|must|should)\b(?![^.]{0,25}\b(?:pedir|ask)\b)|'
    r'\bnao devem? ser (?:tratad|apresentad|afirmad|atribuid|transformad)\w*|'
    r'\bnao existe autorizacao\b|\bversao factual\b|\bnao publicar\b|\bbase do zion\b'
)
_LIST_ITEM = re.compile(r'^\s*(?:[-*•]|\d+[.)])\s')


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


def translated_blocks(text: str) -> list[str]:
    """The paragraphs of a reviewed translation, one language only."""
    return [block for block in (_clean(part) for part in re.split(r'\n\s*\n', text) if part.strip()) if block]


def _section_blocks(knowledge, chunk, language: str) -> tuple[list[str], str] | None:
    """(paragraphs, heading) of a section in that language, or None."""
    section_in = getattr(knowledge, 'section_in', None)
    if section_in is None:
        return (_paragraphs(chunk.text, english=False), chunk.heading) if language == 'pt' else None
    found = section_in(chunk, language)
    if found is None:
        return None
    heading, text = found
    if language in knowledge.source_languages(chunk.source):
        return _paragraphs(text, english=language == 'en'), heading
    return translated_blocks(text), heading


def _picked(blocks: list[str], focus: re.Pattern[str] | None = None) -> list[int]:
    """Indexes of the paragraphs a reply shows: the focused ones, size-bounded."""
    indexes = list(range(len(blocks)))
    if focus is not None:
        indexes = [index for index in indexes if focus.search(blocks[index])] or indexes
    picked: list[int] = []
    size = 0
    for index in indexes:
        block = blocks[index]
        if picked and size + len(block) + 2 > MAX_REPLY_CHARS:
            break
        picked.append(index)
        size += len(block) + 2
    return picked


def _compose_blocks(blocks: list[str], focus: re.Pattern[str] | None = None) -> str:
    return '\n\n'.join(blocks[index] for index in _picked(blocks, focus)).strip()


def _compose(chunk, *, english: bool, focus: re.Pattern[str] | None = None) -> str:
    return _compose_blocks(_paragraphs(chunk.text, english=english), focus)


def _context(chunk) -> str:
    return f'[Contexto oficial: {chunk.heading}]\n{chunk.text}'


def _validated(text: str, chunks, extra_context: str = '') -> bool:
    if not text:
        return False
    context = '\n\n'.join(_context(chunk) for chunk in chunks)
    if extra_context:
        context = f'{context}\n\n{extra_context}'
    return validate_public_response(text, official_context=context).allowed


def _by_heading(knowledge, agent_id: AgentId):
    found = {}
    for chunk in knowledge.chunks:
        if chunk.authority.allows(agent_id):
            found.setdefault(fold(chunk.heading), chunk)
    return found


def _answer_from(knowledge, chunk, language: str, focus=None) -> str | None:
    """The validated text of a section in the reply language, or None.

    A section in its own language goes through the guard as composed. A
    reviewed translation is bound to the fingerprint of its source
    (knowledge.py), and the guard's rules read Portuguese and English: so the
    guard checks the source paragraphs the reply translates, and the
    translation is shown only when they pass.
    """
    found = _section_blocks(knowledge, chunk, language)
    if found is None:
        return None
    blocks, _heading = found
    picked = _picked(blocks, focus)
    text = '\n\n'.join(blocks[index] for index in picked).strip()
    if not text:
        return None
    sources = knowledge.source_languages(chunk.source) if hasattr(knowledge, 'source_languages') else ('pt',)
    if language in sources:
        return text if _validated(text, (chunk,)) else None
    original = _section_blocks(knowledge, chunk, 'pt' if 'pt' in sources else sources[0])
    if original is None or contains_high_confidence_credential(text):
        return None
    source_blocks = original[0]
    # Same paragraphs when the translation keeps the structure (the tests
    # hold every translation to it); otherwise the whole source section.
    if len(source_blocks) == len(blocks):
        source_text = '\n\n'.join(source_blocks[index] for index in picked)
    else:
        source_text = '\n\n'.join(source_blocks)
    return text if _validated(source_text, (chunk,)) else None


def _intent_matches(name: str, pattern: re.Pattern[str], folded: str, language: str, *, own: bool) -> bool:
    patterns = _INTENT_PATTERNS.get(name, {})
    if own:
        return bool(pattern.search(folded)) if language == 'pt' else bool(
            patterns.get(language) and patterns[language].search(folded))
    others = [pattern] + [compiled for lang, compiled in patterns.items() if lang != language]
    return any(candidate.search(folded) for candidate in others)


def _with_launch_status(knowledge, headings, text: str, chunk, language: str,
                        *, status_first: bool) -> tuple[str, tuple[str, ...]] | None:
    """A product answer joined to the reviewed launch answer, or None."""
    status_chunk = headings.get(fold(LAUNCH_HEADING))
    if status_chunk is None:
        return None
    status = _answer_from(knowledge, status_chunk, language)
    if status is None:
        return None
    parts = (status, text) if status_first else (text, status)
    joined = '\n\n'.join(parts)
    if len(joined) > MAX_REPLY_CHARS:
        # Both halves or neither: the swap answer never goes out without the
        # launch answer, nor cut in the middle.
        return None
    return joined, (chunk.heading, status_chunk.heading)


def _intent_answer(knowledge, headings, name: str, heading: str, focus, language: str):
    """(text, headings) of one intent in the reply language, or None."""
    chunk = headings.get(fold(heading))
    if chunk is None:
        return None
    text = _answer_from(knowledge, chunk, language, focus)
    if text is None:
        return None
    if name in _WITH_STATUS:
        return _with_launch_status(knowledge, headings, text, chunk, language,
                                   status_first=_WITH_STATUS[name])
    return text, (chunk.heading,)


def _generic_group_intent(folded: str, group: str | None) -> str | None:
    """The intent a loose "como funciona?" has in this group, or None."""
    intents = _GROUP_GENERIC_INTENT.get(group or '')
    if intents is None:
        return None
    for kind, patterns in _GENERIC_QUESTIONS.items():
        if any(pattern.search(folded) for pattern in patterns.values()):
            return intents[kind]
    return None


def local_answer(knowledge, question: str, *, agent_id: AgentId | str = AgentId.ZION,
                 language: str | None = None, group: str | None = None,
                 strict: bool = False) -> LocalAnswer | None:
    """The best approved answer the bot can give for free, or None.

    ``language`` is the reply language when the caller already knows it (the
    member's Telegram app, a triage); otherwise the question decides.
    ``group`` (regras.grupo_do_chat) is where the question was asked; with
    it, "quais são as regras?" gets that group's rules (2026-12-21) and a
    loose "como funciona?" gets that group's answer.
    ``strict`` keeps only the curated answers (lists, intents, the group's
    answer): no refusal, scope reply, rules, fee composer or search. It is
    what a group question gets without being addressed to the bot.
    """
    try:
        agent = agent_id if isinstance(agent_id, AgentId) else AgentId(str(agent_id).strip().lower())
    except ValueError:
        return None
    lang = resolve_language(question, language)
    folded = _LEAD.sub('', fold(question))
    if not re.search(r'[^\W_]', folded):
        return None
    if _ADVICE.search(folded) or (lang != 'pt' and _ADVICE_I18N.search(folded)):
        return None if strict else LocalAnswer(advice_refusal(lang), HIGH, 'refusal', language=lang)
    if asks_about_token(question):
        return None if strict else LocalAnswer(token_scope_reply(lang), HIGH, 'scope:token', language=lang)
    rules_request = regras.pergunta_sobre_regras(question) if group is not None else None
    if rules_request is not None:
        if strict:
            return None
        rules_language = rules_request.idioma or lang
        return LocalAnswer(regras.resposta_de_regras(rules_request, group, rules_language), HIGH,
                           f'rules:{rules_request.alvo}', language=rules_language)

    canonical = knowledge.canonical_finite_answer(question, agent_id=agent, language=lang) \
        if lang != 'pt' else knowledge.canonical_finite_answer(question, agent_id=agent)
    if canonical:
        return LocalAnswer(canonical, HIGH, 'canonical', language=lang)

    complex_question = question_is_complex(question, lang)
    headings = _by_heading(knowledge, agent)
    passes = (True,) if lang == 'pt' else (True, False)
    for own in passes:
        for name, pattern, heading, focus in INTENTS:
            if not _intent_matches(name, pattern, folded, lang, own=own):
                continue
            if focus is not None and lang != 'pt':
                focus = _FOCUS_I18N.get(name, {}).get(lang)
            found = _intent_answer(knowledge, headings, name, heading, focus, lang)
            if found is None:
                continue
            confidence = MEDIUM if complex_question and name in BROAD_INTENTS else HIGH
            return LocalAnswer(found[0], confidence, f'intent:{name}', found[1], lang)

    generic = _generic_group_intent(folded, group)
    if generic is not None:
        found = _intent_answer(knowledge, headings, generic, _INTENT_HEADINGS[generic], None, lang)
        if found is not None:
            return LocalAnswer(found[0], HIGH, f'group:{generic}', found[1], lang)

    if strict:
        return None

    fee_question = (_FEE.search(folded) and not _FEE_OTHER_TOPIC.search(folded)) if lang == 'pt' else (
        (_FEE.search(folded) or _FEE_I18N.search(folded))
        and not (_FEE_OTHER_TOPIC.search(folded) or _FEE_OTHER_TOPIC_I18N.search(folded)))
    if fee_question:
        # The host-owned composer always states the whole EVM + Solana ladder,
        # so a tier question gets its own line inside the complete schedule.
        context = knowledge.render_context('quais taxas pago platform fee por plano taxas solana jupiter',
                                           agent_id=agent)
        reply = fee_overview_reply(context, question, lang) if context else None
        if reply:
            return LocalAnswer(reply, MEDIUM if complex_question else HIGH, 'fees', language=lang)

    if lang != 'pt':
        return _translated_retrieval(knowledge, question, folded, lang, agent, complex_question)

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
        text = _answer_from(knowledge, chunk, 'pt')
        if text is not None:
            return LocalAnswer(text, HIGH if strong else MEDIUM, 'retrieval', (chunk.heading,))
    return None


def official_answer(knowledge, question: str, *, language: str | None = None, group: str | None = None,
                    agent_id: AgentId | str = AgentId.ZION, statement: bool = False) -> LocalAnswer | None:
    """The curated, high-confidence answer to a loose question in a group, or None.

    Before 2026-12-21 a group question reached the bot only when it named it,
    replied to it or used a product word, so "como funciona?", "a whitelist é
    grátis?" and "já lançou?" met silence although the base answers them.
    A ``statement`` (no question in it) counts only when it reports a problem
    the base has the steps for ("não recebi o e-mail").
    """
    found = local_answer(knowledge, question, agent_id=agent_id, language=language,
                         group=group, strict=True)
    if found is None or found.confidence != HIGH:
        return None
    intent = found.source.split(':', 1)[-1]
    if intent in _PROBLEM_INTENTS and not _PROBLEM_SUBJECT.search(fold(question)):
        return None
    if statement and intent not in _PROBLEM_INTENTS:
        return None
    return found


def fee_overview_reply(official_context: str, question: str, language: str) -> str | None:
    """The EVM and Solana fee schedule in the reply language, or None.

    Same facts and the same checks as response_guard.public_fee_overview_reply,
    which keeps the Portuguese text.
    """
    if language not in ('en', 'es', 'zh'):
        return public_fee_overview_reply(official_context, question)
    evm = _evm_plan_fees(official_context)
    if set(evm) != set(_EVM_TIERS) or _public_solana_fee_reply(official_context) is None:
        return None
    if language == 'es':
        pct = lambda tier: f'{evm[tier]:.2f} %'.replace('.', ',')  # noqa: E731
    else:
        pct = lambda tier: f'{evm[tier]:.2f}%'  # noqa: E731
    compare = not question.strip() or bool(_FEE_COMPARISON[language].search(fold(question)))
    if language == 'en':
        reply = (
            'It depends on the plan and the route. On the supported EVM routes where the fee is active, the '
            f'platform fee is Free/Thrall {pct("free")}, Pro/Drengr {pct("pro")}, Trader/Berserkr {pct("trader")} '
            f'and Pilot/Einherjar {pct("pilot")}. Eligible Solana routes follow the same ladder: on Jupiter, the fee '
            'applies when USDC or SOL is one side of the swap; other pairs on Jupiter have no such fee, and LI.FI '
            'routes leaving Solana are handled separately. Network and third-party costs may apply on top; check '
            'the route costs before confirming.'
        )
        if compare:
            reply += (" This source doesn't compare fees with other platforms, so I can't say whether Z-SWAP "
                      'charges more or less.')
    elif language == 'es':
        reply = (
            'Depende del plan y de la ruta. En las rutas EVM compatibles donde el cobro está activo, la platform '
            f'fee es Free/Thrall {pct("free")}, Pro/Drengr {pct("pro")}, Trader/Berserkr {pct("trader")} y '
            f'Pilot/Einherjar {pct("pilot")}. En las rutas Solana elegibles vale la misma escala: en Jupiter, el cobro '
            'se aplica cuando USDC o SOL es uno de los lados del swap; los demás pares en Jupiter no tienen esa '
            'tarifa, y las rutas LI.FI que salen de Solana se tratan por separado. Puede haber costos de red y de '
            'terceros aparte; revisa los costos de la ruta antes de confirmar.'
        )
        if compare:
            reply += (' Esta fuente no compara tarifas con otras plataformas, así que no puedo decir si Z-SWAP cobra '
                      'más o menos.')
    else:
        reply = (
            '这取决于套餐和路由。在已启用收费的受支持 EVM 路由上，platform fee 为：'
            f'Free/Thrall {pct("free")}、Pro/Drengr {pct("pro")}、Trader/Berserkr {pct("trader")}、'
            f'Pilot/Einherjar {pct("pilot")}。符合条件的 Solana 路由采用同样的阶梯：在 Jupiter 上，'
            '当兑换的一方是 USDC 或 SOL 时收取该费用；Jupiter 上的其他交易对不收取这项费用；'
            '从 Solana 发出的 LI.FI 路由另行处理。网络费用和第三方费用可能另外产生；确认前请查看该路由的费用。'
        )
        if compare:
            reply += '这份资料没有与其他平台比较费用，所以我无法判断 Z-SWAP 收费更高还是更低。'
    return reply if validate_public_response(reply, official_context=official_context).allowed else None


# -- retrieval over the reviewed translations -----------------------------

_STOP_I18N = frozenset({
    # English
    'what', 'which', 'with', 'from', 'that', 'this', 'does', 'have', 'there', 'about', 'your', 'when', 'where',
    'how', 'can', 'the', 'and', 'for', 'are', 'you', 'will', 'would', 'could', 'should', 'into', 'then', 'than',
    'they', 'them', 'their', 'here', 'just', 'also', 'only', 'some', 'any', 'more', 'most', 'very', 'like',
    'want', 'need', 'know', 'tell', 'please', 'help', 'zion', 'z-swap', 'zswap', 'swap', 'mean', 'meaning',
    # Spanish
    'que', 'como', 'cual', 'cuales', 'donde', 'cuando', 'para', 'por', 'con', 'una', 'uno', 'los', 'las', 'del',
    'esto', 'esta', 'este', 'eso', 'esa', 'ese', 'hay', 'puedo', 'puede', 'quiero', 'necesito', 'tengo', 'tiene',
    'sobre', 'pero', 'mas', 'muy', 'todo', 'todos', 'ustedes', 'usted', 'mis', 'sus', 'nos',
})
_HAN_RUN = re.compile(r'[一-鿿]+')
# Question and function characters: a pair made only of them ("是什", "什么",
# "怎么", "意思") never makes two Chinese texts about the same subject.
_ZH_FUNCTION = frozenset('是什么怎如何哪些个为吗呢吧啊的了有没可以能会要我你他她们这那在和与或请问意思一多少不也都还就才被把给让从到对用做办样种')


def _terms(text: str, language: str) -> set[str]:
    folded = fold(text)
    # The stop list is checked before the plural is cut ("does" is not "doe").
    words = {word[:-1] if len(word) > 3 and word.endswith('s') else word
             for word in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', folded)
             if len(word) >= 3 and word not in _STOP_I18N}
    terms = {word[:6] for word in words if word not in _STOP_I18N}
    if language == 'zh':
        for run in _HAN_RUN.findall(folded):
            terms.update(pair for pair in (run[index:index + 2] for index in range(len(run) - 1))
                         if not (pair[0] in _ZH_FUNCTION and pair[1] in _ZH_FUNCTION))
            if len(run) == 1 and run not in _ZH_FUNCTION:
                terms.add(run)
    return terms


_SUBJECT_GATE_I18N = frozenset({
    'whitelist', 'bifrost', 'signup', 'sign-up', 'registration', 'register', 'registered', 'member', 'members',
    'invite', 'invitation', 'group', 'confirmation', 'confirm', 'email', 'e-mail', 'link', 'telegram', 'sale',
    'mint', 'refer', 'referral', 'delete', 'launch', 'refused', 'rejected', 'early', 'pantheon', 'founder',
    'inscripcion', 'inscribir', 'inscribi', 'registro', 'miembro', 'miembros', 'invitacion', 'grupo',
    'confirmacion', 'confirmar', 'correo', 'enlace', 'venta', 'referido', 'borrar', 'lanzamiento', 'rechazado',
    'rechazada', 'panteon', 'lista',
})
_SUBJECT_GATE_ZH = re.compile(r'白名单|报名|登记|会员|邀请|群|确认|邮件|邮箱|链接|销售|发售|推荐|删除|上线|拒绝|'
                              r'抢先体验|早期访问|万神殿|bifrost|telegram|founder')


def _subject_allowed(chunk, folded: str) -> bool:
    if chunk.source not in SUBJECT_GATED_SOURCES:
        return True
    words = set(re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', folded))
    return bool(words & (SUBJECT_GATED_SOURCES[chunk.source] | _SUBJECT_GATE_I18N)) or bool(
        _SUBJECT_GATE_ZH.search(folded))


def _translated_index(knowledge, language: str, agent: AgentId):
    cache = getattr(knowledge, '_zion_translated_index', None)
    key = (language, agent.value, id(getattr(knowledge, 'translations', None)), len(knowledge.chunks))
    if cache is not None and cache[0] == key:
        return cache[1]
    entries = []
    for chunk in knowledge.chunks:
        if not chunk.authority.allows(agent) or (chunk.source, chunk.heading) in GUIDANCE_SECTIONS:
            continue
        found = _section_blocks(knowledge, chunk, language)
        if found is None:
            continue
        blocks, heading = found
        entries.append((chunk, _terms(heading, language), _terms(' '.join(blocks), language)))
    frequency: dict[str, int] = {}
    for _, head, body in entries:
        for term in head | body:
            frequency[term] = frequency.get(term, 0) + 1
    total = max(1, len(entries))
    weights = {term: math.log(1 + total / count) for term, count in frequency.items()}
    index = (entries, weights)
    try:
        knowledge._zion_translated_index = (key, index)
    except AttributeError:
        pass
    return index


def _translated_retrieval(knowledge, question: str, folded: str, language: str, agent: AgentId,
                          complex_question: bool) -> LocalAnswer | None:
    if not hasattr(knowledge, 'section_in'):
        return None
    entries, weights = _translated_index(knowledge, language, agent)
    asked = _terms(_LEAD.sub('', fold(question)), language)
    if not asked:
        return None
    asked_weight = sum(weights.get(term, 1.0) for term in asked) or 1.0
    ranked = []
    for chunk, head, body in entries:
        shared_head = asked & head
        if not shared_head or not _subject_allowed(chunk, folded):
            continue
        covered = sum(weights.get(term, 1.0) for term in asked & (head | body))
        if len(shared_head) < 2 and covered / asked_weight < TRANSLATED_MIN_COVERAGE:
            # One shared heading word is not enough when the question names
            # something the section never mentions ("join" + "whitelist" is
            # not the AMA section).
            continue
        score = 2 * sum(weights.get(term, 0.0) for term in shared_head) + sum(
            weights.get(term, 0.0) for term in (asked & body) - head)
        ranked.append((score, len(shared_head), chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    for score, shared, chunk in ranked[:3]:
        if score < TRANSLATED_MIN_SCORE:
            break
        strong = score >= TRANSLATED_STRONG_SCORE and shared >= 2 and not complex_question
        text = _answer_from(knowledge, chunk, language)
        if text is None:
            continue
        return LocalAnswer(text, HIGH if strong else MEDIUM, 'retrieval', (chunk.heading,), language)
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
