"""Base answers first in the two community groups (the owner, 2026-12-21).

In the Z-SWAP group "como faço um swap?" got MÍMIR's "no answer ready", and
in BIFRÖST "como funciona ?" got no reply at all: a group question reached
the bot only when it named the bot or used a product word, and the base had
no answer for the swap or for "já lançou?". Now a question the approved base
answers with high confidence is answered in the group, in the member's
language, by the agent the router picks or by ZION. A reply to another
member, chatter, a question about another platform and a question the base
cannot answer still get no reply. Nothing here calls a model.
"""
from __future__ import annotations

import asyncio
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from tests.helpers import make_settings
from tests.test_conversation import FakeContext, make_update
from zion import idioma, regras
from zion import local_answers as la
from zion import telegram_app as app
from zion.agents import DEFAULT_AGENT_REGISTRY, AgentId
from zion.community_ai import NO_OFFICIAL_ANSWER, NO_OFFICIAL_ANSWER_I18N
from zion.knowledge import KnowledgeBase
from zion.local_answers import HIGH, MAX_REPLY_CHARS, local_answer, official_answer
from zion.router import ConversationIntent, RouteDecision

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ('pt', 'en', 'es', 'zh')
ZSWAP_GROUP = -1004387103433
EARLY_ACCESS_GROUP = -1006097564034
GROUP = {ZSWAP_GROUP: regras.GRUPO_ZSWAP, EARLY_ACCESS_GROUP: regras.GRUPO_BIFROST}

LIVE_STATUS = {
    'pt': ('já lançou?', 'está no ar?', 'quando posso usar?', 'tem data?', 'já posso usar a plataforma?',
           'a plataforma já funciona?', 'o swap já está disponível?', 'o site da z-swap já está no ar?'),
    'en': ('is it live?', 'has it launched yet?', 'can I use the platform yet?', 'is z-swap live?'),
    'es': ('¿ya lanzó?', '¿la plataforma ya funciona?', '¿ya hay fecha?'),
    'zh': ('上线了吗？', 'Z-SWAP 现在能用吗？', '有日期吗？'),
}
SWAP_HOW = {
    'pt': ('como faço um swap?', 'como funciona o swap?', 'gente, como faço um swap?', 'como funciona a ponte?',
           'como trocar cripto na zswap?'),
    'en': ('how do I swap?', 'how does a bridge work?'),
    'es': ('¿cómo hago un swap?', '¿cómo funciona el puente?'),
    'zh': ('怎么兑换？', '请问怎么跨链？'),
}
LAUNCH_QUESTION = {'pt': 'quando lança?', 'en': 'when does it launch?', 'es': '¿cuándo lanza?',
                   'zh': '什么时候上线？'}
# A loose question in a group is about that group.
GENERIC = {
    'what': {'pt': 'como funciona ?', 'en': 'how does it work?', 'es': '¿cómo funciona?', 'zh': '怎么运作？'},
    'join': {'pt': 'como participo?', 'en': 'how do I join?', 'es': '¿cómo participo?', 'zh': '怎么参与？'},
    'next': {'pt': 'e agora, o que eu faço?', 'en': 'what now?', 'es': '¿y ahora qué hago?', 'zh': '下一步是什么？'},
}
GENERIC_INTENT = {
    regras.GRUPO_ZSWAP: {'what': 'zswap_how', 'join': 'whitelist_join', 'next': 'whitelist_join'},
    regras.GRUPO_BIFROST: {'what': 'early_access_what', 'join': 'early_access_what', 'next': 'sale_when'},
}
# Not about Z-SWAP, or not a question the base answers: silence in a group.
NEVER = (
    'a binance já está funcionando?', 'o metamask já está funcionando?', 'o pix já está funcionando?',
    'como faço um swap na uniswap?', 'como faço swap na phantom?', 'como faço para usar o app do banco?',
    'tem data pro jogo?', 'quando posso usar meu cartão?', 'is it working?', 'is binance live?',
    'how do I swap on uniswap?', '¿ya funciona binance?', '¿cómo uso la app de mi banco?', '币安上线了吗？',
    'e agora?', 'o que é isso?', 'como assim?', 'como funciona o pix?', 'o link não abre',
    'o link do youtube não abre', 'não consigo entrar', 'não recebi meu salário', 'kkkkk', 'alguém aí?',
    'o bitcoin vai subir?', 'devo comprar sol agora?', 'qual o preço do sol?', 'quando o token lista?',
    'quais são as regras?', 'vocês viram o jogo ontem?', 'meu e-mail mudou', 'já comprei', 'já foi',
    'qual o preço do token ZETTA?', 'quando sai o token?', 'when will the token launch?',
)


