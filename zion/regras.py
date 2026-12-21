"""As regras de cada grupo, no idioma de quem pergunta (o dono, 2026-12-21).

O dono aprovou em 21/12/2026 ("pode usar esse texto, está aprovado") o texto
das regras do grupo da Z-SWAP. Ele vai aqui palavra por palavra; as versões em
inglês, espanhol e chinês seguem o português. O BIFRÖST, o grupo privado do
Early Access, segue as Regras do BIFRÖST publicadas no site, em
swap-z.com/regras-do-bifrost; o bot mostra o mesmo resumo da base
(knowledge/whitelist-bifrost.md e knowledge/i18n) e o endereço do texto
completo. No privado, o membro recebe as regras do grupo da Z-SWAP e a
indicação das regras do BIFRÖST.

Os textos são fixos, sem IA, e saem como texto puro (o bot não usa
formatação do Telegram). Mudar uma letra do texto em português pede um novo
OK do dono; o teste guarda o texto aprovado pelo hash.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from . import idioma

# The two community groups the bot serves (the owner, 2026-12-20): the Z-SWAP
# group and BIFRÖST, the private group of the Early Access. Any other group
# gets the Z-SWAP group's texts.
EARLY_ACCESS_GROUP_IDS = frozenset({-1006097564034})

GRUPO_ZSWAP = 'zswap'
GRUPO_BIFROST = 'early_access'
PRIVADO = 'privado'
GRUPOS = (GRUPO_ZSWAP, GRUPO_BIFROST, PRIVADO)

# The text the owner approved on 2026-12-21, as approved. The bold of the
# proposal is gone because Telegram gets plain text here.
REGRAS_ZSWAP = {
    'pt': """Regras do grupo da Z-SWAP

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

As regras podem mudar, e a versão em vigor fica sempre no /rules. O que você escreve aqui fica visível para todos os membros e para o Telegram (Política de Privacidade: swap-z.com/privacidade).""",
    'en': """Z-SWAP group rules

Here you can ask questions, make suggestions and give criticism, always with respect. The group's topics are Z-SWAP and the ZETTA WORLD ecosystem.

🔐 Security
1. Nobody on the team asks for a recovery phrase, private key, password or verification code. Whoever asks is a scammer: do not reply and tell the moderators.
2. The team does not message anyone privately to offer support, investment or sales. Be wary of anyone who does, even with a name and photo similar to the team's.
3. Never post a recovery phrase, private key or personal data, yours or someone else's. If it happens by mistake, the message will be deleted.
4. Do not post shortened links, "airdrop" links, wallet-connection links or links to unknown sites. The moderators may delete any link.

🤝 Conduct
5. Respect always: no insults, harassment, discrimination or threats.
6. No spam, flood, chain messages or promotion of other projects.
7. No adult, violent or illegal content.
8. No promises of profit, selling of "signals" or requests for money.

ℹ️ What the group is not
9. It is not investment advice or an offer to sell.
10. It is not a formal support channel. For support, write to suporte@swap-z.com; for your data, to privacidade@swap-z.com.

⚖️ Moderation
11. Moderation is done by the team, with the help of automated tools. As a rule, a warning or a temporary mute comes first. In serious cases, such as scams, theft of passwords or keys, or threats, the person is removed immediately.
12. Artificial intelligence does not punish anyone on its own, and the rules apply to everyone, including the team.
13. If you think there was a mistake, ask for a review at suporte@swap-z.com.

The rules may change, and the version in force is always in /rules. What you write here is visible to all members and to Telegram (Privacy Policy: swap-z.com/privacidade).""",
    'es': """Reglas del grupo de Z-SWAP

Aquí puedes resolver dudas, dar sugerencias y hacer críticas, siempre con respeto. Los temas del grupo son Z-SWAP y el ecosistema ZETTA WORLD.

