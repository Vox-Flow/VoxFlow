"""Kurallı (regex/anahtar sözcük) Türkçe niyet yorumlayıcı — NLU baseline.

Bu adaptör, LLM olmadan çalışan güvenilir taban çizgisidir. Qwen adaptörü ile
aynı IntentResult sözleşmesini üretir; böylece ikisi aynı test kümesinde
karşılaştırılabilir (experiments/nlu).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date

from voice_assistant.domain.dialogue import DialogueState
from voice_assistant.domain.schemas import Intent, IntentResult
from voice_assistant.services.dates import find_date
from voice_assistant.services.text_utils import normalize, strip_suffix_apostrophe, within_one_edit

CANCEL_WORDS = ("iptal", "vazgeç", "vazgeçtim", "boşver", "boş ver", "kapat şunu", "unut")
AFFIRM_WORDS = ("evet", "onaylıyorum", "onayla", "tamam", "olur", "kesinlikle", "sil gitsin")
DENY_WORDS = ("hayır", "hayir", "yok", "istemiyorum", "olmaz", "silme", "dur")

# Anlaşılan ama ilk sürümde bilinçli olarak desteklenmeyen istekler.
UNSUPPORTED_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bgörev(i|ini|leri|lerini|imi)?\s+(sil|kaldır|temizle)", "görev silme"),
    (r"\bnot(u|unu|ları|larımı|umu)?\s+(sil|kaldır|temizle)", "not silme"),
    (r"\b(tamamla|tamamlandı|bitti olarak|işaretle)", "görev tamamlama"),
    (r"\b(düzenle|değiştir|güncelle)\b", "görev/not düzenleme"),
    (r"\b(müzik|şarkı)\s+(çal|aç|başlat)", "müzik çalma"),
    (r"\b(e-?posta|mail|mesaj)\s+(gönder|yaz|at)", "e-posta/mesaj gönderme"),
    (r"\bhava\s+(durumu|nasıl)", "hava durumu sorgusu"),
    (r"\b(saat kaç|tarih ne)", "saat/tarih sorgusu"),
    (r"\b(bilgisayarı|sistemi)\s+(kapat|yeniden başlat)", "bilgisayarı kapatma"),
    (r"\b(dosya|klasör)\s+(sil|oluştur|taşı)", "dosya işlemleri"),
    (r"\b(komut|terminal(de)?)\b.*?\b(çalıştır|yaz)", "serbest komut çalıştırma"),
)

# Nazik emir kipi: "görev ekleyin", "geçmişi gösteriniz", "notu alın".
# Gerçek ASR çıktısında sık görülüyor — Whisper konuşmayı çoğu zaman bu kipte
# yazıyor (2026-12-04 ölçümü: "görevi ekle" -> "görevi ekleyin", niyet unknown).
# Ek isteğe bağlı olduğundan mevcut yalın kip davranışı değişmez.
_POLITE = r"(?:y?[ıiuü]n(?:[ıiuü]z)?)?"

_TASK_RE = re.compile(
    r"^(?:bana\s+)?(?:yeni\s+)?(?:bir\s+)?görev\s+(?:ekle|oluştur|kaydet|aç|yaz)"
    + _POLITE
    + r"(?:\s*[:,]?\s*(?P<rest>.*))?$"
)
_TASK_SUFFIX_RE = re.compile(
    r"^(?P<rest>.+?)\s+(?:diye|adında|adlı|için|başlıklı)\s+(?:bir\s+)?görev\s+(?:ekle|oluştur|kaydet|yaz)"
    + _POLITE
    + r"$"
)
_TASK_SUFFIX2_RE = re.compile(
    r"^(?P<rest>.+?)\s+görevi(?:ni)?\s+(?:ekle|oluştur|kaydet)" + _POLITE + r"$"
)
_REMIND_RE = re.compile(r"^(?:bana\s+)?(?P<rest>.+?)\s*(?:'?[yn]?[iıuü])?\s+hatırlat$")
_NOTE_RE = re.compile(
    r"^(?:bana\s+)?(?:yeni\s+)?(?:bir\s+)?not\s+(?:al|ekle|oluştur|kaydet|yaz|tut)"
    + _POLITE
    + r"(?:\s*[:,]?\s*(?P<rest>.*))?$"
)
_NOTE_SUFFIX_RE = re.compile(
    r"^(?P<rest>.+?)\s+(?:diye|şeklinde|olarak)\s+(?:bir\s+)?not\s+(?:al|ekle|oluştur|kaydet|yaz|tut)"
    + _POLITE
    + r"$"
)
_NOTE_SUFFIX2_RE = re.compile(
    r"^(?P<rest>.+?)\s+notu(?:nu)?\s+(?:al|ekle|oluştur|kaydet)" + _POLITE + r"$"
)
_LIST_TASKS_RE = re.compile(
    r"(görev(ler)?(im)?(i|ı)?\s+(listele|göster|say|oku)"
    + _POLITE
    + r"|görev(ler)?(im)?(i|ı)?\s+(neler|nelerdir|var mı|neymiş))"
    r"|(görevler(im)?\s*(ne(ler)?|neydi)?\s*$)|(^görevlerim$)|(hangi görevler(im)? var)"
    r"|(yapılacaklar(ı|ım)?(\s+listesi(ni)?)?\s+(listele|göster|neler))|(^yapılacaklar(\s+listesi)?(ım)?$)"
)
_SHOW_HISTORY_RE = re.compile(
    r"geçmiş(i|imi)?\s+(göster|listele|oku|aç)"
    + _POLITE
    + r"|(son\s+)?komutlar(ım)?(ı)?\s+(göster|listele)"
    + _POLITE
)
_CLEAR_HISTORY_RE = re.compile(r"geçmiş(i|imi)?\s+(sil|temizle|kaldır)" + _POLITE)
_OPEN_RE = re.compile(
    r"^(?P<target>.+?)\s+"
    r"(?:aç|başlat|çalıştır|gir)(?:ar mısın|abilir misin|sana)?$"
)
_OPEN_PREFIX_RE = re.compile(r"^(?:aç|başlat)\s+(?P<target>.+)$")

# Arama (search_site): sorgu yalnızca allowlist'teki sitenin `search_url` şablonuna girer.
_LOC = r"['’]?\s?(?:da|de|ta|te|dan|den|tan|ten)"  # youtube'da, google'dan, youtube da
_SEARCH_VERB = r"(?:ara|arat|bul|aratır mısın|arar mısın|bulur musun|aç|göster)"
# "youtube'da sezen aksu ara", "google'dan melike zaman'ı arat"
_SEARCH_SITE_FIRST_RE = re.compile(rf"^(?P<site>.+?){_LOC}\s+(?P<query>.+?)\s+{_SEARCH_VERB}$")
# "sezen aksu'yu youtube'da ara", "kedi videoları youtube'da aç"
_SEARCH_QUERY_FIRST_RE = re.compile(rf"^(?P<query>.+?)\s+(?P<site>\S+?){_LOC}\s+{_SEARCH_VERB}$")
# "youtube'da ara: kedi videoları", "google'da arat sezen aksu"
_SEARCH_PREFIX_RE = re.compile(rf"^(?P<site>.+?){_LOC}\s+(?:ara|arat|bul)\s*[:,]?\s+(?P<query>.+)$")
# "youtube'da ara" → sorgu eksik, sorulur
_SEARCH_NO_QUERY_RE = re.compile(rf"^(?P<site>.+?){_LOC}\s+(?:ara|arat|bul|arama yap)$")

# ASR hata toleransı (#30): komut anahtar sözcüklerinde 1 harflik farka izin verilir.
# Yalnızca `unknown` çıkan girdilerde ikinci geçişte uygulanır; böylece tam eşleşen girdilerin
# sonucu değişmez ve görev başlığı / not içeriği gibi serbest metne dokunulmaz.
TOLERANT_MIN_LEN = 5
COMMAND_VOCAB: frozenset[str] = frozenset(
    {
        "listele", "göster", "görevleri", "görevlerimi", "görevlerim", "görevler", "oluştur",
        "kaydet", "hatırlat", "geçmişi", "geçmişimi", "temizle", "kaldır", "başlat",
        "çalıştır", "yapılacaklar", "iptal", "vazgeç", "vazgeçtim", "boşver",
    }
)  # fmt: skip

TASK_FILLER_WORDS = ("görevi", "görevini", "diye", "adında", "adlı", "için", "başlıklı")


class RuleBasedInterpreter:
    """Belirleyici, hızlı, çevrimdışı niyet yorumlayıcı."""

    def __init__(
        self,
        app_aliases: dict[str, Iterable[str]] | None = None,
        site_aliases: dict[str, Iterable[str]] | None = None,
        today_provider: object | None = None,
    ) -> None:
        self._apps = {k: [normalize(a) for a in v] for k, v in (app_aliases or {}).items()}
        self._sites = {k: [normalize(a) for a in v] for k, v in (site_aliases or {}).items()}
        self._today = today_provider or date.today

    @property
    def name(self) -> str:
        return "rule_based"

    # ------------------------------------------------------------------ public
    def interpret(self, text: str, state: DialogueState) -> IntentResult:
        t = normalize(text)
        res = self._interpret_normalized(text, t, state)
        unresolved_target = any(k.startswith("requested_") for k in res.parameters)
        if res.intent != Intent.UNKNOWN and not unresolved_target:
            return res
        # ASR tek harf hatası yaptıysa (ör. "görevleri listela", "youtubee aç") düzeltilmiş
        # metinle yeniden dene. Düzeltme yalnızca tam çözülen bir sonuç verirse kabul edilir.
        fixed = self._correct_tokens(t)
        if fixed != t:
            retry = self._interpret_normalized(text, fixed, state)
            if retry.intent not in (Intent.UNKNOWN, Intent.UNSUPPORTED) and not any(
                k.startswith("requested_") for k in retry.parameters
            ):
                return retry
        return res

    def _correct_tokens(self, t: str) -> str:
        """Her sözcüğü, tek ve belirsiz olmayan komut/alias sözcüğüne 1 harf farkla eşler."""
        vocab = set(COMMAND_VOCAB)
        for aliases in (*self._apps.values(), *self._sites.values()):
            vocab.update(a for a in aliases if " " not in a)
        out = []
        for tok in t.split():
            if len(tok) >= TOLERANT_MIN_LEN and tok not in vocab:
                cands = {v for v in vocab if len(v) >= TOLERANT_MIN_LEN and within_one_edit(tok, v)}
                if len(cands) == 1:
                    tok = next(iter(cands))
            out.append(tok)
        return " ".join(out)

    def _interpret_normalized(self, text: str, t: str, state: DialogueState) -> IntentResult:
        raw = text
        today: date = self._today()  # type: ignore[operator]

        if not t:
            return self._res(
                Intent.UNKNOWN, raw, question="Bir şey duyamadım. Ne yapmamı istersiniz?"
            )

        if self._matches_any(t, CANCEL_WORDS):
            return self._res(Intent.CANCEL, raw)

        # Onay/ret yalnızca bekleyen onay varsa anlamlıdır.
        if state.pending_confirmation is not None:
            if self._matches_any(t, AFFIRM_WORDS):
                return self._res(Intent.AFFIRM, raw)
            if self._matches_any(t, DENY_WORDS):
                return self._res(Intent.DENY, raw)

        # Eksik parametre bekleniyorsa, kullanıcı metni doğrudan o parametrenin değeri olabilir.
        if state.pending_action is not None:
            filled = self._fill_pending(t, raw, state, today)
            if filled is not None:
                return filled

        # Arama, desteklenmeyen kalıplardan önce: "google'da hava durumu ara" meşru bir aramadır;
        # sonuç yalnızca allowlist'teki sitenin arama sayfasıdır.
        searched = self._parse_search(t, raw)
        if searched:
            return searched

        for pattern, label in UNSUPPORTED_PATTERNS:
            if re.search(pattern, t):
                return self._res(Intent.UNSUPPORTED, raw, params={"requested": label})

        if _CLEAR_HISTORY_RE.search(t):
            return self._res(Intent.CLEAR_HISTORY, raw)
        if _SHOW_HISTORY_RE.search(t):
            return self._res(Intent.SHOW_HISTORY, raw)
        if _LIST_TASKS_RE.search(t):
            params: dict[str, object] = {}
            dm = find_date(t, today)
            if dm:
                params["date"] = dm.value.isoformat()
            return self._res(Intent.LIST_TASKS, raw, params=params)

        task = self._parse_task(t, raw, today)
        if task:
            return task
        note = self._parse_note(t, raw)
        if note:
            return note
        opened = self._parse_open(t, raw)
        if opened:
            return opened

        return self._res(
            Intent.UNKNOWN,
            raw,
            question="Bunu anlayamadım. Örnek: 'görev ekle', 'not al', 'görevleri listele', "
            "'firefox aç'.",
        )

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _matches_any(t: str, words: Iterable[str]) -> bool:
        return any(re.search(rf"(^|\s){re.escape(w)}(\s|$)", t) for w in words)

    def _res(
        self,
        intent: Intent,
        raw: str,
        params: dict[str, object] | None = None,
        question: str | None = None,
        needs_clarification: bool = False,
    ) -> IntentResult:
        return IntentResult(
            intent=intent,
            parameters=dict(params or {}),
            needs_clarification=needs_clarification
            or question is not None
            and intent
            in (
                Intent.CREATE_TASK,
                Intent.CREATE_NOTE,
                Intent.OPEN_APP,
                Intent.OPEN_WEBSITE,
                Intent.SEARCH_SITE,
            ),
            clarification_question=question,
            confidence=1.0 if intent not in (Intent.UNKNOWN,) else 0.0,
            provider=self.name,
            raw_text=raw,
        )

    def _fill_pending(
        self, t: str, raw: str, state: DialogueState, today: date
    ) -> IntentResult | None:
        pending = state.pending_action
        assert pending is not None
        # Kullanıcı bekleyen işlem yerine başka net bir komut verdiyse ona öncelik tanınır.
        if self._looks_like_command(t):
            return None
        params = dict(pending.parameters)
        if pending.missing_parameter == "title":
            dm = find_date(t, today)
            title = self._strip_span(t, dm.span if dm else None)
            title = self._clean_title(title)
            if dm and "date" not in params:
                params["date"] = dm.value.isoformat()
            if not title:
                return None
            params["title"] = raw.strip() if not dm else title
            return self._res(pending.intent, raw, params=params)
        if pending.missing_parameter == "content":
            params["content"] = raw.strip()
            return self._res(pending.intent, raw, params=params)
        if pending.missing_parameter == "query":
            params["query"] = raw.strip()
            return self._res(pending.intent, raw, params=params)
        if pending.missing_parameter in ("app", "site"):
            key = self._lookup(t, self._apps if pending.missing_parameter == "app" else self._sites)
            if key is None:
                return None
            params[pending.missing_parameter] = key
            return self._res(pending.intent, raw, params=params)
        return None

    def _looks_like_command(self, t: str) -> bool:
        return bool(
            _TASK_RE.match(t)
            or _NOTE_RE.match(t)
            or _LIST_TASKS_RE.search(t)
            or _SHOW_HISTORY_RE.search(t)
            or _CLEAR_HISTORY_RE.search(t)
        )

    @staticmethod
    def _strip_span(t: str, span: tuple[int, int] | None) -> str:
        if span is None:
            return t
        return (t[: span[0]] + " " + t[span[1] :]).strip()

    @staticmethod
    def _clean_title(title: str) -> str:
        title = re.sub(r"\s+", " ", title).strip(" ,:")
        title = re.sub(r"^(bana|lütfen|bir|yeni)\s+", "", title)
        for w in TASK_FILLER_WORDS:
            title = re.sub(rf"(^|\s){w}(\s|$)", " ", title)
        title = re.sub(r"\b(için|tarihli|tarihinde|günü)\b$", "", title).strip(" ,:")
        return re.sub(r"\s+", " ", title).strip()

    def _parse_task(self, t: str, raw: str, today: date) -> IntentResult | None:
        m = _TASK_RE.match(t) or _TASK_SUFFIX_RE.match(t) or _TASK_SUFFIX2_RE.match(t)
        if not m and t.endswith("hatırlat"):
            m = _REMIND_RE.match(t)
        if not m:
            return None
        rest = (m.group("rest") or "").strip()
        params: dict[str, object] = {}
        dm = find_date(rest, today)
        if dm:
            params["date"] = dm.value.isoformat()
            rest = self._strip_span(rest, dm.span)
        title = self._clean_title(rest)
        if not title:
            return self._res(
                Intent.CREATE_TASK,
                raw,
                params=params,
                question="Görevin adı ne olsun?",
                needs_clarification=True,
            )
        params["title"] = title
        return self._res(Intent.CREATE_TASK, raw, params=params)

    def _parse_note(self, t: str, raw: str) -> IntentResult | None:
        m = _NOTE_RE.match(t) or _NOTE_SUFFIX_RE.match(t) or _NOTE_SUFFIX2_RE.match(t)
        if not m:
            return None
        rest = (m.group("rest") or "").strip(" ,:")
        if not rest:
            return self._res(
                Intent.CREATE_NOTE,
                raw,
                question="Not içeriği ne olsun?",
                needs_clarification=True,
            )
        return self._res(Intent.CREATE_NOTE, raw, params={"content": rest})

    def _parse_search(self, t: str, raw: str) -> IntentResult | None:
        """'<site>'da <sorgu> ara' kalıpları. Site allowlist'te değilse açıklama ister."""
        m = _SEARCH_PREFIX_RE.match(t) or _SEARCH_SITE_FIRST_RE.match(t)
        if m is None or self._lookup(m.group("site"), self._sites) is None:
            first = m
            m = _SEARCH_QUERY_FIRST_RE.match(t)
            if m is None or self._lookup(m.group("site"), self._sites) is None:
                m = _SEARCH_NO_QUERY_RE.match(t)
                if m is None:
                    if first is not None and " " not in first.group("site").strip():
                        # "instagram'da kedi ara": arama anlaşıldı, site izinli değil
                        return self._unknown_site_for_search(first.group("site").strip(), raw)
                    return None
                site = self._lookup(m.group("site"), self._sites)
                if site is None:
                    return None
                return self._res(
                    Intent.SEARCH_SITE,
                    raw,
                    params={"site": site},
                    question="Ne arayayım?",
                    needs_clarification=True,
                )
        site = self._lookup(m.group("site"), self._sites)
        assert site is not None
        query = self._clean_query(m.group("query"))
        if not query:
            return self._res(
                Intent.SEARCH_SITE,
                raw,
                params={"site": site},
                question="Ne arayayım?",
                needs_clarification=True,
            )
        return self._res(Intent.SEARCH_SITE, raw, params={"site": site, "query": query})

    def _unknown_site_for_search(self, requested: str, raw: str) -> IntentResult:
        return self._res(
            Intent.SEARCH_SITE,
            raw,
            params={"requested_site": requested},
            question=f"'{requested}' izin verilen siteler arasında değil. "
            + self._allowed_hint("site"),
            needs_clarification=True,
        )

    @staticmethod
    def _clean_query(query: str) -> str:
        query = re.sub(r"^(?:bana|lütfen|bir|şu|şunu|bunu)\s+", "", query.strip(" ,:"))
        tokens = query.split()
        if tokens:
            tokens[-1] = strip_suffix_apostrophe(tokens[-1])  # "melike zaman'ı" -> "melike zaman"
        return " ".join(tok for tok in tokens if tok)

    def _parse_open(self, t: str, raw: str) -> IntentResult | None:
        m = _OPEN_RE.match(t) or _OPEN_PREFIX_RE.match(t)
        if not m:
            return None
        target = m.group("target").strip()
        target = re.sub(r"^(bana\s+|lütfen\s+|bir\s+)", "", target)
        app = self._lookup(target, self._apps)
        if app:
            return self._res(Intent.OPEN_APP, raw, params={"app": app})
        site = self._lookup(target, self._sites)
        if site:
            return self._res(Intent.OPEN_WEBSITE, raw, params={"site": site})
        # "aç" anlaşıldı ama hedef izin listesinde değil
        clean_target = re.split(r"['’\s]", target, maxsplit=1)[0].strip()
        if not clean_target:
            clean_target = target
        if re.search(
            r"\b(site|sitesi|web|sayfa|instagram|facebook|twitter|tiktok|reddit|linkedin|youtube|google|wikipedia|ekampus)\b",
            t,
        ):
            intent = Intent.OPEN_WEBSITE
            key = "site"
        else:
            intent = Intent.OPEN_APP
            key = "app"
        return self._res(
            intent,
            raw,
            params={f"requested_{key}": clean_target},
            question=f"'{clean_target}' izin verilen "
            f"{'siteler' if key == 'site' else 'uygulamalar'} arasında değil. "
            + self._allowed_hint(key),
            needs_clarification=True,
        )

    def _allowed_hint(self, key: str) -> str:
        names = sorted(self._sites if key == "site" else self._apps)
        return "İzinli olanlar: " + ", ".join(names) if names else "İzin listesi boş."

    def _lookup(self, target: str, table: dict[str, list[str]]) -> str | None:
        target_n = normalize(target)
        # Türkçe belirtme ve niteleme eki temizliği
        candidates = {target_n}
        candidates.add(re.sub(r"\s+[yn]?[ıiuü]$", "", target_n))
        candidates.add(
            re.sub(
                r"\s+(?:web\s+)?(?:sitesi|sayfas[ıi]|uygulamas[ıi]|program[ıi])(?:n[ıiuü]|[ıiuü])?$",
                "",
                target_n,
            )
        )
        candidates.add(
            re.sub(
                r"\s+(?:web\s+)?(?:site|sayfa|uygulama|program)(?:n[ıiuü]|[ıiuü])?$",
                "",
                target_n,
            )
        )
        candidates.add(re.sub(r"n[ıiuü]$", "", target_n))
        candidates.add(re.sub(r"(s)?[ıiuü]n[ıiuü]$", "", target_n))
        candidates.add(re.sub(r"[yn]?[ıiuü]$", "", target_n))

        cleaned_candidates = {c.strip() for c in candidates if c.strip()}

        for key, aliases in table.items():
            for alias in aliases:
                if alias in cleaned_candidates:
                    return key
        # Alias metnin tamamına eşit değil ama metin içinde geçiyorsa (örn. "bana firefox")
        for key, aliases in table.items():
            for alias in aliases:
                if re.search(rf"(^|\s){re.escape(alias)}(\s|$|['’])", target_n):
                    return key
        return None