def is_question(text: str) -> bool:
    return '?' in text or '？' in text


class BaseAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def answer(self, question, group=regras.GRUPO_ZSWAP, **kwargs):
        language = idioma.idioma_da_resposta(question)
        return official_answer(self.kb, question, language=language, group=group,
                               statement=not is_question(question), **kwargs)

    def test_the_launch_answer_covers_already_live_questions_in_four_languages(self):
        for language, questions in LIVE_STATUS.items():
            launch = local_answer(self.kb, LAUNCH_QUESTION[language], language=language)
            self.assertEqual(launch.source, 'intent:launch_when', language)
            for question in questions:
                with self.subTest(question=question):
                    found = self.answer(question)
                    self.assertIsNotNone(found)
                    self.assertEqual(found.source, 'intent:live_status')
                    self.assertEqual(found.language, language)
                    self.assertEqual(found.text, launch.text)

    def test_the_swap_answer_starts_with_the_launch_answer_and_fits_one_reply(self):
        for language, questions in SWAP_HOW.items():
            launch = local_answer(self.kb, LAUNCH_QUESTION[language], language=language).text
            for question in questions:
                with self.subTest(question=question):
                    found = self.answer(question)
                    self.assertIsNotNone(found)
                    self.assertEqual(found.source, 'intent:swap_how')
                    self.assertEqual(found.language, language)
                    self.assertEqual(found.headings, ('Swaps e pontes', la.LAUNCH_HEADING))
                    self.assertTrue(found.text.startswith(launch + '\n\n'))
                    self.assertGreater(len(found.text), len(launch) + 100)
                    self.assertLessEqual(len(found.text), MAX_REPLY_CHARS)

    def test_how_z_swap_works_is_what_it_is_and_then_the_launch_answer(self):
        launch = local_answer(self.kb, LAUNCH_QUESTION['pt'], language='pt').text
        what = local_answer(self.kb, 'o que é a z-swap?', language='pt')
        self.assertEqual(what.source, 'intent:zswap_what')
        for question in ('como funciona a z-swap?', 'como faço para usar a plataforma?',
                         'como faço para usar o site da z-swap?'):
            with self.subTest(question=question):
                found = self.answer(question)
                self.assertEqual(found.source, 'intent:zswap_how')
                self.assertEqual(found.text, what.text + '\n\n' + launch)

    def test_without_the_launch_section_the_composed_answers_are_not_given(self):
        kb = KnowledgeBase(ROOT / 'knowledge')
        kb.chunks = [chunk for chunk in kb.chunks if la.fold(chunk.heading) != la.fold(la.LAUNCH_HEADING)]
        for question in ('como faço um swap?', 'como funciona a z-swap?', 'já lançou?'):
            with self.subTest(question=question):
                found = local_answer(kb, question, language='pt', group=regras.GRUPO_ZSWAP, strict=True)
                self.assertNotIn(found.source if found else None,
                                 {'intent:swap_how', 'intent:zswap_how', 'intent:live_status'})

    def test_a_composed_answer_longer_than_one_reply_is_not_given(self):
        original = la.MAX_REPLY_CHARS
        self.addCleanup(setattr, la, 'MAX_REPLY_CHARS', original)
        found = self.answer('como faço um swap?')
        la.MAX_REPLY_CHARS = len(found.text) - 1
        self.assertIsNone(self.answer('como faço um swap?'))

    def test_a_loose_question_gets_the_answer_of_its_group(self):
        for group, intents in GENERIC_INTENT.items():
            for kind, questions in GENERIC.items():
                for language, question in questions.items():
                    with self.subTest(group=group, question=question):
                        found = self.answer(question, group=group)
                        self.assertIsNotNone(found)
                        self.assertEqual(found.source, f'group:{intents[kind]}')
                        self.assertEqual(found.language, language)
                        self.assertEqual(found.confidence, HIGH)

    def test_a_loose_question_outside_the_groups_gets_nothing_from_the_group_list(self):
        for group in (None, regras.PRIVADO):
            for questions in GENERIC.values():
                for question in questions.values():
                    with self.subTest(group=group, question=question):
                        found = self.answer(question, group=group)
                        self.assertFalse(found and found.source.startswith('group:'))

    def test_other_platforms_chatter_and_unknown_questions_get_nothing(self):
        for question in NEVER:
            for group in (regras.GRUPO_ZSWAP, regras.GRUPO_BIFROST):
                with self.subTest(question=question, group=group):
                    self.assertIsNone(self.answer(question, group=group))

    def test_strict_mode_keeps_only_the_curated_answers(self):
        for question, source in (('o bitcoin vai subir?', 'refusal'), ('quando sai o token?', 'scope:token'),
                                 ('quais são as regras?', 'rules:'), ('qual a taxa na solana?', 'fees'),
                                 ('qual a taxa da ponte?', 'retrieval')):
            with self.subTest(question=question):
                loose = local_answer(self.kb, question, language='pt', group=regras.GRUPO_ZSWAP)
                self.assertTrue(loose.source.startswith(source))
                self.assertIsNone(local_answer(self.kb, question, language='pt', group=regras.GRUPO_ZSWAP,
                                               strict=True))

    def test_a_complex_question_with_a_broad_answer_is_not_answered_unasked(self):
        question = ('o que é a z-swap e por que ela seria melhor que outras plataformas para traders '
                    'profissionais e iniciantes?')
        found = local_answer(self.kb, question, language='pt', group=regras.GRUPO_ZSWAP, strict=True)
        self.assertEqual((found.source, found.confidence), ('intent:zswap_what', la.MEDIUM))
        self.assertIsNone(self.answer(question))

    def test_a_statement_counts_only_when_it_reports_a_problem_and_names_it(self):
        for question, source in (('não recebi o e-mail', 'intent:email_missing'),
                                 ('o link do telegram não funciona', 'intent:telegram_link'),
                                 ('não consigo entrar no grupo', 'intent:bifrost_refused')):
            with self.subTest(question=question):
                found = self.answer(question, group=regras.GRUPO_BIFROST)
                self.assertEqual(found.source if found else None, source)
        for question in ('o link não abre', 'não consigo entrar', 'quais são os planos', 'a whitelist é grátis'):
            with self.subTest(question=question):
                self.assertIsNone(self.answer(question, group=regras.GRUPO_BIFROST))

    def test_the_private_chat_and_the_old_answers_are_unchanged(self):
        for question, source in (('o que é a z-swap?', 'intent:zswap_what'),
                                 ('quanto custa entrar na whitelist?', 'intent:whitelist_cost'),
                                 ('quando lança?', 'intent:launch_when')):
            with self.subTest(question=question):
                for group in (None, regras.PRIVADO, regras.GRUPO_ZSWAP):
                    found = local_answer(self.kb, question, language='pt', group=group)
                    self.assertEqual(found.source, source)


