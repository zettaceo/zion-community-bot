from __future__ import annotations

import hashlib
import logging
import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from pathlib import Path

from zion.agents import AgentId


logger = logging.getLogger("zion.knowledge")

MAX_KNOWLEDGE_FILE_BYTES = 256 * 1024
MIN_RETRIEVAL_SCORE = 0.25
KNOWLEDGE_MANIFEST = "MANIFEST.md"
MANIFEST_JSON_RE = re.compile(
    r"```json\s*(.*?)\s*```",
    re.IGNORECASE | re.DOTALL,
)


WORD_REGEX = re.compile(r"[A-Za-zÀ-ÿ0-9_'-]{2,}")

# The reviewed sections in the other languages (2026-12-20). The loader reads
# only the top level of the knowledge directory, so knowledge/i18n never
# enters a model context: only the free answers (zion/local_answers.py) read
# it. Each entry names the original section and a fingerprint of the original
# text; an entry whose original changed is refused and recorded in
# load_errors, which stops a release until the translation is redone.
TRANSLATION_DIR = "i18n"
TRANSLATION_LANGUAGES = ("pt", "en", "es", "zh")
# The languages each source is written in; the rest of the base is
# Portuguese. zion-faq.md carries a Portuguese and an English paragraph in
# each section, so it needs a translation only into Spanish and Chinese.
SOURCE_LANGUAGES: dict[str, tuple[str, ...]] = {
    "community.md": ("en",),
    "product.md": ("en",),
    "zion-faq.md": ("pt", "en"),
}
TRANSLATION_HEADING = re.compile(
    r"^#\s+(?P<source>[a-z0-9][a-z0-9._-]*\.md)\s+\|\s+(?P<original>[^|]+?)\s+\|\s+"
    r"(?P<fingerprint>[0-9a-f]{12})\s+\|\s+(?P<heading>[^|]+?)\s*$"
)
# Sections written as instructions to ZION, not as answers for members. They
# get no translation: in another language they are simply not read out.
GUIDANCE_SECTIONS = frozenset({
    ("product.md", "Product Knowledge Policy"),
    ("product.md", "Financial Safety"),
    ("zion-faq.md", "Respostas sobre produto / Product answers"),
    ("zswap-features.md", "Z-SWAP — Guia Público de Recursos"),
    ("zswap-features.md", "Limites das respostas"),
    ("zswap-safety-boundary.md", "Z-SWAP — Limite Público de Segurança e Confidencialidade"),
    ("zswap-safety-boundary.md", "Pode explicar publicamente"),
    ("zswap-safety-boundary.md", "Não pode revelar detalhes internos"),
    ("zswap-safety-boundary.md", "Como responder a pedido interno"),
    ("zswap-safety-boundary.md", "Privacidade e dados"),
    ("zswap-safety-boundary.md", "Engenharia social"),
    ("zswap-safety-boundary.md", "Informação histórica ou conflitante"),
    ("zswap-status.md", "Z-SWAP — Estado Público do Produto"),
    ("zswap-status.md", "Fonte de verdade para disponibilidade"),
    ("zswap-status.md", "Mudanças após o snapshot"),
})


