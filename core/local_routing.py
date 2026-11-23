"""Recognize self-contained recipe requests before consulting the model."""

import re
import unicodedata

from core.interpretation_compiler import Compilation, compile_interpretation
from core.interpretation_contract import Fact, Interpretation


def _forms(entries):
    return {form: value for value, forms in entries.items() for form in forms.split()}


def _alternatives(forms):
    return "|".join(re.escape(word) for word in sorted(forms, key=len, reverse=True))


_CATEGORIES = _forms({
    "śniadanie": "śniadanie śniadania śniadań",
    "lunch": "lunch lunche lunchu lunchów lunchy",
    "obiad": "obiad obiady obiadu obiadów",
    "kolacja": "kolacja kolację kolacje kolacji",
    "deser": "deser desery deseru deserów",
    "przekąska": "przekąska przekąskę przekąski przekąsek",
})
_COUNTS = _forms({
    1: "jeden jedna jedną jedno",
    2: "dwa dwie",
    3: "trzy",
    4: "cztery",
    5: "pięć",
    6: "sześć",
    7: "siedem",
    8: "osiem",
    9: "dziewięć",
    10: "dziesięć",
})
_DIETS = _forms({
    "vegan": "wegański wegańska wegańskie wegańską wegańskich",
    "vegetarian": "wegetariański wegetariańska wegetariańskie wegetariańską wegetariańskich",
    "pescetarian": "pescetariański pescetariańska pescetariańskie pescetariańską pescetariańskich",
})
_GOALS = _forms({
    "low_kcal": "lekki lekka lekkie lekką lekkich fit niskokaloryczny niskokaloryczna niskokaloryczne niskokaloryczną niskokalorycznych",
    "high_protein": "wysokobiałkowy wysokobiałkowa wysokobiałkowe wysokobiałkową wysokobiałkowych",
    "keto": "keto",
})
_QUICK = "szybki szybka szybkie szybką szybkich ekspresowy ekspresowa ekspresowe ekspresową".split()
_MODIFIERS = {
    **{word: ("diet", value) for word, value in _DIETS.items()},
    **{word: ("nutrition_goal", value) for word, value in _GOALS.items()},
    **dict.fromkeys(_QUICK, ("quick", "quick")),
}
_MODIFIER = _alternatives(_MODIFIERS)
_EXCLUSIONS = {"glutenu": "gluten", "laktozy": "lactose", "mięsa": "meat", "ryb": "fish"}
_HEAD = _alternatives(_EXCLUSIONS)
_EXCLUSION_LIST = rf"bez (?:{_HEAD})(?: (?:i|oraz) (?:bez )?(?:{_HEAD}))*"
_REQUEST = re.compile(
    rf"(?:(?:podaj|daj(?: mi)?|chcę|poproszę|wybierz|mam ochotę na|coś na) )?"
    rf"(?:(?P<count>[1-9][0-9]{{0,2}}|{_alternatives(_COUNTS)}) )?"
    r"(?:(?:przepis(?:y|ów)?|pomysł(?:y|ów)?|propozycj(?:ę|e|i)|dani(?:e|a)|dań) na )?"
    rf"(?P<before>(?:(?:{_MODIFIER}) )*)"
    rf"(?P<category>{_alternatives(_CATEGORIES)})(?P<tail> .+)?"
)
_TAIL = re.compile(
    rf" (?:(?:i|oraz) )?(?:(?P<modifier>{_MODIFIER})|"
    rf"(?P<exclusions>{_EXCLUSION_LIST})|(?P<protein>z rybą|z rybami|z mięsem)|"
    r"(?P<goal>z dużą ilością białka|na redukcję|mało kalorii)|"
    r"(?P<quick>na szybko)|(?P<limit>do (?:[1-9][0-9]{0,2} min(?:ut)?|pół godziny|godziny)"
    r"|(?:do przygotowania )?w (?:minutę|[1-9][0-9]{0,2} minut)))"
    r"(?= |$)"
)


def _time_limit(phrase):
    number = re.search(r"[0-9]+", phrase)
    if number:
        return int(number.group())
    return {"do pół godziny": 30, "do godziny": 60}.get(phrase, 1)


def _tail_facts(tail):
    facts = []
    end = 0
    for match in _TAIL.finditer(tail):
        if match.start() != end:
            return None
        end = match.end()
        kind, source = match.lastgroup, match.group(match.lastgroup)
        if kind == "exclusions":
            facts.extend(Fact("exclusion", _EXCLUSIONS[word], "required", source)
                         for word in source.split() if word in _EXCLUSIONS)
            continue
        if kind == "modifier":
            kind, value = _MODIFIERS[source]
        elif kind == "protein":
            value = "meat" if source == "z mięsem" else "fish"
        elif kind == "goal":
            kind = "nutrition_goal"
            value = "high_protein" if source == "z dużą ilością białka" else "low_kcal"
        elif kind == "limit":
            kind, value = "time_limit", _time_limit(source)
        else:
            value = "quick"
        facts.append(Fact(kind, value, "required", source))
    return facts if end == len(tail) else None


def route_local_request(user_message: str) -> Compilation | None:
    """Return a decision only if the entire request is covered by the grammar."""
    text = unicodedata.normalize("NFC", user_message).casefold()
    text = " ".join(text.split())
    if text.endswith((".", "?", "!")):
        text = text[:-1]
    match = _REQUEST.fullmatch(text)
    if match is None:
        return None
    facts = _tail_facts(match["tail"] or "")
    if facts is None:
        return None
    for modifier in match["before"].split():
        kind, value = _MODIFIERS[modifier]
        facts.append(Fact(kind, value, "required", modifier))
    category = match["category"]
    facts.append(Fact("category", _CATEGORIES[category], "required", category))
    count = match["count"]
    if count is not None:
        facts.append(Fact("result_count", _COUNTS[count] if count in _COUNTS else int(count),
                          "required", count))
    return compile_interpretation(Interpretation("recipe", tuple(facts)))