🔐 Seguridad
1. Nadie del equipo pide la frase de recuperación, la clave privada, la contraseña o el código de verificación. Quien lo pida es un estafador: no respondas y avisa a la moderación.
2. El equipo no escribe a nadie por privado para ofrecer soporte, inversión o ventas. Desconfía de quien lo haga, aunque tenga un nombre y una foto parecidos a los del equipo.
3. Nunca publiques la frase de recuperación, la clave privada ni datos personales, tuyos o de otra persona. Si ocurre por error, el mensaje será borrado.
4. No publiques enlaces acortados, de "airdrop", de conexión de billetera ni de sitios desconocidos. La moderación puede borrar cualquier enlace.

🤝 Convivencia
5. Respeto siempre: sin insultos, acoso, discriminación ni amenazas.
6. Sin spam, flood, cadenas ni propaganda de otros proyectos.
7. Sin contenido adulto, violento o ilegal.
8. Sin promesas de ganancia, venta de "señales" ni pedidos de dinero.

ℹ️ Lo que el grupo no es
9. No es recomendación de inversión ni oferta de venta.
10. No es un canal formal de soporte. Para soporte, escribe a suporte@swap-z.com; para tus datos, a privacidade@swap-z.com.

⚖️ Moderación
11. La moderación la hace el equipo, con ayuda de herramientas automáticas. Por regla general, primero viene un aviso o un silencio temporal. En casos graves, como estafa, robo de contraseñas o claves, o amenazas, la persona es expulsada en el acto.
12. La inteligencia artificial no castiga a nadie por sí sola, y las reglas valen para todos, incluido el equipo.
13. Si crees que hubo un error, pide una revisión en suporte@swap-z.com.

Las reglas pueden cambiar, y la versión vigente está siempre en /rules. Lo que escribes aquí es visible para todos los miembros y para Telegram (Política de Privacidad: swap-z.com/privacidade).""",
    'zh': """Z-SWAP 群规

在这里，你可以提问、提出建议和批评，但请始终保持尊重。本群的话题是 Z-SWAP 和 ZETTA WORLD 生态系统。

🔐 安全
1. 团队里没有人会索要助记词、私钥、密码或验证码。索要的人就是骗子：不要回复，并告知管理员。
2. 团队不会私信任何人提供支持、投资或销售。如果有人这样做，请保持警惕，即使对方的名字和头像与团队成员相似。
3. 切勿发布助记词、私钥或个人信息，无论是你自己的还是他人的。如果误发，该消息将被删除。
4. 不要发布短链接、“空投”链接、钱包连接链接或陌生网站链接。管理员可以删除任何链接。

🤝 社区礼仪
5. 始终保持尊重：不辱骂、不骚扰、不歧视、不威胁。
6. 不发垃圾信息、不刷屏、不发连锁信息、不宣传其他项目。
7. 不发布成人、暴力或违法内容。
8. 不承诺收益、不出售“信号”、不索要钱财。

ℹ️ 本群不是什么
9. 本群不是投资建议，也不是销售要约。
10. 本群不是正式的支持渠道。如需支持，请发邮件至 suporte@swap-z.com ；涉及你的个人数据，请发邮件至 privacidade@swap-z.com 。

⚖️ 管理
11. 管理由团队在自动化工具的协助下进行。一般情况下，先给予警告或临时禁言。严重情况，例如诈骗、盗取密码或密钥、威胁他人，将立即移出群组。
12. 人工智能不会单独惩罚任何人，规则对所有人都适用，包括团队成员。
13. 如果你认为处理有误，请发邮件至 suporte@swap-z.com 申请复核。

