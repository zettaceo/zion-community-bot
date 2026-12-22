"""Explicit completion boundary for offline evaluation and future runtime wiring.

No provider is activated by importing this module. Runtime continues to use its
current Mistral path until price, privacy and quality acceptance is complete.
No model may execute tools or choose moderation actions through this boundary.
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import httpx

from .secret_store import SecretStore, SecretStoreError


class ProviderError(RuntimeError):
    """A fixed error code only: never response bodies, headers or input text."""


@dataclass(frozen=True, slots=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cached_input_tokens: int = 0


class CompletionProvider(Protocol):
    @property
    def configured(self) -> bool: ...

    async def complete(self, messages: list[dict[str, str]], *, max_tokens: int) -> Completion: ...


class MistralCompletionProvider:
    """Uses the existing provider's pacing, fixed endpoint and protected store."""
    def __init__(self, client):
        self.client = client

    @property
    def configured(self) -> bool:
        return self.client.configured

    async def complete(self, messages: list[dict[str, str]], *, max_tokens: int) -> Completion:
        result = await self.client._chat(messages, max_tokens=max_tokens)
        return Completion(result.text, result.model, result.input_tokens,
                          result.output_tokens, result.latency_ms)


class KimiCompletionProvider:
    """Text-only, no tools, no hidden-reasoning export, no automatic retry.

    A timeout/5xx is an uncertain charge: callers must reserve before sending
    and retain that reservation on failure. Automatic fallback is not safe here.
    Numeric prices and live eligibility are deliberately not inferred.
    """
    CHAT_URL = 'https://api.moonshot.ai/v1/chat/completions'
    MODELS_URL = 'https://api.moonshot.ai/v1/models'
    MODELS = frozenset({'kimi-k2.6', 'kimi-k3'})
    RESPONSE_LIMIT = 1024 * 1024

    def __init__(self, store: SecretStore, *, model: str,
                 transport: httpx.AsyncBaseTransport | None = None):
        if model not in self.MODELS:
            raise ValueError('unreviewed Kimi model')
        self.store = store
        self.model = model
        self._transport = transport

    @property
    def configured(self) -> bool:
        return self.store.status() == SecretStore.PRIVATE

    def _client(self) -> httpx.AsyncClient:
        # Keep historical protocol fixtures runnable via explicit MockTransport.
        # Provisioning and evaluation commands can no longer contact Moonshot.
        if not isinstance(self._transport, httpx.MockTransport):
            raise ProviderError('provider_retired')
        return httpx.AsyncClient(timeout=httpx.Timeout(45.0), follow_redirects=False,
                                 trust_env=False, transport=self._transport)

    @staticmethod
    def _status(status: int) -> None:
        if status == 200:
            return
        if status in (401, 403):
            raise ProviderError('credential_rejected')
        if status == 429:
            raise ProviderError('rate_limited')
        if 300 <= status < 400:
            raise ProviderError('redirect_rejected')
        raise ProviderError('provider_unavailable')

    async def validate_candidate(self, candidate: str) -> None:
        try:
            candidate = SecretStore.normalize_candidate(candidate)
            async with self._client() as client:
                async with client.stream('GET', self.MODELS_URL,
                                         headers={'Authorization': 'Bearer ' + candidate}) as response:
                    self._status(response.status_code)
        except (httpx.HTTPError, SecretStoreError):
            raise ProviderError('credential_validation_unavailable') from None

    async def complete(self, messages: list[dict[str, str]], *, max_tokens: int) -> Completion:
        if type(max_tokens) is not int or not 1 <= max_tokens <= 4096:
            raise ValueError('invalid completion limit')
        if not 1 <= len(messages) <= 16 or any(
            set(m) != {'role', 'content'} or m['role'] not in {'system', 'user', 'assistant'}
            or not isinstance(m['content'], str) for m in messages
        ):
            raise ValueError('invalid completion messages')
        if sum(len(m['content'].encode('utf-8')) for m in messages) > 48000:
            raise ValueError('completion input exceeds bound')
        try:
            credential = self.store.read()
            if not credential:
                raise ProviderError('credential_missing')
        except SecretStoreError:
            raise ProviderError('credential_unsafe') from None
        payload = {'model': self.model, 'messages': messages, 'max_tokens': max_tokens,
                   'stream': False}
        if self.model == 'kimi-k2.6':
            payload['thinking'] = {'type': 'disabled'}
        else:
            payload['reasoning_effort'] = 'low'
        started = time.monotonic()
        try:
            async with self._client() as client:
                async with client.stream('POST', self.CHAT_URL, json=payload,
                                         headers={'Authorization': 'Bearer ' + credential}) as response:
                    self._status(response.status_code)
                    body = bytearray()
                    async for part in response.aiter_bytes():
                        body.extend(part)
                        if len(body) > self.RESPONSE_LIMIT:
                            raise ProviderError('response_too_large')
            data = json.loads(body)
            choices = data['choices']
            if len(choices) != 1 or choices[0].get('finish_reason') != 'stop':
                raise ProviderError('incomplete_response')
            message = choices[0]['message']
            if message.get('tool_calls') or message.get('function_call'):
                raise ProviderError('tool_call_rejected')
            text = message['content']
            usage = data['usage']
            prompt, completion = usage['prompt_tokens'], usage['completion_tokens']
            cached = usage.get('prompt_tokens_details', {}).get('cached_tokens',
                               usage.get('cached_tokens', 0))
            if any(type(n) is not int or n < 0 for n in (prompt, completion, cached)):
                raise ProviderError('invalid_usage')
            if cached > prompt or completion > max_tokens or prompt > 60000:
                raise ProviderError('invalid_usage')
            if not isinstance(text, str) or not text.strip() or len(text) > 32000:
                raise ProviderError('invalid_content')
            if data.get('model') != self.model:
                raise ProviderError('model_mismatch')
            return Completion(text, self.model, prompt, completion,
                              int((time.monotonic() - started) * 1000), cached)
        except (httpx.HTTPError, UnicodeError, ValueError, KeyError, TypeError, IndexError):
            raise ProviderError('invalid_or_unavailable_response') from None


