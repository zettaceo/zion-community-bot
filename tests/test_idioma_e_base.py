"""The answer comes in the language of the question, from the Z-SWAP and Early
Access base only, and nothing about a token (the owner, 2026-12-20)."""
from __future__ import annotations

import asyncio
import json
import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, patch

from telegram import Message

from tests import test_community_ai as community
from tests.helpers import make_settings, write_test_knowledge_manifest
from zion import idioma
from zion import local_answers as la
from zion.agents import AgentId
from zion.ai_service import LOCAL_KNOWLEDGE_MODEL, AIService
from zion.community_ai import LOCAL_ONLY, NO_OFFICIAL_ANSWER, NO_OFFICIAL_ANSWER_I18N, question_topics
from zion.db import ZionDB
from zion.knowledge import GUIDANCE_SECTIONS, KnowledgeBase, KnowledgeClassification, section_fingerprint
from zion.knowledge_tools import _WALLET_CONNECTION_PAIR, _wallet_connection_companions
from zion.local_answers import (ADVICE_REFUSAL, TOKEN_SCOPE_REPLY, asks_about_token, fold, local_answer,
                                small_talk_reply)
from zion.telegram_app import EARLY_ACCESS_GROUP_IDS, _FIXED_ANSWER_TRANSLATIONS, _community_help_reply

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ('pt', 'en', 'es', 'zh')
ZSWAP_GROUP = -1004387103433
EARLY_ACCESS_GROUP = -1006097564034

# The questions members ask most, in the four languages, and the section that answers them.
CORE_QUESTIONS = {
    'whitelist_join': ('como entro na whitelist?', 'how do I join the whitelist?',
                       '¿cómo entro en la whitelist?', '怎么加入白名单？'),
    'whitelist_cost': ('quanto custa entrar na whitelist?', 'how much does it cost to join the whitelist?',
                       '¿cuánto cuesta entrar en la whitelist?', '加入白名单要花钱吗？'),
    'bifrost_what': ('o que é o bifrost?', 'what is bifrost?', '¿qué es BIFRÖST?', 'BIFRÖST 是什么？'),
    'bifrost_join': ('como entro no bifrost?', 'how do I join bifrost?', '¿cómo entro en BIFRÖST?',
                     '怎么进入 BIFRÖST？'),
    'sale_when': ('quando abre a venda do founder pass?', 'when does the founder pass sale open?',
                  '¿cuándo abre la venta del Founder Pass?', 'Founder Pass 什么时候开售？'),
    'founder_pass': ('o que é o founder pass?', 'what is the founder pass?', '¿qué es el founder pass?',
                     'Founder Pass 是什么？'),
    'wallet_choice': ('qual carteira uso na whitelist?', 'which wallet do I use for the whitelist?',
                      '¿qué billetera uso en la whitelist?', '白名单用什么钱包？'),
    'wallet_connect': ('como conecto minha carteira?', 'how do I connect my wallet?',
                       '¿cómo conecto mi billetera?', '怎么连接钱包？'),
    'email_missing': ('não recebi o e-mail de confirmação', "I didn't get the confirmation email",
                      'no recibí el correo de confirmación', '我没收到确认邮件'),
    'telegram_link': ('o link do telegram não funciona', 'the telegram link does not work',
                      'el enlace de telegram no funciona', 'Telegram 链接打不开'),
    'delete_signup': ('como apago minha inscrição?', 'how do I delete my sign-up?',
                      '¿cómo borro mi inscripción?', '怎么删除我的报名？'),
    'referral': ('posso indicar amigos?', 'can I invite friends?', '¿puedo invitar amigos?', '可以邀请朋友吗？'),
    'early_access_what': ('como funciona o early access?', 'how does early access work?',
                          '¿cómo funciona el early access?', 'Early Access 怎么运作？'),
    'zswap_what': ('o que é a z-swap?', 'what is z-swap?', '¿qué es z-swap?', 'Z-SWAP 是什么？'),
    'zion_what': ('o que é o zion?', 'what is zion?', '¿qué es zion?', 'ZION 是什么？'),
    'custody': ('a z-swap é custodial?', 'is z-swap custodial?', '¿z-swap es custodial?', 'Z-SWAP 是托管的吗？'),
    'wallet_drained': ('minha carteira foi drenada, o que faço?', 'my wallet was drained, what do I do?',
                       'me vaciaron la billetera, ¿qué hago?', '钱包被盗了怎么办？'),
    'plans': ('quais são os planos?', 'what plans are there?', '¿qué planes hay?', '有哪些方案？'),
    'safety': ('como vejo se um token é golpe?', 'how do I check if a token is a scam?',
               '¿cómo sé si un token es una estafa?', '怎么判断一个代币是不是骗局？'),
}
TOKEN_QUESTIONS = {
    'pt': ('qual o preço do token ZETTA?', 'quando sai o token?', 'vai ter airdrop do token?',
           'ZION, qual o preço do token?'),
    'en': ('what is the price of the ZETTA token?', 'when will the token launch?', 'is there a token airdrop?'),
    'es': ('¿cuál es el precio del token ZETTA?', '¿cuándo sale el token?'),
    'zh': ('ZETTA 代币价格是多少？', '代币什么时候上线？'),
}
# Tokens as a thing to swap or to check are the product, not the project's token.
PRODUCT_QUESTIONS = ('quais tokens posso trocar?', 'what tokens can I swap?', 'can I swap tokens on solana?',
                     'como vejo se um token é golpe?', 'how do I revoke a token approval?', '可以兑换哪些代币？',
                     'a zetta chain já está ativa?', 'qual o preço do founder pass?', 'o que é a whitelist?')