群规可能会更新，现行版本始终可通过 /rules 查看。你在这里发送的内容对所有成员和 Telegram 可见。隐私政策：swap-z.com/privacidade""",
}

# The BIFRÖST rules: the heading and the summary of the base, word for word
# (pt in knowledge/whitelist-bifrost.md, the others in knowledge/i18n). The
# rules themselves are the legal text at swap-z.com/regras-do-bifrost.
_BIFROST_TITULO = {
    'pt': 'Regras do BIFRÖST',
    'en': 'BIFRÖST rules',
    'es': 'Reglas de BIFRÖST',
    'zh': 'BIFRÖST 规则',
}
_BIFROST_RESUMO = {
    'pt': ('Resumo das regras publicadas em swap-z.com/regras-do-bifrost:', (
        'Ninguém da equipe pede frase de recuperação, chave privada, senha ou código de verificação. '
        'Quem pedir é golpista: não responda e avise a moderação.',
        'A equipe não chama ninguém no privado para oferecer suporte, investimento ou venda.',
        'Não publique links encurtados, de airdrop, de conexão de carteira ou de sites desconhecidos.',
        'Respeito sempre: sem ofensas, spam, flood, propaganda de outros projetos, promessas de lucro ou '
        'pedidos de dinheiro.',
        'A moderação é feita pela equipe, com a ajuda de ferramentas automáticas, e as medidas são '
        'proporcionais.',
    )),
    'en': ('Summary of the rules published at swap-z.com/regras-do-bifrost:', (
        'Nobody on the team asks for a recovery phrase, private key, password or verification code. '
        'Whoever asks is a scammer: do not reply and tell the moderators.',
        'The team does not message anyone privately to offer support, investment or sales.',
        'Do not post shortened links, airdrop links, wallet-connection links or links to unknown sites.',
        'Respect always: no insults, spam, flood, promotion of other projects, promises of profit or '
        'requests for money.',
        'Moderation is done by the team, with the help of automated tools, and the measures are '
        'proportionate.',
    )),
    'es': ('Resumen de las reglas publicadas en swap-z.com/regras-do-bifrost:', (
        'Nadie del equipo pide la frase de recuperación, la clave privada, la contraseña o el código de '
        'verificación. Quien lo pida es un estafador: no respondas y avisa a la moderación.',
        'El equipo no escribe a nadie por privado para ofrecer soporte, inversión o ventas.',
        'No publiques enlaces acortados, de airdrop, de conexión de billetera ni de sitios desconocidos.',
        'Respeto siempre: sin insultos, spam, flood, propaganda de otros proyectos, promesas de ganancia ni '
        'pedidos de dinero.',
        'La moderación la hace el equipo, con ayuda de herramientas automáticas, y las medidas son '
        'proporcionales.',
    )),
    'zh': ('swap-z.com/regras-do-bifrost 上发布的规则摘要：', (
        '团队里没有人会索要助记词、私钥、密码或验证码。索要的人就是骗子：不要回复，并告知管理员。',
        '团队不会私信任何人提供支持、投资或销售。',
        '不要发布短链接、空投链接、钱包连接链接或陌生网站链接。',
        '始终保持尊重：不辱骂、不发垃圾信息、不刷屏、不宣传其他项目、不承诺收益、不索要钱财。',
        '管理由团队在自动化工具的协助下进行，处理措施与情况相称。',
    )),
}
REGRAS_BIFROST = {
    lang: f'{_BIFROST_TITULO[lang]}\n\n{intro}\n\n' + '\n'.join(f'• {item}' for item in itens)
    for lang, (intro, itens) in _BIFROST_RESUMO.items()
}

# In a private chat the "here" of the group text would be wrong on its own,
# so a short line says whose rules these are and where BIFRÖST's live.
_PRIVADO_ABERTURA = {
    'pt': 'Estas são as regras do grupo da Z-SWAP:',
    'en': 'These are the rules of the Z-SWAP group:',
    'es': 'Estas son las reglas del grupo de Z-SWAP:',
    'zh': '以下是 Z-SWAP 群的群规：',
}
_PRIVADO_BIFROST = {
    'pt': 'No BIFRÖST, o grupo privado do Early Access, valem as Regras do BIFRÖST: '
          'swap-z.com/regras-do-bifrost',
    'en': 'In BIFRÖST, the private Early Access group, the BIFRÖST rules apply: swap-z.com/regras-do-bifrost',
    'es': 'En BIFRÖST, el grupo privado del Early Access, valen las Reglas de BIFRÖST: '
          'swap-z.com/regras-do-bifrost',
    'zh': '在 Early Access 的私人群组 BIFRÖST 中，适用 BIFRÖST 规则：swap-z.com/regras-do-bifrost',
}
REGRAS_PRIVADO = {
    lang: f'{_PRIVADO_ABERTURA[lang]}\n\n{REGRAS_ZSWAP[lang]}\n\n{_PRIVADO_BIFROST[lang]}'
    for lang in idioma.IDIOMAS
}

_TEXTOS = {GRUPO_ZSWAP: REGRAS_ZSWAP, GRUPO_BIFROST: REGRAS_BIFROST, PRIVADO: REGRAS_PRIVADO}


def grupo_do_chat(chat_id: int | None, chat_type: str | None = None) -> str:
    """'zswap' | 'early_access' | 'privado': whose rules this chat gets.

    A private chat (or one the caller cannot name) gets the private text; the
    BIFRÖST group gets its rules; any other group gets the Z-SWAP group's.
    """
    if chat_type == 'private' or chat_id is None or chat_id > 0:
        return PRIVADO
    if chat_id in EARLY_ACCESS_GROUP_IDS:
        return GRUPO_BIFROST
    return GRUPO_ZSWAP


def texto_das_regras(grupo: str, lang: str | None) -> str:
    """The fixed rules text of a group in one of the four languages."""
    textos = _TEXTOS[grupo] if grupo in _TEXTOS else REGRAS_PRIVADO
    return textos[idioma.idioma_suportado(lang) or 'pt']


@dataclass(frozen=True, slots=True)
class PedidoDeRegras:
    """A member asking for the rules.

    ``alvo`` is 'grupo' (the rules of the chat the question came from),
    'zswap' or 'bifrost' when the question names the group. ``idioma`` is
    the language of the words when only one of the four explains them.
    """
    alvo: str
    idioma: str | None = None


def _dobrar(texto: str) -> str:
    folded = ''.join(c for c in unicodedata.normalize('NFKD', (texto or '').casefold())
                     if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', folded).strip()


# A command, a mention or the bot's name in front of the question.
_ABERTURA = re.compile(r'^(?:/\w+(?:@\w+)?\s+|@\w+[\s,:;-]*|z[\s-]?ion(?![a-z0-9])[\s,:;-]*)+')
_PALAVRA = re.compile(r'[a-z0-9]+')
_HAN = re.compile(r'[㐀-䶿一-鿿]')

# Precision first: a question counts only when every word in it is a rules
# word, a question or request word, a word for the group or a courtesy. "as
# regras da whitelist" or "regras de negócio" carry a word of their own and
# keep their old path (the base, or nothing).
_REGRAS = {
    'pt': {'regra', 'regras', 'norma', 'normas', 'regulamento'},
    'en': {'rule', 'rules', 'guideline', 'guidelines'},
    'es': {'regla', 'reglas', 'norma', 'normas', 'reglamento'},
}
_GRUPO = {
    'pt': {'grupo', 'comunidade', 'chat', 'canal'},
    'en': {'group', 'community', 'chat', 'channel'},
    'es': {'grupo', 'comunidad', 'chat', 'canal'},
}
_MOLDURA = {
    'pt': set("""
        quais qual que onde cade como e eh sao seriam serao estao esta ficam fica tem ha existe existem
        algum alguma alguns algumas me mostra mostre mostrar manda mande mandar envia envie enviar passa passe
        passar fala fale falar diz diga dizer explica explique explicar ver ler saber
        conhecer lembrar quero queria gostaria posso pode podia poderia consigo vejo encontro acho leio
        encontrar achar o a os as de do da dos das no na nos nas em pra para pro por sobre deste desta desse
        dessa neste nesta nesse nessa este esse essa aqui daqui ai aki favor pf pfv pfvr pls oi ola opa ei
        bom boa dia tarde noite gente pessoal galera voce vc voces vcs alguem mim entao so ok zion mesmo
        todas vigentes atuais oficiais obrigado obrigada
    """.split()),
    'en': set("""
        what whats which where are is the of this that these here in for can could i we you find see read
        get any there show me us send tell give share please pls plz do does have has our your zion hey hi
        hello so ok and about list to at current official again know want would like kindly thanks a an all
        some
    """.split()),
    'es': set("""
        cuales cual que donde como son estan esta hay existen existe alguna algunas algun me muestra
        muestrame mostrar manda mandame enviar envia enviame pasa pasame dime decir di explica explicame
        cuentame ver leer saber conocer quiero queria quisiera gustaria puedo puede podria podrias encuentro
        veo leo encontrar el la los las de del en para por sobre este esto aqui aca favor porfa hola buenas
        oye zion y gracias ok todas oficiales vigentes actuales nos mi tu usted alguien a
    """.split()),
}
_NOME_ZSWAP = {'z', 'swap', 'zswap'}
_NOME_BIFROST = {'bifrost'}
_NOME_EARLY_ACCESS = {'early', 'access'}

# Chinese has no spaces: what is left after taking out the rules words, the
# question words and the words for the group has to be nothing.
_ZH_REGRAS = ('群规则', '群规', '规则', '规定', '守则', '规矩')
_ZH_MOLDURA = tuple(sorted("""
    请问 请 你好 您好 大家好 我想 想要 想 知道 了解 看看 看一下 看下 看 一下 告诉我 告诉 发一下 发下 发 给我 能 可以
    吗 呢 呀 啊 吧 这个群 本群 这里 这儿 群里 群组 群 社区 的 有没有 有 什么 哪些 是 在哪里 在哪儿 在哪 哪里 哪儿
    没有 一些 都 现在 目前 官方 和
