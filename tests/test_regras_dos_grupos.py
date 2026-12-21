"""The rules of each group, in the member's language (the owner, 2026-12-21).

The Z-SWAP group gets the text the owner approved, word for word; BIFRÖST
gets the summary of its published rules; a private chat gets the Z-SWAP
group's rules and a pointer to BIFRÖST's. /rules, /regras and "quais são as
regras?" all answer from the same fixed texts, never from a model.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from telegram import Chat, Message, Update, User

from tests import test_community_ai as community
from tests.helpers import make_settings
from tests.test_conversation import FakeContext, make_update
from zion import idioma, regras
from zion.ai_service import AIService
from zion.db import ZionDB
from zion.knowledge import KnowledgeBase
from zion.local_answers import HIGH, TOKEN_SCOPE_REPLY, local_answer
from zion.models import AIAnswer
from zion.telegram_app import (EARLY_ACCESS_GROUP_IDS, Runtime, _community_help_reply, build_application,
                               moderation_handler, rules_command, telegram_ai_reply_text)

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ('pt', 'en', 'es', 'zh')
ZSWAP_GROUP = -1004387103433
EARLY_ACCESS_GROUP = -1006097564034
OTHER_GROUP = -1009999999999
PRIVATE_CHAT = 424242
# sha256 of the Portuguese text the owner approved on 2026-12-21, without the
# bold of the proposal. Changing a letter of it needs the owner's new OK.
APPROVED_PT_SHA256 = '8129f02a5e587146a713946b7e1c239f4c22ed56d8385e87d882ad56fcc7735e'

RULES_QUESTIONS = {
    'pt': ('quais são as regras?', 'quais são as regras do grupo?', 'tem regras aqui?', 'onde estão as regras?',
           'quais as regras da comunidade?', 'ZION, quais são as regras do grupo, por favor?', 'regras',
           'Bom dia pessoal, quais são as regras?', 'me manda as regras do grupo', '@zionbot regras do chat'),
    'en': ('what are the rules?', 'what are the group rules?', 'where can I find the rules of this group?',
           'rules please', 'are there any rules here?', 'show me the community guidelines'),
    'es': ('¿cuáles son las reglas?', '¿cuáles son las reglas del grupo?', '¿dónde están las reglas?',
           '¿hay reglas aquí?', 'muéstrame las reglas de la comunidad'),
    'zh': ('群规是什么？', '这个群有什么规则？', '本群的规则在哪里？', '请问群规', '社区规则是什么'),
}
BIFROST_QUESTIONS = {
    'pt': 'quais são as regras do bifrost?', 'en': 'what are the BIFRÖST rules?',
    'es': '¿cuáles son las reglas de bifrost?', 'zh': 'BIFRÖST 规则是什么？',
}
ZSWAP_NAMED_QUESTIONS = {
    'pt': 'quais são as regras do grupo da Z-SWAP?', 'en': 'what are the Z-SWAP group rules?',
    'es': '¿cuáles son las reglas del grupo de Z-SWAP?', 'zh': 'Z-SWAP 群规',
}
# Rules of something else, or not a request at all: the old path keeps them.
NOT_RULES_QUESTIONS = (
    'quais são as regras da whitelist?', 'regras de negócio', 'as regras do trading', 'quais as regras do token?',
    'quais são as regras para entrar no bifrost?', 'leia as regras', 'eu li as regras', 'regras da conta',
    'quais as regras do airdrop?', 'regras da zswap', 'quais são as regras do founder pass?',
    'tem regra contra spam?', 'as regras são chatas', 'what are the whitelist rules?',
    'is there a rule against spam?', 'what are the trading rules?', '¿cuáles son las reglas del airdrop?',
    '¿cuáles son las reglas de la whitelist?', '交易规则是什么', '白名单的规则是什么？', '空投规则', '',
    'o que é a z-swap?', 'quanto custa entrar na whitelist?', '/rules',
)


def section_body(path: Path, heading_line: str) -> str:
    """The text under a heading of a knowledge file, up to the next heading."""
    lines = path.read_text(encoding='utf-8').split('\n')
    start = lines.index(heading_line) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith('# ')), len(lines))
    return '\n'.join(lines[start:end]).strip()


def numbered_items(text: str) -> list[int]:
    return [int(match) for match in re.findall(r'(?m)^(\d+)\. ', text)]


class ApprovedTextTests(unittest.TestCase):
    def test_the_portuguese_text_is_the_one_the_owner_approved(self):
        text = regras.REGRAS_ZSWAP['pt']
        self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), APPROVED_PT_SHA256)
        self.assertTrue(text.startswith('Regras do grupo da Z-SWAP\n\nAqui você pode tirar dúvidas'))
        self.assertTrue(text.endswith('(Política de Privacidade: swap-z.com/privacidade).'))

    def test_every_language_keeps_the_shape_of_the_approved_text(self):
        approved = regras.REGRAS_ZSWAP['pt'].split('\n')
        blank = [i for i, line in enumerate(approved) if not line]
        sections = [(i, line.split(' ')[0]) for i, line in enumerate(approved) if line and line[0] in '🔐🤝ℹ⚖']
        self.assertEqual([mark for _, mark in sections], ['🔐', '🤝', 'ℹ️', '⚖️'])
        for language in LANGUAGES:
            with self.subTest(language=language):
                lines = regras.REGRAS_ZSWAP[language].split('\n')
                self.assertEqual(len(lines), len(approved))
                self.assertEqual([i for i, line in enumerate(lines) if not line], blank)
                self.assertEqual([(i, line.split(' ')[0]) for i, line in enumerate(lines)
                                  if line and line[0] in '🔐🤝ℹ⚖'], sections)
                self.assertEqual(numbered_items(regras.REGRAS_ZSWAP[language]), list(range(1, 14)))

    def test_addresses_commands_and_names_are_the_same_in_every_language(self):
        def facts(text):
            return (sorted(re.findall(r'[\w.]+@swap-z\.com', text)), re.findall(r'swap-z\.com/[\w-]+', text),
                    re.findall(r'/rules\b', text), text.count('ZETTA WORLD'), text.count('Z-SWAP'),
                    text.count('"') + text.count('“') + text.count('”'))
        approved = facts(regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(approved[0], ['privacidade@swap-z.com', 'suporte@swap-z.com', 'suporte@swap-z.com'])
        for language in LANGUAGES:
            with self.subTest(language=language):
                self.assertEqual(facts(regras.REGRAS_ZSWAP[language]), approved)

    def test_each_text_reads_in_its_language(self):
        for group, texts in (('zswap', regras.REGRAS_ZSWAP), ('bifrost', regras.REGRAS_BIFROST),
                             ('privado', regras.REGRAS_PRIVADO)):
            self.assertEqual(sorted(texts), sorted(LANGUAGES))
            for language in LANGUAGES:
                with self.subTest(group=group, language=language):
                    self.assertEqual(idioma.idioma_da_resposta(texts[language]), language)

    def test_every_text_fits_one_message_and_passes_the_reply_cleaner_unchanged(self):
        for group in regras.GRUPOS:
            for language in LANGUAGES:
                with self.subTest(group=group, language=language):
                    text = regras.texto_das_regras(group, language)
                    self.assertLessEqual(len(text), 3900)
                    self.assertEqual(telegram_ai_reply_text(text), text)
                    self.assertNotIn('**', text)

    def test_the_private_text_is_the_group_text_with_a_pointer_to_bifrost(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                text = regras.REGRAS_PRIVADO[language]
                self.assertIn('\n\n' + regras.REGRAS_ZSWAP[language] + '\n\n', text)
                self.assertTrue(text.endswith('swap-z.com/regras-do-bifrost'))
                self.assertIn('BIFRÖST', text.split('\n')[-1])


class BifrostRulesTests(unittest.TestCase):
    """BIFRÖST keeps the rules published on the site: the bot reads out the base."""

    def base_section(self, language):
        if language == 'pt':
            return 'Regras do BIFRÖST', section_body(ROOT / 'knowledge' / 'whitelist-bifrost.md',
                                                     '# Regras do BIFRÖST')
        path = ROOT / 'knowledge' / 'i18n' / f'{language}.md'
        line = next(line for line in path.read_text(encoding='utf-8').split('\n')
                    if line.startswith('# whitelist-bifrost.md | Regras do BIFRÖST | '))
        return line.split(' | ')[3], section_body(path, line)

    def test_the_bifrost_text_is_the_base_section_word_for_word(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                heading, body = self.base_section(language)
                expected = heading + '\n\n' + re.sub(r'(?m)^- ', '• ', body)
                self.assertEqual(regras.REGRAS_BIFROST[language], expected)

    def test_the_bifrost_text_points_to_the_full_rules(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                self.assertIn('swap-z.com/regras-do-bifrost', regras.REGRAS_BIFROST[language])
                self.assertEqual(regras.REGRAS_BIFROST[language].count('\n• '), 5)


class GroupOfChatTests(unittest.TestCase):
    def test_each_chat_gets_its_group(self):
        cases = (((ZSWAP_GROUP, 'supergroup'), 'zswap'), ((EARLY_ACCESS_GROUP, 'supergroup'), 'early_access'),
                 ((OTHER_GROUP, 'supergroup'), 'zswap'), ((PRIVATE_CHAT, 'private'), 'privado'),
                 ((PRIVATE_CHAT, None), 'privado'), ((None, None), 'privado'),
                 ((ZSWAP_GROUP, None), 'zswap'), ((EARLY_ACCESS_GROUP, Chat.SUPERGROUP), 'early_access'))
        for (chat_id, chat_type), group in cases:
            with self.subTest(chat_id=chat_id, chat_type=chat_type):
                self.assertEqual(regras.grupo_do_chat(chat_id, chat_type), group)

    def test_the_group_numbers_live_in_one_place(self):
        self.assertIs(EARLY_ACCESS_GROUP_IDS, regras.EARLY_ACCESS_GROUP_IDS)
        self.assertEqual(regras.EARLY_ACCESS_GROUP_IDS, frozenset({EARLY_ACCESS_GROUP}))

    def test_an_unknown_language_or_group_falls_back(self):
        self.assertEqual(regras.texto_das_regras('zswap', None), regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(regras.texto_das_regras('zswap', 'pt-BR'), regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(regras.texto_das_regras('zswap', 'de'), regras.REGRAS_ZSWAP['en'])
        self.assertEqual(regras.texto_das_regras('outro', 'es'), regras.REGRAS_PRIVADO['es'])


class RulesQuestionTests(unittest.TestCase):
    def test_a_rules_question_is_recognized_in_four_languages(self):
        for language, questions in RULES_QUESTIONS.items():
            for question in questions:
                with self.subTest(question=question):
                    self.assertEqual(regras.pergunta_sobre_regras(question),
                                     regras.PedidoDeRegras('grupo', language))

    def test_a_question_naming_the_group_gets_that_group(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                self.assertEqual(regras.pergunta_sobre_regras(BIFROST_QUESTIONS[language]),
                                 regras.PedidoDeRegras('bifrost', language))
                self.assertEqual(regras.pergunta_sobre_regras(ZSWAP_NAMED_QUESTIONS[language]),
                                 regras.PedidoDeRegras('zswap', language))

    def test_rules_of_something_else_are_not_a_rules_question(self):
        for question in NOT_RULES_QUESTIONS:
            with self.subTest(question=question):
                self.assertIsNone(regras.pergunta_sobre_regras(question))

    def test_words_shared_by_two_languages_leave_the_language_open(self):
        self.assertEqual(regras.pergunta_sobre_regras('normas?'), regras.PedidoDeRegras('grupo', None))
        self.assertEqual(regras.pergunta_sobre_regras('quais são as normas?'),
                         regras.PedidoDeRegras('grupo', 'pt'))
        self.assertEqual(regras.pergunta_sobre_regras('¿cuáles son las normas?'),
                         regras.PedidoDeRegras('grupo', 'es'))

    def test_a_long_message_is_not_a_rules_question(self):
        self.assertIsNone(regras.pergunta_sobre_regras('quais são as regras ' + 'por favor ' * 20))


class CommunityHelpRulesTests(unittest.TestCase):
    """The group reply, the private routing and its delivery share this reply."""

    def test_each_chat_gets_its_rules_in_the_language_of_the_question(self):
        for language in LANGUAGES:
            question = RULES_QUESTIONS[language][0]
            with self.subTest(language=language):
                self.assertEqual(_community_help_reply(question, ZSWAP_GROUP), regras.REGRAS_ZSWAP[language])
                self.assertEqual(_community_help_reply(question, EARLY_ACCESS_GROUP),
                                 regras.REGRAS_BIFROST[language])
                self.assertEqual(_community_help_reply(question, OTHER_GROUP), regras.REGRAS_ZSWAP[language])
                self.assertEqual(_community_help_reply(question, PRIVATE_CHAT), regras.REGRAS_PRIVADO[language])

    def test_a_named_group_wins_over_the_chat(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                self.assertEqual(_community_help_reply(BIFROST_QUESTIONS[language], ZSWAP_GROUP),
                                 regras.REGRAS_BIFROST[language])
                self.assertEqual(_community_help_reply(BIFROST_QUESTIONS[language], PRIVATE_CHAT),
                                 regras.REGRAS_BIFROST[language])
                self.assertEqual(_community_help_reply(ZSWAP_NAMED_QUESTIONS[language], EARLY_ACCESS_GROUP),
                                 regras.REGRAS_ZSWAP[language])
                self.assertEqual(_community_help_reply(ZSWAP_NAMED_QUESTIONS[language], PRIVATE_CHAT),
                                 regras.REGRAS_PRIVADO[language])

    def test_the_app_decides_only_when_the_words_do_not(self):
        self.assertEqual(_community_help_reply('normas?', ZSWAP_GROUP, 'es'), regras.REGRAS_ZSWAP['es'])
        self.assertEqual(_community_help_reply('normas?', ZSWAP_GROUP), regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(_community_help_reply('quais são as regras?', ZSWAP_GROUP, 'en'),
                         regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(_community_help_reply('rules?', ZSWAP_GROUP, 'pt'), regras.REGRAS_ZSWAP['en'])

    def test_other_questions_keep_their_old_reply(self):
        for question in NOT_RULES_QUESTIONS:
            with self.subTest(question=question):
                self.assertIsNone(_community_help_reply(question, ZSWAP_GROUP))
        self.assertIn('BIFRÖST', _community_help_reply('que grupo é esse?', EARLY_ACCESS_GROUP))
        self.assertNotIn('Regras', _community_help_reply('que grupo é esse?', ZSWAP_GROUP))


class LocalAnswerRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def test_with_the_group_a_rules_question_gets_that_groups_rules(self):
        for group in regras.GRUPOS:
            for language in LANGUAGES:
                with self.subTest(group=group, language=language):
                    answer = local_answer(self.kb, RULES_QUESTIONS[language][0], group=group)
                    self.assertEqual((answer.text, answer.confidence, answer.source, answer.language),
                                     (regras.texto_das_regras(group, language), HIGH, 'rules:grupo', language))

    def test_without_the_group_nothing_changes(self):
        for language in LANGUAGES:
            with self.subTest(language=language):
                answer = local_answer(self.kb, RULES_QUESTIONS[language][0])
                self.assertFalse(answer is not None and answer.source.startswith('rules:'))

    def test_the_token_scope_and_the_old_bifrost_intent_still_come_first_or_stay(self):
        token = local_answer(self.kb, 'qual o preço do token ZETTA?', group='zswap')
        self.assertEqual((token.text, token.source), (TOKEN_SCOPE_REPLY['pt'], 'scope:token'))
        entry = local_answer(self.kb, 'quais são as regras para entrar no bifrost?', group='zswap')
        self.assertEqual(entry.source, 'intent:bifrost_rules')


class AIServiceRulesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = replace(make_settings(Path(tmp.name)), ai_enabled=False)
        self.db = ZionDB(self.settings.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)
        self.ai = AIService(self.settings, self.db, KnowledgeBase(ROOT / 'knowledge'))

    def ask(self, question, chat_id, **kwargs):
        return asyncio.run(self.ai.answer(chat_id=chat_id, user_id=2, question=question, **kwargs))

    def test_a_rules_question_gets_the_rules_of_the_chat_without_a_provider(self):
        for chat_id, texts in ((ZSWAP_GROUP, regras.REGRAS_ZSWAP), (EARLY_ACCESS_GROUP, regras.REGRAS_BIFROST),
                               (PRIVATE_CHAT, regras.REGRAS_PRIVADO), (None, regras.REGRAS_PRIVADO)):
            for language in LANGUAGES:
                with self.subTest(chat_id=chat_id, language=language):
                    answer = self.ask(RULES_QUESTIONS[language][0], chat_id)
                    self.assertEqual((answer.text, answer.model), (texts[language], 'zion-local'))
        rows = self.db._conn.execute(
            "SELECT metadata_json FROM ai_events WHERE purpose='support_answer'").fetchall()
        self.assertEqual(len(rows), 16)
        for row in rows:
            metadata = json.loads(row['metadata_json'])
            self.assertEqual((metadata['local_template'], metadata['provider_called']), ('group_rules', False))
        self.assertEqual(self.db.ai_tokens_since(0), 0)

    def test_the_words_choose_the_language_before_a_decided_one(self):
        self.assertEqual(self.ask('normas?', ZSWAP_GROUP, reply_language='es').text, regras.REGRAS_ZSWAP['es'])
        self.assertEqual(self.ask('quais são as regras?', ZSWAP_GROUP, reply_language='en').text,
                         regras.REGRAS_ZSWAP['pt'])

    def test_every_agent_answers_the_rules_the_same_way(self):
        for agent in ('zion', 'eir', 'freyr', 'mimir'):
            with self.subTest(agent=agent):
                answer = self.ask('what are the rules?', PRIVATE_CHAT, agent_id=agent)
                self.assertEqual(answer.text, regras.REGRAS_PRIVADO['en'])


class RulesCommandTests(unittest.IsolatedAsyncioTestCase):
    async def run_rules(self, chat_id, chat_type, *, app_language=None, args=()):
        message = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(effective_message=message,
                                 effective_chat=SimpleNamespace(id=chat_id, type=chat_type),
                                 effective_user=SimpleNamespace(id=2, language_code=app_language))
        await rules_command(update, SimpleNamespace(args=list(args)))
        message.reply_text.assert_awaited_once()
        return message.reply_text.call_args.args[0]

    async def test_each_chat_gets_its_rules(self):
        self.assertEqual(await self.run_rules(ZSWAP_GROUP, 'supergroup'), regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(await self.run_rules(EARLY_ACCESS_GROUP, 'supergroup'), regras.REGRAS_BIFROST['pt'])
        self.assertEqual(await self.run_rules(OTHER_GROUP, 'supergroup'), regras.REGRAS_ZSWAP['pt'])
        self.assertEqual(await self.run_rules(PRIVATE_CHAT, 'private'), regras.REGRAS_PRIVADO['pt'])

    async def test_the_telegram_app_language_decides(self):
        for app_language, language in (('en', 'en'), ('es', 'es'), ('zh-hans', 'zh'), ('pt-br', 'pt'),
                                       ('de', 'en'), (None, 'pt')):
            with self.subTest(app_language=app_language):
                self.assertEqual(await self.run_rules(ZSWAP_GROUP, 'supergroup', app_language=app_language),
                                 regras.REGRAS_ZSWAP[language])

    async def test_an_argument_picks_the_language(self):
        self.assertEqual(await self.run_rules(EARLY_ACCESS_GROUP, 'supergroup', app_language='en', args=['ZH']),
                         regras.REGRAS_BIFROST['zh'])
        self.assertEqual(await self.run_rules(ZSWAP_GROUP, 'supergroup', app_language='es', args=['xx']),
                         regras.REGRAS_ZSWAP['es'])

    async def test_no_message_no_reply(self):
        await rules_command(SimpleNamespace(effective_message=None), SimpleNamespace(args=[]))

    def test_regras_and_rules_are_the_same_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            application = build_application(make_settings(Path(tmp)))
            try:
                callbacks = {}
                for handlers in application.handlers.values():
                    for handler in handlers:
                        for name in getattr(handler, 'commands', ()) or ():
                            callbacks.setdefault(name, handler.callback)
                self.assertIs(callbacks['rules'], rules_command)
                self.assertIs(callbacks['regras'], rules_command)
            finally:
                application.bot_data['zion_runtime'].close()


class CommunityRespondRulesTests(unittest.IsolatedAsyncioTestCase):
    """/ask and a direct question go through respond(): the rules stay local."""

    setUp = community.CommunityRespondTests.setUp
    respond = community.CommunityAITests.respond
    new_app = community.CommunityAITests.new_app
    seed_pilot_consent = community.CommunityAITests.seed_pilot_consent
    ask = community.CommunityRespondTests.ask
    posts = community.CommunityRespondTests.posts

    async def test_a_rules_question_gets_the_rules_of_the_group_and_never_reaches_grok(self):
        self.seed_pilot_consent()
        for chat, text in ((Chat(ZSWAP_GROUP, Chat.SUPERGROUP), regras.REGRAS_ZSWAP['pt']),
                           (Chat(EARLY_ACCESS_GROUP, Chat.SUPERGROUP), regras.REGRAS_BIFROST['pt']),
                           (community.CHAT, regras.REGRAS_ZSWAP['pt']),
                           (Chat(community.AUTHOR.id, Chat.PRIVATE), regras.REGRAS_PRIVADO['pt'])):
            with self.subTest(chat=chat.id):
                replies, _ = await self.ask('/ask quais são as regras?', chat=chat)
                self.assertEqual(replies, [text])
        replies, _ = await self.ask('/ask what are the rules?', chat=Chat(ZSWAP_GROUP, Chat.SUPERGROUP), mid=12)
        self.assertEqual(replies, [regras.REGRAS_ZSWAP['en']])
        self.assertEqual(self.posts(), [])
        self.assertEqual(self.app.stats['local'], 5)


class GroupHandlerRulesTests(unittest.IsolatedAsyncioTestCase):
    """The real group entry: a member's message, addressed to the bot or not."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / 'knowledge').mkdir()
        self.rt = Runtime(make_settings(root))
        self.addCleanup(self.rt.close)
        self.context = SimpleNamespace(
            application=SimpleNamespace(bot_data={'zion_runtime': self.rt}, create_task=Mock()),
            bot=SimpleNamespace(id=community.BOT.id, username='zionbot'),
        )

    async def send(self, chat_id, text, mid=10):
        # One member per message: the test flood limit is three messages.
        member = User(700000 + mid, 'Synthetic Member', False)
        with patch.object(Message, 'reply_text', AsyncMock()) as reply:
            await moderation_handler(Update(mid, message=community.msg(
                chat=Chat(chat_id, Chat.SUPERGROUP), who=member, text=text, mid=mid)), self.context)
        return [call.args[0] for call in reply.call_args_list]

    async def test_each_group_gets_its_rules_in_the_language_of_the_question(self):
        for mid, (chat_id, texts) in enumerate(((ZSWAP_GROUP, regras.REGRAS_ZSWAP),
                                                (EARLY_ACCESS_GROUP, regras.REGRAS_BIFROST)), start=10):
            for offset, language in enumerate(LANGUAGES):
                with self.subTest(chat_id=chat_id, language=language):
                    replies = await self.send(chat_id, RULES_QUESTIONS[language][0], mid=mid * 10 + offset)
                    self.assertEqual(replies, [texts[language]])
        self.context.application.create_task.assert_not_called()

    async def test_other_group_talk_gets_no_rules(self):
        replies = await self.send(ZSWAP_GROUP, 'eu li as regras ontem')
        self.assertNotIn(regras.REGRAS_ZSWAP['pt'], replies)


class PrivateConversationRulesTests(unittest.TestCase):
    """ZION's private chat: the routing sends a rules question to the fixed text."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / 'knowledge').mkdir()
        self.runtime = Runtime(make_settings(root))
        self.addCleanup(self.runtime.close)
        self.context = FakeContext(self.runtime)
        self.runtime.ai.answer = AsyncMock(return_value=AIAnswer(text='resposta do modelo', model='test'))

    def test_a_rules_question_in_private_gets_the_private_text(self):
        for index, language in enumerate(LANGUAGES):
            with self.subTest(language=language):
                update = make_update(RULES_QUESTIONS[language][0], chat_type='private', user_id=1,
                                     message_id=300 + index)
                asyncio.run(moderation_handler(update, self.context))
                self.assertEqual(update.effective_message.replies, [regras.REGRAS_PRIVADO[language]])
        self.runtime.ai.answer.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
