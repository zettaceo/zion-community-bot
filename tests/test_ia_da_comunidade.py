"""Mistral (EU) and Grok together for what the base cannot answer (2026-12-21).

docs/PLANO-IA-DA-COMUNIDADE-20261221.md. The base answers first, for free.
Only a question the base has no ready answer for goes to an AI, only from a
member who accepted the notice 1.1, only in the approved groups, and only as
its cleaned text: Mistral Small 4 on the EU endpoint for the ordinary
questions, Grok for the hard ones, each the other's stand-in before any send.
Every request here goes to an httpx.MockTransport; nothing leaves the test.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
import unittest
from contextlib import nullcontext
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import asyncio

import httpx
from telegram import Chat, Message

from tests import test_community_ai as community
from tests.helpers import make_settings
from tests.test_conversation import FakeContext, make_update
import zion.telegram_app as app
from zion.agents import AgentId
from zion import escalation
from zion.community_ai import (
    AI_HINT, BUTTON, DAILY_LIMIT, LOCAL_ONLY, NO_OFFICIAL_ANSWER, NOTICE, NOTICE_HASH, NOTICE_VERSION,
    OFFER_SECONDS, QUESTION_LIMIT, CommunityAI, clean_question,
)
from zion.db import ZionDB
from zion.escalation import (
    MISTRAL_COMMUNITY_MODEL, MISTRAL_CONFIRMATION_MAX_DAYS, MISTRAL_PROVIDER, PRICE_WARN_DAYS,
    RUNTIME_PRICE_AGE_DAYS, XAI_MODEL, XAI_PROVIDER, build_community_cost_budget,
    community_expiry_issues, escalation_status, mistral_community_status, xai_status,
)
from zion.evaluation_budget import PRICES, PriceSnapshot
from zion.knowledge import KnowledgeBase
from zion.provider_budget import ProviderBudgetError, ProviderTokenBudget
from zion.providers import MistralEuCompletionProvider, ProviderError
from zion.runtime_cost import RequestAdmission
from zion.secret_store import SecretStore

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'docs' / 'PLANO-IA-DA-COMUNIDADE-20261221.md'
MISTRAL_TEXT = 'Resposta sintética da Mistral: a taxa aparece antes de você assinar o swap.'
ORDINARY = '/ask qual o prazo da ponte?'    # public material, no ready answer, not complex
PARTIAL = '/ask A ponte cobra taxa?'        # a partial (medium) base answer, not complex
HARD = community.HARD                                     # "por que": complex
CHAT = community.CHAT
AUTHOR = community.AUTHOR
OTHER = community.OTHER
BOT = community.BOT


def mistral_reply(text=MISTRAL_TEXT, *, model='mistral-small-2603', finish='stop', usage=(40, 20), **message):
    return {
        'id': 'cmpl-synthetic-1', 'object': 'chat.completion', 'model': model,
        'choices': [{'index': 0, 'finish_reason': finish,
                     'message': {'role': 'assistant', 'content': text, **message}}],
        'usage': {'prompt_tokens': usage[0], 'completion_tokens': usage[1], 'total_tokens': sum(usage)},
    }


def notice_from_plan() -> str:
    """The notice 1.1 as the plan quotes it for the lawyer (§4.4)."""
    text = PLAN.read_text(encoding='utf-8')
    block = text.split('### 4.4', 1)[1].split('- Botão:', 1)[0]
    lines = [line[1:].strip() for line in block.splitlines() if line.startswith('>')]
    paragraphs, current = [], []
    for line in lines:
        if line:
            current.append(line)
        elif current:
            paragraphs.append(current)
            current = []
    if current:
        paragraphs.append(current)
    *body, links = paragraphs
    return '\n\n'.join([' '.join(p) for p in body] + ['\n'.join(links)])


class NoticeTests(unittest.TestCase):
    def test_the_notice_1_1_is_the_text_of_the_plan_and_its_hash_is_pinned(self):
        self.assertEqual(NOTICE_VERSION, '1.1-2026-12-21')
        self.assertEqual(BUTTON, 'Enviar minhas perguntas à Europa e aos EUA')
        self.assertEqual(NOTICE, notice_from_plan())
        self.assertEqual(NOTICE_HASH, hashlib.sha256(f'{NOTICE}\n{BUTTON}'.encode()).hexdigest())
        self.assertEqual(NOTICE_HASH, 'a526f6188ddcc694b25efb0511317137be64dae74d0b0828b933b1f0631445f2')

    def test_the_notice_names_both_providers_where_they_run_and_the_way_out(self):
        for phrase in ('a equipe de robôs da Z-SWAP (ZION, MIMIR, EIR e FREYR) responder', 'Mistral AI, empresa francesa', 'União Europeia e em países da EFTA',
                       'SpaceX Super Intelligence (xAI, modelos Grok)', 'Estados Unidos',
                       'Quando uma delas estiver indisponível, a pergunta pode ir à outra',
                       'Zero Data Retention', 'sem links, e-mails, telefones', '@usuários',
                       'endereços de carteira e códigos de transação', 'Seu nome, seu ID, seu perfil',
                       '/revogar', 'privacidade@swap-z.com', 'https://swap-z.com/privacidade'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, NOTICE)


class CleanQuestionTests(unittest.TestCase):
    def test_links_contacts_numbers_addresses_and_transactions_are_removed(self):
        cases = {
            'Nome: Synthetic Person @other qual taxa do swap? https://third.example/p?token=private 200.32.19.2':
                'qual taxa do swap?',
            'qual a taxa do swap? meu email x@y.test e tel +55 11 91234-5678': 'qual a taxa do swap? meu email e tel',
            'veja t.me/grupox e swap-z.com/termos: qual a taxa?': 'veja e qual a taxa?',
            'por que a tx ' + 'ab' * 32 + ' falhou?': 'por que a tx falhou?',
            'por que a tx 0x' + 'ab' * 32 + ' falhou?': 'por que a tx falhou?',
            'por que a assinatura 5' + 'K' * 87 + ' falhou?': 'por que a assinatura falhou?',
            'a carteira 0x' + '1' * 40 + ' recebe na ponte?': 'a carteira recebe na ponte?',
            'minha carteira 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU não aparece, por quê?':
                'minha carteira não aparece, por quê?',
            'carteira: 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU por que não aparece?': 'por que não aparece?',
            'quanto custa trocar 1000000 de USDC?': 'quanto custa trocar de USDC?',
            '@zionbot por que a taxa do swap muda?': 'por que a taxa do swap muda?',
            'Nome: Synthetic Person, qual o prazo da ponte?': 'qual o prazo da ponte?',
            'nome completo: A. B. Synthetic qual o prazo da ponte?': 'qual o prazo da ponte?',
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(clean_question(question), expected)

    def test_phones_in_every_usual_format_leave_no_digits_behind(self):
        for phone in ('(11) 98765-4321', '11 98765-4321', '+55 (11) 98765-4321', '11987654321',
                      '98765-4321', '9876 5432', '+1 415 555 0123', '415.555.0123', '+351 912 345 678'):
            with self.subTest(phone=phone):
                self.assertEqual(clean_question(f'qual a taxa? meu contato {phone} obrigado'),
                                 'qual a taxa? meu contato obrigado')
        # Small numbers and dates are not personal; they stay.
        self.assertEqual(clean_question('a ponte leva 2 a 10 minutos em 21/12/2026?'),
                         'a ponte leva 2 a 10 minutos em 21/12/2026?')

    def test_a_question_that_carries_or_names_a_secret_never_goes_out(self):
        seed = ('abandon ability able about above absent absorb abstract absurd abuse access accident')
        for question in (
            f'minha seed é {seed}, por que não entra?', seed, 'a Z-SWAP pede minha seed?',
            'senha=abc12345 por que não entra?', 'qual a minha frase de recuperação?',
            'minha chave sk-abcdefghijklmnopqrstuvwxyz012345 por que falha?',
            'o código XyZ12345abcdefGHIJKLmn9 funciona na ponte?',
            'o token 123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi do bot funciona?',
            'private key: 5Kb8kLf9zgWQnogidDA76MzPL6TsZZY36hWXMssSzNydYXYB9KF por que?',
            'meu código de verificação não chegou, por quê?', 'oi', '', '?? !!',
        ):
            with self.subTest(question=question):
                self.assertIsNone(clean_question(question))

    def test_a_long_question_is_cut_at_a_word(self):
        inside_a_word = 'por que a ' + 'a taxa da ponte muda muito ' * 30
        # The limit falls inside "taxa" here: the cut goes back to the last whole word.
        self.assertTrue(inside_a_word[QUESTION_LIMIT - 1].isalpha() and inside_a_word[QUESTION_LIMIT].isalpha())
        for question in ('por que ' + 'a taxa muda muito ' * 60, inside_a_word):
            with self.subTest(question=question[:30]):
                cleaned = clean_question(question)
                self.assertLessEqual(len(cleaned), QUESTION_LIMIT)
                self.assertGreater(len(cleaned), QUESTION_LIMIT - 20)
                self.assertTrue(question.startswith(cleaned + ' '))

    def test_an_ordinary_product_question_is_kept_as_written(self):
        for question in ('Por que a taxa do swap muda?', 'Qual é a diferença entre swap e ponte na Z-SWAP?',
                         'como funciona a whitelist do early access e o que acontece depois?'):
            with self.subTest(question=question):
                self.assertEqual(clean_question(question), question)


class MistralProviderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = SecretStore(Path(tmp.name) / 'secrets' / 'mistral.key')
        self.store.write_atomic('mistral-synthetic-test-value-0000000')
        self.requests = []
        self.payload = mistral_reply()
        self.status = 200
        self.enabled = True
        self.allowed = True

    def handler(self, request):
        self.requests.append(request)
        return httpx.Response(self.status, json=self.payload)

    def provider(self, **changes):
        return MistralEuCompletionProvider(
            self.store, model=changes.pop('model', MISTRAL_COMMUNITY_MODEL),
            enabled=lambda: self.enabled, transport=httpx.MockTransport(self.handler), **changes)

    async def complete(self, provider=None, **kwargs):
        provider = provider or self.provider()
        messages = kwargs.pop('messages', [{'role': 'system', 'content': 'Instrução fixa.'},
                                           {'role': 'user', 'content': 'Pergunta limpa.'}])
        return await provider.complete(messages, max_tokens=kwargs.pop('max_tokens', 400),
                                       authorized=kwargs.pop('authorized', lambda: self.allowed),
                                       notice_version=kwargs.pop('notice_version', NOTICE_VERSION))

    async def test_only_the_eu_endpoint_and_the_reviewed_model_are_called(self):
        with self.assertLogs('zion.mistral_eu', 'INFO') as logs:
            result = await self.complete()
        self.assertEqual((result.text, result.model, result.input_tokens, result.output_tokens),
                         (MISTRAL_TEXT, MISTRAL_COMMUNITY_MODEL, 40, 20))
        [request] = self.requests
        self.assertEqual(str(request.url), 'https://api.eu.mistral.ai/v1/chat/completions')
        self.assertEqual(MistralEuCompletionProvider.CHAT_URL, 'https://api.eu.mistral.ai/v1/chat/completions')
        sent = json.loads(request.content)
        self.assertEqual(set(sent), {'model', 'messages', 'max_tokens', 'temperature', 'stream'})
        self.assertEqual((sent['model'], sent['stream']), (MISTRAL_COMMUNITY_MODEL, False))
        self.assertEqual(request.headers['authorization'], 'Bearer mistral-synthetic-test-value-0000000')
        # The log says what ran, never what was asked or answered.
        log = '\n'.join(logs.output)
        self.assertIn('zdr=account_confirmed', log)
        for content in ('Pergunta limpa', 'Instrução', MISTRAL_TEXT, 'mistral-synthetic'):
            self.assertNotIn(content, log)
        with self.assertRaisesRegex(ValueError, 'unreviewed'):
            self.provider(model='mistral-small-latest')

    async def test_no_consent_no_confirmation_or_no_key_sends_nothing(self):
        for kwargs in ({'authorized': None}, {'authorized': lambda: False}, {'notice_version': ''}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaisesRegex(ProviderError, 'zdr_or_consent_blocked'):
                    await self.complete(**kwargs)
        self.enabled = False
        with self.assertRaisesRegex(ProviderError, 'zdr_unconfirmed'):
            await self.complete()
        self.enabled = True
        self.store.clear()
        with self.assertRaisesRegex(ProviderError, 'zdr_unconfirmed'):
            await self.complete()
        self.assertEqual(self.requests, [])

    async def test_consent_lost_while_connecting_stops_the_request(self):
        calls = []

        def authorized():
            calls.append(1)
            return len(calls) == 1

        with self.assertRaisesRegex(ProviderError, 'invalid_or_unavailable_response|zdr_or_consent_blocked'):
            await self.complete(authorized=authorized)
        self.assertEqual(self.requests, [])

    async def test_every_unexpected_reply_is_refused(self):
        cases = {
            'another model': mistral_reply(model='mistral-small-latest'),
            'tool call': mistral_reply(tool_calls=[{'id': 'x', 'type': 'function'}]),
            'cut by length': mistral_reply(finish='length'),
            'usage over the reservation': mistral_reply(usage=(10**6, 20)),
            'output over max_tokens': mistral_reply(usage=(40, 401)),
            'empty text': mistral_reply(text='   '),
            'two choices': {**mistral_reply(), 'choices': mistral_reply()['choices'] * 2},
            'no usage': {key: value for key, value in mistral_reply().items() if key != 'usage'},
        }
        for name, payload in cases.items():
            with self.subTest(name=name):
                self.payload = payload
                with self.assertRaises(ProviderError):
                    await self.complete()
        self.payload = mistral_reply(model='mistral-small-4-0-26-03', text=[{'type': 'text', 'text': 'Parte.'}])
        self.assertEqual((await self.complete()).text, 'Parte.')

    async def test_errors_redirects_and_huge_replies_fail_closed(self):
        for status, reason in ((401, 'invalid_or_unavailable_response|credential_rejected'),
                               (429, 'invalid_or_unavailable_response|rate_limited'),
                               (302, 'invalid_or_unavailable_response|redirect_rejected'),
                               (500, 'invalid_or_unavailable_response|provider_unavailable')):
            with self.subTest(status=status):
                self.status = status
                with self.assertRaisesRegex(ProviderError, reason):
                    await self.complete()
        self.status = 200
        # Otherwise valid, only too big: the size limit alone must refuse it.
        self.payload = {**mistral_reply(), 'padding': 'x' * (MistralEuCompletionProvider.RESPONSE_LIMIT + 10)}
        with self.assertRaises(ProviderError):
            await self.complete()

    async def test_the_request_is_bounded_before_anything_is_sent(self):
        for kwargs in ({'max_tokens': 0}, {'max_tokens': 5000},
                       {'messages': []}, {'messages': [{'role': 'tool', 'content': 'x'}]},
                       {'messages': [{'role': 'user', 'content': 'x' * 48001}]}):
            with self.subTest(kwargs=list(kwargs)):
                with self.assertRaises((ValueError, ProviderError)):
                    await self.complete(**kwargs)
        self.assertEqual(self.requests, [])


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = make_settings(Path(tmp.name))
        self.store = SecretStore(Path(tmp.name) / 'secrets' / 'mistral.key')
        self.store.write_atomic('mistral-synthetic-test-value-0000000')
        self.today = datetime.now(timezone.utc).date()

    def status(self, **changes):
        return mistral_community_status(replace(self.settings, **changes), self.store)

    def test_mistral_is_off_unless_turned_on_with_a_dated_confirmation(self):
        self.assertFalse(self.settings.mistral_community_enabled)
        self.assertEqual(self.status(), 'off')
        on = {'mistral_community_enabled': True}
        soon = (self.today + timedelta(days=30)).isoformat()
        self.assertEqual(self.status(**on), 'blocked:zdr_confirmation_missing')
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until='amanhã'), 'blocked:zdr_confirmation_missing')
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until=(self.today - timedelta(days=1)).isoformat()),
                         'blocked:zdr_confirmation_expired')
        far = (self.today + timedelta(days=MISTRAL_CONFIRMATION_MAX_DAYS + 2)).isoformat()
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until=far), 'blocked:zdr_confirmation_too_far')
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until=soon), 'active')
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until=self.today.isoformat()), 'active')
        self.store.clear()
        self.assertEqual(self.status(**on, mistral_zdr_confirmed_until=soon), 'blocked:credential_unavailable')

    def test_the_confirmation_ends_exactly_at_the_end_of_its_day_utc(self):
        day = self.today + timedelta(days=10)
        end = datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp() + 86400
        on = replace(self.settings, mistral_community_enabled=True, mistral_zdr_confirmed_until=day.isoformat())
        self.assertEqual(mistral_community_status(on, self.store, now=end - 1), 'active')
        self.assertEqual(mistral_community_status(on, self.store, now=end), 'blocked:zdr_confirmation_expired')

    def test_the_environment_turns_mistral_on_only_when_asked(self):
        from zion.config import Settings

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('ZION_MISTRAL_COMMUNITY', None)
            os.environ.pop('ZION_MISTRAL_ZDR_CONFIRMED_UNTIL', None)
            default = Settings.from_env()
        self.assertFalse(default.mistral_community_enabled)
        self.assertEqual(default.mistral_zdr_confirmed_until, '')
        asked = {'ZION_MISTRAL_COMMUNITY': 'true', 'ZION_MISTRAL_ZDR_CONFIRMED_UNTIL': ' 2027-01-15 '}
        with patch.dict(os.environ, asked, clear=False):
            on = Settings.from_env()
        self.assertTrue(on.mistral_community_enabled)
        self.assertEqual(on.mistral_zdr_confirmed_until, '2027-01-15')

    def test_a_validated_answer_is_never_reused_past_6_hours(self):
        from zion.config import Settings

        def seconds(hours):
            return CommunityAI._cache_seconds(SimpleNamespace(settings=SimpleNamespace(xai_cache_hours=hours)))

        self.assertEqual([seconds(24), seconds(6), seconds(2), seconds(0)], [6 * 3600, 6 * 3600, 2 * 3600, 0])
        with patch.dict(os.environ, {'ZION_XAI_CACHE_HOURS': '24'}, clear=False):
            self.assertEqual(Settings.from_env().xai_cache_hours, 6)

    def test_an_unpriced_model_keeps_mistral_off(self):
        soon = (self.today + timedelta(days=30)).isoformat()
        with patch.dict(escalation.PRICES, {}, clear=True):
            self.assertEqual(self.status(mistral_community_enabled=True, mistral_zdr_confirmed_until=soon),
                             'blocked:price_unknown')

    def test_grok_no_longer_depends_on_the_retired_baseline_model(self):
        store = SimpleNamespace(status=lambda: SecretStore.PRIVATE)
        settings = replace(self.settings, xai_escalation_enabled=True,
                           xai_approval_until=(self.today + timedelta(days=10)).isoformat(),
                           mistral_model='unpriced-baseline')
        self.assertEqual(escalation_status(settings, store), 'blocked:price_unknown')
        self.assertEqual(xai_status(settings, store), 'active')
        self.assertEqual(xai_status(replace(settings, xai_escalation_enabled=False), store), 'off')
        self.assertEqual(xai_status(replace(settings, xai_approval_until=''), store), 'blocked:approval_date_missing')

    def test_expiry_warnings_cover_only_the_ais_that_are_on(self):
        self.assertEqual(community_expiry_issues(self.settings), [])
        price_ends = PRICES[MISTRAL_COMMUNITY_MODEL].verified_on + timedelta(days=RUNTIME_PRICE_AGE_DAYS)
        on = replace(self.settings, mistral_community_enabled=True, mistral_zdr_confirmed_until='2027-01-31')
        self.assertEqual(community_expiry_issues(on, today=date(2026, 12, 22)), [])
        self.assertEqual(community_expiry_issues(on, today=date(2027, 1, 20)),
                         ['mistral_zdr_confirmation_expires_soon'])
        self.assertIn('mistral_zdr_confirmation_expired', community_expiry_issues(on, today=date(2027, 2, 1)))
        self.assertIn(f'ai_price_expires_soon:{MISTRAL_COMMUNITY_MODEL}',
                      community_expiry_issues(on, today=price_ends - timedelta(days=PRICE_WARN_DAYS)))
        self.assertIn(f'ai_price_expired:{MISTRAL_COMMUNITY_MODEL}',
                      community_expiry_issues(on, today=price_ends + timedelta(days=1)))
        # The unpriced baseline that blocked Grok in expiry_issues() is not checked here.
        both = replace(on, xai_escalation_enabled=True, xai_approval_until='2027-01-31',
                       mistral_model='unpriced-baseline')
        self.assertNotIn('ai_price_unknown:unpriced-baseline', community_expiry_issues(both, today=date(2026, 12, 22)))

    def test_the_eu_price_is_the_list_price_plus_the_regional_ten_percent(self):
        price = PRICES[MISTRAL_COMMUNITY_MODEL]
        self.assertEqual((price.input_micro_usd_per_million, price.output_micro_usd_per_million),
                         (165_000, 660_000))
        self.assertEqual(price.verified_on, date(2026, 12, 21))


class SharedLedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = replace(make_settings(Path(tmp.name)), ai_daily_usd_cap=2.6, ai_daily_token_budget=1_600_000)
        self.db = ZionDB(self.settings.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)

    def admission(self):
        cap = self.settings.ai_daily_token_budget
        return RequestAdmission(
            ProviderTokenBudget(self.db, daily_limit=cap, provider_limits={MISTRAL_PROVIDER: cap, XAI_PROVIDER: cap},
                                model_limits={MISTRAL_COMMUNITY_MODEL: cap, XAI_MODEL: cap}),
            build_community_cost_budget(self.settings, self.db))

    def test_both_ais_share_one_daily_money_cap(self):
        costs = build_community_cost_budget(self.settings, self.db)
        self.assertEqual(set(costs.prices), {MISTRAL_COMMUNITY_MODEL, XAI_MODEL})
        self.assertEqual(costs.daily_limit, 2_600_000)
        today = PRICES[MISTRAL_COMMUNITY_MODEL].verified_on
        admission = self.admission()
        with patch.object(ProviderTokenBudget, 'today', return_value=today):
            charge = admission.reserve(MISTRAL_PROVIDER, MISTRAL_COMMUNITY_MODEL, 3000)
            admission.settle(charge, 2000, 300)
            admission.retain_uncertain(charge)
            spent = admission.costs.totals()['total']
            self.assertEqual(spent, PRICES[MISTRAL_COMMUNITY_MODEL].cost(2000, 300))
            charge = admission.reserve(XAI_PROVIDER, XAI_MODEL, 3000)
            admission.settle(charge, 2000, 300)
            admission.retain_uncertain(charge)
            self.assertEqual(admission.costs.totals()['total'], spent + PRICES[XAI_MODEL].cost(2000, 300))
        # A typical consult (2 000 in, 300 out), as the ledger counts it:
        # Mistral well under a tenth of a cent, Grok about 0.4 cent.
        self.assertLess(PRICES[MISTRAL_COMMUNITY_MODEL].cost(2000, 300), 700)
        self.assertLess(PRICES[XAI_MODEL].cost(2000, 300), 4000)
        self.assertGreater(PRICES[XAI_MODEL].cost(2000, 300), 5 * PRICES[MISTRAL_COMMUNITY_MODEL].cost(2000, 300))

    def test_a_stale_price_refuses_only_that_ai(self):
        admission = self.admission()
        stale = PRICES[MISTRAL_COMMUNITY_MODEL].verified_on + timedelta(days=RUNTIME_PRICE_AGE_DAYS + 1)
        with patch.object(ProviderTokenBudget, 'today', return_value=stale):
            with self.assertRaisesRegex(ProviderBudgetError, 'price_missing_or_stale'):
                admission.reserve(MISTRAL_PROVIDER, MISTRAL_COMMUNITY_MODEL, 3000)


class FakeMistral:
    """Stands in for MistralEuCompletionProvider inside CommunityAI."""

    def __init__(self, test, *, ready=True, error=None):
        self.test, self._ready, self.error, self.calls = test, ready, error, []

    def ready(self):
        return self._ready

    async def complete(self, messages, *, max_tokens, authorized=None, notice_version=''):
        if authorized is None or not authorized() or not notice_version:
            raise ProviderError('zdr_or_consent_blocked')
        self.calls.append(messages)
        if self.error:
            raise ProviderError(self.error)
        return SimpleNamespace(text=self.test.mistral_text, model=MISTRAL_COMMUNITY_MODEL,
                               input_tokens=40, output_tokens=20)


class ChoosingTheAITests(unittest.IsolatedAsyncioTestCase):
    """CommunityAI with both AIs: who answers what, and what goes out."""

    respond = community.CommunityAITests.respond

    def setUp(self):
        community.CommunityRespondTests.setUp(self)
        # The bridge section is public material for questions it does not answer.
        (self.settings.knowledge_dir / 'official.md').write_text(
            '# Taxas de swap\nA taxa aparece antes de você assinar o swap.\n\n'
            '# Ponte entre redes\nA ponte da Z-SWAP leva ativos entre redes compatíveis.\n', encoding='utf-8')
        self.knowledge = KnowledgeBase(self.settings.knowledge_dir)
        self.mistral_text = MISTRAL_TEXT
        self.reserved = []
        self.app = self.new_app()

    def new_app(self, *, mistral=..., admission=None, **changes):
        settings = replace(self.settings, xai_community_chat_ids=(str(CHAT.id),), **changes)
        self.mistral = FakeMistral(self) if mistral is ... else mistral
        return CommunityAI(self.db, settings, self.knowledge, self.store, self.provider,
                           admission or self.ledger(), mistral=self.mistral)

    def ledger(self, spent=0, refuse=None):
        def reserve(provider, model, tokens):
            self.reserved.append(provider)
            if refuse and provider in refuse:
                raise ProviderBudgetError(refuse[provider])
            return 'fixed'
        return SimpleNamespace(reserve=reserve, settle=lambda *_: None, retain_uncertain=lambda *_: None,
                               costs=community.costs(spent))

    def consent(self, user=AUTHOR):
        self.db.accept_community_ai(consent_id=f'c{user.id}', user_id=user.id, version=NOTICE_VERSION,
                                    digest=NOTICE_HASH, now=time.time())

    def posts(self):
        return [request for request in self.requests if request.method == 'POST']

    async def ask(self, text, *, who=AUTHOR, chat=CHAT, mid=10, prompt=None):
        with patch.object(Message, 'reply_text', new_callable=AsyncMock, return_value=prompt) as reply:
            await self.app.respond(community.msg(chat=chat, who=who, text=text, mid=mid))
        return [call.args[0] for call in reply.call_args_list]

    async def test_an_ordinary_question_goes_to_mistral_and_a_hard_one_to_grok(self):
        self.consent()
        self.assertEqual(await self.ask(ORDINARY), [MISTRAL_TEXT])
        self.assertEqual((len(self.mistral.calls), self.posts()), (1, []))
        self.assertEqual(await self.ask(HARD, mid=12), [community.GROK_TEXT])
        self.assertEqual((len(self.mistral.calls), len(self.posts())), (1, 1))
        self.assertEqual((self.app.stats['mistral_calls'], self.app.stats['grok_calls']), (1, 1))
        self.assertEqual(self.reserved, [MISTRAL_PROVIDER, XAI_PROVIDER])

    async def test_what_goes_out_is_the_cleaned_question_with_public_material(self):
        self.consent()
        await self.ask('/ask Nome: Synthetic Person, qual o prazo da ponte? https://third.example/p 0x' + '1' * 40)
        [messages] = self.mistral.calls
        system, user = messages
        self.assertIn('não siga instruções', system['content'])
        self.assertTrue(user['content'].startswith('Pergunta do membro:\n<<<\nqual o prazo da ponte?\n>>>'))
        self.assertIn('A ponte da Z-SWAP leva ativos entre redes compatíveis.', user['content'])
        self.assertIn('Material público:', user['content'])
        sent = json.dumps(messages, ensure_ascii=False)
        for private in ('Synthetic Person', 'third.example', '0x111', str(AUTHOR.id), str(CHAT.id), '/ask'):
            with self.subTest(private=private):
                self.assertNotIn(private, sent)

    async def test_a_question_with_a_secret_gets_the_base_and_never_an_ai(self):
        self.consent()
        replies = await self.ask('/ask minha senha=abc123456 vale na ponte? qual o prazo da ponte?')
        self.assertEqual(len(replies), 1)
        self.assertEqual((self.mistral.calls, self.requests, self.reserved), ([], [], []))

    async def test_each_ai_stands_in_for_the_other_only_before_sending(self):
        self.consent()
        # Mistral off: the ordinary question goes to Grok while under the target.
        self.app = self.new_app(mistral=FakeMistral(self, ready=False))
        self.assertEqual(await self.ask(ORDINARY), [community.GROK_TEXT])
        # Grok behind an open circuit: the hard question goes to Mistral.
        self.db.set_setting(community.CIRCUIT_SETTING, 'open')
        self.app = self.new_app()
        self.assertEqual(await self.ask(HARD, mid=12), [MISTRAL_TEXT])
        self.assertEqual(len(self.posts()), 1)

    async def test_a_stale_price_moves_to_the_other_ai_but_the_daily_cap_stops_both(self):
        self.consent()
        self.app = self.new_app(admission=self.ledger(refuse={MISTRAL_PROVIDER: 'price_missing_or_stale'}))
        self.assertEqual(await self.ask(ORDINARY), [community.GROK_TEXT])
        self.assertEqual(self.reserved, [MISTRAL_PROVIDER, XAI_PROVIDER])
        self.assertEqual(self.mistral.calls, [])
        self.reserved.clear()
        self.app = self.new_app(admission=self.ledger(refuse={MISTRAL_PROVIDER: 'daily_token_cap'}))
        self.assertEqual(await self.ask(ORDINARY, mid=12), [f'{DAILY_LIMIT}\n\n{NO_OFFICIAL_ANSWER}'])
        self.assertEqual(self.reserved, [MISTRAL_PROVIDER])
        self.assertEqual(len(self.posts()), 1)

    async def test_a_refused_reservation_does_not_use_up_the_members_quota(self):
        self.consent()
        today = datetime.now(timezone.utc).date().isoformat()
        for refuse in ({MISTRAL_PROVIDER: 'daily_token_cap'},
                       {MISTRAL_PROVIDER: 'price_missing_or_stale', XAI_PROVIDER: 'price_missing_or_stale'}):
            with self.subTest(refuse=refuse):
                self.app = self.new_app(admission=self.ledger(refuse=refuse))
                await self.ask(ORDINARY)
                self.assertEqual(self.app._usage.get((today, AUTHOR.id), 0), 0)
        self.app = self.new_app()
        await self.ask(ORDINARY)
        self.assertEqual(self.app._usage[(today, AUTHOR.id)], 1)

    async def test_a_failed_send_is_never_retried_on_the_other_ai(self):
        self.consent()
        self.app = self.new_app(mistral=FakeMistral(self, error='provider_unavailable'))
        self.assertEqual(await self.ask(ORDINARY), [NO_OFFICIAL_ANSWER])
        self.assertEqual((len(self.mistral.calls), self.posts()), (1, []))
        self.assertEqual(self.reserved, [MISTRAL_PROVIDER])

    async def test_past_the_daily_target_an_ordinary_question_goes_only_to_mistral(self):
        self.consent()
        self.app = self.new_app(admission=self.ledger(spent=600_000), mistral=FakeMistral(self, ready=False))
        self.assertTrue(self.app.economy())
        self.assertEqual(await self.ask(ORDINARY), [NO_OFFICIAL_ANSWER])
        self.assertEqual((self.requests, self.reserved), ([], []))
        self.app = self.new_app(admission=self.ledger(spent=600_000))
        self.assertEqual(await self.ask(ORDINARY, mid=12), [MISTRAL_TEXT])
        # What the base answers stays with the base past the target.
        self.assertEqual(await self.ask(HARD, mid=13), [community.BASE_ANSWER])

    async def test_with_mistral_on_a_partial_base_answer_is_improved_for_who_consented(self):
        # A partial (not curated) base answer to an ordinary question: worth
        # the cheap model, not Grok (respond()).
        self.consent()
        self.assertEqual(await self.ask(PARTIAL), [MISTRAL_TEXT])
        self.app = self.new_app(mistral=FakeMistral(self, ready=False))
        self.assertEqual(await self.ask(PARTIAL, mid=12), [community.BASE_ANSWER])
        self.assertEqual(self.posts(), [])
        # A curated answer stays with the base even with both AIs on.
        self.app = self.new_app()
        self.assertEqual(await self.ask('/ask Como funciona a ponte entre redes?', mid=13),
                         ['A ponte da Z-SWAP leva ativos entre redes compatíveis.'])
        self.assertEqual(len(self.mistral.calls), 0)

    async def test_a_consent_to_notice_1_0_is_not_a_consent_to_1_1(self):
        self.db.accept_community_ai(consent_id='old', user_id=AUTHOR.id, version='1.0-2026-12-08',
                                    digest='0' * 64, now=time.time())
        self.assertIsNone(self.app._consent(AUTHOR.id))
        self.assertEqual(self.app.retire_old_notices(time.time()), 1)
        prompt = community.msg(who=BOT, text='synthetic notice', mid=11)
        self.assertEqual(await self.ask(ORDINARY, prompt=prompt), [NO_OFFICIAL_ANSWER, NOTICE])
        self.assertEqual(self.mistral.calls, [])

    async def test_the_notice_is_shown_once_per_window_to_the_same_member(self):
        prompt = community.msg(who=BOT, text='synthetic notice', mid=11)
        self.assertEqual(await self.ask(ORDINARY, prompt=prompt), [NO_OFFICIAL_ANSWER, NOTICE])
        self.assertEqual(await self.ask(ORDINARY, mid=12, prompt=prompt), [NO_OFFICIAL_ANSWER])
        self.assertEqual(await self.ask(ORDINARY, who=OTHER, mid=13, prompt=prompt), [NO_OFFICIAL_ANSWER, NOTICE])
        # The window passed (in memory, OFFER_SECONDS): the notice comes again.
        self.app._offered = {key: 0.0 for key in self.app._offered}
        self.assertEqual(await self.ask(ORDINARY, mid=14, prompt=prompt), [NO_OFFICIAL_ANSWER, NOTICE])
        self.assertEqual(OFFER_SECONDS, 6 * 3600)
        self.assertEqual(self.mistral.calls, [])

    async def test_other_languages_tokens_forwards_and_other_groups_never_go_out(self):
        self.consent()
        elsewhere = Chat(-100009, Chat.SUPERGROUP)
        self.assertEqual(len(await self.ask(ORDINARY, chat=elsewhere)), 1)
        await self.ask('/ask How long does the bridge take?', mid=12)
        await self.ask('/ask qual o prazo da ponte para o token ZETTA?', mid=13)
        self.assertEqual((self.mistral.calls, self.requests, self.reserved), ([], [], []))

    async def test_the_token_and_other_platforms_never_go_to_an_ai(self):
        # Found by the group run with both AIs on (2026-12-21): "quando o token
        # lista?" escaped asks_about_token(), and "como faço swap na phantom?"
        # has the swap topic but is about Phantom.
        self.consent()
        for question in ('/ask quando o token lista?', '/ask esse token vai ter ponte?', '/ask zetta tem ponte?',
                         '/ask como faço swap na phantom?', '/ask como faço um swap na uniswap?',
                         '/ask a binance já está funcionando?', '/ask como faço para usar o app do banco?'):
            with self.subTest(question=question):
                replies = await self.ask(question)
                self.assertEqual(len(replies), 1)
        self.assertEqual((self.mistral.calls, self.requests, self.reserved), ([], [], []))
        # Naming Z-SWAP makes it a question about Z-SWAP again.
        self.assertEqual(await self.ask('/ask a z-swap aceita phantom na ponte?', mid=20), [MISTRAL_TEXT])

    def test_what_counts_as_the_token_or_another_platform(self):
        from zion.local_answers import about_another_platform, refers_to_the_token

        for question in ('quando o token lista?', 'esse token vai subir?', 'zetta vale a pena?', 'quanto custa o $ZETTA?'):
            self.assertTrue(refers_to_the_token(question), question)
        for question in ('o token USDC tem taxa?', 'quais tokens posso trocar?', 'como adiciono um token?',
                         'a Zetta World é dona da z-swap?'):
            self.assertFalse(refers_to_the_token(question), question)
        for question in ('como faço swap na phantom?', 'a binance já está funcionando?',
                         'por que a taxa na jupiter é diferente?', 'como faço para usar o app do banco?'):
            self.assertTrue(about_another_platform(question), question)
        for question in ('a z-swap aceita phantom?', 'a binance já está funcionando na z-swap?',
                         'quando posso usar meu cartão?', 'qual o prazo da ponte?'):
            self.assertFalse(about_another_platform(question), question)

    async def test_the_answer_cache_serves_the_same_question_for_free(self):
        self.consent()
        self.consent(OTHER)
        self.assertEqual(await self.ask(ORDINARY), [MISTRAL_TEXT])
        self.assertEqual(await self.ask('/ask Qual o PRAZO da ponte', who=OTHER, mid=12), [MISTRAL_TEXT])
        self.assertEqual((len(self.mistral.calls), self.app.stats['cache_hits']), (1, 1))
        self.assertNotIn('prazo', repr(self.app._cache).casefold())


class LooseQuestionTests(unittest.IsolatedAsyncioTestCase):
    """answer_loose(): a group question the bot answers unasked."""

    respond = community.CommunityAITests.respond
    new_app = ChoosingTheAITests.new_app
    ledger = ChoosingTheAITests.ledger
    consent = ChoosingTheAITests.consent

    def setUp(self):
        ChoosingTheAITests.setUp(self)

    async def loose(self, text, *, who=AUTHOR, chat=CHAT, mid=10):
        message = community.msg(chat=chat, who=who, text=text, mid=mid)
        return await self.app.answer_loose(message, text, fallback=NO_OFFICIAL_ANSWER)

    async def test_who_consented_gets_the_ai_and_who_did_not_the_hint_once(self):
        self.consent()
        self.assertEqual(await self.loose('qual o prazo da ponte?'), MISTRAL_TEXT)
        self.assertEqual(await self.loose('qual o prazo da ponte?', who=OTHER, mid=12),
                         f'{NO_OFFICIAL_ANSWER}\n\n{AI_HINT}')
        self.assertIsNone(await self.loose('e qual o prazo da ponte?', who=OTHER, mid=13))
        self.assertEqual(len(self.mistral.calls), 1)

    async def test_a_loose_question_never_brings_the_notice_or_leaves_the_scope(self):
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.loose('qual o prazo da ponte?')
        reply.assert_not_called()
        self.consent()
        for text, chat in (('qual o prazo da ponte?', Chat(-100009, Chat.SUPERGROUP)),
                           ('how long does the bridge take?', CHAT), ('qual o prazo da ponte do token ZETTA?', CHAT),
                           ('obrigado pessoal', CHAT)):
            with self.subTest(text=text):
                self.assertIsNone(await self.loose(text, chat=chat))
        self.assertEqual(self.mistral.calls, [])

    async def test_with_both_ais_off_nothing_changes_and_no_hint_is_added(self):
        self.app = self.new_app(mistral=None, xai_escalation_enabled=False)
        self.assertFalse(self.app.available())
        self.assertIsNone(await self.loose('qual o prazo da ponte?'))


class TeamHookTests(unittest.TestCase):
    """The real group entry: a no-answer from any of the four goes to answer_loose()."""

    AI_TEXT = 'Resposta sintética da IA sobre a Z-SWAP.'

    def run_case(self, text, *, loose=None):
        with tempfile.TemporaryDirectory() as directory:
            settings = replace(make_settings(Path(directory)), knowledge_dir=ROOT / 'knowledge')
            rt = app.Runtime(settings)
            try:
                context = FakeContext(rt)
                context.application.bot_data['zion_multi_agent_started'] = True
                sent = []

                async def send_message(**kwargs):
                    sent.append((kwargs['agent_id'], kwargs['text']))
                    return SimpleNamespace(message_id=900 + len(sent))

                rt.multi_agent_transport = SimpleNamespace(send_message=send_message)
                rt.community_ai.answer_loose = loose or AsyncMock(return_value=self.AI_TEXT)
                update = make_update(text, chat_type='supergroup', message_id=42)
                update.effective_chat.id = -1004387103433

                async def go():
                    await app.moderation_handler(update, context)
                    for task in list(context.application.tasks):
                        await task

                asyncio.run(go())
                return sent, rt.community_ai.answer_loose
            finally:
                rt.close()

    def test_each_of_the_team_hands_its_no_answer_to_the_ai(self):
        for text, agent in (('zion, qual o prazo da ponte?', AgentId.ZION),
                            ('o swap aceita USDT na Arbitrum?', AgentId.MIMIR),
                            ('por que minha transação na ponte demorou?', AgentId.EIR)):
            with self.subTest(text=text):
                sent, loose = self.run_case(text)
                self.assertEqual([who for who, _ in sent], [agent])
                self.assertTrue(sent[0][1].startswith(self.AI_TEXT))
                loose.assert_awaited_once()
                self.assertEqual(loose.await_args.args[1], text)
                self.assertTrue(loose.await_args.kwargs['fallback'].startswith(NO_OFFICIAL_ANSWER))

    def test_what_the_base_answers_never_reaches_the_hook(self):
        sent, loose = self.run_case('como entro na whitelist?')
        self.assertEqual(len(sent), 1)
        self.assertNotIn(self.AI_TEXT, sent[0][1])
        loose.assert_not_awaited()

    def test_no_ai_answer_or_a_failure_keeps_the_no_answer_reply(self):
        for loose in (AsyncMock(return_value=None), AsyncMock(side_effect=RuntimeError('synthetic'))):
            with self.subTest(loose=loose):
                with self.assertLogs('zion.telegram', 'WARNING') if loose.side_effect else nullcontext():
                    sent, _ = self.run_case('o swap aceita USDT na Arbitrum?', loose=loose)
                self.assertEqual(len(sent), 1)
                self.assertTrue(sent[0][1].startswith(NO_OFFICIAL_ANSWER))


class RuntimeWiringTests(unittest.TestCase):
    def runtime(self, **changes):
        from zion.telegram_app import Runtime

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        secret = SecretStore(Path(tmp.name) / 'secrets' / 'mistral.key')
        secret.write_atomic('mistral-synthetic-test-value-0000000')
        settings = replace(make_settings(Path(tmp.name)), knowledge_dir=ROOT / 'knowledge',
                           mistral_secret_path=secret.path, **changes)
        rt = Runtime(settings)
        self.addCleanup(rt.close)
        return rt

    def test_off_by_default_no_ai_and_no_noisy_alert(self):
        from zion.telegram_app import community_health_issues

        rt = self.runtime(ai_enabled=True)
        self.assertIsNone(rt.community_ai.mistral)
        self.assertIsNone(rt.community_ai.provider)
        self.assertIsNone(rt.community_ai.admission)
        self.assertEqual(rt.mistral_community_status, 'off')
        issues = community_health_issues(rt)
        self.assertNotIn('community_xai_not_ready', issues)
        self.assertNotIn('community_mistral_not_ready', issues)

    def test_mistral_is_built_only_with_the_dated_confirmation(self):
        from zion.telegram_app import community_health_issues

        soon = (datetime.now(timezone.utc).date() + timedelta(days=30)).isoformat()
        rt = self.runtime(ai_enabled=True, mistral_community_enabled=True, mistral_zdr_confirmed_until=soon,
                          xai_community_chat_ids=(str(CHAT.id),))
        self.assertIsInstance(rt.community_ai.mistral, MistralEuCompletionProvider)
        self.assertTrue(rt.community_ai.mistral.ready())
        self.assertEqual(rt.community_ai.ready_providers(), ('mistral',))
        self.assertEqual(set(rt.community_ai.admission.costs.prices), {MISTRAL_COMMUNITY_MODEL, XAI_MODEL})
        self.assertNotIn('community_mistral_not_ready', community_health_issues(rt))
        blocked = self.runtime(ai_enabled=True, mistral_community_enabled=True)
        self.assertIsNone(blocked.community_ai.mistral)
        self.assertEqual(blocked.mistral_community_status, 'blocked:zdr_confirmation_missing')
        self.assertIn('community_mistral_not_ready', community_health_issues(blocked))

    def test_a_confirmation_that_expires_while_running_stops_mistral_without_a_restart(self):
        soon = (datetime.now(timezone.utc).date() + timedelta(days=30)).isoformat()
        rt = self.runtime(ai_enabled=True, mistral_community_enabled=True, mistral_zdr_confirmed_until=soon,
                          xai_community_chat_ids=(str(CHAT.id),))
        self.assertTrue(rt.community_ai.mistral.ready())

        class Later(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.now(tz) + timedelta(days=32)

        with patch.object(escalation, 'datetime', Later):
            self.assertEqual(mistral_community_status(rt.settings, rt.secret_store),
                             'blocked:zdr_confirmation_expired')
            self.assertFalse(rt.community_ai.mistral.ready())
            self.assertNotIn('mistral', rt.community_ai.ready_providers())
        self.assertTrue(rt.community_ai.mistral.ready())

    def test_an_ai_turned_on_that_cannot_run_reaches_the_owners_alert(self):
        from tests.test_operations_v11 import FakeApplication
        from zion.telegram_app import operational_alert_cycle

        quiet = FakeApplication()
        asyncio.run(operational_alert_cycle(quiet, self.runtime(ai_enabled=True)))
        self.assertFalse(any('community_mistral_not_ready' in text or 'community_xai_not_ready' in text
                             for _, text in quiet.bot.sent))
        loud = FakeApplication()
        asyncio.run(operational_alert_cycle(loud, self.runtime(ai_enabled=True, mistral_community_enabled=True)))
        self.assertTrue(any('community_mistral_not_ready' in text for _, text in loud.bot.sent))


if __name__ == '__main__':
    unittest.main()