class XaiCompletionProvider:
    """xAI (Grok) on the OpenAI-compatible endpoint: text only, no tools, no retry.

    Same boundary as the Kimi adapter: a timeout/5xx is an uncertain charge,
    callers reserve before sending and retain that reservation on failure.
    `reasoning_effort` is always 'none': `max_completion_tokens` caps only the
    visible output (docs.grok.com, chat completions reference), so hidden
    reasoning would escape the reservation bound and poison the ledger.
    Reported reasoning tokens are still billed and counted as output.
    """
    CHAT_URL = 'https://api.x.ai/v1/chat/completions'
    RESPONSES_URL = 'https://api.x.ai/v1/responses'
    MODELS_URL = 'https://api.x.ai/v1/models'
    CALLER_URL = 'https://api.x.ai/v1/me'
    MODELS = frozenset({'grok-4.3'})
    RESPONSE_LIMIT = 1024 * 1024

    def __init__(self, store: SecretStore, *, model: str,
                 transport: httpx.AsyncBaseTransport | None = None,
                 zdr_team_id: str | None = None,
                 zdr_failure: Callable[[], None] | None = None):
        if model not in self.MODELS:
            raise ValueError('unreviewed xAI model')
        self.store = store
        self.model = model
        # The served id may carry a dated snapshot suffix of the SAME model;
        # any other family or version is a mismatch.
        self._served = re.compile(re.escape(model) + r'(?:-latest|-[0-9]{4,8})?')
        self._transport = transport
        self._zdr_team_id = zdr_team_id
        self._zdr_failure = zdr_failure
        self._zdr_latched = False

    def _check_zdr(self, response: httpx.Response, *, notice_version: str) -> str:
        request_id = response.headers.get('x-request-id', '')
        if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,128}', request_id):
            request_id = '-'
        if response.headers.get('x-zero-data-retention') != 'true':
            logging.getLogger('zion.xai').warning(
                'request_id=%s model=%s input_tokens=0 output_tokens=0 notice=%s zdr=false',
                request_id, self.model, notice_version,
            )
            self._open_zdr_circuit()
            raise ProviderError('zdr_unconfirmed')
        return request_id

    def _open_zdr_circuit(self) -> None:
        self._zdr_latched = True
        if self._zdr_failure:
            self._zdr_failure()

    async def _check_key_boundary(
        self, client: httpx.AsyncClient, headers: dict[str, str], *, notice_version: str,
    ) -> None:
        async with client.stream('GET', self.CALLER_URL, headers=headers) as response:
            self._check_zdr(response, notice_version=notice_version)
            self._status(response.status_code)
            body = bytearray()
            async for part in response.aiter_bytes():
                body.extend(part)
                if len(body) > 16_384:
                    raise ProviderError('key_status_invalid')
        status = json.loads(body)
        key = status.get('api_key')
        if (status.get('team_id') != self._zdr_team_id or status.get('zdr_status') != 'zdr'
                or status.get('team_blocked') is not False or not isinstance(key, dict)
                or key.get('blocked') is not False or key.get('disabled') is not False):
            self._open_zdr_circuit()
            raise ProviderError('key_status_invalid')

    @staticmethod
    def _stateless_result(data: dict) -> tuple[str, int, int, int]:
        if (data.get('status') != 'completed' or data.get('store') is not False
                or data.get('previous_response_id') is not None or data.get('error')):
            raise ProviderError('incomplete_response')
        output = data['output']
        if not isinstance(output, list) or not 1 <= len(output) <= 2:
            raise ProviderError('invalid_response_items')
        parts = []
        for item in output:
            if item.get('type') == 'reasoning':
                continue
            if item.get('type') != 'message' or item.get('role') != 'assistant':
                raise ProviderError('tool_call_rejected')
            for part in item['content']:
                if part.get('type') != 'output_text' or part.get('annotations'):
                    raise ProviderError('invalid_output_part')
                parts.append(part['text'])
        usage = data['usage']
        prompt, completion = usage['input_tokens'], usage['output_tokens']
        cached = (usage.get('input_tokens_details') or {}).get('cached_tokens', 0)
        if usage.get('num_server_side_tools_used', 0) != 0:
            raise ProviderError('tool_call_rejected')
        return '\n'.join(parts), prompt, completion, cached

    @property
    def configured(self) -> bool:
        return self.store.status() == SecretStore.PRIVATE

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=httpx.Timeout(45.0), follow_redirects=False,
                                 trust_env=False, transport=self._transport)

    _status = staticmethod(KimiCompletionProvider._status)

    async def validate_candidate(self, candidate: str) -> None:
        try:
            candidate = SecretStore.normalize_candidate(candidate)
            async with self._client() as client:
                async with client.stream('GET', self.MODELS_URL,
                                         headers={'Authorization': 'Bearer ' + candidate}) as response:
                    self._status(response.status_code)
        except (httpx.HTTPError, SecretStoreError):
            raise ProviderError('credential_validation_unavailable') from None

    async def complete(self, messages: list[dict[str, str]], *, max_tokens: int,
                       authorized: Callable[[], bool] | None = None,
                       notice_version: str = '') -> Completion:
        if self._zdr_team_id and (
            self._zdr_latched or authorized is None or not notice_version or not authorized()
        ):
            raise ProviderError('zdr_or_consent_blocked')
        if type(max_tokens) is not int or not 1 <= max_tokens <= 4096:
            raise ValueError('invalid completion limit')
        if not 1 <= len(messages) <= 16 or any(
            set(m) != {'role', 'content'} or m['role'] not in {'system', 'user', 'assistant'}
            or not isinstance(m['content'], str) for m in messages
        ):
            raise ValueError('invalid completion messages')
        if sum(len(m['content'].encode('utf-8')) for m in messages) > 48000:
            raise ValueError('completion input exceeds bound')
        # Every caller reserves exactly this many input tokens plus max_tokens
        # (AIService: serialized bytes + 256 + output bound). Usage above it
        # would poison both ledgers and stop ALL AI, so it is refused here and
        # the caller keeps the reservation as an uncertain charge instead.
        input_bound = len(json.dumps(messages, ensure_ascii=False).encode('utf-8')) + 256
        try:
            credential = self.store.read()
            if not credential:
                raise ProviderError('credential_missing')
        except SecretStoreError:
            raise ProviderError('credential_unsafe') from None
        payload = {'model': self.model, 'messages': messages,
                   'max_completion_tokens': max_tokens, 'reasoning_effort': 'none',
                   'stream': False}
        if self._zdr_team_id:
            # The legacy ChatRequest schema does not define `store`.
            payload = {
                'model': self.model,
                'input': [
                    {'role': message['role'], 'content': [{'type': 'input_text', 'text': message['content']}]}
                    for message in messages
                ],
                'max_output_tokens': max_tokens,
                'reasoning': {'effort': 'none'},
                'stream': False,
                'store': False,
            }
        url = self.RESPONSES_URL if self._zdr_team_id else self.CHAT_URL
        headers = {'Authorization': 'Bearer ' + credential}
        request_id = '-'
        started = time.monotonic()
        try:
            async with self._client() as client:
                if self._zdr_team_id:
                    if self._zdr_latched or authorized is None or not authorized():
                        raise ProviderError('zdr_or_consent_blocked')
                    await self._check_key_boundary(client, headers, notice_version=notice_version)
                    if self._zdr_latched or authorized is None or not authorized():
                        raise ProviderError('zdr_or_consent_blocked')
                async with client.stream('POST', url, json=payload,
                                         headers=headers) as response:
                    if self._zdr_team_id:
                        request_id = self._check_zdr(response, notice_version=notice_version)
                    self._status(response.status_code)
                    body = bytearray()
                    async for part in response.aiter_bytes():
                        body.extend(part)
                        if len(body) > self.RESPONSE_LIMIT:
                            raise ProviderError('response_too_large')
            data = json.loads(body)
            if self._zdr_team_id:
                if data.get('store') is not False:
                    self._open_zdr_circuit()
                    raise ProviderError('response_storage_unconfirmed')
                text, prompt, completion, cached = self._stateless_result(data)
                # Responses already includes reasoning in output_tokens.
                reasoning = 0
            else:
                choices = data['choices']
                if len(choices) != 1 or choices[0].get('finish_reason') != 'stop':
                    raise ProviderError('incomplete_response')
                message = choices[0]['message']
                if message.get('tool_calls') or message.get('function_call'):
                    raise ProviderError('tool_call_rejected')
                text = message['content']
                usage = data['usage']
                prompt, completion = usage['prompt_tokens'], usage['completion_tokens']
                cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0)
                reasoning = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens', 0)
            if any(type(n) is not int or n < 0 for n in (prompt, completion, cached, reasoning)):
                raise ProviderError('invalid_usage')
            if cached > prompt or completion > max_tokens or prompt > 60000:
                raise ProviderError('invalid_usage')
            if prompt > input_bound or completion + reasoning > max_tokens:
                raise ProviderError('usage_exceeds_reservation')
            if not isinstance(text, str) or not text.strip() or len(text) > 32000:
                raise ProviderError('invalid_content')
            served = data.get('model')
            if not isinstance(served, str) or not self._served.fullmatch(served):
                raise ProviderError('model_mismatch')
            if self._zdr_team_id:
                logging.getLogger('zion.xai').info(
                    'request_id=%s model=%s input_tokens=%s output_tokens=%s notice=%s zdr=true',
                    request_id, self.model, prompt, completion + reasoning, notice_version,
                )
            # Reasoning is billed even when 'none' was requested; it is output.
            return Completion(text, self.model, prompt, completion + reasoning,
                              int((time.monotonic() - started) * 1000), cached)
        except (httpx.HTTPError, UnicodeError, ValueError, KeyError, TypeError, IndexError,
                AttributeError):
            raise ProviderError('invalid_or_unavailable_response') from None


