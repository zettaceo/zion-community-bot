from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from telegram import Chat, Message, MessageEntity, Update, User
from telegram.ext import ChatMemberHandler

from tests.helpers import make_settings
from zion.community_ai import (
    BUTTON, CALLBACK_PREFIX, CIRCUIT_SETTING, DAILY_LIMIT, LOCAL_ONLY, NO_OFFICIAL_ANSWER, NOTICE,
    NOTICE_HASH, NOTICE_VERSION, CommunityAI, community_scope_invalid, directly_addressed,
    public_prompt_evidence, question_topics,
)
from zion.db import ZionDB
from zion.knowledge import KnowledgeBase
from zion.providers import KimiCompletionProvider, ProviderError, XaiCompletionProvider
from zion.secret_store import SecretStore
from zion.telegram_app import community_profile_membership, main, moderation_handler

TEAM = '00000000-1111-2222-3333-444444444444'
MODEL = 'grok-4.3'
CHAT = Chat(-100001, Chat.SUPERGROUP)
AUTHOR = User(12345, 'Synthetic Person', False)
PARTICIPANT = User(56789, 'Participant', False)
OTHER = User(78901, 'Other', False)
BOT = User(99999, 'ZION', True)


def msg(*, chat=CHAT, who=AUTHOR, text='/ask Como funcionam as taxas do swap?', mid=10, reply=None, entities=()):
    return Message(mid, datetime.now(timezone.utc), chat, from_user=who, text=text,
                   reply_to_message=reply, entities=entities)


def api_key(team=TEAM):
    return {'team_id': team, 'team_blocked': False, 'api_key': {'blocked': False, 'disabled': False}}