""".split(), key=len, reverse=True))
_ZH_RUIDO = re.compile(r'[\s\W_]+')


def _pedido_chines(dobrado: str) -> PedidoDeRegras | None:
    resto = _ZH_RUIDO.sub('', dobrado)
    if not any(palavra in resto for palavra in _ZH_REGRAS):
        return None
    for palavra in _ZH_REGRAS + _ZH_MOLDURA:
        resto = resto.replace(palavra, '')
    resto = resto.replace('zion', '')
    if not resto:
        return PedidoDeRegras('grupo', 'zh')
    if resto in {'zswap'}:
        return PedidoDeRegras('zswap', 'zh')
    if resto in {'bifrost'}:
        return PedidoDeRegras('bifrost', 'zh')
    return None


def _pedido_latino(palavras: list[str], lang: str) -> str | None:
    if not any(p in _REGRAS[lang] for p in palavras):
        return None
    resto = {p for p in palavras if p not in _REGRAS[lang] | _GRUPO[lang] | _MOLDURA[lang]}
    tem_grupo = any(p in _GRUPO[lang] for p in palavras)
    if not resto:
        return 'grupo'
    if resto <= _NOME_BIFROST or (tem_grupo and resto <= _NOME_EARLY_ACCESS):
        return 'bifrost'
    if tem_grupo and resto <= _NOME_ZSWAP:
        return 'zswap'
    return None


def pergunta_sobre_regras(texto: str) -> PedidoDeRegras | None:
    """A request for the group rules ("quais são as regras?"), or None."""
    dobrado = _ABERTURA.sub('', _dobrar(texto)).strip()
    # A bare command ("/rules") is the command's business, not a question.
    if not dobrado or dobrado.startswith('/') or len(dobrado) > 160:
        return None
    if _HAN.search(dobrado):
        return _pedido_chines(dobrado)
    palavras = _PALAVRA.findall(dobrado.replace("'", '').replace('’', ''))
    if not palavras or len(palavras) > 20:
        return None
    achados = {lang: alvo for lang in ('pt', 'en', 'es') if (alvo := _pedido_latino(palavras, lang))}
    if not achados:
        return None
    alvos = set(achados.values())
    alvo = alvos.pop() if len(alvos) == 1 else 'grupo'
    return PedidoDeRegras(alvo, next(iter(achados)) if len(achados) == 1 else None)


def resposta_de_regras(pedido: PedidoDeRegras, grupo: str, lang: str | None) -> str:
    """The rules text this request gets in a chat of ``grupo`` (grupo_do_chat).

    The language of the words wins when only one language explains them;
    otherwise ``lang``, the language the caller already uses for this member.
    """
    lang = pedido.idioma or lang
    if pedido.alvo == 'bifrost':
        grupo = GRUPO_BIFROST
    elif pedido.alvo == 'zswap' and grupo != PRIVADO:
        grupo = GRUPO_ZSWAP
    return texto_das_regras(grupo, lang)