MONTHS = {
    'janeiro': 1, 'fevereiro': 2, 'março': 3, 'abril': 4, 'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
    'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12, 'january': 1, 'february': 2, 'march': 3,
    'april': 4, 'may': 5, 'june': 6, 'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11,
    'december': 12, 'enero': 1, 'febrero': 2, 'marzo': 3, 'mayo': 5, 'junio': 6, 'julio': 7,
    'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12,
}


def fixed_tokens(text: str) -> dict[str, set[str]]:
    """What a translation must carry unchanged: numbers, addresses, emails and commands."""
    folded = text.casefold()
    numbers = set(re.findall(r'\d+', folded))
    # A month spelled out ("16 de outubro") is a number in Chinese ("10 月 16 日").
    for name, number in MONTHS.items():
        if re.search(r'\b\d{1,2} de ' + name + r'\b|\b' + name + r' \d{1,2}\b', folded):
            numbers.add(str(number))
    return {
        'numbers': numbers,
        'addresses': set(re.findall(r'[a-z0-9.-]+\.(?:com|global|is|io)(?:/[a-z0-9/_-]*)?', folded)),
        'emails': set(re.findall(r'[a-z0-9._-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+', folded)),
        'commands': set(re.findall(r'(?<![\w/])/[a-z]+\b', folded)),
    }


def reads_as(text: str) -> str:
    return idioma.idioma_da_resposta(text)


# Spanish shares most short words with Portuguese, so the detector (made for
# questions) is not the judge of a Spanish paragraph: Portuguese marks are.
PORTUGUESE_MARKS = re.compile(r'[ãõç]|\b(?:não|você|são|também|estão)\b')


def check_language(case: unittest.TestCase, text: str, language: str) -> None:
    if language == 'zh':
        case.assertRegex(text, r'[一-鿿]')
        return
    if language == 'pt':
        case.assertEqual(reads_as(text), 'pt', text[:80])
        return
    case.assertIsNone(PORTUGUESE_MARKS.search(text.casefold()), text[:80])
    if language == 'en':
        case.assertEqual(reads_as(text), 'en', text[:80])


