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
_FILTER_ADJECTIVES = _forms({
    "gluten": "bezglutenowy bezglutenowa bezglutenowe bezglutenową bezglutenowych",
    "lactose": "bezlaktozowy bezlaktozowa bezlaktozowe bezlaktozową bezlaktozowych",
})
_FISH_ADJECTIVES = "rybny rybna rybne rybną rybnych".split()
_AUDIENCES = {
    "dla wegan": ("diet", "vegan"),
    "dla wegetarian": ("diet", "vegetarian"),
    "dla pescetarian": ("diet", "pescetarian"),
    "dla mięsożercy": ("protein", "meat"),
    "dla mięsożerców": ("protein", "meat"),
}
_GOALS = _forms({
    "low_kcal": "lekki lekka lekkie lekką lekkich fit niskokaloryczny niskokaloryczna niskokaloryczne niskokaloryczną niskokalorycznych",
    "high_protein": "wysokobiałkowy wysokobiałkowa wysokobiałkowe wysokobiałkową wysokobiałkowych",
    "keto": "keto",
})
_QUICK = "szybki szybka szybkie szybką szybkich ekspresowy ekspresowa ekspresowe ekspresową".split()
_MODIFIERS = {
    **{word: ("diet", value) for word, value in _DIETS.items()},
    **{word: ("nutrition_goal", value) for word, value in _GOALS.items()},
    **{word: ("exclusion", value) for word, value in _FILTER_ADJECTIVES.items()},
    **dict.fromkeys(_FISH_ADJECTIVES, ("protein", "fish")),
    **dict.fromkeys(_QUICK, ("quick", "quick")),
}
_MODIFIER = _alternatives(_MODIFIERS)
_EXCLUSIONS = {"glutenu": "gluten", "laktozy": "lactose", "mięsa": "meat", "ryb": "fish"}
_HEAD = _alternatives(_EXCLUSIONS)
_EXCLUSION_LIST = rf"bez (?:{_HEAD})(?: (?:i|oraz) (?:bez )?(?:{_HEAD}))*"
_WAIVER = rf"nie (?:musi|muszą) być (?:bez (?:{_HEAD}|jaj|jajek)|{_alternatives(_FILTER_ADJECTIVES)})"
_FISH_PERMISSION = r"ryby (?:mogą być|są dozwolone)"
_FRONT_CLAUSE = re.compile(
    rf"(?:(?:coś )?(?P<exclusions>{_EXCLUSION_LIST})(?:, (?:ale )?(?P<permission>{_FISH_PERMISSION}))?"
    rf"(?:, na | i | oraz )|(?P<waiver>{_WAIVER}), )"
)
_FINAL_CLAUSE = re.compile(rf", (?:(?P<waiver>{_WAIVER})|(?:ale )?(?P<permission>{_FISH_PERMISSION}))$")
_AUDIENCE = _alternatives(_AUDIENCES)
_REQUEST = re.compile(
    rf"(?:(?:podaj|daj(?: mi)?|chcę|poproszę|proszę o|potrzebuję|wybierz|mam ochotę na) )?"
    rf"(?:(?P<count>[1-9][0-9]{{0,2}}|{_alternatives(_COUNTS)}) )?"
    rf"(?:(?:coś|przepis(?:u|y|ów)?|pomysł(?:y|ów)?|propozycj(?:ę|e|i)|dani(?:e|a)|dań)"
    rf"(?: (?P<audience>{_AUDIENCE}))? na )?"
    r"(?:(?:zwykły|zwykła|zwykłe|zwykłą) )?"
    rf"(?P<before>(?:(?:{_MODIFIER}) )*)"
    rf"(?P<category>{_alternatives(_CATEGORIES)})(?P<tail> .+)?"
)
_TAIL = re.compile(
    rf" (?:(?:i|oraz) )?(?:(?P<modifier>{_MODIFIER})|"
    rf"(?P<exclusions>{_EXCLUSION_LIST})|(?P<protein>z rybą|z rybami|z mięsem)|(?P<audience>{_AUDIENCE})|"
    r"(?P<goal>z dużą ilością białka|na redukcję|dla osoby na redukcji|mało kalorii)|"
    r"(?P<quick>na szybko)|(?P<limit>do (?:[1-9][0-9]{0,2} min(?:ut)?|pół godziny|godziny)"
    r"|(?:do przygotowania )?w (?:minutę|[1-9][0-9]{0,2} minut)))"
    r"(?= |$)"
)


def _time_limit(phrase):
    number = re.search(r"[0-9]+", phrase)
    if number:
        return int(number.group())
    return {"do pół godziny": 30, "do godziny": 60}.get(phrase, 1)


def _exclusion_facts(source):
    return [Fact("exclusion", _EXCLUSIONS[word], "required", source)
            for word in source.split() if word in _EXCLUSIONS]


def _clause_facts(clause):
    parts = clause.groupdict()
    facts = _exclusion_facts(parts["exclusions"]) if parts.get("exclusions") else []
    if parts["permission"]:
        facts.append(Fact("protein", "fish", "permitted", parts["permission"]))
    if parts["waiver"]:
        head = parts["waiver"].rsplit(" ", 1)[-1]
        value = _FILTER_ADJECTIVES.get(head) or _EXCLUSIONS.get(head)
        if value is None:
            facts.append(Fact("unsupported", "exclusion", "waived", parts["waiver"]))
        else:
            facts.append(Fact("exclusion", value, "waived", parts["waiver"]))
    return facts


def _tail_facts(tail):
    facts = []
    end = 0
    for match in _TAIL.finditer(tail):
        if match.start() != end:
            return None
        end = match.end()
        kind, source = match.lastgroup, match.group(match.lastgroup)
        if kind == "exclusions":
            facts.extend(_exclusion_facts(source))
            continue
        if kind == "modifier":
            kind, value = _MODIFIERS[source]
        elif kind == "audience":
            kind, value = _AUDIENCES[source]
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
    facts = []
    front = _FRONT_CLAUSE.match(text)
    if front:
        facts.extend(_clause_facts(front))
        text = text[front.end():]
    final = _FINAL_CLAUSE.search(text)
    if final:
        facts.extend(_clause_facts(final))
        text = text[:final.start()]
    match = _REQUEST.fullmatch(text)
    if match is None:
        return None
    tail_facts = _tail_facts(match["tail"] or "")
    if tail_facts is None:
        return None
    facts.extend(tail_facts)
    audience = match["audience"]
    if audience:
        kind, value = _AUDIENCES[audience]
        facts.append(Fact(kind, value, "required", audience))
    for modifier in match["before"].split():
        kind, value = _MODIFIERS[modifier]
        facts.append(Fact(kind, value, "required", modifier))
    category = match["category"]
    facts.append(Fact("category", _CATEGORIES[category], "required", category))
    count = match["count"]
    if count is not None:
        facts.append(Fact("result_count", _COUNTS[count] if count in _COUNTS else int(count),
                          "required", count))
    if any(fact.kind == "protein" and fact.status == "permitted" for fact in facts):
        exclusions = {fact.value for fact in facts if fact.kind == "exclusion" and fact.status == "required"}
        if "meat" not in exclusions:
            return None
        if "fish" in exclusions or any(fact.kind == "diet" and fact.value in {"vegan", "vegetarian"}
                                       for fact in facts):
            return Compilation("no_search")
    return compile_interpretation(Interpretation("recipe", tuple(facts)))