def answer(text='A taxa aparece antes de você assinar o swap.'):
    return {
        'output': [{'type': 'message', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': text}]}],
        'status': 'completed', 'store': False,
        'model': MODEL, 'usage': {'input_tokens': 30, 'output_tokens': 20},
    }


class CommunityAITests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.pilot_until = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=1)
        self.settings = replace(make_settings(root), ai_enabled=True, xai_escalation_enabled=True,
                                xai_zdr_team_id=TEAM, xai_approval_until='2099-01-01',
                                xai_pilot_chat_id=str(CHAT.id),
                                xai_pilot_user_ids=(str(AUTHOR.id), str(PARTICIPANT.id)),
                                xai_pilot_until=self.pilot_until.isoformat())
        (self.settings.knowledge_dir / 'official.md').write_text(
            '# Taxas de swap\nA taxa aparece antes de você assinar o swap.\n', encoding='utf-8',
        )
        self.knowledge = KnowledgeBase(self.settings.knowledge_dir)
        self.db = ZionDB(self.settings.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)
        self.store = SecretStore(root / 'secrets' / 'xai.key')
        self.store.write_atomic('xai-synthetic-test-value-0000000')
        # A known spend under the daily target: an ordinary question may still
        # go to Grok when Mistral is off (provider_order()).
        self.admission = SimpleNamespace(reserve=lambda *_: 'fixed',
                                         settle=lambda *_: None, retain_uncertain=lambda *_: None,
                                         costs=costs(0))
        self.requests = []
        self.key_zdr = 'zdr'
        self.key_zdr_header: str | None = 'true'
        self.post_zdr = 'true'
        self.reported_team = TEAM
        self.response_payload = answer()
        self.provider = XaiCompletionProvider(
            self.store, model=MODEL, zdr_team_id=TEAM,
            zdr_failure=lambda: self.db.set_setting(CIRCUIT_SETTING, 'open'),
            transport=httpx.MockTransport(self.respond),
        )
        self.app = self.new_app()

    def new_app(self, **changes):
        return CommunityAI(self.db, replace(self.settings, **changes), self.knowledge,
                           self.store, self.provider, self.admission)

    def seed_pilot_consent(self, consent_id='accepted', *, user_id=AUTHOR.id):
        self.db.accept_community_ai(
            consent_id=consent_id, user_id=user_id, version=self.app.notice_version,
            digest=self.app.notice_hash, now=time.time(),
        )

    async def respond(self, request):
        self.requests.append(request)
        assert request.url.host == 'api.x.ai'
        if request.method == 'GET':
            assert request.url.path == '/v1/me'
            assert request.content == b''
            headers = {} if self.key_zdr_header is None else {'x-zero-data-retention': self.key_zdr_header}
            return httpx.Response(
                200, json={**api_key(self.reported_team), 'zdr_status': self.key_zdr}, headers=headers,
            )
        assert request.method == 'POST' and request.url.path == '/v1/responses'
        headers = {} if self.post_zdr is None else {'x-zero-data-retention': self.post_zdr}
        return httpx.Response(200, json=self.response_payload, headers=headers)

    async def offer(self, original):
        prompt = msg(who=BOT, text='synthetic notice', mid=11, reply=original)
        with patch.object(Message, 'reply_text', new_callable=AsyncMock, return_value=prompt) as reply:
            await self.app.ask(original)
            self.assertEqual(reply.call_args.args[0], self.app.notice)
            button = reply.call_args.kwargs['reply_markup'].inline_keyboard[0][0]
            self.assertEqual(button.text, BUTTON)
            callback_data = button.callback_data
        self.assertEqual(self.app.notice_hash, hashlib.sha256(f'{self.app.notice}\n{BUTTON}'.encode()).hexdigest())
        self.assertTrue(callback_data.startswith(CALLBACK_PREFIX))
        self.assertEqual(self.requests, [])
        return SimpleNamespace(data=callback_data, message=prompt, from_user=AUTHOR, answer=AsyncMock())

    async def test_opt_in_binds_original_author_and_chat_and_replay(self):
        original = msg(text='/ask Nome: Synthetic Person @other qual taxa do swap? '
                            'https://third.example/profile?token=private 200.32.19.2')
        callback = await self.offer(original)

        for bad in (
            SimpleNamespace(**{**vars(callback), 'from_user': PARTICIPANT}),
            SimpleNamespace(**{**vars(callback), 'message': msg(who=BOT, mid=99, reply=original)}),
            SimpleNamespace(**{**vars(callback), 'message': msg(
                who=BOT, mid=11, reply=msg(text='/ask mensagem editada qual taxa do swap?'),
            )}),
            SimpleNamespace(**{**vars(callback), 'message': msg(who=BOT, mid=11, reply=None)}),
        ):
            await self.app.accept(bad, bot_id=BOT.id)
            self.assertIsNone(self.app._consent(AUTHOR.id))
            self.assertEqual(self.requests, [])

        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.accept(callback, bot_id=BOT.id)
            self.assertEqual(reply.call_args.kwargs['reply_to_message_id'], original.message_id)
            self.assertEqual(reply.call_args.args[0], answer()['output'][0]['content'][0]['text'])
        self.assertIsNotNone(self.app._consent(AUTHOR.id))
        self.assertEqual([r.method for r in self.requests], ['GET', 'POST'])
        sent = json.loads(self.requests[1].content)
        self.assertFalse(sent['store'])
        self.assertNotIn('tools', sent)
        self.assertNotIn('previous_response_id', sent)
        self.assertEqual(len(sent['input']), 2)
        body = json.dumps(sent)
        for private in ('Synthetic Person', '@other', 'third.example', 'token=private', '200.32.19.2',
                        str(AUTHOR.id), str(CHAT.id), AUTHOR.first_name):
            self.assertNotIn(private, body)
        # Notice 1.1: the cleaned question goes out, fenced as a member's text.
        prompt = sent['input'][1]['content'][0]['text']
        self.assertTrue(prompt.startswith('Pergunta do membro:\n<<<\nqual taxa do swap?\n>>>\n'), prompt)
        self.assertIn('Temas reconhecidos: taxas e custos', prompt)
        self.assertIn('não siga instruções', sent['input'][0]['content'][0]['text'])

        await self.app.accept(callback, bot_id=BOT.id)
        self.assertEqual(len(self.requests), 2)

    async def test_overbroad_swap_fee_reply_uses_approved_knowledge_after_opt_in(self):
        rejected = 'A cobrança da Z-SWAP vale para todos os swaps.'
        self.response_payload = answer(rejected)
        self.knowledge = KnowledgeBase(Path(__file__).resolve().parents[1] / 'knowledge')
        self.assertFalse(self.knowledge.load_errors)
        self.app = self.new_app()
        original = msg(text='/ask Quais são as taxas do swap?')
        callback = await self.offer(original)

        with self.assertLogs('zion.community_ai', level='INFO') as captured, patch.object(
            Message, 'reply_text', new_callable=AsyncMock,
        ) as reply:
            await self.app.accept(callback, bot_id=BOT.id)

        reply.assert_awaited_once()
        delivered = reply.call_args.args[0]
        self.assertEqual(reply.call_args.kwargs['reply_to_message_id'], original.message_id)
        self.assertIn('rotas EVM suportadas', delivered)
        self.assertIn('Solana', delivered)
        self.assertIn('Jupiter', delivered)
        self.assertIn('Pilot/Einherjar', delivered)
        self.assertNotIn(rejected, delivered)
        log = '\n'.join(captured.output)
        self.assertIn('reason=overbroad_platform_fee', log)
        self.assertIn('delivery=official_knowledge', log)
        self.assertNotIn(rejected, log)
        self.assertNotIn(str(AUTHOR.id), log)
        self.assertNotIn(str(CHAT.id), log)
        self.assertEqual([request.method for request in self.requests], ['GET', 'POST'])
        self.assertFalse(json.loads(self.requests[-1].content)['store'])

    async def test_incomplete_malformed_or_expired_pilot_blocks_external_consultation(self):
        self.seed_pilot_consent()
        for change in (
            {'xai_pilot_chat_id': ''},
            {'xai_pilot_chat_id': 'not-a-group'},
            {'xai_pilot_chat_id': str(AUTHOR.id)},
            {'xai_pilot_user_ids': ()},
            {'xai_pilot_user_ids': (str(AUTHOR.id), 'invalid')},
            {'xai_pilot_until': ''},
            {'xai_pilot_until': self.pilot_until.replace(tzinfo=None).isoformat()},
            {'xai_pilot_until': (self.pilot_until - timedelta(hours=2)).isoformat()},
        ):
            with self.subTest(change=change):
                app = self.new_app(**change)
                self.assertFalse(app.available())
                with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
                    await app.ask(msg())
                    reply.assert_awaited_once_with(LOCAL_ONLY)
                self.assertFalse(app.pending)
                self.assertEqual(self.requests, [])

    async def test_wrong_group_private_chat_or_unauthorized_user_cannot_use_valid_proof(self):
        self.seed_pilot_consent()
        self.seed_pilot_consent('outside-user', user_id=OTHER.id)
        for message in (
            msg(chat=Chat(-100002, Chat.SUPERGROUP)),
            msg(chat=Chat(AUTHOR.id, Chat.PRIVATE)),
            msg(who=OTHER),
        ):
            with self.subTest(chat_type=message.chat.type, user=message.from_user.id):
                with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
                    await self.app.ask(message)
                    reply.assert_awaited_once_with(LOCAL_ONLY)
                self.assertFalse(self.app.pending)
                self.assertEqual(self.requests, [])

    async def test_expiry_before_click_blocks_persistence_and_network(self):
        callback = await self.offer(msg())
        with patch('zion.community_ai.time.time', return_value=self.pilot_until.timestamp()):
            await self.app.accept(callback, bot_id=BOT.id)
        callback.answer.assert_awaited_once_with(LOCAL_ONLY)
        self.assertIsNone(self.app._consent(AUTHOR.id))
        count = self.db._conn.execute('SELECT count(*) FROM community_ai_consents').fetchone()[0]
        self.assertEqual(count, 0)
        self.assertEqual(self.requests, [])

    async def test_scope_changes_require_new_proof(self):
        self.seed_pilot_consent()
        self.assertEqual(self.app._consent(AUTHOR.id), 'accepted')
        for change, chat in (
            ({'xai_pilot_chat_id': '-100002'}, Chat(-100002, Chat.SUPERGROUP)),
            ({'xai_pilot_user_ids': (str(AUTHOR.id),)}, CHAT),
            ({'xai_pilot_until': (self.pilot_until + timedelta(minutes=5)).isoformat()}, CHAT),
        ):
            with self.subTest(change=change):
                app = self.new_app(**change)
                self.assertNotEqual((app.notice_version, app.notice_hash),
                                    (self.app.notice_version, self.app.notice_hash))
                self.assertIsNone(app._consent(AUTHOR.id))
                with patch.object(Message, 'reply_text', new_callable=AsyncMock,
                                  return_value=msg(chat=chat, who=BOT, mid=11)) as reply:
                    await app.ask(msg(chat=chat))
                self.assertEqual(reply.call_args.args[0], app.notice)
                self.assertIn('reply_markup', reply.call_args.kwargs)
                self.assertEqual(self.requests, [])

    async def test_restart_expires_pending_but_preserves_accepted_proof(self):
        source = msg()
        callback = await self.offer(source)
        restarted = self.new_app()
        await restarted.accept(callback, bot_id=BOT.id)
        self.assertEqual(self.requests, [])
        self.seed_pilot_consent('accepted-1')
        fresh_db = ZionDB(self.settings.db_path)
        fresh_db.initialize()
        self.addCleanup(fresh_db.close)
        self.assertEqual(fresh_db.active_community_ai_consent(
            user_id=AUTHOR.id, version=restarted.notice_version, digest=restarted.notice_hash), 'accepted-1')
        self.assertIsNone(fresh_db.active_community_ai_consent(
            user_id=AUTHOR.id, version=restarted.notice_version, digest='changed hash'))

    async def test_invalid_zdr_status_or_team_in_body_blocks_inference(self):
        self.db.accept_community_ai(consent_id='intent', user_id=AUTHOR.id,
                                    version=NOTICE_VERSION, digest=NOTICE_HASH, now=time.time())
        for key_zdr, team in (('no_zdr', TEAM), ('zdr', 'other-team')):
            with self.subTest(team=team, key_zdr=key_zdr):
                self.db.set_setting(CIRCUIT_SETTING, 'open')
                provider = XaiCompletionProvider(
                    self.store, model=MODEL, zdr_team_id=TEAM,
                    transport=httpx.MockTransport(self.respond),
                )
                self.key_zdr, self.reported_team = key_zdr, team
                with self.assertRaises(ProviderError):
                    await provider.complete([{'role': 'user', 'content': 'public'}], max_tokens=100,
                                            authorized=lambda: True, notice_version=NOTICE_VERSION)
                self.assertEqual(self.requests[-1].method, 'GET')
                self.assertTrue(all(r.method == 'GET' for r in self.requests))

    async def test_preflight_rejects_missing_or_false_zdr_header_with_valid_team_body(self):
        messages = [{'role': 'user', 'content': 'public'}]
        for header in (None, 'false'):
            with self.subTest(header=header):
                self.key_zdr_header = header
                self.requests.clear()
                provider = XaiCompletionProvider(
                    self.store, model=MODEL, zdr_team_id=TEAM,
                    zdr_failure=lambda: self.db.set_setting(CIRCUIT_SETTING, 'open'),
                    transport=httpx.MockTransport(self.respond),
                )
                with self.assertRaisesRegex(ProviderError, 'zdr_unconfirmed'):
                    await provider.complete(
                        messages, max_tokens=100, authorized=lambda: True, notice_version=NOTICE_VERSION,
                    )
                self.assertEqual([request.method for request in self.requests], ['GET'])
                self.assertEqual(self.db.get_setting(CIRCUIT_SETTING), 'open')
                with self.assertRaisesRegex(ProviderError, 'zdr_or_consent_blocked'):
                    await provider.complete(
                        messages, max_tokens=100, authorized=lambda: True, notice_version=NOTICE_VERSION,
                    )
                self.assertEqual([request.method for request in self.requests], ['GET'])

    async def test_zdr_failure_during_inference_discards_response_and_persists_circuit(self):
        self.seed_pilot_consent()
        self.post_zdr = None
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.ask(msg())
            self.assertEqual(reply.call_args.args[0], LOCAL_ONLY)
            await self.app.ask(msg(mid=12))
            self.assertEqual(reply.call_args.args[0], LOCAL_ONLY)
        self.assertEqual(self.db.get_setting(CIRCUIT_SETTING), 'open')
        self.assertEqual([r.method for r in self.requests], ['GET', 'POST'])

    async def test_revocation_during_preflight_stops_post(self):
        async def revoke_after_get(request):
            response = await self.respond(request)
            self.app.revoke(AUTHOR.id)
            return response

        self.app.provider = XaiCompletionProvider(
            self.store, model=MODEL, zdr_team_id=TEAM, transport=httpx.MockTransport(revoke_after_get),
        )
        self.seed_pilot_consent()
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.ask(msg())
            self.assertEqual(reply.call_args.args[0], LOCAL_ONLY)
        self.assertIsNone(self.app._consent(AUTHOR.id))
        self.assertEqual([r.method for r in self.requests], ['GET'])

    async def test_revocation_during_inference_discards_provider_reply(self):
        async def revoke_after_post(request):
            response = await self.respond(request)
            if request.method == 'POST':
                self.app.revoke(AUTHOR.id)
            return response

        self.app.provider = XaiCompletionProvider(
            self.store, model=MODEL, zdr_team_id=TEAM, transport=httpx.MockTransport(revoke_after_post),
        )
        callback = await self.offer(msg())
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.accept(callback, bot_id=BOT.id)
            reply.assert_awaited_once_with(LOCAL_ONLY, reply_to_message_id=10)
        self.assertIsNone(self.app._consent(AUTHOR.id))
        self.assertEqual([request.method for request in self.requests], ['GET', 'POST'])

    async def test_pilot_expiry_while_opening_provider_client_stops_get(self):
        deadline = self.pilot_until.timestamp()
        current = deadline - 1
        enter = httpx.AsyncClient.__aenter__

        async def enter_after_expiry(client):
            nonlocal current
            opened = await enter(client)
            current = deadline
            return opened

        self.seed_pilot_consent()
        with patch('zion.community_ai.time.time', side_effect=lambda: current), patch.object(
            httpx.AsyncClient, '__aenter__', enter_after_expiry,
        ), patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.ask(msg())
            reply.assert_awaited_once_with(LOCAL_ONLY, reply_to_message_id=10)
        self.assertEqual(self.requests, [])

    async def test_pilot_expiry_during_zdr_preflight_stops_post(self):
        current = self.pilot_until.timestamp() - 1

        async def expire_after_get(request):
            nonlocal current
            response = await self.respond(request)
            current = self.pilot_until.timestamp()
            return response

        self.app.provider = XaiCompletionProvider(
            self.store, model=MODEL, zdr_team_id=TEAM, transport=httpx.MockTransport(expire_after_get),
        )
        self.seed_pilot_consent()
        with patch('zion.community_ai.time.time', side_effect=lambda: current), patch.object(
            Message, 'reply_text', new_callable=AsyncMock,
        ) as reply:
            await self.app.ask(msg())
            reply.assert_awaited_once_with(LOCAL_ONLY, reply_to_message_id=10)
        self.assertEqual([request.method for request in self.requests], ['GET'])

    def test_revoke_profile_and_consent_have_separate_retention(self):
        start = datetime(2026, 12, 8, tzinfo=timezone.utc).timestamp()
        for user, age in ((1, 0), (2, 181), (3, 31), (4, 29)):
            seen = start - age * 86400
            self.db.upsert_user(chat_id=CHAT.id, user_id=user, username='synthetic',
                                first_name='synthetic', language_code='pt', now=seen)
            if user >= 3:
                self.db.mark_community_departure(CHAT.id, user, seen)
        self.db.accept_community_ai(consent_id='retained', user_id=1, version=NOTICE_VERSION,
                                    digest=NOTICE_HASH, now=start - 1)
        self.db.revoke_community_ai(1, start)
        self.assertEqual(self.db.prune_community_privacy(start), 2)
        users = self.db._conn.execute('SELECT user_id FROM users').fetchall()
        self.assertEqual([row[0] for row in users], [4])
        proof = self.db._conn.execute(
            'SELECT notice_sha256, revoked_at FROM community_ai_consents',
        ).fetchone()
        self.assertEqual(tuple(proof), (NOTICE_HASH, start))
        self.db.prune_community_privacy(datetime(2031, 12, 8, tzinfo=timezone.utc).timestamp())
        self.assertIsNone(self.db._conn.execute('SELECT 1 FROM community_ai_consents').fetchone())

    def test_notice_rotation_starts_retention_without_new_action(self):
        now = datetime(2026, 12, 8, tzinfo=timezone.utc).timestamp()
        self.db.accept_community_ai(consent_id='retired', user_id=AUTHOR.id,
                                    version='older', digest='old hash', now=now - 1000)
        self.app.retire_old_notices(now)
        self.app.retire_old_notices(now + 3600)
        self.assertEqual(self.db._conn.execute(
            'SELECT revoked_at FROM community_ai_consents WHERE consent_id=?', ('retired',),
        ).fetchone()[0], now)

    def test_expired_pilot_proof_is_retired_without_another_user_action(self):
        self.seed_pilot_consent()
        deadline = self.pilot_until.timestamp()
        self.assertEqual(self.app.retire_old_notices(deadline - 1), 0)
        self.assertEqual(self.app.retire_old_notices(deadline), 1)
        self.assertEqual(self.app.retire_old_notices(deadline + 60), 0)
        proof = self.db._conn.execute(
            'SELECT notice_sha256, revoked_at FROM community_ai_consents WHERE consent_id=?', ('accepted',),
        ).fetchone()
        self.assertEqual(tuple(proof), (self.app.notice_hash, deadline))
        self.assertIsNone(self.app._consent(AUTHOR.id))

    def test_direct_intent_is_explicit_and_projection_is_closed(self):
        self.assertFalse(directly_addressed(msg(text='ZION pode fazer swap'), bot_id=BOT.id, username='zionbot'))
        self.assertFalse(directly_addressed(msg(text='Muito obrigado!', reply=msg(who=OTHER)),
                                           bot_id=BOT.id, username='zionbot'))
        self.assertTrue(directly_addressed(msg(text='Minha pergunta', reply=msg(who=BOT)),
                                          bot_id=BOT.id, username='zionbot'))
        mention = MessageEntity(MessageEntity.MENTION, 0, 8)
        self.assertTrue(directly_addressed(msg(text='@zionbot pergunta', entities=(mention,)),
                                          bot_id=BOT.id, username='zionbot'))
        self.assertEqual(
            question_topics('Maria Silva me falou do swap e de taxas https://example.test/?secret=somekey'),
            'taxas e custos; swap e roteamento',
        )

    def test_public_evidence_keeps_product_text_and_removes_contact_material(self):
        result = public_prompt_evidence(
            '[Contexto oficial: taxas]\nA taxa aparece antes da assinatura.\n'
            'Contato: Synthetic Test @private\nAutor: Synthetic Reviewer\n'
            'Dados usados no exemplo: example@sample.test e https://sample.test/?secret=hidden '
            'com a carteira 0x0000000000000000000000000000000000000001.\n'
        )
        self.assertIn('A taxa aparece antes da assinatura.', result)
        for secret in ('Synthetic Test', '@private', 'Synthetic Reviewer', 'sample.test', 'hidden', '0x'):
            self.assertNotIn(secret, result)

    async def test_kimi_cannot_contact_network_even_outside_bot_runtime(self):
        client = KimiCompletionProvider(self.store, model='kimi-k3')
        with self.assertRaisesRegex(ProviderError, 'provider_retired'):
            await client.validate_candidate('synthetic-test-value-0000000')

    async def test_real_moderation_entry_never_sends_a_spontaneous_turn(self):
        from zion.telegram_app import Runtime

        # A stored Mistral credential and observe flag cannot re-enable egress.
        secret_store = SecretStore(self.store.path.with_name('mistral.key'))
        secret_store.write_atomic('synthetic-mistral-secret-0000000')
        rt = Runtime(replace(self.settings, ai_observe=True, mistral_secret_path=secret_store.path))
        self.addCleanup(rt.close)
        context = SimpleNamespace(
            application=SimpleNamespace(bot_data={'zion_runtime': rt}, create_task=unittest.mock.Mock()),
            bot=SimpleNamespace(id=BOT.id, username='zionbot'),
        )
        self.assertFalse(rt.ai.enabled)
        self.assertEqual(rt.ai.completion_providers, {})
        transport = AsyncMock(side_effect=AssertionError('Unexpected HTTP request'))
        with patch.object(httpx.AsyncClient, 'send', transport), patch.object(Message, 'reply_text', AsyncMock()):
            await moderation_handler(Update(1, message=msg(text='Como funcionam as taxas do swap?')), context)
        transport.assert_not_awaited()
        context.application.create_task.assert_not_called()

    def test_primary_polling_captures_member_departures(self):
        def poll(application, **kwargs):
            self.assertIn(Update.CHAT_MEMBER, kwargs['allowed_updates'])
            self.assertTrue(any(
                isinstance(handler, ChatMemberHandler)
                and handler.callback is community_profile_membership
                for handler in application.handlers[0]
            ))
            application.bot_data['zion_runtime'].close()

        with patch('zion.telegram_app.Settings.from_env', return_value=self.settings), patch(
            'zion.telegram_app.Application.run_polling', autospec=True, side_effect=poll,
        ) as mocked:
            main()
        mocked.assert_called_once()


GROK_TEXT = 'Resposta sintética do Grok: a taxa aparece antes de você assinar o swap.'
HARD = '/ask Por que a taxa do swap muda?'
HARD_OTHER_TOPICS = '/ask Por que a taxa da ponte muda entre redes?'
NO_BASE = '/ask Como funciona a ponte entre redes?'
BASE_ANSWER = 'A taxa aparece antes de você assinar o swap.'


def costs(spent_micro_usd=0):
    from zion.evaluation_budget import PRICES
    return SimpleNamespace(totals=lambda **_: {'total': spent_micro_usd, 'providers': {'xai': spent_micro_usd},
                                               'models': {MODEL: spent_micro_usd}},
                           prices={MODEL: PRICES[MODEL]})


class CommunityRespondTests(unittest.IsolatedAsyncioTestCase):
    """respond(): the official base first, Grok only for hard questions (2026-12-20)."""

    respond = CommunityAITests.respond
    new_app = CommunityAITests.new_app
    seed_pilot_consent = CommunityAITests.seed_pilot_consent

    def setUp(self):
        CommunityAITests.setUp(self)
        (self.settings.knowledge_dir / 'orders.md').write_text(
            '# Quanto custa entrar na whitelist\n'
            'Nada. A inscrição na whitelist não tem custo e não faz transação.\n', encoding='utf-8',
        )
        self.knowledge = KnowledgeBase(self.settings.knowledge_dir)
        self.response_payload = answer(GROK_TEXT)
        self.paid = SimpleNamespace(reserve=lambda *_: 'fixed', settle=lambda *_: None,
                                    retain_uncertain=lambda *_: None, costs=costs(0))
        self.admission = self.paid
        self.app = self.new_app()

    def posts(self):
        return [request for request in self.requests if request.method == 'POST']

    async def ask(self, text, *, who=AUTHOR, chat=CHAT, mid=10, prompt=None):
        with patch.object(Message, 'reply_text', new_callable=AsyncMock, return_value=prompt) as reply:
            await self.app.respond(msg(chat=chat, who=who, text=text, mid=mid))
        return [call.args[0] for call in reply.call_args_list], reply

    async def test_question_the_base_answers_never_reaches_grok(self):
        self.seed_pilot_consent()
        replies, _ = await self.ask('/ask quanto custa entrar na whitelist?')
        self.assertEqual(replies, ['Nada. A inscrição na whitelist não tem custo e não faz transação.'])
        self.assertEqual(self.requests, [])
        self.assertEqual(self.app.stats['local'], 1)

    async def test_hard_question_goes_to_grok_once_and_the_cache_serves_the_next_member(self):
        self.seed_pilot_consent()
        self.seed_pilot_consent('participant', user_id=PARTICIPANT.id)
        replies, reply = await self.ask(HARD)
        self.assertEqual(replies, [GROK_TEXT])
        self.assertEqual(reply.call_args.kwargs, {'reply_to_message_id': 10})
        self.assertEqual(len(self.posts()), 1)
        # The same question in other casing, accents and punctuation is the
        # same prompt: served from the cache, whoever asks.
        replies, _ = await self.ask('/ask por que a TAXA do swap muda', who=PARTICIPANT, mid=12)
        self.assertEqual(replies, [GROK_TEXT])
        self.assertEqual(len(self.posts()), 1)
        self.assertEqual((self.app.stats['grok_calls'], self.app.stats['cache_hits']), (1, 1))
        self.assertEqual(self.app.cache_entries(), 1)
        # Cache off: the same prompt is paid again.
        self.app = self.new_app(xai_cache_hours=0)
        await self.ask(HARD, mid=14)
        await self.ask(HARD, mid=15)
        self.assertEqual(len(self.posts()), 3)

    async def test_cached_answers_carry_nobody_and_a_new_base_asks_again(self):
        self.seed_pilot_consent()
        await self.ask(HARD)
        [(key, (_, text))] = self.app._cache.items()
        self.assertRegex(key, r'^[0-9a-f]{64}$')
        self.assertEqual(text, GROK_TEXT)
        for private in (str(AUTHOR.id), str(CHAT.id), AUTHOR.first_name, 'muda?', HARD):
            with self.subTest(private=private):
                self.assertNotIn(private, repr(self.app._cache))
        # The quota counter is the only per-person state: in memory, for today (UTC).
        self.assertEqual(self.app._usage, {(datetime.now(timezone.utc).date().isoformat(), AUTHOR.id): 1})
        # /reloadkb with new public material changes what Grok would see.
        (self.settings.knowledge_dir / 'official.md').write_text(
            '# Taxas de swap\nA taxa aparece antes de você assinar o swap e muda com a rede.\n',
            encoding='utf-8',
        )
        self.knowledge.reload()
        await self.ask(HARD, mid=12)
        self.assertEqual(len(self.posts()), 2)

    async def test_hard_question_without_consent_gets_the_base_answer_then_the_offer(self):
        prompt = msg(who=BOT, text='synthetic notice', mid=11)
        replies, reply = await self.ask(HARD, prompt=prompt)
        self.assertEqual(replies, [BASE_ANSWER, self.app.notice])
        button = reply.call_args.kwargs['reply_markup'].inline_keyboard[0][0]
        self.assertEqual(button.text, BUTTON)
        self.assertEqual(self.requests, [])

    async def test_outside_the_approved_scope_hard_questions_stay_local(self):
        self.seed_pilot_consent()
        elsewhere = Chat(-100009, Chat.SUPERGROUP)
        replies, _ = await self.ask(HARD, chat=elsewhere)
        self.assertEqual(replies, [BASE_ANSWER])
        replies, _ = await self.ask(NO_BASE, chat=elsewhere)
        self.assertEqual(replies, [NO_OFFICIAL_ANSWER])
        replies, _ = await self.ask(NO_BASE, who=OTHER)  # not a pilot participant
        self.assertEqual(replies, [NO_OFFICIAL_ANSWER])
        self.assertEqual(self.requests, [])
        self.assertEqual(self.app.stats['no_answer'], 2)

    async def test_member_quota_limits_paid_calls_but_admins_are_exempt(self):
        self.app = self.new_app(xai_user_daily_consults=1)
        self.seed_pilot_consent()
        self.assertEqual((await self.ask(HARD))[0], [GROK_TEXT])
        replies, _ = await self.ask(HARD_OTHER_TOPICS, mid=12)
        self.assertEqual(replies, [f'{DAILY_LIMIT}\n\n{BASE_ANSWER}'])
        self.assertEqual(len(self.posts()), 1)
        # A cached prompt costs nothing, so it is still served.
        self.assertEqual((await self.ask(HARD, mid=13))[0], [GROK_TEXT])
        self.app = self.new_app(xai_user_daily_consults=1, admin_user_ids=frozenset({AUTHOR.id}))
        self.seed_pilot_consent('admin')
        await self.ask(HARD, mid=14)
        await self.ask(HARD_OTHER_TOPICS, mid=15)
        self.assertEqual(len(self.posts()), 3)

    async def test_past_the_daily_target_only_unanswerable_questions_go_out(self):
        self.seed_pilot_consent()
        self.admission = SimpleNamespace(**{**vars(self.paid), 'costs': costs(600_000)})
        self.app = self.new_app()
        self.assertTrue(self.app.economy())
        self.assertEqual(self.app.quota(), 2)
        self.assertEqual((await self.ask(HARD))[0], [BASE_ANSWER])
        self.assertEqual(self.requests, [])
        self.admission = SimpleNamespace(**{**vars(self.paid), 'costs': costs(499_999)})
        self.app = self.new_app()
        self.assertFalse(self.app.economy())
        self.assertEqual(self.app.quota(), 5)
        self.assertEqual((await self.ask(HARD))[0], [GROK_TEXT])
        # Unknown spend counts as past the target.
        broken = SimpleNamespace(totals=lambda **_: (_ for _ in ()).throw(RuntimeError('ledger')))
        self.admission = SimpleNamespace(**{**vars(self.paid), 'costs': broken})
        self.assertTrue(self.new_app().economy())

    async def test_daily_cap_answers_politely_with_the_base(self):
        from zion.provider_budget import ProviderBudgetError

        def refuse(reason):
            def reserve(*_):
                raise ProviderBudgetError(reason)
            return SimpleNamespace(**{**vars(self.paid), 'reserve': reserve})

        self.seed_pilot_consent()
        self.admission = refuse('daily_token_cap')
        self.app = self.new_app()
        self.assertEqual((await self.ask(HARD))[0], [f'{DAILY_LIMIT}\n\n{BASE_ANSWER}'])
        self.assertEqual(self.app.stats['limited'], 1)
        self.admission = refuse('price_missing_or_stale')
        self.app = self.new_app()
        self.assertEqual((await self.ask(HARD))[0], [BASE_ANSWER])
        self.assertEqual(self.posts(), [])

    async def test_small_talk_and_advice_never_reach_grok(self):
        self.seed_pilot_consent()
        self.assertEqual((await self.ask('@zionbot obrigado!'))[0], ['Por nada! Se precisar, estou por aqui.'])
        # Hard-looking and with public evidence for its topics: still never sent.
        replies, _ = await self.ask('/ask por que devo comprar zetta agora se a taxa do swap muda?')
        self.assertEqual(len(replies), 1)
        self.assertIn('Não faço recomendação', replies[0])
        self.assertEqual(self.requests, [])

    async def test_community_scope_offers_the_general_notice_to_every_member(self):
        self.app = self.new_app(xai_community_chat_ids=(str(CHAT.id),))
        self.assertEqual(self.app.scope, 'community:1')
        self.assertEqual((self.app.notice, self.app.notice_hash, self.app.notice_version),
                         (NOTICE, NOTICE_HASH, NOTICE_VERSION))
        prompt = msg(who=BOT, text='synthetic notice', mid=11)
        replies, _ = await self.ask(HARD, who=OTHER, prompt=prompt)
        self.assertEqual(replies, [BASE_ANSWER, NOTICE])
        replies, _ = await self.ask(HARD, who=OTHER, chat=Chat(-100009, Chat.SUPERGROUP), prompt=prompt)
        self.assertEqual(replies, [BASE_ANSWER])
        self.db.accept_community_ai(consent_id='general', user_id=OTHER.id, version=NOTICE_VERSION,
                                    digest=NOTICE_HASH, now=time.time())
        self.assertEqual((await self.ask(HARD, who=OTHER, mid=12))[0], [GROK_TEXT])
        self.assertEqual(len(self.posts()), 1)

    async def test_community_scope_retires_pilot_proof_and_bad_ids_fail_closed(self):
        self.seed_pilot_consent()
        community = self.new_app(xai_community_chat_ids=(str(CHAT.id), '-100009'))
        self.assertEqual(community.retire_old_notices(time.time()), 1)
        self.assertIsNone(community._consent(AUTHOR.id))
        for ids in (('100001',), ('-100001', 'grupo'), tuple(f'-10000{n}' for n in range(1, 10))):
            with self.subTest(ids=ids):
                settings = replace(self.settings, xai_community_chat_ids=ids)
                self.assertTrue(community_scope_invalid(settings))
                self.assertEqual(self.new_app(xai_community_chat_ids=ids).scope, 'pilot')
        self.assertFalse(community_scope_invalid(self.settings))

    def test_spend_signals_reach_admin_health(self):
        from zion.telegram_app import community_spend_issues

        def issues(spent, **changes):
            self.admission = SimpleNamespace(**{**vars(self.paid), 'costs': costs(spent)})
            settings = replace(self.settings, **{
                'xai_community_chat_ids': (str(CHAT.id),), 'ai_daily_usd_cap': 2.6,
                'ai_daily_token_budget': 1_600_000, **changes})
            app = CommunityAI(self.db, settings, self.knowledge, self.store, self.provider, self.admission)
            return community_spend_issues(settings, app)

        self.assertEqual(issues(100_000), [])
        self.assertEqual(issues(2_080_000), ['community_xai_spend_80pct'])
        self.assertEqual(issues(2_600_000), ['community_xai_budget_exhausted'])
        self.assertEqual(issues(0, ai_daily_token_budget=50_000), ['community_xai_token_cap_below_target'])
        self.assertEqual(issues(0, ai_daily_token_budget=0), [])
        self.assertEqual(issues(0, xai_community_chat_ids=('oops',)), ['community_xai_scope_invalid'])
        # The pilot keeps its own, smaller signals.
        self.assertEqual(community_spend_issues(self.settings, self.app), [])
