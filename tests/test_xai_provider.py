"""xAI (grok-4.3) adapter: official endpoint, strict parsing, ledger-safe usage."""
from __future__ import annotations

import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from zion.provider_secrets import ProviderSecretStore
from zion.providers import ProviderError, XaiCompletionProvider


class XaiTransportTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ProviderSecretStore(Path(self.temp.name) / 'secrets').for_provider('xai')
        self.candidate = 'xai-' + secrets.token_urlsafe(48)
        self.store.write_atomic(self.candidate)

    def response(self):
        return {'model': 'grok-4.3', 'choices': [{'finish_reason': 'stop', 'message': {
            'role': 'assistant', 'content': 'Resposta pública.',
            'reasoning_content': 'NEVER_RETURN_REASONING'}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5,
                      'prompt_tokens_details': {'cached_tokens': 3},
                      'completion_tokens_details': {'reasoning_tokens': 2}}}

    def client(self, handler):
        return XaiCompletionProvider(self.store, model='grok-4.3',
                                     transport=httpx.MockTransport(handler))

    async def test_official_endpoint_parameters_and_reasoning_not_returned(self):
        calls = []
        async def respond(request):
            calls.append(request)
            return httpx.Response(200, json=self.response())
        client = self.client(respond)
        result = await client.complete([{'role': 'user', 'content': 'Pergunta sintética'}], max_tokens=128)
        self.assertEqual(str(calls[0].url), 'https://api.x.ai/v1/chat/completions')
        self.assertEqual(calls[0].headers['authorization'], 'Bearer ' + self.candidate)
        data = json.loads(calls[0].content)
        self.assertEqual(data['model'], 'grok-4.3')
        self.assertEqual(data['max_completion_tokens'], 128)
        # Hidden reasoning is not capped by max_completion_tokens: always off.
        self.assertEqual(data['reasoning_effort'], 'none')
        self.assertIs(data['stream'], False)
        for absent in ('max_tokens', 'temperature', 'tools', 'tool_choice', 'search_parameters'):
            self.assertNotIn(absent, data)
        self.assertNotIn('NEVER_RETURN_REASONING', repr(result))
        self.assertNotIn(self.candidate, repr(result))
        self.assertEqual((result.input_tokens, result.cached_input_tokens), (10, 3))
        # Reasoning tokens are billed as output even when 'none' was requested.
        self.assertEqual(result.output_tokens, 7)
        self.assertEqual(result.model, 'grok-4.3')
        self.assertEqual(len(calls), 1)

    async def test_served_id_must_be_the_same_model_or_its_dated_snapshot(self):
        for served, accepted in (('grok-4.3', True), ('grok-4.3-latest', True),
                                 ('grok-4.3-20261201', True), ('grok-4.3-mini', False),
                                 ('grok-4.31', False), ('grok-4.7', False), ('', False)):
            with self.subTest(served=served):
                data = self.response(); data['model'] = served
                client = self.client(lambda request: httpx.Response(200, json=data))
                if accepted:
                    result = await client.complete([{'role': 'user', 'content': 'x'}], max_tokens=64)
                    self.assertEqual(result.model, 'grok-4.3')
                else:
                    with self.assertRaises(ProviderError):
                        await client.complete([{'role': 'user', 'content': 'x'}], max_tokens=64)

    async def test_http_failures_never_echo_provider_body_or_retry(self):
        for code in (302, 400, 401, 403, 429, 500, 503):
            with self.subTest(code=code):
                calls = []
                async def respond(request):
                    calls.append(request)
                    return httpx.Response(code, text=self.candidate,
                                          headers={'Location': 'https://attacker.invalid'})
                with self.assertRaises(ProviderError) as error:
                    await self.client(respond).complete([{'role': 'user', 'content': 'synthetic'}],
                                                        max_tokens=20)
                self.assertNotIn(self.candidate, str(error.exception))
                self.assertEqual(len(calls), 1)

    async def test_rejects_malformed_or_unsafe_responses(self):
        faults = ('usage', 'tool', 'function', 'truncated', 'model', 'negative', 'boolean',
                  'over_limit', 'cached_over_prompt', 'empty', 'two_choices', 'reasoning_type')
        for fault in faults:
            with self.subTest(fault=fault):
                data = self.response()
                message, usage = data['choices'][0]['message'], data['usage']
                if fault == 'usage': del data['usage']
                if fault == 'tool': message['tool_calls'] = [{'name': 'delete'}]
                if fault == 'function': message['function_call'] = {'name': 'delete'}
                if fault == 'truncated': data['choices'][0]['finish_reason'] = 'length'
                if fault == 'model': data['model'] = 'unreviewed'
                if fault == 'negative': usage['prompt_tokens'] = -1
                if fault == 'boolean': usage['prompt_tokens'] = True
                if fault == 'over_limit': usage['completion_tokens'] = 129
                if fault == 'cached_over_prompt': usage['prompt_tokens_details']['cached_tokens'] = 11
                if fault == 'empty': message['content'] = '   '
                if fault == 'two_choices': data['choices'].append(data['choices'][0])
                if fault == 'reasoning_type': usage['completion_tokens_details']['reasoning_tokens'] = '2'
                client = self.client(lambda request: httpx.Response(200, json=data))
                with self.assertRaises(ProviderError):
                    await client.complete([{'role': 'user', 'content': 'synthetic'}], max_tokens=128)

    async def test_usage_above_the_callers_reservation_is_refused(self):
        messages = [{'role': 'user', 'content': 'synthetic'}]
        bound = len(json.dumps(messages, ensure_ascii=False).encode('utf-8')) + 256
        for case in ('prompt', 'reasoning'):
            with self.subTest(case=case):
                data = self.response()
                if case == 'prompt':
                    # e.g. a provider-side prompt the reservation never priced
                    data['usage']['prompt_tokens'] = bound + 1
                else:
                    data['usage']['completion_tokens'] = 100
                    data['usage']['completion_tokens_details']['reasoning_tokens'] = 29
                client = self.client(lambda request: httpx.Response(200, json=data))
                with self.assertRaises(ProviderError) as error:
                    await client.complete(messages, max_tokens=128)
                self.assertEqual(str(error.exception), 'usage_exceeds_reservation')
        data = self.response()
        data['usage']['prompt_tokens'] = bound
        data['usage']['completion_tokens'] = 100
        data['usage']['completion_tokens_details']['reasoning_tokens'] = 28
        result = await self.client(lambda request: httpx.Response(200, json=data)).complete(
            messages, max_tokens=128)
        self.assertEqual((result.input_tokens, result.output_tokens), (bound, 128))

    async def test_missing_usage_details_mean_zero(self):
        data = self.response()
        del data['usage']['prompt_tokens_details'], data['usage']['completion_tokens_details']
        result = await self.client(lambda request: httpx.Response(200, json=data)).complete(
            [{'role': 'user', 'content': 'x'}], max_tokens=64)
        self.assertEqual((result.cached_input_tokens, result.output_tokens), (0, 5))

    async def test_bad_input_does_not_send_or_read_secret(self):
        client = self.client(lambda request: self.fail('network attempted'))
        with patch.object(self.store, 'read', side_effect=AssertionError('credential read')):
            for messages, limit in (([{'role': 'tool', 'content': 'x'}], 128),
                                    ([{'role': 'user', 'content': 'x' * 48001}], 128),
                                    ([{'role': 'user', 'content': 'x'}], 0),
                                    ([{'role': 'user', 'content': 'x'}], 4097),
                                    ([{'role': 'user', 'content': 'x', 'name': 'y'}], 128),
                                    ([], 128)):
                with self.assertRaises(ValueError):
                    await client.complete(messages, max_tokens=limit)

    async def test_timeout_and_oversized_response_are_sanitized(self):
        async def timeout(request):
            raise httpx.ReadTimeout(self.candidate)
        for handler in (timeout, lambda request: httpx.Response(200, content=b'x' * (1024 * 1024 + 1)),
                        lambda request: httpx.Response(200, content=b'not json')):
            with self.assertRaises(ProviderError) as error:
                await self.client(handler).complete([{'role': 'user', 'content': 'synthetic'}],
                                                    max_tokens=128)
            self.assertNotIn(self.candidate, str(error.exception))

    async def test_candidate_validation_lists_models_and_never_echoes_the_key(self):
        calls = []
        async def respond(request):
            calls.append(request)
            return httpx.Response(200, json={'data': [{'id': 'grok-4.3'}]})
        await self.client(respond).validate_candidate(self.candidate)
        self.assertEqual((calls[0].method, str(calls[0].url)), ('GET', 'https://api.x.ai/v1/models'))
        self.assertEqual(calls[0].headers['authorization'], 'Bearer ' + self.candidate)
        for code, expected in ((401, 'credential_rejected'), (403, 'credential_rejected'),
                               (429, 'rate_limited'), (500, 'provider_unavailable')):
            with self.subTest(code=code):
                client = self.client(lambda request: httpx.Response(code, text=self.candidate))
                with self.assertRaises(ProviderError) as error:
                    await client.validate_candidate(self.candidate)
                self.assertEqual(str(error.exception), expected)
        async def down(request):
            raise httpx.ConnectError(self.candidate)
        with self.assertRaises(ProviderError) as error:
            await self.client(down).validate_candidate(self.candidate)
        self.assertEqual(str(error.exception), 'credential_validation_unavailable')
        with self.assertRaises(ProviderError):
            await self.client(respond).validate_candidate('short')

    def test_only_the_reviewed_model_and_a_private_store(self):
        with self.assertRaises(ValueError):
            XaiCompletionProvider(self.store, model='grok-4.7')
        self.assertTrue(XaiCompletionProvider(self.store, model='grok-4.3').configured)
        self.store.path.chmod(0o644)
        self.assertFalse(XaiCompletionProvider(self.store, model='grok-4.3').configured)


if __name__ == '__main__':
    unittest.main()