class LanguageDetectionTests(unittest.TestCase):
    def test_the_question_decides_the_language(self):
        cases = {
            'como entro na whitelist?': 'pt',
            'how do I join the whitelist?': 'en',
            '¿cómo entro en la whitelist?': 'es',
            '怎么加入白名单？': 'zh',
            'Как попасть в whitelist?': 'en',
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(idioma.idioma_da_resposta(text), expected)

    def test_the_telegram_app_breaks_a_tie_and_a_fifth_language_gets_english(self):
        # The ö of BIFRÖST is a name, not German: alone it is no evidence at all.
        self.assertEqual(idioma.idioma_da_resposta('BIFRÖST?', 'es'), 'es')
        self.assertEqual(idioma.idioma_da_resposta('BIFRÖST?', 'zh-hans'), 'zh')
        self.assertEqual(idioma.idioma_da_resposta('BIFRÖST?', 'fr'), 'en')
        self.assertEqual(idioma.idioma_da_resposta('BIFRÖST?'), 'pt')
        self.assertEqual(idioma.idioma_da_resposta('como entro na whitelist?', 'en'), 'pt')

    def test_a_decided_code_maps_to_one_of_the_four(self):
        self.assertEqual(idioma.idioma_suportado('pt-BR'), 'pt')
        self.assertEqual(idioma.idioma_suportado('zh-hant'), 'zh')
        self.assertEqual(idioma.idioma_suportado('de'), 'en')
        self.assertIsNone(idioma.idioma_suportado('und'))
        self.assertIsNone(idioma.idioma_suportado(None))


class FixedTextsTests(unittest.TestCase):
    def test_every_fixed_reply_exists_in_the_four_languages_and_reads_as_it(self):
        for name, texts in (('advice', ADVICE_REFUSAL), ('token', TOKEN_SCOPE_REPLY),
                            ('no answer', NO_OFFICIAL_ANSWER_I18N)):
            self.assertEqual(set(texts), set(LANGUAGES), name)
            for language in LANGUAGES:
                with self.subTest(text=name, language=language):
                    self.assertEqual(reads_as(texts[language]), language)
        self.assertEqual(NO_OFFICIAL_ANSWER_I18N['pt'], NO_OFFICIAL_ANSWER)

    def test_the_advice_refusal_is_the_same_in_the_group_and_in_private(self):
        translated = _FIXED_ANSWER_TRANSLATIONS[ADVICE_REFUSAL['pt']]
        for language in ('en', 'es', 'zh'):
            with self.subTest(language=language):
                self.assertEqual(translated[language], ADVICE_REFUSAL[language])

    def test_small_talk_answers_in_the_greeting_language(self):
        for greeting, language in (('oi', 'pt'), ('hello', 'en'), ('hola', 'es'), ('你好', 'zh'),
                                   ('thanks', 'en'), ('gracias', 'es'), ('谢谢', 'zh')):
            with self.subTest(greeting=greeting):
                reply = small_talk_reply(greeting)
                self.assertTrue(reply)
                self.assertEqual(reads_as(reply), language)


class TokenScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def test_a_token_question_gets_the_scope_reply_in_its_language(self):
        for language, questions in TOKEN_QUESTIONS.items():
            for question in questions:
                with self.subTest(question=question):
                    self.assertTrue(asks_about_token(question))
                    answer = local_answer(self.kb, question)
                    self.assertEqual((answer.source, answer.confidence, answer.language),
                                     ('scope:token', la.HIGH, language))
                    self.assertEqual(answer.text, TOKEN_SCOPE_REPLY[language])

    def test_tokens_as_part_of_the_product_are_not_blocked(self):
        for question in PRODUCT_QUESTIONS:
            with self.subTest(question=question):
                self.assertFalse(asks_about_token(question))
                answer = local_answer(self.kb, question)
                self.assertTrue(answer is None or answer.source != 'scope:token')

    def test_the_base_has_no_token_section_to_read_out(self):
        for chunk in self.kb.chunks:
            with self.subTest(section=chunk.heading):
                self.assertNotRegex(fold(chunk.heading), r'\btoken (?:zetta|do projeto|da zetta)\b')


class LocalAnswersInFourLanguagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def test_the_main_questions_get_the_same_section_in_each_language(self):
        for intent, questions in CORE_QUESTIONS.items():
            for language, question in zip(LANGUAGES, questions):
                with self.subTest(intent=intent, language=language):
                    answer = local_answer(self.kb, question)
                    self.assertIsNotNone(answer)
                    self.assertEqual((answer.source, answer.language), (f'intent:{intent}', language))
                    check_language(self, answer.text, language)

    def test_the_same_question_in_other_words_finds_the_same_section(self):
        cases = {
            'intent:wallet_drained': ('drenaram minha carteira', 'como revogo uma aprovação?', 'someone drained my wallet',
                                      'how do I revoke an approval?', '¿cómo revoco una aprobación?', '怎么撤销授权？'),
            'intent:email_missing': ('como confirmo meu e-mail?', 'how do I confirm my email?',
                                     '¿cómo confirmo mi correo?', '怎么确认我的邮箱？'),
            'canonical': ('quais corretoras posso conectar?', 'which exchanges can I connect?',
                          '¿qué exchanges puedo conectar?', '可以连接哪些交易所？'),
        }
        for source, questions in cases.items():
            for question in questions:
                with self.subTest(question=question):
                    answer = local_answer(self.kb, question)
                    self.assertIsNotNone(answer)
                    self.assertEqual((answer.source, answer.language), (source, reads_as(question)))
                    check_language(self, answer.text, answer.language)

    def test_near_misses_keep_their_own_answer(self):
        for question, source in (('como conecto minha carteira?', 'intent:wallet_connect'),
                                 ('como removo minha inscrição?', 'intent:delete_signup'),
                                 ('não recebi o e-mail de confirmação', 'intent:email_missing')):
            with self.subTest(question=question):
                self.assertEqual(local_answer(self.kb, question).source, source)
        self.assertIsNone(local_answer(self.kb, 'o token sumiu da lista'))

    def test_a_chinese_question_word_alone_finds_no_section(self):
        # "是什么" / "什么意思" are in many headings; alone they used to pick ELEVATED.
        for question in ('这是什么？', '什么意思？', '方案是什么？', '滑点是什么？', '什么是 gas？'):
            with self.subTest(question=question):
                self.assertIsNone(local_answer(self.kb, question))
        answer = local_answer(self.kb, 'ELEVATED 是什么意思？')
        self.assertEqual((answer.source, answer.headings), ('retrieval', ('O que significa ELEVATED?',)))

    def test_an_english_question_frame_is_not_a_subject(self):
        self.assertFalse({'doe', 'thi', 'mean'} & la._terms('what does this mean for the whitelist', 'en'))
        answer = local_answer(self.kb, 'what does ELEVATED mean?')
        self.assertEqual((answer.source, answer.language), ('retrieval', 'en'))
        self.assertIn('temporary operating state', answer.text)

    def test_advice_is_refused_in_the_language_of_the_question(self):
        for language, question in zip(LANGUAGES, ('devo comprar agora?', 'should I buy now?',
                                                  '¿debo comprar ahora?', '现在应该买吗？')):
            with self.subTest(language=language):
                answer = local_answer(self.kb, question)
                self.assertEqual((answer.source, answer.text), ('refusal', ADVICE_REFUSAL[language]))

    def test_the_caller_language_wins_over_the_question(self):
        answer = local_answer(self.kb, 'whitelist?', language='es')
        self.assertTrue(answer is None or answer.language == 'es')
        answer = local_answer(self.kb, 'quanto custa entrar na whitelist?', language='zh')
        self.assertEqual((answer.source, answer.language), ('intent:whitelist_cost', 'zh'))

    def test_a_leading_zion_is_an_address_unless_the_question_is_about_zion(self):
        self.assertEqual(local_answer(self.kb, 'ZION 是什么？').source, 'intent:zion_what')
        self.assertEqual(local_answer(self.kb, 'ZION, o que é a whitelist?').source, 'intent:whitelist_what')
        self.assertEqual(local_answer(self.kb, '@zion como entro no bifrost?').source, 'intent:bifrost_join')

    def test_a_bilingual_faq_section_reads_one_language_at_a_time(self):
        chunk = next(c for c in self.kb.chunks if c.heading == 'O que significa ELEVATED?')
        portuguese = la._section_blocks(self.kb, chunk, 'pt')[0]
        english = la._section_blocks(self.kb, chunk, 'en')[0]
        self.assertEqual((len(portuguese), len(english)), (1, 1))
        self.assertIn('estado operacional temporário', portuguese[0])
        self.assertIn('temporary operating state', english[0])


class TranslatedBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def original(self, chunk) -> str:
        languages = self.kb.source_languages(chunk.source)
        return 'pt' if 'pt' in languages else languages[0]

    def answerable(self):
        for chunk in self.kb.chunks:
            if (chunk.source, chunk.heading) in GUIDANCE_SECTIONS:
                continue
            if chunk.authority.classification is not KnowledgeClassification.PUBLIC:
                continue
            if la._section_blocks(self.kb, chunk, self.original(chunk))[0]:
                yield chunk

    def test_the_base_and_its_translations_load_without_errors(self):
        self.assertEqual(self.kb.load_errors, [])
        self.assertEqual(set(self.kb.translations), set(LANGUAGES))

    def test_every_public_section_exists_in_the_four_languages(self):
        sections = list(self.answerable())
        self.assertGreaterEqual(len(sections), 100)
        for chunk in sections:
            for language in LANGUAGES:
                with self.subTest(section=chunk.heading, language=language):
                    self.assertIsNotNone(self.kb.section_in(chunk, language))

    def test_no_translation_of_an_instruction_section(self):
        for language, entries in self.kb.translations.items():
            for source, heading, _fingerprint in entries:
                with self.subTest(language=language, section=heading):
                    self.assertNotIn((source, heading), GUIDANCE_SECTIONS)

    def test_a_translation_keeps_paragraphs_numbers_addresses_emails_and_commands(self):
        for chunk in self.answerable():
            original = la._section_blocks(self.kb, chunk, self.original(chunk))[0]
            expected = fixed_tokens('\n\n'.join(original))
            for language in LANGUAGES:
                if language in self.kb.source_languages(chunk.source):
                    continue
                translated = la._section_blocks(self.kb, chunk, language)[0]
                with self.subTest(section=chunk.heading, language=language):
                    self.assertEqual(len(translated), len(original))
                    self.assertEqual(fixed_tokens('\n\n'.join(translated)), expected)

    def test_a_translation_reads_as_its_language(self):
        for language in ('en', 'es', 'zh'):
            for (source, heading, _fingerprint), section in self.kb.translations[language].items():
                with self.subTest(language=language, section=heading):
                    check_language(self, section.text, language)

    def test_a_translated_section_answers_exactly_when_the_original_does(self):
        for chunk in self.answerable():
            original = la._answer_from(self.kb, chunk, self.original(chunk)) is not None
            for language in LANGUAGES:
                with self.subTest(section=chunk.heading, language=language):
                    self.assertEqual(la._answer_from(self.kb, chunk, language) is not None, original)

    def test_every_intent_answers_in_the_four_languages(self):
        headings = la._by_heading(self.kb, AgentId.ZION)
        for name, _pattern, heading, _focus in la.INTENTS:
            chunk = headings.get(fold(heading))
            for language in LANGUAGES:
                with self.subTest(intent=name, language=language):
                    self.assertIsNotNone(chunk)
                    self.assertIsNotNone(la._answer_from(self.kb, chunk, language))

    def test_a_focused_intent_finds_its_paragraph_in_each_language(self):
        headings = la._by_heading(self.kb, AgentId.ZION)
        for name, _pattern, heading, focus in la.INTENTS:
            if focus is None:
                continue
            chunk = headings[fold(heading)]
            for language, pattern in la._FOCUS_I18N[name].items():
                with self.subTest(intent=name, language=language):
                    blocks = la._section_blocks(self.kb, chunk, language)[0]
                    self.assertTrue(any(pattern.search(block) for block in blocks))


class TranslationLoaderTests(unittest.TestCase):
    """A translation that no longer matches its original is refused, never shown."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write_test_knowledge_manifest(self.root, files=('official.md', 'community.md', 'zswap-features.md'))
        (self.root / 'official.md').write_text(
            '# Laboratório / Bancada\nO Laboratório permite testar estratégias com capital simulado.\n',
            encoding='utf-8')
        (self.root / 'community.md').write_text('# Community Rules\nMembers may ask questions.\n',
                                                encoding='utf-8')
        (self.root / 'zswap-features.md').write_text('# Limites das respostas\nRegra interna.\n',
                                                     encoding='utf-8')
        (self.root / 'i18n').mkdir()

    @staticmethod
    def workbench(kb):
        return next(c for c in kb.chunks if c.heading == 'Laboratório / Bancada')

    def fingerprint(self, source, heading):
        kb = KnowledgeBase(self.root)
        chunk = next(c for c in kb.chunks if (c.source, c.heading) == (source, heading))
        return section_fingerprint(chunk.text)

    def test_each_bad_entry_is_refused_and_recorded(self):
        good = self.fingerprint('official.md', 'Laboratório / Bancada')
        rules = self.fingerprint('community.md', 'Community Rules')
        limits = self.fingerprint('zswap-features.md', 'Limites das respostas')
        (self.root / 'i18n' / 'en.md').write_text('\n'.join((
            'Nota sem título.',
            f'# official.md | Laboratório / Bancada | {good} | Workbench',
            'The Workbench lets you test strategies with simulated capital.',
            f'# official.md | Laboratório / Bancada | {good} | Workbench again',
            'A second copy.',
            '# official.md | Laboratório / Bancada | not-a-print | Workbench',
            'Bad print.',
            f'# missing.md | Laboratório / Bancada | {good} | Workbench',
            'Unknown file.',
            f'# official.md | Seção que não existe | {good} | Nothing',
            'Unknown section.',
            '# official.md | Laboratório / Bancada | 000000000000 | Workbench',
            'Old text.',
            f'# community.md | Community Rules | {rules} | Community rules',
            'Same language as the original.',
            f'# zswap-features.md | Limites das respostas | {limits} | Answer limits',
            'An instruction section.',
        )) + '\n', encoding='utf-8')
        (self.root / 'i18n' / 'es.md').write_text(
            f'# official.md | Laboratório / Bancada | {good} | Banco de pruebas\n', encoding='utf-8')
        kb = KnowledgeBase(self.root)
        self.assertEqual(sorted(kb.load_errors), sorted([
            'i18n/en.md:duplicate_translation', 'i18n/en.md:heading_invalid', 'i18n/en.md:unknown_source',
            'i18n/en.md:unknown_section', 'i18n/en.md:stale_translation', 'i18n/en.md:same_language',
            'i18n/en.md:guidance_section', 'i18n/es.md:empty_translation',
        ]))
        [kept] = kb.translations['en'].values()
        self.assertEqual(kept.text, 'The Workbench lets you test strategies with simulated capital.')
        self.assertNotIn('es', kb.translations)

    def test_a_changed_original_silences_its_translation(self):
        good = self.fingerprint('official.md', 'Laboratório / Bancada')
        (self.root / 'i18n' / 'en.md').write_text(
            f'# official.md | Laboratório / Bancada | {good} | Workbench\n'
            'The Workbench lets you test strategies with simulated capital.\n', encoding='utf-8')
        kb = KnowledgeBase(self.root)
        self.assertIsNotNone(la._answer_from(kb, self.workbench(kb), 'en'))
        (self.root / 'official.md').write_text(
            '# Laboratório / Bancada\nO Laboratório permite testar estratégias e comparar resultados.\n',
            encoding='utf-8')
        kb = KnowledgeBase(self.root)
        self.assertEqual(kb.load_errors, ['i18n/en.md:stale_translation'])
        self.assertIsNone(kb.section_in(self.workbench(kb), 'en'))
        self.assertIsNone(local_answer(kb, 'what is the workbench?'))

    def test_a_symlinked_translation_is_refused(self):
        outside = self.root.parent / f'{self.root.name}-outside.md'
        outside.write_text('# official.md | Laboratório / Bancada | 000000000000 | X\nY\n', encoding='utf-8')
        self.addCleanup(outside.unlink)
        (self.root / 'i18n' / 'en.md').symlink_to(outside)
        kb = KnowledgeBase(self.root)
        self.assertEqual(kb.load_errors, ['i18n/en.md:ValueError'])
        self.assertNotIn('en', kb.translations)


class TranslatedReplySafetyTests(unittest.TestCase):
    """The guard reads the original paragraphs; a translation never shows what they cannot."""

    def kb_with(self, original: str, translation: str) -> KnowledgeBase:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_test_knowledge_manifest(root, files=('official.md',))
        (root / 'official.md').write_text(f'# Laboratório / Bancada\n{original}\n', encoding='utf-8')
        kb = KnowledgeBase(root)
        print_ = section_fingerprint(kb.chunks[0].text)
        (root / 'i18n').mkdir()
        (root / 'i18n' / 'en.md').write_text(
            f'# official.md | Laboratório / Bancada | {print_} | Workbench\n{translation}\n', encoding='utf-8')
        kb = KnowledgeBase(root)
        self.assertEqual(kb.load_errors, [])
        return kb

    def test_a_rejected_original_is_not_read_out_in_another_language(self):
        kb = self.kb_with('A Bancada garante lucro de 20% ao mês para todo membro.',
                          'The Workbench lets you test strategies.')
        self.assertIsNone(la._answer_from(kb, kb.chunks[0], 'en'))
        self.assertIsNone(local_answer(kb, 'what is the workbench?'))

    def test_an_approved_original_is_read_out_in_the_translation(self):
        kb = self.kb_with('O Laboratório permite testar estratégias com capital simulado.',
                          'The Workbench lets you test strategies with simulated capital.')
        self.assertEqual(la._answer_from(kb, kb.chunks[0], 'en'),
                         'The Workbench lets you test strategies with simulated capital.')

    def test_a_translation_carrying_a_credential_is_not_read_out(self):
        kb = self.kb_with('O Laboratório permite testar estratégias com capital simulado.',
                          'Use 123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi to test strategies.')
        self.assertIsNone(la._answer_from(kb, kb.chunks[0], 'en'))


class GroupHelpTests(unittest.TestCase):
    def test_the_early_access_group_is_bifrost(self):
        self.assertEqual(EARLY_ACCESS_GROUP_IDS, frozenset({EARLY_ACCESS_GROUP}))

    def test_each_group_explains_itself_in_the_language_of_the_question(self):
        questions = {'pt': 'que grupo é esse?', 'en': 'what is this group?', 'es': '¿qué grupo es este?',
                     'zh': '这是什么群？'}
        for language, question in questions.items():
            with self.subTest(language=language):
                early = _community_help_reply(question, EARLY_ACCESS_GROUP)
                zswap = _community_help_reply(question, ZSWAP_GROUP)
                self.assertIn('BIFRÖST', early)
                self.assertNotIn('BIFRÖST', zswap)
                self.assertIn('Z-SWAP', zswap)
                self.assertEqual((reads_as(early), reads_as(zswap)), (language, language))

    def test_other_text_is_not_a_help_request(self):
        self.assertIsNone(_community_help_reply('quanto custa entrar na whitelist?', EARLY_ACCESS_GROUP))


class WalletCompanionTests(unittest.TestCase):
    def test_the_authentication_section_follows_the_connection_how_to(self):
        kb = KnowledgeBase(ROOT / 'knowledge')
        connect = next(c for c in kb.chunks if (c.source, c.heading) == _WALLET_CONNECTION_PAIR[0])
        others = [c for c in kb.chunks if (c.source, c.heading) not in _WALLET_CONNECTION_PAIR][:11]
        result = _wallet_connection_companions([connect] + others, kb.chunks, AgentId.ZION, 12)
        self.assertEqual(len(result), 12)
        self.assertEqual([(c.source, c.heading) for c in result[:2]], list(_WALLET_CONNECTION_PAIR))
        self.assertEqual(result[2:], others[:10])
        self.assertEqual(_wallet_connection_companions(others, kb.chunks, AgentId.ZION, 12), others)


class AIServiceLanguageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = replace(make_settings(Path(tmp.name)), ai_enabled=False)
        self.db = ZionDB(self.settings.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)
        self.ai = AIService(self.settings, self.db, KnowledgeBase(ROOT / 'knowledge'))

    def ask(self, question, **kwargs):
        return asyncio.run(self.ai.answer(chat_id=1, user_id=2, question=question, **kwargs))

    def test_the_section_comes_in_the_language_of_the_question(self):
        for language, question in zip(LANGUAGES, CORE_QUESTIONS['whitelist_cost']):
            with self.subTest(language=language):
                answer = self.ask(question)
                self.assertEqual(answer.model, LOCAL_KNOWLEDGE_MODEL)
                check_language(self, answer.text, language)
        self.assertEqual(self.db.ai_tokens_since(0), 0)

    def test_a_token_question_gets_the_scope_reply_in_its_language_without_a_provider(self):
        for language, questions in TOKEN_QUESTIONS.items():
            with self.subTest(language=language):
                answer = self.ask(questions[0])
                self.assertEqual((answer.text, answer.model), (TOKEN_SCOPE_REPLY[language], 'zion-local'))
        rows = self.db._conn.execute(
            "SELECT metadata_json FROM ai_events WHERE purpose='support_answer'").fetchall()
        self.assertEqual(len(rows), 4)
        for row in rows:
            metadata = json.loads(row['metadata_json'])
            self.assertEqual((metadata['local_template'], metadata['provider_called']), ('token_scope', False))
        self.assertEqual(self.db.ai_tokens_since(0), 0)

    def test_a_decided_reply_language_wins(self):
        answer = self.ask('qual o preço do token ZETTA?', reply_language='es')
        self.assertEqual(answer.text, TOKEN_SCOPE_REPLY['es'])


class CommunityLanguageTests(unittest.IsolatedAsyncioTestCase):
    """respond() and /ask: Grok only for Portuguese, never for a token question."""

    setUp = community.CommunityRespondTests.setUp
    respond = community.CommunityAITests.respond
    new_app = community.CommunityAITests.new_app
    seed_pilot_consent = community.CommunityAITests.seed_pilot_consent
    ask = community.CommunityRespondTests.ask
    posts = community.CommunityRespondTests.posts

    async def test_a_question_in_another_language_never_reaches_grok(self):
        self.seed_pilot_consent()
        for language, question in (('en', '/ask Why does the swap fee change so much?'),
                                   ('es', '/ask ¿Por qué cambia tanto la tarifa del swap?'),
                                   ('zh', '/ask 为什么兑换费用变化这么大？')):
            with self.subTest(language=language):
                replies, _ = await self.ask(question)
                self.assertEqual(replies, [NO_OFFICIAL_ANSWER_I18N[language]])
        self.assertEqual(self.posts(), [])

    async def test_a_token_question_gets_the_scope_reply_and_never_reaches_grok(self):
        # Questions with Grok topics (fees, swap), so only the token gate keeps them local.
        self.seed_pilot_consent()
        replies, _ = await self.ask('/ask o token ZETTA vai ter taxa menor no swap?')
        self.assertEqual(replies, [TOKEN_SCOPE_REPLY['pt']])
        replies, _ = await self.ask('/ask Will the ZETTA token have a lower swap fee?', mid=12)
        self.assertEqual(replies, [TOKEN_SCOPE_REPLY['en']])
        self.assertEqual(self.posts(), [])

    async def test_grok_is_possible_only_for_a_portuguese_question_off_the_token(self):
        hard = community.HARD
        self.assertTrue(self.app._grok_possible(community.msg(text=hard), hard, 'pt'))
        for language in ('en', 'es', 'zh'):
            with self.subTest(language=language):
                self.assertFalse(self.app._grok_possible(community.msg(text=hard), hard, language))
        token = '/ask o token ZETTA vai ter taxa menor no swap?'
        self.assertTrue(question_topics(token))
        self.assertFalse(self.app._grok_possible(community.msg(text=token), token, 'pt'))

    async def test_the_ask_command_keeps_a_token_question_local(self):
        self.seed_pilot_consent()
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.ask(community.msg(text='/ask a taxa do swap vale para o token ZETTA?'))
        self.assertEqual(reply.call_args.args[0], LOCAL_ONLY)
        self.assertEqual(self.requests, [])

    async def test_the_ask_command_keeps_another_language_local(self):
        self.seed_pilot_consent()
        question = '/ask Why does the swap fee change so much?'
        self.assertTrue(question_topics(question))
        with patch.object(Message, 'reply_text', new_callable=AsyncMock) as reply:
            await self.app.ask(community.msg(text=question))
        self.assertEqual(reply.call_args.args[0], LOCAL_ONLY)
        self.assertEqual(self.requests, [])


if __name__ == '__main__':
    unittest.main()
