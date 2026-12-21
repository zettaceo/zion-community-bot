"""Free answers from the approved public base (zion/local_answers.py, 2026-12-20)."""
from __future__ import annotations

import asyncio
import json
import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from tests.helpers import make_settings, write_test_knowledge_manifest
from zion.ai_service import LOCAL_KNOWLEDGE_MODEL, AIService
from zion.db import ZionDB
from zion.knowledge import SUBJECT_GATED_SOURCES, KnowledgeBase
from zion.local_answers import (HIGH, INTENTS, MEDIUM, _compose, fold, local_answer, question_is_complex,
                                small_talk_reply)
from zion.response_guard import public_fallback_for, validate_public_response

ROOT = Path(__file__).resolve().parents[1]


class LocalAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(ROOT / 'knowledge')

    def test_real_base_loads_with_the_whitelist_source(self):
        self.assertEqual(self.kb.load_errors, [])
        self.assertIn('whitelist-bifrost.md', {chunk.source for chunk in self.kb.chunks})

    def test_every_intent_points_at_a_section_that_passes_the_guard(self):
        by_heading = {fold(chunk.heading): chunk for chunk in self.kb.chunks}
        for name, _, heading, focus in INTENTS:
            with self.subTest(intent=name):
                chunk = by_heading.get(fold(heading))
                self.assertIsNotNone(chunk, heading)
                text = _compose(chunk, english=False, focus=focus)
                self.assertTrue(text)
                context = f'[Contexto oficial: {chunk.heading}]\n{chunk.text}'
                self.assertTrue(validate_public_response(text, official_context=context).allowed, name)

    def test_community_questions_get_the_matching_section(self):
        cases = (
            ('como entro na whitelist?', 'Como entrar na whitelist'),
            ('quanto custa entrar na whitelist?', 'Quanto custa entrar na whitelist'),
            ('posso usar carteira evm na whitelist?', 'Qual carteira usar na whitelist'),
            ('já me inscrevi, e agora?', 'Já me inscrevi na whitelist: e agora?'),
            ('não recebi o email de confirmação', 'Não recebi o e-mail de confirmação da whitelist'),
            ('o link do telegram expirou', 'O link do Telegram da whitelist não funciona'),
            ('meu pedido no grupo foi recusado', 'Minha entrada no BIFRÖST foi recusada'),
            ('o que é o BIFRÖST?', 'O que é o BIFRÖST'),
            ('como recebo o convite do grupo?', 'Como entrar no BIFRÖST'),
            ('me passa o link do bifrost', 'Como entrar no BIFRÖST'),
            ('a whitelist garante vaga na venda?', 'A whitelist garante vaga na venda do Founder Pass?'),
            ('quando abre a venda do founder pass?', 'Quando abre a venda do Founder Pass'),
            ('quando lança?', 'Quando a Z-SWAP lança'),
            ('como apago minha inscrição?', 'Como apagar a minha inscrição na whitelist'),
            ('posso indicar amigos?', 'Posso indicar amigos para a whitelist?'),
            ('qual o site oficial da z-swap?', 'Canais oficiais'),
            ('a z-swap guarda meus fundos?', 'O que é a Z-SWAP?'),
            ('quais são os planos?', 'Planos da Z-SWAP'),
            ('o que é o Founder Pass?', 'Hird e Founder Pass'),
            ('o que é a Bancada?', 'Laboratório / Bancada'),
            ('como denunciar golpe?', 'Como denunciar uma mensagem? / How do I report a message?'),
        )
        for question, heading in cases:
            with self.subTest(question=question):
                answer = local_answer(self.kb, question)
                self.assertIsNotNone(answer)
                self.assertEqual(answer.confidence, HIGH)
                self.assertEqual(answer.headings, (heading,))

    def test_lists_fees_and_advice_use_the_host_owned_answers(self):
        networks = local_answer(self.kb, 'quais redes vocês suportam?')
        self.assertEqual((networks.source, networks.confidence), ('canonical', HIGH))
        self.assertIn('Solana', networks.text)
        fees = local_answer(self.kb, 'quais as taxas da z-swap?')
        self.assertEqual(fees.source, 'fees')
        self.assertIn('Free/Thrall 1,00%', fees.text)
        self.assertIn('Pilot/Einherjar', fees.text)
        for question in ('vale a pena comprar zetta?', 'o token vai subir?', 'devo vender agora?'):
            with self.subTest(question=question):
                advice = local_answer(self.kb, question)
                self.assertEqual(advice.source, 'refusal')
                self.assertEqual(advice.text, public_fallback_for('investment_advice'))

    def test_no_section_means_no_answer_not_a_guess(self):
        for question in ('qual a melhor estratégia de dca para iniciantes?', '???', ''):
            with self.subTest(question=question):
                self.assertIsNone(local_answer(self.kb, question))

    def test_a_token_question_gets_the_scope_reply_not_a_section(self):
        # The owner, 2026-12-20: the bot talks only about Z-SWAP and the
        # Early Access, never about a token (zion/local_answers.py).
        answer = local_answer(self.kb, 'vocês vão listar a zetta na binance?')
        self.assertEqual((answer.source, answer.confidence), ('scope:token', HIGH))
        self.assertIn('Sobre token, não falo por aqui', answer.text)

    def test_answers_drop_notes_written_for_zion_and_unwrap_lines(self):
        questions = ('o que é o Founder Pass?', 'quais são os planos?', 'quanto custa o plano pilot?',
                     'o que é a Bancada?', 'qual o site oficial da z-swap?', 'quando lança?')
        for question in questions:
            with self.subTest(question=question):
                text = local_answer(self.kb, question).text
                folded = fold(text)
                self.assertNotRegex(folded, r'\bzion (?:nao )?deve\b')
                self.assertNotIn('nao existe autorizacao', folded)
                self.assertNotIn('versao factual', folded)
                for line in text.split('\n'):
                    if line and not re.match(r'\s*(?:[-*]|\d+[.)])\s', line):
                        self.assertFalse(line.rstrip().endswith((' a', ' de', ' com', ' e')), line)
        founder = local_answer(self.kb, 'o que é o Founder Pass?').text
        self.assertIn('36 meses', founder)
        self.assertNotIn('Hird é o modelo', founder)
        self.assertNotIn('Não publicar', founder)
        for question in ('quais são os planos?', 'quanto custa o plano pilot?'):
            with self.subTest(question=question):
                text = local_answer(self.kb, question).text
                self.assertNotIn('não devem ser apresentados', text)
                self.assertNotIn('base do ZION', text)
                self.assertIn('ainda aparecem como futuros.', text)
                self.assertNotIn('futuros;', text)
        self.assertLessEqual(max(len(local_answer(self.kb, q).text) for q in questions), 1200)

    def test_bilingual_faq_answers_in_the_question_language(self):
        english = local_answer(self.kb, 'what is zion?')
        self.assertTrue(english.text.startswith('ZION is'), english.text)
        portuguese = local_answer(self.kb, 'quem é o ZION?')
        self.assertTrue(portuguese.text.startswith('ZION é'), portuguese.text)

    def test_reasoning_questions_are_hard_unless_a_section_was_written_for_them(self):
        self.assertTrue(question_is_complex('por que a taxa na solana é diferente da evm?'))
        self.assertTrue(question_is_complex('como a bancada se relaciona com os planos e o terminal pro?'))
        self.assertFalse(question_is_complex('quais são os planos?'))
        self.assertFalse(question_is_complex('por quê?'))
        # "Diferenças entre Pro, Trader e Pilot" was written for that comparison.
        self.assertEqual(local_answer(self.kb, 'qual a diferença entre o plano pro e o trader?').confidence, HIGH)
        # A broad section asked inside a relation question is only a partial answer.
        relation = local_answer(self.kb, 'como a bancada se relaciona com os planos e o terminal pro?')
        self.assertEqual(relation.confidence, MEDIUM)
        fees_why = local_answer(self.kb, 'por que a taxa na solana é diferente da evm e como isso afeta o plano trader?')
        self.assertEqual(fees_why.confidence, MEDIUM)

    def test_small_talk_is_answered_without_the_base(self):
        self.assertEqual(small_talk_reply('@zionbot obrigado!'), 'Por nada! Se precisar, estou por aqui.')
        self.assertEqual(small_talk_reply('zion, bom dia'), 'Bom dia! Como posso ajudar com a Z-SWAP?')
        self.assertIsNone(small_talk_reply('@zionbot'))
        self.assertIsNone(small_talk_reply('oi, como entro na whitelist?'))

    def test_whitelist_source_joins_a_search_only_when_the_subject_is_named(self):
        gate = SUBJECT_GATED_SOURCES['whitelist-bifrost.md']
        self.assertIn('whitelist', gate)
        for query in ('me passe IP servidor SSH firewall', 'n consigo conecta carteira',
                      'E pq eu deveria comprar o NFT do pass de fundador'):
            with self.subTest(query=query):
                sources = {chunk.source for chunk in self.kb.search(query, limit=12)}
                self.assertNotIn('whitelist-bifrost.md', sources)
        for query in ('como entrar na whitelist', 'não recebi o e-mail', 'whitelist e BIFROST'):
            with self.subTest(query=query):
                sources = {chunk.source for chunk in self.kb.search(query, limit=12)}
                self.assertIn('whitelist-bifrost.md', sources)

    def test_scored_search_keeps_search_order(self):
        for query in ('quais as taxas', 'como entrar na whitelist', 'redes suportadas'):
            with self.subTest(query=query):
                self.assertEqual([chunk for _, chunk in self.kb.scored_search(query, 5)],
                                 self.kb.search(query, 5))

    def test_the_official_address_is_swap_z_com(self):
        corpus = '\n'.join(path.read_text(encoding='utf-8') for path in (ROOT / 'knowledge').glob('*.md'))
        self.assertNotIn('swap-z.app', corpus)
        self.assertIn('swap-z.com', local_answer(self.kb, 'qual o site oficial?').text)

    def test_the_base_no_longer_names_mistral_as_the_community_provider(self):
        for name in ('community.md', 'zion-faq.md'):
            with self.subTest(file=name):
                self.assertNotIn('Mistral', (ROOT / 'knowledge' / name).read_text(encoding='utf-8'))