class NoAnswerReadyTranslationTests(unittest.TestCase):
    def test_the_no_answer_sentence_is_in_the_language_of_the_question(self):
        self.assertEqual(app._translate_fixed_answer(NO_OFFICIAL_ANSWER, 'pt'), NO_OFFICIAL_ANSWER)
        for language in ('en', 'es', 'zh'):
            with self.subTest(language=language):
                self.assertEqual(app._translate_fixed_answer(NO_OFFICIAL_ANSWER, language),
                                 NO_OFFICIAL_ANSWER_I18N[language])


class GroupConversationTests(unittest.TestCase):
    """The real group entry, with the agents' messages caught before Telegram."""

    def run_case(self, chat_id, text, *, reply_to=None):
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
                update = make_update(text, chat_type='supergroup', message_id=42)
                update.effective_chat.id = chat_id
                if reply_to is not None:
                    update.effective_message.reply_to_message = SimpleNamespace(
                        message_id=41, from_user=SimpleNamespace(id=reply_to, username='outro'))

                async def go():
                    await app.moderation_handler(update, context)
                    for task in list(context.application.tasks):
                        await task

                asyncio.run(go())
                return sent, list(update.effective_message.replies)
            finally:
                rt.close()

    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def expected(self, chat_id, text):
        language = idioma.idioma_da_resposta(text)
        return official_answer(self.kb, text, language=language, group=GROUP[chat_id]).text

    def test_the_two_questions_of_the_owners_screenshots_are_answered(self):
        for chat_id, text in ((ZSWAP_GROUP, 'como faço um swap?'), (EARLY_ACCESS_GROUP, 'como funciona ?')):
            with self.subTest(chat_id=chat_id, text=text):
                sent, _replies = self.run_case(chat_id, text)
                self.assertEqual(len(sent), 1)
                self.assertNotIn('Ainda não tenho uma resposta oficial pronta', sent[0][1])
                self.assertIn(self.expected(chat_id, text).split('\n\n')[0], sent[0][1])

    def test_loose_questions_are_answered_in_the_language_of_the_question(self):
        cases = ((EARLY_ACCESS_GROUP, 'how does it work?'), (EARLY_ACCESS_GROUP, '¿cómo funciona?'),
                 (ZSWAP_GROUP, '怎么运作？'), (ZSWAP_GROUP, 'está no ar?'),
                 (EARLY_ACCESS_GROUP, 'a whitelist garante vaga?'), (EARLY_ACCESS_GROUP, 'não recebi o e-mail'))
        for chat_id, text in cases:
            with self.subTest(chat_id=chat_id, text=text):
                sent, _replies = self.run_case(chat_id, text)
                self.assertEqual(len(sent), 1)
                self.assertIn(self.expected(chat_id, text).split('\n\n')[0], sent[0][1])

    def test_a_reply_to_another_member_chatter_and_other_platforms_get_no_reply(self):
        sent, replies = self.run_case(EARLY_ACCESS_GROUP, 'como funciona?', reply_to=123456)
        self.assertEqual((sent, replies), ([], []))
        for text in ('a binance já está funcionando?', 'kkkkk', 'o link não abre', 'vocês viram o jogo ontem?'):
            with self.subTest(text=text):
                sent, replies = self.run_case(ZSWAP_GROUP, text)
                self.assertEqual((sent, replies), ([], []))