def section_fingerprint(text: str) -> str:
    """The first 12 hex digits of the sha256 of a section body."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _translation_entries(text: str) -> list[tuple[str, str]]:
    """(heading line, body) pairs of a translation file; the preamble is a note."""
    entries: list[tuple[str, str]] = []
    heading: str | None = None
    buffer: list[str] = []
    for line in text.splitlines():
        if line.startswith("#"):
            if heading is not None:
                entries.append((heading, "\n".join(buffer).strip()))
            heading, buffer = line, []
        elif heading is not None:
            buffer.append(line)
    if heading is not None:
        entries.append((heading, "\n".join(buffer).strip()))
    return entries

STOPWORDS = {
    "a", "as", "ao", "aos", "com", "como", "da", "das", "de", "do",
    "dos", "e", "em", "esta", "este", "eu", "isso", "isto", "na", "nas",
    "no", "nos", "o", "os", "ou", "para", "por", "que", "qual", "quais",
    "se", "sem", "ser", "sobre", "um", "uma",
    # Chat fillers: "então manda aí as rotas" ranked "ZION AI" first.
    "entao", "manda", "mande", "ai", "pq", "vc", "tipo", "ne",
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "what", "when", "where", "which", "who", "why", "with",
}


# Curated product vocabulary keeps short, natural questions useful without
# relying on model memory.  Groups are intentionally small and auditable: if a
# member says "plano profissional", retrieval must reach the same approved
# facts as "plano Pro", while unrelated words are left untouched.
TOKEN_ALIASES = (
    frozenset({"founder", "fundador", "fundadores", "founders"}),
    frozenset({"parceria", "parcerias", "parceiro", "parceiros", "partnership", "comercial"}),
    frozenset({"concorrente", "concorrentes", "concorrencia", "consolidada", "consolidadas"}),
    frozenset({"plano", "planos", "tier", "tiers", "nivel", "niveis"}),
    frozenset({
        "beneficio", "beneficios", "vantagem", "vantagens", "recurso",
        "recursos", "inclui", "incluso",
    }),
    frozenset({"free", "gratis", "gratuito", "thrall"}),
    frozenset({"pro", "profissional", "drengr", "freyr"}),
    frozenset({"trader", "berserkr", "thor"}),
    frozenset({"pilot", "piloto", "einherjar", "odin"}),
    frozenset({"assinatura", "mensal", "recorrente", "hird"}),
    frozenset({"passe", "pass", "nft", "panteao"}),
    frozenset({"taxa", "taxas", "fee", "fees", "cobrar", "cobra",
               "cobram", "cobranca", "cobrancas"}),
    frozenset({"analise", "analises", "cota", "cotas", "limite", "limites"}),
    frozenset({"preco", "precos", "valor", "valores", "custo", "custos"}),
    frozenset({"comparar", "comparacao", "diferenca", "diferencas"}),
    frozenset({"rede", "redes", "network", "networks", "chain", "chains",
               "blockchain", "blockchains"}),
    frozenset({"ordem", "ordens", "order", "orders"}),
    frozenset({"cex", "corretora", "corretoras", "exchange", "exchanges"}),
)

TIER_ALIASES = {
    "free": frozenset({"free", "gratis", "gratuito", "thrall"}),
    "pro": frozenset({"pro", "profissional", "drengr", "freyr"}),
    "trader": frozenset({"trader", "berserkr", "thor"}),
    "pilot": frozenset({"pilot", "piloto", "einherjar", "odin"}),
}

TOPIC_ALIASES = (
    frozenset({
        "rede", "redes", "network", "networks", "chain", "chains",
        "blockchain", "blockchains",
    }),
    frozenset({
        "cex", "corretora", "corretoras", "exchange", "exchanges",
    }),
    frozenset({
        "terminal", "indicador", "indicadores", "ema", "rsi", "macd",
        "vwap", "bollinger", "stochastic", "obv", "timeframe",
    }),
    frozenset({
        "ordem", "ordens", "market", "limit", "stop", "oco",
    }),
    frozenset({
        "launchpad", "governance", "buy", "on-ramp", "otc", "p2p",
        "nft", "soon", "pre-launch", "coming",
    }),
    frozenset({
        "taxa", "taxas", "fee", "fees", "cobrar", "cobra", "cobram",
        "cobranca", "cobrancas", "evm", "solana",
    }),
    frozenset({
        "plano", "planos", "tier", "tiers", "free", "pro", "trader",
        "pilot",
    }),
)


def _normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in folded if not unicodedata.combining(char))


def _agent_id_or_none(agent_id: AgentId | str) -> AgentId | None:
    try:
        return (
            agent_id
            if isinstance(agent_id, AgentId)
            else AgentId(str(agent_id).strip().lower())
        )
    except ValueError:
        return None


# Members write the product name every way; "zswap" found nothing before
# 2026-11-02. Normalising (not expanding) keeps ranking identical for "Z-SWAP".
# Sources about one subject only. Their chunks join a search only when the
# query names that subject: the dense whitelist FAQ (2026-12-20) otherwise
# pushed general sections out of unrelated contexts ("me passe IP ...",
# "n consigo conecta carteira", "pass de fundador"). Matched on the raw query
# tokens, before aliases, so an alias cannot open the gate by itself.
SUBJECT_GATED_SOURCES: dict[str, frozenset[str]] = {
    "whitelist-bifrost.md": frozenset({
        "whitelist", "bifrost", "inscricao", "inscricoes", "inscrever", "inscrevi", "inscrito",
        "inscrita", "cadastro", "cadastrei", "panteao", "membro", "convite", "grupo", "confirmacao",
        "confirmar", "confirmei", "email", "e-mail", "emails", "e-mails", "link", "links", "telegram",
        "venda", "mint", "indicar", "indicacao", "apagar", "lancamento", "lanca", "lancar",
        "recusado", "recusada", "recusou", "early", "lista",
    }),
}

_NAME_VARIANTS = {"ox": "0x", "zerox": "0x", "zswap": "z-swap", "swapz": "z-swap", "swap-z": "z-swap", "zetaswap": "z-swap"}


def _base_tokens(text: str) -> set[str]:
    tokens = {
        _NAME_VARIANTS.get(token, token)
        for token in (_normalize(match.group(0)) for match in WORD_REGEX.finditer(text or ""))
    }
    return {
        token
        for token in tokens
        if token not in STOPWORDS
    }


def _tokens(text: str) -> set[str]:
    tokens = _base_tokens(text)
    expanded = set(tokens)
    for group in TOKEN_ALIASES:
        if tokens & group:
            expanded.update(group)
    return expanded


def _canonical_heading_bonus(
    query_tokens: set[str],
    heading: str,
) -> float:
    normalized_heading = _normalize(heading)
    if query_tokens & {"parceria", "parcerias", "partnership"} and normalized_heading == "comunidade e parcerias":
        return 3.0
    if query_tokens & {"concorrente", "concorrentes", "consolidadas", "consolidada"}:
        if normalized_heading.endswith("posicionamento institucional publico"):
            return 3.0
        if normalized_heading in {"produto antes de promessa", "mapa publico da plataforma"}:
            return 2.5
    if (
        query_tokens & {"ordem", "ordens", "order", "orders"}
        and normalized_heading == "painel de ordens"
    ):
        return 3.0
    if (
        query_tokens
        & {
            "rede", "redes", "network", "networks", "chain", "chains",
            "blockchain", "blockchains",
        }
        and (
            normalized_heading == "redes"
            or normalized_heading.startswith("redes disponiveis")
        )
    ):
        return 2.5
    if (
        query_tokens
        & {"cex", "corretora", "corretoras", "exchange", "exchanges"}
        and normalized_heading in {
            "cex",
            "corretoras cex suportadas",
        }
    ):
        return 2.5
    return 0.0


def _first_bullet_block(text: str) -> list[str]:
    items: list[str] = []
    started = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("- "):
            started = True
            item = line[2:].strip().rstrip(".")
            if item:
                items.append(item)
            continue
        if started and line:
            break
    return items


def _join_pt(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} e {items[1]}"
    return ", ".join(items[:-1]) + f" e {items[-1]}"


# The other languages of the three complete lists (2026-12-20).
_CANONICAL_LIST_WORDS = re.compile(
    r"\b(?:which|list|types|supported|supports|support|available|"
    r"cuales|listar|existen|soporta|soportadas|soportados|compatibles|admite|"
    r"disponibles)\b|哪些|支持|列表|可用|有什么|"
    r"\b(?:que|what) (?:exchanges|redes|networks|ordenes|orders|cadenas|chains|blockchains)\b"
)
_CANONICAL_FRAMES: dict[str, dict[str, str]] = {
    "pt": {
        "orders": "No Terminal Pro, os tipos de ordem documentados são: {items}.",
        "cex": "As corretoras CEX suportadas no registro público atual são: {items}.",
        "networks": "As redes ativas são: {items}.",
        "chain_soon": " A ZETTA Chain está coming soon e ainda não é uma rede ativa.",
    },
    "en": {
        "orders": "In Terminal Pro, the documented order types are: {items}.",
        "cex": "The CEX exchanges supported in the current public registry are: {items}.",
        "networks": "The active networks are: {items}.",
        "chain_soon": " ZETTA Chain is coming soon and is not an active network yet.",
    },
    "es": {
        "orders": "En Terminal Pro, los tipos de orden documentados son: {items}.",
        "cex": "Los exchanges CEX compatibles en el registro público actual son: {items}.",
        "networks": "Las redes activas son: {items}.",
        "chain_soon": " ZETTA Chain está coming soon y todavía no es una red activa.",
    },
    "zh": {
        "orders": "在 Terminal Pro 中，已记录的订单类型有：{items}。",
        "cex": "当前公开登记中支持的 CEX 交易所有：{items}。",
        "networks": "目前已上线的网络有：{items}。",
        "chain_soon": "ZETTA Chain 即将推出（coming soon），目前还不是已上线的网络。",
    },
}
_LIST_AND = {"pt": " e ", "en": " and ", "es": " y ", "zh": " 和 "}


def _join_items(items: list[str], language: str) -> str:
    if language == "pt" or language not in _LIST_AND:
        return _join_pt(items)
    if len(items) <= 1:
        return "".join(items)
    if language == "zh":
        return "、".join(items[:-1]) + _LIST_AND["zh"] + items[-1]
    if len(items) == 2:
        return items[0] + _LIST_AND[language] + items[1]
    return ", ".join(items[:-1]) + _LIST_AND[language] + items[-1]


def _mentioned_tiers(text: str) -> set[str]:
    tokens = _base_tokens(text)
    return {
        tier
        for tier, aliases in TIER_ALIASES.items()
        if tokens & aliases
    }


def _mentioned_topics(text: str) -> set[int]:
    tokens = _base_tokens(text)
    return {
        index
        for index, aliases in enumerate(TOPIC_ALIASES)
        if tokens & aliases
    }


class KnowledgeClassification(str, Enum):
    PUBLIC = "PUBLIC"
    CONTROLLED = "CONTROLLED"
    INTERNAL = "INTERNAL"
    SECRET = "SECRET"


class KnowledgeSourceStatus(str, Enum):
    CURRENT = "CURRENT"
    HISTORICAL = "HISTORICAL"
    SUPERSEDED = "SUPERSEDED"
    EXCLUDED = "EXCLUDED"
    DRAFT = "DRAFT"
    UNVERIFIED = "UNVERIFIED"


@dataclass(frozen=True, slots=True)
class KnowledgeSource:
    filename: str
    classification: KnowledgeClassification
    status: KnowledgeSourceStatus
    version: str
    source_identity: str
    allowed_agents: frozenset[AgentId]
    source_id: str = ""
    title: str = ""
    source_type: str = ""
    snapshot_date: str = ""
    authority: str = ""
    supersedes: tuple[str, ...] = ()
    superseded_by: str | None = None
    freshness: str = "snapshot_only"
    valid_until: date | None = None
    notes: str = ""

    def allows(self, agent_id: AgentId) -> bool:
        return (
            self.status is KnowledgeSourceStatus.CURRENT
            and not self.superseded_by
            and (self.valid_until is None or datetime.now(timezone.utc).date() <= self.valid_until)
            and self.classification
            in {
                KnowledgeClassification.PUBLIC,
                KnowledgeClassification.CONTROLLED,
            }
            and agent_id in self.allowed_agents
        )


@dataclass(frozen=True, slots=True)
class KnowledgeChunk:
    source: str
    heading: str
    text: str
    authority: KnowledgeSource


@dataclass(frozen=True, slots=True)
class TranslatedSection:
    language: str
    source: str
    original_heading: str
    fingerprint: str
    heading: str
    text: str


class KnowledgeBase:
    def __init__(self, directory: Path):
        self.directory = directory
        self.chunks: list[KnowledgeChunk] = []
        self.load_errors: list[str] = []
        self.sources: dict[str, KnowledgeSource] = {}
        self.translations: dict[str, dict[tuple[str, str, str], TranslatedSection]] = {}
        self.reload()

    def reload(self) -> int:
        self.chunks.clear()
        self.load_errors.clear()
        self.sources.clear()
        self.translations = {}
        if not self.directory.exists():
            return 0

        root = self.directory.resolve()

        try:
            self.sources = self._load_manifest(root)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            self.load_errors.append(
                f"{KNOWLEDGE_MANIFEST}:{type(exc).__name__}"
            )
            logger.warning(
                "Knowledge manifest rejected | error=%s",
                type(exc).__name__,
            )
            return 0

        for path in sorted(self.directory.glob("*.md")):
            if path.name.lower() in {"readme.md", KNOWLEDGE_MANIFEST.lower()}:
                continue
            try:
                if path.is_symlink():
                    raise ValueError("symlink_not_allowed")

                resolved = path.resolve()
                resolved.relative_to(root)

                if path.stat().st_size > MAX_KNOWLEDGE_FILE_BYTES:
                    raise ValueError("file_too_large")

                authority = self.sources.get(path.name)
                if authority is None:
                    raise ValueError("unclassified_source")
                self.chunks.extend(self._parse_file(path, authority))
            except (OSError, UnicodeError, ValueError) as exc:
                error = f"{path.name}:{type(exc).__name__}"
                self.load_errors.append(error)
                logger.warning(
                    "Knowledge file rejected | file=%s | error=%s",
                    path.name,
                    type(exc).__name__,
                )

        self._load_translations(root)
        return len(self.chunks)

    # -- the reviewed sections in other languages (knowledge/i18n) -----------

    def source_languages(self, source: str) -> tuple[str, ...]:
        return SOURCE_LANGUAGES.get(source, ("pt",))

    def _load_translations(self, root: Path) -> None:
        directory = root / TRANSLATION_DIR
        if not directory.exists():
            return
        originals: dict[tuple[str, str], set[str]] = {}
        for chunk in self.chunks:
            originals.setdefault((chunk.source, chunk.heading), set()).add(
                section_fingerprint(chunk.text)
            )
        for language in TRANSLATION_LANGUAGES:
            path = directory / f"{language}.md"
            if not path.exists():
                continue
            label = f"{TRANSLATION_DIR}/{language}.md"
            try:
                if path.is_symlink() or directory.is_symlink():
                    raise ValueError("symlink_not_allowed")
                path.resolve().relative_to(root)
                if path.stat().st_size > MAX_KNOWLEDGE_FILE_BYTES:
                    raise ValueError("file_too_large")
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError, ValueError) as exc:
                self._translation_error(label, type(exc).__name__)
                continue
            found: dict[tuple[str, str, str], TranslatedSection] = {}
            for entry, body in _translation_entries(text):
                match = TRANSLATION_HEADING.match(entry)
                if match is None:
                    self._translation_error(label, "heading_invalid")
                    continue
                source = match["source"]
                original = match["original"].strip()
                fingerprint = match["fingerprint"]
                if source not in self.sources:
                    reason = "unknown_source"
                elif language in self.source_languages(source):
                    reason = "same_language"
                elif (source, original) not in originals:
                    reason = "unknown_section"
                elif fingerprint not in originals[(source, original)]:
                    reason = "stale_translation"
                elif (source, original) in GUIDANCE_SECTIONS:
                    reason = "guidance_section"
                elif not body:
                    reason = "empty_translation"
                elif (source, original, fingerprint) in found:
                    reason = "duplicate_translation"
                else:
                    found[(source, original, fingerprint)] = TranslatedSection(
                        language=language,
                        source=source,
                        original_heading=original,
                        fingerprint=fingerprint,
                        heading=match["heading"].strip(),
                        text=body,
                    )
                    continue
                self._translation_error(label, reason)
            if found:
                self.translations[language] = found

    def _translation_error(self, label: str, reason: str) -> None:
        self.load_errors.append(f"{label}:{reason}")
        logger.warning(
            "Knowledge translation rejected | file=%s | error=%s",
            label,
            reason,
        )

    def section_in(
        self,
        chunk: KnowledgeChunk,
        language: str,
    ) -> tuple[str, str] | None:
        """(heading, text) of this reviewed section in that language, or None.

        The source language is the section itself; any other language needs a
        current translation of exactly this text. Nothing falls back to the
        original: a member never gets the base in a language they did not use.
        """
        if language in self.source_languages(chunk.source):
            return chunk.heading, chunk.text
        found = self.translations.get(language, {}).get(
            (chunk.source, chunk.heading, section_fingerprint(chunk.text))
        )
        if found is None:
            return None
        return found.heading, found.text

    def _load_manifest(self, root: Path) -> dict[str, KnowledgeSource]:
        path = root / KNOWLEDGE_MANIFEST
        if path.is_symlink() or not path.is_file():
            raise ValueError("manifest_missing_or_unsafe")
        if path.stat().st_size > MAX_KNOWLEDGE_FILE_BYTES:
            raise ValueError("manifest_too_large")
        text = path.read_text(encoding="utf-8")
        match = MANIFEST_JSON_RE.search(text)
        if match is None:
            raise ValueError("manifest_json_missing")
        payload = json.loads(match.group(1))
        schema_version = payload.get("schema_version")
        if schema_version not in (1, 2):
            raise ValueError("manifest_schema_unsupported")
        rows = payload.get("sources")
        if not isinstance(rows, list):
            raise ValueError("manifest_sources_invalid")

        sources: dict[str, KnowledgeSource] = {}
        for raw in rows:
            if not isinstance(raw, dict):
                raise ValueError("manifest_source_invalid")
            filename = str(raw.get("file", "")).strip()
            if (
                not filename
                or Path(filename).name != filename
                or not filename.lower().endswith(".md")
                or filename.lower() in {
                    "readme.md",
                    KNOWLEDGE_MANIFEST.lower(),
                }
                or filename in sources
            ):
                raise ValueError("manifest_filename_invalid")
            version = str(raw.get("version", "")).strip()
            source_identity = str(raw.get("source_identity", "")).strip()
            raw_agents = raw.get("allowed_agents")
            if not version or not source_identity or not isinstance(
                raw_agents, list
            ):
                raise ValueError("manifest_metadata_incomplete")
            try:
                classification = KnowledgeClassification(
                    str(raw.get("classification", "")).upper()
                )
                status = KnowledgeSourceStatus(
                    str(raw.get("status", "")).upper()
                )
                agents = frozenset(
                    AgentId(str(agent).strip().lower())
                    for agent in raw_agents
                )
            except ValueError as exc:
                raise ValueError("manifest_enum_invalid") from exc
            if not agents:
                raise ValueError("manifest_agents_empty")
            metadata = {}
            if schema_version == 2:
                for field in ("id", "title", "source_type", "snapshot_date", "authority", "freshness", "notes"):
                    if not isinstance(raw.get(field), str) or not raw[field].strip():
                        raise ValueError("manifest_metadata_incomplete")
                date.fromisoformat(raw["snapshot_date"])
                supersedes = raw.get("supersedes")
                superseded_by = raw.get("superseded_by")
                if (not isinstance(supersedes, list)
                    or any(not isinstance(item, str) or not item for item in supersedes)
                    or len(set(supersedes)) != len(supersedes)
                    or (superseded_by is not None and (not isinstance(superseded_by, str) or not superseded_by))):
                    raise ValueError("manifest_supersession_invalid")
                if raw["freshness"] not in {"snapshot_only", "expires"}:
                    raise ValueError("manifest_freshness_invalid")
                expiry = raw.get("valid_until")
                if raw["freshness"] == "expires":
                    if not isinstance(expiry, str):
                        raise ValueError("manifest_expiry_missing")
                    expiry = date.fromisoformat(expiry)
                    if expiry < date.fromisoformat(raw["snapshot_date"]):
                        raise ValueError("manifest_expiry_invalid")
                elif expiry is not None:
                    raise ValueError("manifest_expiry_unexpected")
                metadata = dict(source_id=raw["id"], title=raw["title"],
                    source_type=raw["source_type"], snapshot_date=raw["snapshot_date"],
                    authority=raw["authority"], supersedes=tuple(supersedes),
                    superseded_by=superseded_by, freshness=raw["freshness"],
                    valid_until=expiry, notes=raw["notes"])
            sources[filename] = KnowledgeSource(
                filename=filename,
                classification=classification,
                status=status,
                version=version,
                source_identity=source_identity,
                allowed_agents=agents,
                **metadata,
            )
        if schema_version == 2:
            by_id = {source.source_id: source for source in sources.values()}
            if len(by_id) != len(sources):
                raise ValueError("manifest_duplicate_source_id")
            for source in sources.values():
                for prior in source.supersedes:
                    if prior not in by_id or by_id[prior].superseded_by != source.source_id:
                        raise ValueError("manifest_supersession_conflict")
                if source.superseded_by:
                    successor = by_id.get(source.superseded_by)
                    if not successor or source.source_id not in successor.supersedes:
                        raise ValueError("manifest_supersession_conflict")
                    if source.status is KnowledgeSourceStatus.CURRENT:
                        raise ValueError("manifest_current_source_superseded")
                visited = {source.source_id}
                cursor = source
                while cursor.superseded_by:
                    if cursor.superseded_by in visited:
                        raise ValueError("manifest_supersession_cycle")
                    visited.add(cursor.superseded_by)
                    next_source = by_id.get(cursor.superseded_by)
                    if next_source is None:
                        raise ValueError("manifest_supersession_unknown")
                    cursor = next_source
        return sources

    def _parse_file(
        self,
        path: Path,
        authority: KnowledgeSource,
    ) -> list[KnowledgeChunk]:
        text = path.read_text(encoding="utf-8")
        chunks: list[KnowledgeChunk] = []
        heading = path.stem
        buffer: list[str] = []

        def flush() -> None:
            nonlocal buffer
            body = "\n".join(buffer).strip()
            if body:
                chunks.append(
                    KnowledgeChunk(
                        source=path.name,
                        heading=heading,
                        text=body,
                        authority=authority,
                    )
                )
            buffer = []

        for line in text.splitlines():
            if line.startswith("#"):
                flush()
                heading = line.lstrip("#").strip() or path.stem
            else:
                buffer.append(line)
        flush()
        return chunks

    def search(
        self,
        query: str,
        limit: int = 4,
        *,
        agent_id: AgentId | str = AgentId.ZION,
    ) -> list[KnowledgeChunk]:
        return [chunk for _, chunk in self.scored_search(query, limit, agent_id=agent_id)]

    def scored_search(
        self,
        query: str,
        limit: int = 4,
        *,
        agent_id: AgentId | str = AgentId.ZION,
    ) -> list[tuple[float, KnowledgeChunk]]:
        """Same ranking as search(), with the score (zion/local_answers.py)."""
        selected_agent = _agent_id_or_none(agent_id)
        if selected_agent is None:
            return []
        query_tokens = _tokens(query)
        if not query_tokens:
            return []

        requested_tiers = _mentioned_tiers(query)
        requested_topics = _mentioned_topics(query)
        named = _base_tokens(query)

        scored: list[tuple[float, KnowledgeChunk]] = []
        for chunk in self.chunks:
            if not chunk.authority.allows(selected_agent):
                continue
            gate = SUBJECT_GATED_SOURCES.get(chunk.source)
            if gate is not None and not gate & named:
                continue
            heading_tiers = _mentioned_tiers(chunk.heading)
            heading_topics = _mentioned_topics(chunk.heading)
            if (
                requested_tiers
                and heading_tiers
                and not requested_tiers.intersection(heading_tiers)
            ):
                # An exact tier question must not be grounded primarily by a
                # different tier merely because both headings contain "plano".
                continue

            chunk_tokens = _tokens(chunk.heading + "\n" + chunk.text)
            overlap = query_tokens & chunk_tokens
            canonical_bonus = _canonical_heading_bonus(query_tokens, chunk.heading)
            if not overlap and canonical_bonus <= 0:
                continue

            score = len(overlap) / max(1, len(query_tokens))
            heading_overlap = query_tokens & _tokens(chunk.heading)
            score += 0.35 * len(heading_overlap)
            score += canonical_bonus
            if (
                requested_tiers
                and heading_tiers.intersection(requested_tiers)
                and _normalize(chunk.heading).startswith("plano ")
            ):
                score += 0.75

            topic_overlap = requested_topics & heading_topics
            if topic_overlap:
                # Curated headings are a stronger signal than incidental body
                # mentions. This prevents broad product chunks from outranking
                # the canonical section for requests such as "quais redes?".
                score += 1.5 * len(topic_overlap)

            # Reject a weak incidental overlap in long questions. A heading
            # match may still qualify because headings are curated signals.
            if score < MIN_RETRIEVAL_SCORE:
                continue

            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[: max(1, limit)]

    def canonical_finite_answer(
        self,
        query: str,
        *,
        agent_id: AgentId | str = AgentId.ZION,
        language: str = "pt",
    ) -> str | None:
        """The complete reviewed list of orders, networks or exchanges.

        The list words and the frame follow the reply language (2026-12-20);
        the items are product names and stay as written in the base.
        """
        frames = _CANONICAL_FRAMES.get(language, _CANONICAL_FRAMES["pt"])
        folded = _normalize(query)
        asks_list = bool(
            re.search(
                r"\b(?:quais|liste|lista|tipos|existem|suporta|suportadas|"
                r"suportados|disponiveis|disponivel)\b",
                folded,
            )
            or (language != "pt" and _CANONICAL_LIST_WORDS.search(folded))
        )
        if not asks_list:
            return None

        target_heading: str | None = None
        kind = ""
        if re.search(r"\b(?:ordem|ordens|order|orders|orden|ordenes)\b|订单|委托单|挂单", folded):
            target_heading = "painel de ordens"
            kind = "orders"
        elif re.search(
            r"\b(?:rede|redes|network|networks|chain|chains|"
            r"blockchain|blockchains|red|cadenas?)\b|网络|公链|区块链|哪些链|什么链|支持的链",
            folded,
        ):
            target_heading = "redes"
            kind = "networks"
        elif re.search(
            r"\b(?:cex|corretora|corretoras|exchange|exchanges)\b|交易所",
            folded,
        ):
            target_heading = "cex"
            kind = "cex"

        if target_heading is None:
            return None

        selected_agent = _agent_id_or_none(agent_id)
        if selected_agent is None:
            return None

        candidates = [
            chunk
            for chunk in self.chunks
            if _normalize(chunk.heading) == target_heading
            and chunk.authority.allows(selected_agent)
        ]
        if not candidates and kind == "networks":
            candidates = [
                chunk
                for chunk in self.chunks
                if _normalize(chunk.heading).startswith(
                    "redes disponiveis"
                )
                and chunk.authority.allows(selected_agent)
            ]
        if not candidates:
            return None

        items = _first_bullet_block(candidates[0].text)
        if not items:
            return None

        joined = _join_items(items, language)
        if kind == "orders":
            return frames["orders"].format(items=joined)
        if kind == "cex":
            return frames["cex"].format(items=joined)

        status = ""
        if any(
            "zetta chain" in _normalize(chunk.text)
            and "coming soon" in _normalize(chunk.text)
            for chunk in candidates
        ):
            status = frames["chain_soon"]
        return frames["networks"].format(items=joined) + status

    def source_labels(
        self,
        query: str,
        limit: int = 4,
        *,
        agent_id: AgentId | str = AgentId.ZION,
    ) -> list[str]:
        labels: list[str] = []
        for chunk in self.search(query, limit, agent_id=agent_id):
            label = f"{chunk.source} — {chunk.heading}"
            if label not in labels:
                labels.append(label)
        return labels

    def render_context(
        self,
        query: str,
        limit: int = 4,
        max_chars: int = 8000,
        *,
        agent_id: AgentId | str = AgentId.ZION,
    ) -> str:
        chunks = self.search(query, limit, agent_id=agent_id)
        if not chunks:
            return ""

        remaining = max(256, int(max_chars))
        rendered: list[str] = []

        for chunk in chunks:
            # The model needs approved content, not repository metadata.
            # Keeping file names out of the prompt prevents internal knowledge
            # layout from leaking into community-facing answers.
            prefix = f"[Contexto oficial: {chunk.heading}]\n"
            if len(prefix) >= remaining:
                break

            body_budget = remaining - len(prefix)
            body = chunk.text[:body_budget]
            rendered.append(prefix + body)
            remaining -= len(prefix) + len(body) + 2

            if remaining <= 0:
                break

        return "\n\n".join(rendered)