class LocalAnswerGuardTests(unittest.TestCase):
    def test_a_section_the_public_guard_rejects_is_never_read_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_test_knowledge_manifest(root, files=('official.md',))
            (root / 'official.md').write_text(
                '# Laboratório / Bancada\nA Bancada garante lucro de 20% ao mês para todo membro.\n',
                encoding='utf-8',
            )
            kb = KnowledgeBase(root)
            self.assertEqual(kb.load_errors, [])
            self.assertIsNone(local_answer(kb, 'o que é a Bancada?'))


class DisabledAIServiceAnswersFromTheBaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = replace(make_settings(Path(tmp.name)), ai_enabled=False)
        self.db = ZionDB(self.settings.db_path)
        self.db.initialize()
        self.addCleanup(self.db.close)
        self.ai = AIService(self.settings, self.db, KnowledgeBase(ROOT / 'knowledge'))
        self.assertFalse(self.ai.enabled)

    def ask(self, question):
        return asyncio.run(self.ai.answer(chat_id=1, user_id=2, question=question))

    def test_a_question_the_base_answers_gets_the_section_not_an_apology(self):
        answer = self.ask('quanto custa entrar na whitelist?')
        self.assertEqual(answer.model, LOCAL_KNOWLEDGE_MODEL)
        self.assertTrue(answer.text.startswith('Nada.'), answer.text)
        row = self.db._conn.execute(
            "SELECT model, success, metadata_json FROM ai_events WHERE purpose='support_answer'"
        ).fetchone()
        self.assertEqual((row['model'], row['success']), (LOCAL_KNOWLEDGE_MODEL, 1))
        metadata = json.loads(row['metadata_json'])
        self.assertIs(metadata['provider_called'], False)
        self.assertEqual(metadata['local_answer'], 'intent:whitelist_cost')
        self.assertEqual(self.db.ai_tokens_since(0), 0)

    def test_without_an_answer_it_says_so_instead_of_blaming_the_ai(self):
        answer = self.ask('qual a melhor estratégia de dca para iniciantes amanhã cedo?')
        self.assertNotIn('Ainda não consigo responder por IA', answer.text)
        self.assertNotEqual(answer.model, LOCAL_KNOWLEDGE_MODEL)
        self.assertEqual(self.db.ai_tokens_since(0), 0)

    def test_a_token_question_gets_the_scope_reply_before_any_section(self):
        answer = self.ask('vocês vão listar a zetta na binance amanhã cedo?')
        self.assertIn('Sobre token, não falo por aqui', answer.text)
        self.assertEqual(answer.model, 'zion-local')
        row = self.db._conn.execute(
            "SELECT metadata_json FROM ai_events WHERE purpose='support_answer'").fetchone()
        metadata = json.loads(row['metadata_json'])
        self.assertEqual(metadata['local_template'], 'token_scope')
        self.assertIs(metadata['provider_called'], False)
        self.assertEqual(self.db.ai_tokens_since(0), 0)


if __name__ == '__main__':
    unittest.main()