class BaseVoiceTests(unittest.TestCase):
    """ZION answers what the routed agent cannot read in the base."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        settings = replace(make_settings(Path(tmp.name)), knowledge_dir=ROOT / 'knowledge')
        self.rt = app.Runtime(settings)
        self.addCleanup(self.rt.close)
        self.context = FakeContext(self.rt)

    def needed(self, text, agent):
        update = make_update(text, chat_type='supergroup', message_id=42)
        update.effective_chat.id = ZSWAP_GROUP
        speaker = None if agent is None else DEFAULT_AGENT_REGISTRY.get(agent)
        decision = RouteDecision(intent=ConversationIntent.TECHNICAL, speaker=speaker, confidence=0.8,
                                 reason='test')
        return app._base_voice_needed(update, self.context, text, decision)

    def test_zion_answers_when_no_agent_claims_the_question_or_the_agent_cannot_read_it(self):
        self.assertTrue(self.needed('a whitelist garante vaga?', None))
        self.assertTrue(self.needed('quem é o zion?', AgentId.MIMIR))
        self.assertTrue(self.needed('quem é o zion?', AgentId.FREYR))

    def test_the_agent_keeps_the_question_when_it_can_answer_or_the_base_cannot(self):
        self.assertFalse(self.needed('quem é o zion?', AgentId.ZION))
        self.assertFalse(self.needed('quem é o zion?', AgentId.EIR))
        self.assertFalse(self.needed('quais redes?', AgentId.MIMIR))
        self.assertFalse(self.needed('o bitcoin vai subir?', AgentId.MIMIR))
        self.assertFalse(self.needed('vocês viram o jogo ontem?', None))


if __name__ == '__main__':
    unittest.main()
