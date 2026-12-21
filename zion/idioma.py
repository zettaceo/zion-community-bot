"""Idioma de uma mensagem, determinístico e barato.

`detectar` (pt/en/es) serve o privado dos outros agentes desde 2026-11-18: o
modelo pequeno respondia em português a quem escrevia em espanhol.

`idioma_da_resposta` (2026-12-20) decide em que idioma o ZION responde quando
não há IA nenhuma: a base oficial existe em pt, en, es e zh (knowledge/i18n).
O dono pediu: "tem que indentificar o idioma e responder no mesmo indioma".
Ordem: caracteres chineses; outros alfabetos; as palavras e os acentos; num
empate, o idioma do app do Telegram; senão, português.
"""
from __future__ import annotations

import re
import unicodedata

IDIOMAS = ('pt', 'en', 'es', 'zh')

_PALAVRAS = {
    "pt": set("""nao voce voces quero tenho estou esta isso essa esse meu minha nossa nosso como quando tambem
                 obrigado obrigada ola oi pra pro entao mas seu sua do da dos das no na nos nas sim agora
                 tem vai vao pode posso preciso queria gostaria fazer falar alguem equipe porque qual quais""".split()),
    "es": set("""usted ustedes quiero tengo estoy eso esa ese mi mis nuestro nuestra como cuando tambien gracias
                 hola pero su del los las si ahora tiene puede puedo necesito quisiera hacer hablar alguien
                 equipo porque cual cuales les ofrecemos interesa cuanto cuantos pagan hay muy""".split()),
    "en": set("""the you your i my our we is are am can could would what how when where who please thanks
                 thank hello hi with for team want need have has do does will this that it if and pay""".split()),
}


def _fold(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in texto if not unicodedata.combining(c)).lower()


def detectar(texto: str) -> str | None:
    """'pt' | 'en' | 'es' quando há evidência suficiente; None quando é curto/ambíguo."""
    bruto = (texto or "").lower()
    pontos = {"pt": 0.0, "es": 0.0, "en": 0.0}
    if "¿" in bruto or "¡" in bruto or "ñ" in bruto:
        pontos["es"] += 3
    if re.search(r"[çãõ]", bruto):
        pontos["pt"] += 3
    for palavra in re.findall(r"[a-z]+", _fold(texto)):
        for lang, conjunto in _PALAVRAS.items():
            if palavra in conjunto:
                pontos[lang] += 1
    melhor = max(pontos, key=pontos.get)
    ordenados = sorted(pontos.values(), reverse=True)
    if ordenados[0] >= 2 and ordenados[0] - ordenados[1] >= 1:
        return melhor
    return None


# -- idioma da resposta do ZION (pt, en, es, zh) ------------------------------

# Palavras que, numa pergunta comum, só uma das línguas usa (já sem acento).
# Ficam de fora as palavras comuns a duas línguas (como, para, que, entrar,
# funciona, grupo, seguro, gratis) e os nomes do produto (whitelist, early
# access, founder pass, wallet, swap): um brasileiro escreve "early access" e
# um espanhol escreve "como funciona", e isso não diz o idioma de ninguém.
_PALAVRAS_RESPOSTA = {lang: frozenset(words.split()) for lang, words in {
    'pt': """nao voce voces vc vcs sim ola oi obrigado obrigada valeu eu meu minha meus minhas seu sua seus suas
             nosso nossa isso isto esse essa esses essas aquele aquela um uma uns umas o os do da dos das ao aos
             na nas num numa pra pela pelo pelas pelos com sem tambem tb tbm ja ainda agora entao qual quais
             quando quanto quanta quantos quantas onde tem tenho temos estou estao sao foi vai vou pode posso
             podem consigo preciso precisa quero gostaria fazer faco faz fiz falar sei recebi chegou muito muita
             mais carteira taxa taxas inscricao inscrevi cadastro comunidade alguem ninguem tudo coisa e em
             lancamento lanca venda preco custa custo golpe ta bom boa noite mim cade apagar receber recebo
             esqueci pq""",
    'es': """si hola gracias usted ustedes yo mi mis nuestro nuestra el los las del al una un y pero tambien ya
             todavia ahora entonces cual cuales cuando cuanto cuanta cuantos cuantas donde tiene tengo tenemos
             estoy estan son fue voy puede puedo pueden puedes necesito necesita quiero quisiera hacer hago hace
             hice hablar recibi llego llega muy mucho mucha muchos billetera cartera comision comisiones tarifa
             inscripcion comunidad alguien nadie eso esto ese esa es en lanzamiento venta precio cuesta costo
             estafa enlace correo hay con sin buenos buenas tardes noches unirme ayuda ayudame borrar recibo
             olvide sirve""",
    'en': """the an is are am was were be been do does did can could would should will what how when where who
             why which i my you your we our it its this that these those there here to of and or for with from
             about in on at by not yes please thanks thank thx hello hi hey join get got have has need want help
             work works cost costs much many safe buy sell received receive sign signed up connect if just still
             already yet any some i'm it's what's whats how's where's there's can't don't doesn't isn't won't
             didn't good morning afternoon evening night welcome""",
    # Só para saber que a pergunta não está em pt, es nem en: a resposta sai em inglês.
    'fr': """le les des est je vous nous pour avec sur une pas comment quoi bonjour merci qui dans ce cette
             c'est rejoindre combien quand""",
    'de': """der und ist ich nicht wie wann wo mit fur ein eine danke hallo bitte kann konnen""",
    'it': """il gli sono grazie ciao perche dove non questo questa voglio""",
}.items()}
# Fracas: indicam, mas sozinhas não decidem ("fees?" de um brasileiro).
_PESO_MEIO = {
    'en': frozenset({'fee', 'fees', 'group'}),
    'es': frozenset({'la', 'tu', 'te', 'lo'}),
    'pt': frozenset({'la', 'te', 'lo', 'as'}),
}

