"""Explicit, versioned consent for the optional ZION community consultation.

Since 2026-12-20 a direct question is answered from the approved public base
first (zion/local_answers.py, free). Grok is consulted only for the questions
the base cannot settle on its own, only in the approved groups, only after the
member's consent, and inside the daily money cap, a per-member daily quota and
an in-memory answer cache keyed by the exact prompt (respond()).

The answer comes in the language of the question (pt, en, es, zh). The consent
notice is a legal text that exists only in Portuguese, so the consultation is
offered only to questions in Portuguese until the lawyer approves the notice
in the other languages; a question about a token never reaches Grok.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import secrets
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, MessageEntity

from .agents import AgentId
from .ai_service import sanitize_for_ai
from .escalation import XAI_MODEL, XAI_PROVIDER, escalation_status
from .knowledge_tools import KnowledgeTools
from . import idioma, regras
from .local_answers import HIGH, asks_about_token, local_answer, question_is_complex, small_talk_reply
from .logging_safe import contains_high_confidence_credential
from .models import OperatingState
from .provider_budget import ProviderBudgetError
from .response_guard import public_fallback_for, public_fee_overview_reply, validate_public_response

logger = logging.getLogger(__name__)

NOTICE_VERSION = '1.0-2026-12-08'
NOTICE = (
    'Consulta opcional ao Grok\n\n'
    'A pessoa física identificada nos Termos da Z-SWAP é responsável pelo tratamento. '
    'Ao aceitar, você autoriza o envio dos temas reconhecidos nas suas perguntas diretas ao ZION '
    'à SpaceX Super Intelligence, fornecedora nos Estados Unidos, pelo endpoint global, para gerar respostas. '
    'O provedor processa a pergunta sob Zero Data Retention, sem manter o conteúdo após a resposta. '
    'Esse envio é opcional e sua participação no grupo independe dele. '
    'Você pode revogar a qualquer momento com /revogar. Canal: privacidade@swap-z.com.\n\n'
    'Termos: https://swap-z.com/termos\n'
    'Política de Privacidade: https://swap-z.com/privacidade'
)
BUTTON = 'Enviar minhas perguntas aos EUA e responder'
NOTICE_HASH = hashlib.sha256(f'{NOTICE}\n{BUTTON}'.encode()).hexdigest()
PILOT_NOTICE = (
    'Homologação privada do ZION. Esta autorização vale somente neste grupo '
    'e termina junto com a janela de teste.\n\n'
    + NOTICE
)
PILOT_NOTICE_HASH = hashlib.sha256(f'{PILOT_NOTICE}\n{BUTTON}'.encode()).hexdigest()
CALLBACK_PREFIX = 'zl6:'
CIRCUIT_SETTING = 'community_xai_zdr_circuit'
LOCAL_ONLY = (
    'A consulta ao Grok está indisponível. Você pode usar /help ou consultar '
    'as informações oficiais em https://swap-z.com.'
)
REVIEW_ONLY = (
    'O Zion não conseguiu validar a resposta com a base pública da Z-SWAP. '
    'Consulte as informações oficiais em https://swap-z.com.'
)
# respond(): the polite answers when the paid consultation does not run.
DAILY_LIMIT = (
    'Por hoje, o ZION responde só com a base oficial da Z-SWAP. '
    'A consulta ao Grok volta amanhã.'
)
NO_OFFICIAL_ANSWER = (
    'Ainda não tenho uma resposta oficial pronta para isso. '
    'Se quiser, reformule a pergunta ou fale com a equipe da Z-SWAP.'
)
NO_OFFICIAL_ANSWER_I18N = {
    'pt': NO_OFFICIAL_ANSWER,
    'en': ("I don't have an official answer ready for that yet. "
           'You can rephrase the question or talk to the Z-SWAP team.'),
    'es': ('Todavía no tengo una respuesta oficial lista para eso. '
           'Si quieres, reformula la pregunta o habla con el equipo de Z-SWAP.'),
    'zh': '我暂时还没有关于这个问题的官方答案。你可以换个说法再问，或联系 Z-SWAP 团队。',
}
# The token and money budgets both refuse with this reason once the UTC day
# is spent; anything else (stale price, broken accounting) is a fault.
DAILY_CAP_REASONS = frozenset({'daily_token_cap'})
CACHE_ENTRIES = 256
FILTERED_CACHE_SECONDS = 1800
MAX_COMMUNITY_CHATS = 8
COMMANDS = re.compile(r'^/(?:ask|summary|translate)(?:@[A-Za-z0-9_]+)?\s+', re.IGNORECASE)

# Only these public concepts can be projected from a question. No unknown word,
# name, address, third-party quote, arbitrary URL or previous turn enters xAI.
TOPICS = {
    'como funciona': r'como|how|funciona|explain|explica',
    'taxas e custos': r'taxas?|fees?|custos?|gas',
    'status de disponibilidade': r'disponivel|status|disponibilidade|available|roadmap|quando',
    'seguranca e golpes': r'golpes?|fraude|scam|seguranca|security|safe|phishing',
    'carteiras e conexao': r'carteira|wallet|walletconnect|conectar|metamask|phantom|solflare',
    'swap e roteamento': r'swaps?|troca|exchange|roteador|roteamento',
    'pontes e redes': r'bridges?|pontes?|rede|redes|network|chain|evm|solana|ethereum',
    'planos e Founder Pass': r'planos?|founders?|passes?|freyr|thor|odin|pilot|trader|pricing',
    'whitelist e BIFROST': r'whitelist|early access|cadastro|bifrost|inscri\w*',
    'Bancada e DCA': r'bancada|dca|autopilot|celeiro',
    'corretoras': r'cex|corretoras?|binance|bybit',
    'ZION Guardian': r'zion|guardian',
}
SENSITIVE = re.compile(
    r'https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+\.\w+|@[\w.]+|'
    r'(?<!\w)0x[0-9a-f]{40}\b|\b[1-9A-HJ-NP-Za-km-z]{32,64}\b|'
    r'(?<!\w)\+?\d[\d .():-]{3,}\d(?!\w)|'
    r'\b(?:cpf|id|telefone|email|nome|wallet|carteira)\s*[:=]\s*\S+',
    re.IGNORECASE,
)


def public_prompt_evidence(text: str) -> str:
    """Minimize references without copying contact or contextual identity lines."""
    excluded = re.compile(
        r'\b(?:nome(?: completo)?|name|autor(?:a)?|owner|respons[aá]vel|contat[oa]|contact|'
        r'cpf|rg|e-?mail|telefone|address|endere[cç]o pessoal)\s*[:=]',
        re.IGNORECASE,
    )
    lines = (
        SENSITIVE.sub('[referência omitida]', sanitize_for_ai(line))
        for line in text.splitlines()
        if not excluded.search(line) and not contains_high_confidence_credential(line)
    )
    return '\n'.join(lines).strip()[:4000]


def question_topics(text: str) -> str:
    if contains_high_confidence_credential(text):
        return ''
    filtered = SENSITIVE.sub(' ', sanitize_for_ai(text))
    folded = ''.join(
        character for character in unicodedata.normalize('NFKD', filtered.casefold())
        if not unicodedata.combining(character)
    )
    return '; '.join(
        topic for topic, pattern in TOPICS.items()
        if re.search(rf'(?<!\w)(?:{pattern})(?!\w)', folded)
    )


def extract_question(message: Message) -> str:
    return COMMANDS.sub('', message.text or '').strip()


def directly_addressed(message: Message, *, bot_id: int | None, username: str) -> bool:
    if message.chat.type == 'private':
        return True
    reply = message.reply_to_message
    if reply is not None and reply.from_user is not None and reply.from_user.id == bot_id:
        return True
    for entity, text in message.parse_entities([MessageEntity.MENTION, MessageEntity.TEXT_MENTION]).items():
        if entity.user is not None and entity.user.id == bot_id:
            return True
        if username and text.casefold() == f'@{username.casefold()}':
            return True
    return False


@dataclass(frozen=True, slots=True)
class PendingConsent:
    user_id: int
    chat_id: int
    original_id: int
    original_hash: str
    expires_at: float
    prompt_id: int | None = None


@dataclass(frozen=True, slots=True)
class PilotScope:
    chat_id: int = field(repr=False)
    user_ids: frozenset[int] = field(repr=False)
    expires_at: float

    @classmethod
    def from_settings(cls, settings) -> PilotScope | None:
        if not re.fullmatch(r'-[1-9][0-9]*', settings.xai_pilot_chat_id):
            return None
        users = settings.xai_pilot_user_ids
        if not users or any(not re.fullmatch(r'[1-9][0-9]*', user) for user in users):
            return None
        try:
            expiry = datetime.fromisoformat(settings.xai_pilot_until)
            if expiry.utcoffset() is None:
                return None
            return cls(
                int(settings.xai_pilot_chat_id),
                frozenset(int(user) for user in users),
                expiry.timestamp(),
            )
        except (ValueError, OverflowError, OSError):
            return None

    def notice_version(self) -> str:
        scope = json.dumps([self.chat_id, sorted(self.user_ids), self.expires_at])
        revision = hashlib.sha256(scope.encode()).hexdigest()
        return f'{NOTICE_VERSION}-piloto-{revision}'


@dataclass(frozen=True, slots=True)
class CommunityScope:
    """The approved community groups (ZION_XAI_COMMUNITY_CHAT_IDS).

    Every human member of these groups may be offered the consultation; the
    notice is the general one (NOTICE_VERSION), not the pilot's. Anything but a
    short list of group ids disables the scope instead of guessing.
    """
    chat_ids: frozenset[int] = field(repr=False)

    @classmethod
    def from_settings(cls, settings) -> CommunityScope | None:
        raw = tuple(getattr(settings, 'xai_community_chat_ids', ()) or ())
        if not raw or len(raw) > MAX_COMMUNITY_CHATS:
            return None
        if any(not re.fullmatch(r'-[1-9][0-9]*', item) for item in raw):
            return None
        return cls(frozenset(int(item) for item in raw))


def community_scope_invalid(settings) -> bool:
    """Configured but unusable: health says so instead of silently piloting."""
    raw = tuple(getattr(settings, 'xai_community_chat_ids', ()) or ())
    return bool(raw) and CommunityScope.from_settings(settings) is None


class CommunityAI:
    def __init__(self, db, settings, knowledge, store, provider, admission):
        self.db = db
        self.settings = settings
        self.knowledge = knowledge
        self.store = store
        self.provider = provider
        self.admission = admission
        self._community = CommunityScope.from_settings(settings)
        # The community scope supersedes the private pilot: one notice at a time.
        self._pilot = None if self._community else PilotScope.from_settings(settings)
        if self._community is not None:
            self.notice = NOTICE
            self.notice_hash = NOTICE_HASH
            self.notice_version = NOTICE_VERSION
        else:
            self.notice = PILOT_NOTICE
            self.notice_hash = PILOT_NOTICE_HASH
            self.notice_version = self._pilot.notice_version() if self._pilot else ''
        if community_scope_invalid(settings):
            logger.warning('Grupos da comunidade ignorados | reason=invalid_chat_ids')
        self.pending: dict[str, PendingConsent] = {}
        self._dispatch = asyncio.Lock()
        self._cache: dict[str, tuple[float, str]] = {}
        self._usage: dict[tuple[str, int], int] = {}
        self.stats = {'local': 0, 'no_answer': 0, 'grok_calls': 0, 'cache_hits': 0, 'limited': 0}

    @property
    def scope(self) -> str:
        if self._community is not None:
            return f'community:{len(self._community.chat_ids)}'
        return 'pilot' if self._pilot is not None else 'off'

    def retire_old_notices(self, now: float) -> int:
        if self._community is not None:
            return self.db.retire_community_ai_notices(
                version=self.notice_version, digest=self.notice_hash, now=now,
            )
        if self._pilot is None or self._pilot.expires_at <= now:
            return self.db.retire_community_ai_notices(version='', digest='', now=now)
        return self.db.retire_community_ai_notices(
            version=self.notice_version, digest=self.notice_hash, now=now,
        )

    def _scope_open(self) -> bool:
        if self._community is not None:
            return True
        return self._pilot is not None and self._pilot.expires_at > time.time()

    def available(self) -> bool:
        return bool(
            self._scope_open()
            and self.provider is not None
            and escalation_status(self.settings, self.store) == 'active'
            and self.settings.ai_enabled
            and self.db.get_operating_state() in {OperatingState.NORMAL, OperatingState.ELEVATED}
            and self.db.get_setting(CIRCUIT_SETTING) is None
        )

    def _allowed(self, message: Message) -> bool:
        author = message.from_user
        if author is None or author.is_bot or message.chat.type not in {'group', 'supergroup'}:
            return False
        if self._community is not None:
            in_scope = message.chat.id in self._community.chat_ids
        else:
            pilot = self._pilot
            in_scope = pilot is not None and message.chat.id == pilot.chat_id and author.id in pilot.user_ids
        return in_scope and self.available()

    def _consent(self, user_id: int) -> str | None:
        return self.db.active_community_ai_consent(
            user_id=user_id, version=self.notice_version, digest=self.notice_hash,
        )

    async def respond(self, message: Message) -> None:
        """A direct question: the official base first, Grok only when it is hard.

        Hard means the base has no answer, or the question asks for reasoning
        (why, comparison, relation) that no reviewed section holds ready-made.
        Hard questions go to Grok only where ask() would (approved group,
        recognized topics, own words), after consent; otherwise the member gets
        the best official answer or an honest "no official answer yet".
        """
        if message.from_user is None or message.from_user.is_bot:
            return
        question = extract_question(message)
        language = idioma.idioma_da_resposta(question, getattr(message.from_user, 'language_code', None))
        small = small_talk_reply(question, language)
        if small:
            await message.reply_text(small, reply_to_message_id=message.message_id)
            return
        try:
            local = local_answer(self.knowledge, question, language=language,
                                 group=regras.grupo_do_chat(message.chat.id, message.chat.type))
        except Exception as exc:
            logger.warning('Resposta local indisponível | error=%s', type(exc).__name__)
            local = None
        fallback = local.text if local is not None else None
        # High answers stay local: curated sections, the finite lists, the
        # investment refusal and the token scope reply are all high by
        # construction (local_answers.py).
        hard = local is None or (local.confidence != HIGH and question_is_complex(question, language))
        if hard and local is not None and self.economy():
            # Past the daily target only what the base cannot answer goes out.
            hard = False
        if hard and self._grok_possible(message, question, language):
            replied = False
            try:
                consent = self._consent(message.from_user.id)
                if consent:
                    await self._answer(message, question, consent, fallback=fallback)
                    return
                if fallback is not None:
                    await message.reply_text(fallback, reply_to_message_id=message.message_id)
                    replied = True
                    self.stats['local'] += 1
                await self._offer_consent(message)
                return
            except Exception as exc:
                logger.warning('Consulta ao Grok não iniciada | error=%s', type(exc).__name__)
                if replied:
                    return
        self.stats['local' if fallback is not None else 'no_answer'] += 1
        await message.reply_text(
            fallback if fallback is not None else NO_OFFICIAL_ANSWER_I18N.get(language, NO_OFFICIAL_ANSWER),
            reply_to_message_id=message.message_id,
        )

    def _grok_possible(self, message: Message, question: str, language: str = 'pt') -> bool:
        # The consent notice exists only in Portuguese (legal text); a token
        # question is outside the bot's subjects (the owner, 2026-12-20).
        if language != 'pt' or asks_about_token(question):
            return False
        if message.forward_origin or message.external_reply or not question_topics(question):
            return False
        try:
            return self._allowed(message)
        except Exception as exc:
            logger.warning('Escopo do Grok indisponível | error=%s', type(exc).__name__)
            return False

    # -- money: today's spend, the economy target, the per-member quota, cache --

    def spend_today_micro_usd(self) -> int | None:
        costs = getattr(self.admission, 'costs', None)
        if costs is None:
            return None
        try:
            return int(costs.totals()['providers'].get(XAI_PROVIDER, 0))
        except Exception:
            return None

    def daily_target_micro_usd(self) -> int:
        target = float(getattr(self.settings, 'xai_daily_target_usd', 0.5))
        return max(1, int(round(target * 1_000_000)))

    def economy(self) -> bool:
        """Spend at or past the daily target, or unknown: fail toward saving."""
        spent = self.spend_today_micro_usd()
        return spent is None or spent >= self.daily_target_micro_usd()

    def quota(self) -> int:
        if self.economy():
            return int(getattr(self.settings, 'xai_user_daily_consults_economy', 2))
        return int(getattr(self.settings, 'xai_user_daily_consults', 5))

    def _take_quota(self, user_id: int) -> bool:
        if user_id in getattr(self.settings, 'admin_user_ids', frozenset()):
            return True
        day = datetime.now(timezone.utc).date().isoformat()
        for key in [key for key in self._usage if key[0] != day]:
            del self._usage[key]
        used = self._usage.get((day, user_id), 0)
        if used >= self.quota():
            return False
        self._usage[(day, user_id)] = used + 1
        return True

    def _cache_seconds(self) -> int:
        hours = int(getattr(self.settings, 'xai_cache_hours', 6))
        return max(0, min(24, hours)) * 3600

    def _cache_key(self, topics: str, evidence: str) -> str:
        material = json.dumps([topics, evidence, XAI_MODEL, self.notice_version], ensure_ascii=False)
        return hashlib.sha256(material.encode()).hexdigest()

    def _cache_get(self, key: str) -> str | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        expires, text = entry
        if expires <= time.monotonic():
            self._cache.pop(key, None)
            return None
        return text

    def _cache_put(self, key: str, text: str, seconds: int) -> None:
        if seconds <= 0:
            return
        now = time.monotonic()
        if len(self._cache) >= CACHE_ENTRIES:
            for stale in [k for k, (expires, _) in self._cache.items() if expires <= now]:
                del self._cache[stale]
            while len(self._cache) >= CACHE_ENTRIES:
                self._cache.pop(next(iter(self._cache)))
        self._cache[key] = (now + seconds, text)

    def cache_entries(self) -> int:
        now = time.monotonic()
        return sum(1 for expires, _ in self._cache.values() if expires > now)

    async def ask(self, message: Message) -> None:
        if message.from_user is None or message.from_user.is_bot:
            return
        question = extract_question(message)
        language = idioma.idioma_da_resposta(question, getattr(message.from_user, 'language_code', None))
        # Forwarded messages and quotes are outside the author's opt-in; a
        # token question is outside the bot's subjects; the consent notice
        # exists only in Portuguese (legal text), so only Portuguese goes out.
        if (not question_topics(question) or message.forward_origin or message.external_reply
                or asks_about_token(question) or language != 'pt'):
            await message.reply_text(LOCAL_ONLY)
            return
        try:
            if self._allowed(message):
                active = self._consent(message.from_user.id)
                if active:
                    await self._answer(message, question, active)
                else:
                    await self._offer_consent(message)
                return
        except Exception as exc:
            logger.warning(
                'Consulta local indisponível | error=%s', type(exc).__name__,
            )
        await message.reply_text(LOCAL_ONLY)

    async def _offer_consent(self, message: Message) -> None:
        if not self._allowed(message):
            await message.reply_text(LOCAL_ONLY)
            return
        now = time.monotonic()
        user_id = message.from_user.id
        chat_id = message.chat.id
        for token, pending in tuple(self.pending.items()):
            if pending.expires_at <= now or (pending.user_id, pending.chat_id) == (user_id, chat_id):
                del self.pending[token]
        if len(self.pending) >= 512:
            await message.reply_text(LOCAL_ONLY)
            return
        token = secrets.token_urlsafe(24)
        original_hash = hashlib.sha256(message.text.encode()).hexdigest()
        self.pending[token] = PendingConsent(user_id, chat_id, message.message_id, original_hash, now + 600)
        try:
            prompt = await message.reply_text(
                self.notice,
                reply_to_message_id=message.message_id,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton(BUTTON, callback_data=CALLBACK_PREFIX + token)],
                ]),
            )
        except Exception:
            self.pending.pop(token, None)
            raise
        if token in self.pending:
            self.pending[token] = PendingConsent(
                user_id, chat_id, message.message_id, original_hash, now + 600, prompt.message_id,
            )

    async def accept(self, query, *, bot_id: int) -> None:
        token = str(query.data).removeprefix(CALLBACK_PREFIX)
        pending = self.pending.get(token)
        prompt = query.message
        original = prompt.reply_to_message if isinstance(prompt, Message) else None
        if (
            pending is None or pending.expires_at <= time.monotonic()
            or pending.user_id != query.from_user.id
            or not isinstance(prompt, Message)
            or prompt.from_user is None or prompt.from_user.id != bot_id
            or prompt.chat.id != pending.chat_id or prompt.message_id != pending.prompt_id
            or original is None or original.from_user is None
            or original.chat.id != pending.chat_id or original.message_id != pending.original_id
            or original.from_user.id != pending.user_id or not original.text
            or original.forward_origin or original.external_reply
            or hashlib.sha256(original.text.encode()).hexdigest() != pending.original_hash
        ):
            await query.answer('Este aviso só pode ser confirmado pelo autor da pergunta original.')
            return

        del self.pending[token]
        try:
            if not self._allowed(original):
                await query.answer(LOCAL_ONLY)
                return
            self.db.accept_community_ai(
                consent_id=token, user_id=pending.user_id,
                version=self.notice_version, digest=self.notice_hash, now=time.time(),
            )
        except Exception:
            await query.answer('Não foi possível registrar sua autorização.')
            return

        await query.answer('Autorização registrada.')
        await self._answer(original, extract_question(original), token)

    async def _answer(self, message: Message, question: str, consent_id: str,
                      *, fallback: str | None = None) -> None:
        topics = question_topics(question)
        user_id = message.from_user.id

        def authorized() -> bool:
            try:
                return self._allowed(message) and self._consent(user_id) == consent_id
            except Exception:
                return False

        response = LOCAL_ONLY
        if topics:
            async with self._dispatch:
                if authorized():
                    response = await self._consult(topics, authorized, user_id=user_id)
        if not authorized():
            if response != LOCAL_ONLY:
                logger.info('Resposta da consulta retida | reason=authorization_lost')
            response = LOCAL_ONLY
        if fallback and response == LOCAL_ONLY:
            response = fallback
        elif fallback and response == DAILY_LIMIT:
            response = f'{DAILY_LIMIT}\n\n{fallback}'
        await message.reply_text(response, reply_to_message_id=message.message_id)

    async def _consult(self, topics: str, authorized, *, user_id: int | None = None) -> str:
        try:
            evidence = public_prompt_evidence(KnowledgeTools(self.knowledge).call(
                'search_approved_knowledge', {'query': topics}, agent_id=AgentId.ZION,
            ).render())
            if not evidence:
                return LOCAL_ONLY
            # The prompt is exactly (topics, evidence): an identical prompt
            # within the window gets the same validated answer for free.
            key = self._cache_key(topics, evidence)
            cached = self._cache_get(key)
            if cached is not None:
                self.stats['cache_hits'] += 1
                return cached
            if user_id is not None and not self._take_quota(user_id):
                self.stats['limited'] += 1
                logger.info('Consulta ao Grok recusada | reason=member_daily_quota')
                return DAILY_LIMIT
            messages = [
                {'role': 'system', 'content': (
                    'Responda em português de forma curta e com base apenas no material público aprovado. '
                    'Ao informar taxas, preserve as condições por rede, rota e plano. Se citar uma tabela, '
                    'inclua todos os planos aplicáveis e diferencie a taxa da plataforma dos custos de rede e terceiros. '
                    'Preserve qualificadores de disponibilidade. Não dê recomendações financeiras, '
                    'não solicite segredos, não invente informações e não execute ferramentas.'
                )},
                {'role': 'user', 'content': f'Temas da consulta: {topics}\nMaterial público:\n{evidence}'},
            ]
            max_tokens = 400
            bound = len(json.dumps(messages, ensure_ascii=False).encode()) + 256 + max_tokens
            charge = self.admission.reserve(XAI_PROVIDER, XAI_MODEL, bound)
            self.stats['grok_calls'] += 1
            try:
                result = await self.provider.complete(
                    messages, max_tokens=max_tokens, authorized=authorized,
                    notice_version=self.notice_version,
                )
                self.admission.settle(charge, result.input_tokens, result.output_tokens)
                check = validate_public_response(result.text, official_context=evidence)
                if check.allowed:
                    self._cache_put(key, result.text, self._cache_seconds())
                    return result.text
                fallback = None
                if check.reason == 'overbroad_platform_fee' and 'taxas e custos' in topics.split('; '):
                    fallback = public_fee_overview_reply(evidence, topics)
                if fallback is None:
                    fallback = public_fallback_for(check.reason, official_context=evidence, question=topics)
                fallback = 'Resposta da base pública da Z-SWAP:\n\n' + fallback
                filtered_seconds = min(FILTERED_CACHE_SECONDS, self._cache_seconds())
                if validate_public_response(fallback, official_context=evidence).allowed:
                    logger.info(
                        'Resposta do Grok filtrada | reason=%s delivery=official_knowledge', check.reason,
                    )
                    self._cache_put(key, fallback, filtered_seconds)
                    return fallback
                logger.info('Resposta do Grok filtrada | reason=%s delivery=withheld', check.reason)
                self._cache_put(key, REVIEW_ONLY, filtered_seconds)
                return REVIEW_ONLY
            finally:
                self.admission.retain_uncertain(charge)
        except ProviderBudgetError as exc:
            logger.warning('Consulta ao provedor encerrada | error=ProviderBudgetError reason=%s', exc)
            if str(exc) in DAILY_CAP_REASONS:
                self.stats['limited'] += 1
                return DAILY_LIMIT
        except Exception as exc:
            logger.warning(
                'Consulta ao provedor encerrada | error=%s', type(exc).__name__,
            )
        return LOCAL_ONLY

    def revoke(self, user_id: int) -> None:
        self.db.revoke_community_ai(user_id, time.time())
        for token, pending in tuple(self.pending.items()):
            if pending.user_id == user_id:
                self.pending.pop(token)
