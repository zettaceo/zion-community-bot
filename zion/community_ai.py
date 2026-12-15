"""Explicit, versioned consent for the optional ZION community consultation."""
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
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, MessageEntity

from .agents import AgentId
from .ai_service import sanitize_for_ai
from .escalation import XAI_MODEL, XAI_PROVIDER, escalation_status
from .knowledge_tools import KnowledgeTools
from .logging_safe import contains_high_confidence_credential
from .models import OperatingState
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
    'token ZETTA': r'zetta|tokens?',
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


class CommunityAI:
    def __init__(self, db, settings, knowledge, store, provider, admission):
        self.db = db
        self.settings = settings
        self.knowledge = knowledge
        self.store = store
        self.provider = provider
        self.admission = admission
        self._pilot = PilotScope.from_settings(settings)
        self.notice = PILOT_NOTICE
        self.notice_hash = PILOT_NOTICE_HASH
        self.notice_version = self._pilot.notice_version() if self._pilot else ''
        self.pending: dict[str, PendingConsent] = {}
        self._dispatch = asyncio.Lock()

    def retire_old_notices(self, now: float) -> int:
        if self._pilot is None or self._pilot.expires_at <= now:
            return self.db.retire_community_ai_notices(version='', digest='', now=now)
        return self.db.retire_community_ai_notices(
            version=self.notice_version, digest=self.notice_hash, now=now,
        )

    def available(self) -> bool:
        return bool(
            self._pilot is not None
            and self._pilot.expires_at > time.time()
            and self.provider is not None
            and escalation_status(self.settings, self.store) == 'active'
            and self.settings.ai_enabled
            and self.db.get_operating_state() in {OperatingState.NORMAL, OperatingState.ELEVATED}
            and self.db.get_setting(CIRCUIT_SETTING) is None
        )

    def _allowed(self, message: Message) -> bool:
        pilot = self._pilot
        author = message.from_user
        return (
            pilot is not None
            and message.chat.type in {'group', 'supergroup'}
            and message.chat.id == pilot.chat_id
            and author is not None
            and not author.is_bot
            and author.id in pilot.user_ids
            and self.available()
        )

    def _consent(self, user_id: int) -> str | None:
        return self.db.active_community_ai_consent(
            user_id=user_id, version=self.notice_version, digest=self.notice_hash,
        )

    async def ask(self, message: Message) -> None:
        if message.from_user is None or message.from_user.is_bot:
            return
        question = extract_question(message)
        # Forwarded messages and quotes are outside the author's opt-in.
        if not question_topics(question) or message.forward_origin or message.external_reply:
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

    async def _answer(self, message: Message, question: str, consent_id: str) -> None:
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
                    response = await self._consult(topics, authorized)
        if not authorized():
            if response != LOCAL_ONLY:
                logger.info('Resposta da consulta retida | reason=authorization_lost')
            response = LOCAL_ONLY
        await message.reply_text(response, reply_to_message_id=message.message_id)

    async def _consult(self, topics: str, authorized) -> str:
        try:
            evidence = public_prompt_evidence(KnowledgeTools(self.knowledge).call(
                'search_approved_knowledge', {'query': topics}, agent_id=AgentId.ZION,
            ).render())
            if not evidence:
                return LOCAL_ONLY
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
            try:
                result = await self.provider.complete(
                    messages, max_tokens=max_tokens, authorized=authorized,
                    notice_version=self.notice_version,
                )
                self.admission.settle(charge, result.input_tokens, result.output_tokens)
                check = validate_public_response(result.text, official_context=evidence)
                if check.allowed:
                    return result.text
                fallback = None
                if check.reason == 'overbroad_platform_fee' and 'taxas e custos' in topics.split('; '):
                    fallback = public_fee_overview_reply(evidence, topics)
                if fallback is None:
                    fallback = public_fallback_for(check.reason, official_context=evidence, question=topics)
                fallback = 'Resposta da base pública da Z-SWAP:\n\n' + fallback
                if validate_public_response(fallback, official_context=evidence).allowed:
                    logger.info(
                        'Resposta do Grok filtrada | reason=%s delivery=official_knowledge', check.reason,
                    )
                    return fallback
                logger.info('Resposta do Grok filtrada | reason=%s delivery=withheld', check.reason)
                return REVIEW_ONLY
            finally:
                self.admission.retain_uncertain(charge)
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