_HAN = re.compile(r'[㐀-䶿一-鿿豈-﫿]')
_KANA = re.compile(r'[぀-ヿ]')
_HANGUL = re.compile(r'[ᄀ-ᇿ가-힯]')
_LETRA = re.compile(r'[^\W\d_]')
_LATINA = re.compile(r'[a-zA-ZÀ-ɏ]')
_RUIDO = re.compile(
    r'https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+\.\w+|@\w+|(?<!\w)/\w+(?:@\w+)?|\b0x[0-9a-fA-F]+\b'
)


def idioma_do_app(codigo: str | None) -> str | None:
    """'pt-br' → 'pt', 'zh-hans' → 'zh'; None quando o Telegram não informa."""
    if not isinstance(codigo, str) or not codigo.strip():
        return None
    base = codigo.strip().lower().replace('_', '-').split('-')[0]
    return base or None


def idioma_suportado(codigo: str | None) -> str | None:
    """Um dos quatro idiomas para um código já decidido ('pt-br', 'fr', 'und'...).

    Um idioma fora dos quatro recebe inglês; 'und' ou nada devolve None, e
    quem chamou decide pelo texto.
    """
    base = idioma_do_app(codigo)
    if base is None or base in ('und', 'mul', 'zxx', 'xx'):
        return None
    return base if base in IDIOMAS else 'en'


# Nomes próprios com letra de outro idioma: o "ö" de BIFRÖST não é alemão.
_NOMES_PROPRIOS = re.compile(r'(?i)bifr[öo]st')


def pontuar(texto: str) -> dict[str, float]:
    """Pontos de cada idioma latino (pt, es, en, fr, de, it) para o texto."""
    texto = _NOMES_PROPRIOS.sub(' ', texto or '')
    bruto = texto.lower()
    pontos = {lang: 0.0 for lang in _PALAVRAS_RESPOSTA}
    if '¿' in bruto or '¡' in bruto:
        pontos['es'] += 3
    if 'ñ' in bruto:
        pontos['es'] += 2
    if re.search(r'[ãõ]', bruto):
        pontos['pt'] += 2
    if 'ç' in bruto:
        pontos['pt'] += 1.5
    if re.search(r'[êô]', bruto):
        pontos['pt'] += 0.5
    if re.search(r'[èùœëï]', bruto):
        pontos['fr'] += 1
    if re.search(r'[äöß]', bruto):
        pontos['de'] += 1
    dobrado = re.sub(r'\be-?mails?\b', ' ', _fold(texto))
    for palavra in re.findall(r"[a-z]+(?:'[a-z]+)?", dobrado):
        for lang, conjunto in _PALAVRAS_RESPOSTA.items():
            if palavra in conjunto:
                pontos[lang] += 1
        for lang, conjunto in _PESO_MEIO.items():
            if palavra in conjunto:
                pontos[lang] += 0.5
    return pontos


def idioma_da_resposta(texto: str, codigo_do_app: str | None = None) -> str:
    """'pt' | 'en' | 'es' | 'zh': o idioma em que o ZION responde a este texto.

    Chinês pelos caracteres; outro alfabeto (russo, árabe, japonês, coreano...)
    recebe inglês; texto latino segue as palavras e os acentos. Sem evidência
    clara, vale o idioma do app do Telegram, se for um dos quatro; um app em
    outro idioma recebe inglês; sem app, português, o idioma da comunidade.
    """
    limpo = _RUIDO.sub(' ', texto or '')
    if _KANA.search(limpo) or _HANGUL.search(limpo):
        return 'en'
    letras = len(_LETRA.findall(limpo))
    han = len(_HAN.findall(limpo))
    if han and han * 5 >= letras:
        return 'zh'
    latinas = len(_LATINA.findall(limpo))
    outras = letras - han - latinas
    if outras >= 3 and outras >= latinas:
        return 'en'
    pontos = pontuar(limpo)
    ordenados = sorted(pontos.items(), key=lambda item: item[1], reverse=True)
    (melhor, topo), (_, segundo) = ordenados[0], ordenados[1]
    if topo >= 1 and topo - segundo >= 1:
        return melhor if melhor in IDIOMAS else 'en'
    app = idioma_do_app(codigo_do_app)
    if app in IDIOMAS:
        return app
    if app is not None:
        return 'en'
    return 'pt'
