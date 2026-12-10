"""Owner-approved xAI (grok-4.3) escalation: composition, scope and fail-safes.

Kimi is retired from the runtime: ZION_KIMI_ESCALATION never composes it.
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.helpers import make_settings
from zion.ai_service import AIService
from zion.db import ZionDB
from zion.escalation import (XAI_MODEL, XAI_PROVIDER, approval_expiry, build_ai_composition,
                             escalation_status)
from zion.evaluation_budget import PRICES
from zion.knowledge import KnowledgeBase
from zion.models import AIAnswer
from zion.provider_budget import ProviderTokenBudget
from zion.providers import Completion, ProviderError, XaiCompletionProvider
from zion.runtime_cost import RuntimeCostBudget
from zion.secret_store import SecretStore

ROOT = Path(__file__).resolve().parents[1]
HARD = ('Concerteza deve ter plataformas mais baratas, que oferecem '
        'a mesma coisa que a zswap e já consolidadas no mercado')


class Store:
    def __init__(self, status=SecretStore.PRIVATE):
        self._status = status

    def status(self):
        return self._status

    def read(self):
        return 'synthetic-xai-key-for-tests-000000000000'


class FakeGrok:
    configured = True

    def __init__(self):
        self.calls = []

    async def complete(self, messages, *, max_tokens):
        self.calls.append(messages)
        return Completion('Resposta do Grok baseada na fonte pública.', XAI_MODEL, 900, 80, 5)


class FakeMistral:
    configured = True

    def __init__(self):
        self.calls = 0

    async def answer(self, **_kwargs):
        self.calls += 1
        return AIAnswer(text='Resposta do Ministral.', model='ministral-8b-2512',
                        input_tokens=10, output_tokens=5, latency_ms=1)


class EscalationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = replace(make_settings(Path(temp.name)), ai_enabled=True,
                            knowledge_dir=ROOT / 'knowledge', ai_daily_token_budget=1000000)
        self.db = ZionDB(self.base.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)
        self.later = (date.today() + timedelta(days=2)).isoformat()
        self.active = replace(self.base, xai_escalation_enabled=True,
                              xai_approval_until=self.later, ai_daily_usd_cap=2.0)

    def test_off_by_default_keeps_the_baseline_only_service(self):
        self.assertEqual(escalation_status(self.base, Store()), 'off')
        self.assertEqual(build_ai_composition(self.base, self.db, Store()), {})

    def test_every_missing_condition_blocks(self):
        yesterday = (date.today() - timedelta(days=2)).isoformat()
        cases = {
            'blocked:approval_date_missing': replace(self.active, xai_approval_until=''),
            'blocked:approval_expired': replace(self.active, xai_approval_until=yesterday),
            'blocked:price_unknown': replace(self.active, mistral_model='unpriced-model'),
        }
        for expected, settings in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(escalation_status(settings, Store()), expected)
                self.assertEqual(build_ai_composition(settings, self.db, Store()), {})
        for status in (SecretStore.MISSING, SecretStore.UNSAFE):
            with self.subTest(status=status):
                self.assertEqual(escalation_status(self.active, Store(status)),
                                 'blocked:credential_unavailable')
                self.assertEqual(build_ai_composition(self.active, self.db, Store(status)), {})

    def test_approval_expires_at_end_of_day_utc(self):
        self.assertIsNone(approval_expiry('amanhã'))
        self.assertEqual(approval_expiry('2026-11-02') - approval_expiry('2026-11-01'), 86400)

    def test_the_retired_kimi_flag_composes_nothing(self):
        legacy = replace(self.base, kimi_escalation_enabled=True, kimi_approval_until=self.later)
        with self.assertLogs('zion.escalation', level='WARNING') as logs:
            self.assertEqual(build_ai_composition(legacy, self.db, Store()), {})
        self.assertIn('Kimi aposentada', '\n'.join(logs.output))
        both = replace(self.active, kimi_escalation_enabled=True, kimi_approval_until=self.later)
        composition = build_ai_composition(both, self.db, Store())
        self.assertEqual(set(composition['completion_providers']), {(XAI_PROVIDER, XAI_MODEL)})
        self.assertEqual([(a.provider, a.model) for a in composition['generation_policy'].approvals],
                         [(XAI_PROVIDER, XAI_MODEL)])

    def test_composition_wires_the_real_adapter_prices_and_caps(self):
        composition = build_ai_composition(self.active, self.db, Store())
        self.assertEqual(set(composition), {'generation_policy', 'completion_providers',
                                            'runtime_cost_budget'})
        adapter = composition['completion_providers'][(XAI_PROVIDER, XAI_MODEL)]
        self.assertIsInstance(adapter, XaiCompletionProvider)
        self.assertEqual(adapter.model, 'grok-4.3')
        costs = composition['runtime_cost_budget']
        self.assertEqual(set(costs.prices), {self.active.mistral_model, XAI_MODEL})

    def service(self):
        composition = build_ai_composition(self.active, self.db, Store())
        grok = FakeGrok()
        composition['completion_providers'] = {(XAI_PROVIDER, XAI_MODEL): grok}
        ai = AIService(self.active, self.db, KnowledgeBase(ROOT / 'knowledge'), **composition)
        ai.client = FakeMistral()
        return ai, grok

    def ask(self, ai, question, agent='zion'):
        today = PRICES[XAI_MODEL].verified_on
        with patch.object(ProviderTokenBudget, 'today', return_value=today), \
                patch.object(RuntimeCostBudget, 'today', return_value=today):
            return asyncio.run(ai.answer(chat_id=1, user_id=2, question=question, agent_id=agent))

    def test_only_hard_public_turns_go_to_grok_without_history(self):
        ai, grok = self.service()
        answer = self.ask(ai, HARD)
        self.assertEqual(answer.model, XAI_MODEL)
        # One generation; grok-4.3 is not a measured grounding reviewer.
        self.assertEqual(len(grok.calls), 1)
        self.assertNotIn('User:', str(grok.calls[0]))
        simple = self.ask(ai, 'Quais redes a Z-SWAP suporta atualmente?')
        self.assertNotEqual(simple.model, XAI_MODEL)
        self.assertEqual(len(grok.calls), 1)

    def test_a_guard_rejected_grok_reply_gets_one_grok_rewrite(self):
        ai, grok = self.service()
        replies = iter(['Use /api/admin/SECRET_CANARY',
                        'Resposta do Grok baseada na fonte pública.'])

        async def complete(messages, *, max_tokens):
            grok.calls.append(messages)
            return Completion(next(replies), XAI_MODEL, 900, 80, 5)
        grok.complete = complete
        answer = self.ask(ai, HARD)
        self.assertEqual(len(grok.calls), 2)
        self.assertEqual(answer.text, 'Resposta do Grok baseada na fonte pública.')
        self.assertNotIn('User:', str(grok.calls[1]))

    def test_spent_budget_falls_back_to_the_baseline_answer(self):
        ai, grok = self.service()
        ai.runtime_cost_budget.request_limit = 1
        answer = self.ask(ai, HARD)
        self.assertEqual(grok.calls, [])
        self.assertNotIn('limite de uso', answer.text)

    def test_a_refused_overrun_fails_that_turn_only(self):
        """An xAI reply above the reservation never poisons the ledgers."""
        ai, grok = self.service()

        async def overrun(messages, *, max_tokens):
            grok.calls.append(messages)
            raise ProviderError('usage_exceeds_reservation')
        grok.complete = overrun
        self.ask(ai, HARD)
        self.assertEqual(len(grok.calls), 1)
        today = PRICES[XAI_MODEL].verified_on
        charged = ai.runtime_cost_budget.totals(today=today)['providers'].get(XAI_PROVIDER, 0)
        self.assertGreater(charged, 0)  # the reservation stays as an uncertain charge
        self.assertTrue(ai.accounting_healthy)
        ai.runtime_cost_budget.totals(today=today)  # raises if the ledger were poisoned
        simple = self.ask(ai, 'Quais redes a Z-SWAP suporta atualmente?')
        for refusal in ('limite de uso', 'indisponível'):
            self.assertNotIn(refusal, simple.text)


if __name__ == '__main__':
    unittest.main()