class MistralEuCompletionProvider:
    """Mistral on the EU regional endpoint, for the community consultation only.

    docs.mistral.ai/inference/regional-inference (read 2026-12-21): the global
    api.mistral.ai makes no commitment about where inference runs, while
    api.eu.mistral.ai runs in data centres in EU and EFTA countries. Only the
    EU endpoint is ever called here, with one reviewed model, text only: no
    tools, no retry, no streaming, a bounded request and response.

    Mistral offers no per-request proof of Zero Data Retention (no header, no
    status call): ZDR is an account setting. The owner's dated confirmation of
    that setting and of training off is the gate (`enabled`, normally
    escalation.mistral_community_status() == 'active'), checked right before
    the request together with the member's consent (`authorized`).
    """
    CHAT_URL = 'https://api.eu.mistral.ai/v1/chat/completions'
    MODELS = frozenset({'mistral-small-2603'})
    # Names the API may report for the same model (docs.mistral.ai/models/
    # mistral-small-4-0-26-03); never a "-latest" alias, which can move.
    SERVED = {'mistral-small-2603': frozenset({'mistral-small-2603', 'mistral-small-4-0-26-03'})}
    RESPONSE_LIMIT = 1024 * 1024

    def __init__(self, store: SecretStore, *, model: str,
                 enabled: Callable[[], bool],
                 transport: httpx.AsyncBaseTransport | None = None):
        if model not in self.MODELS:
            raise ValueError('unreviewed Mistral model')
        self.store = store
        self.model = model
        self._enabled = enabled
        self._transport = transport

    @property
    def configured(self) -> bool:
        return self.store.status() == SecretStore.PRIVATE

    def ready(self) -> bool:
        try:
            return bool(self._enabled()) and self.configured
        except Exception:
            return False

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=httpx.Timeout(30.0), follow_redirects=False,
                                 trust_env=False, transport=self._transport)

    _status = staticmethod(KimiCompletionProvider._status)

    @staticmethod
    def _text(content) -> str:
        if isinstance(content, str):
            return content
        if not isinstance(content, list):
            raise ProviderError('invalid_content')
        parts = []
        for part in content:
            if not isinstance(part, dict) or part.get('type') != 'text' or not isinstance(part.get('text'), str):
                raise ProviderError('invalid_output_part')
            parts.append(part['text'])
        return ''.join(parts)

    async def complete(self, messages: list[dict[str, str]], *, max_tokens: int,
                       authorized: Callable[[], bool] | None = None,
                       notice_version: str = '') -> Completion:
        if authorized is None or not notice_version or not authorized():
            raise ProviderError('zdr_or_consent_blocked')
        if not self.ready():
            raise ProviderError('zdr_unconfirmed')
        if type(max_tokens) is not int or not 1 <= max_tokens <= 4096:
            raise ValueError('invalid completion limit')
        if not 1 <= len(messages) <= 16 or any(
            set(m) != {'role', 'content'} or m['role'] not in {'system', 'user', 'assistant'}
            or not isinstance(m['content'], str) for m in messages
        ):
            raise ValueError('invalid completion messages')
        if sum(len(m['content'].encode('utf-8')) for m in messages) > 48000:
            raise ValueError('completion input exceeds bound')
        # The caller reserves the serialized bytes + 256 + max_tokens; usage
        # above that bound is refused (see XaiCompletionProvider.complete).
        input_bound = len(json.dumps(messages, ensure_ascii=False).encode('utf-8')) + 256
        try:
            credential = self.store.read()
            if not credential:
                raise ProviderError('credential_missing')
        except SecretStoreError:
            raise ProviderError('credential_unsafe') from None
        payload = {'model': self.model, 'messages': messages, 'max_tokens': max_tokens,
                   'temperature': 0.1, 'stream': False}
        headers = {'Authorization': 'Bearer ' + credential}
        started = time.monotonic()
        try:
            async with self._client() as client:
                # Consent or the confirmation may have ended while connecting.
                if not authorized() or not self.ready():
                    raise ProviderError('zdr_or_consent_blocked')
                async with client.stream('POST', self.CHAT_URL, json=payload,
                                         headers=headers) as response:
                    self._status(response.status_code)
                    body = bytearray()
                    async for part in response.aiter_bytes():
                        body.extend(part)
                        if len(body) > self.RESPONSE_LIMIT:
                            raise ProviderError('response_too_large')
            data = json.loads(body)
            choices = data['choices']
            if not isinstance(choices, list) or len(choices) != 1 or choices[0].get('finish_reason') != 'stop':
                raise ProviderError('incomplete_response')
            message = choices[0]['message']
            if message.get('tool_calls') or message.get('function_call'):
                raise ProviderError('tool_call_rejected')
            text = self._text(message.get('content'))
            usage = data['usage']
            prompt, completion = usage['prompt_tokens'], usage['completion_tokens']
            if any(type(n) is not int or n < 0 for n in (prompt, completion)):
                raise ProviderError('invalid_usage')
            if prompt > input_bound or completion > max_tokens:
                raise ProviderError('usage_exceeds_reservation')
            if not text.strip() or len(text) > 32000:
                raise ProviderError('invalid_content')
            if data.get('model') not in self.SERVED[self.model]:
                raise ProviderError('model_mismatch')
            request_id = data.get('id')
            if not isinstance(request_id, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,128}', request_id):
                request_id = '-'
            logging.getLogger('zion.mistral_eu').info(
                'request_id=%s model=%s input_tokens=%s output_tokens=%s notice=%s zdr=account_confirmed',
                request_id, self.model, prompt, completion, notice_version,
            )
            return Completion(text, self.model, prompt, completion,
                              int((time.monotonic() - started) * 1000))
        except (httpx.HTTPError, UnicodeError, ValueError, KeyError, TypeError, IndexError,
                AttributeError):
            raise ProviderError('invalid_or_unavailable_response') from None
