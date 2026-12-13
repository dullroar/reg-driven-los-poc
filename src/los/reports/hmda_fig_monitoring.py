"""Convert restricted snapshot demographics to the FIG cells of one reporting role."""

from collections.abc import Mapping
from typing import Any

Cell = tuple[str, str]
BLANK: Cell = ("", "")
WITHHELD = "Your role does not read the monitoring information."
PARTY_ORDER = "The stored register row does not identify which party belongs in this reporting role."
# Appendix B treats electronic applications with video as in-person. The catalog's
# online channel does not distinguish them from electronic applications without video.
REMOTE_CHANNELS = frozenset({"mail", "telephone"})
ETHNICITY = {
    "hispanic_or_latino": "1",
    "mexican": "11",
    "puerto_rican": "12",
    "cuban": "13",
    "other_hispanic_or_latino": "14",
    "not_hispanic_or_latino": "2",
}
RACE = {
    "american_indian_or_alaska_native": "1",
    "asian": "2",
    "asian_indian": "21",
    "chinese": "22",
    "filipino": "23",
    "japanese": "24",
    "korean": "25",
    "vietnamese": "26",
    "other_asian": "27",
    "black_or_african_american": "3",
    "native_hawaiian_or_other_pacific_islander": "4",
    "native_hawaiian": "41",
    "guamanian_or_chamorro": "42",
    "samoan": "43",
    "other_pacific_islander": "44",
    "white": "5",
}
SEX = {"male": "1", "female": "2", "both": "6"}


def _value(text: str) -> Cell:
    return text, ""


def _missing(reason: str) -> Cell:
    return "", reason


def _dictionary(value: Any) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _category_cells(
    values: Mapping,
    name: str,
    codes: dict[str, str],
    other_keys: tuple[str, ...],
    decline: str,
    channel: str,
    absent: bool = False,
) -> list[Cell]:
    raw = _dictionary(values.get(name))
    chosen = raw.get("categories", [])
    fields = [_value(raw[key]) if isinstance(raw.get(key), str) and raw[key].strip() else BLANK for key in other_keys]
    observed = _dictionary(values.get("collected_by_observation_or_surname")).get(name)
    if observed is True and (absent or channel in REMOTE_CHANNELS or channel == "conflict"):
        return [
            _missing(f"The recorded {name} observation conflicts with the collection context."),
            *([BLANK] * (4 + len(fields))),
        ]
    translated = []
    if isinstance(chosen, list):
        for selected in chosen:
            if not isinstance(selected, (int, str)) or isinstance(selected, bool):
                break
            token = str(selected)
            value = token if token in codes.values() else codes.get(token)
            if not value:
                break
            if value not in translated:
                translated.append(value)
        else:
            if 0 < len(translated) <= 5:
                restricted = (
                    {"11", "12", "13", "14"}
                    if name == "ethnicity"
                    else {"21", "22", "23", "24", "25", "26", "27", "41", "42", "43", "44"}
                )
                cells = [
                    _missing(f"The observed {name} subcategory needs review.")
                    if observed is True and code in restricted
                    else _value(code)
                    for code in translated
                ]
                if observed is True:
                    fields = [
                        _missing(f"The observed {name} detail needs review.") if text else BLANK for text, _ in fields
                    ]
                return [*cells, *([BLANK] * (5 - len(translated))), *fields]
            if not chosen and any(text for text, _ in fields):
                # Text-only detail is reportable only as information supplied by the applicant.
                if observed is True:
                    fields = [
                        _missing(f"The observed {name} detail needs review.") if text else BLANK for text, _ in fields
                    ]
                return [*([BLANK] * 5), *fields]
            if (
                not chosen
                and (absent or _dictionary(values.get("applicant_declined")).get(name) is True)
                and (absent or channel in REMOTE_CHANNELS)
                and observed is not True
            ):
                return [_value(decline), *([BLANK] * (4 + len(fields)))]
    reason = (
        f"The recorded {name} selections do not map to five or fewer FIG codes."
        if chosen
        else f"No reportable {name} selection or applicable refusal is recorded for this party."
    )
    return [_missing(reason), *([BLANK] * 4), *fields]


def _sex(values: Mapping, channel: str, absent: bool = False) -> Cell:
    raw = values.get("sex")
    observed = _dictionary(values.get("collected_by_observation_or_surname")).get("sex")
    if observed is True and (absent or channel in REMOTE_CHANNELS or channel == "conflict"):
        return _missing("The recorded sex observation conflicts with the collection context.")
    if isinstance(raw, str) and raw in SEX:
        return _value(SEX[raw])
    declined = absent or raw == "not_provided" or _dictionary(values.get("applicant_declined")).get("sex") is True
    if declined and (absent or channel in REMOTE_CHANNELS) and observed is not True:
        return _value("3")
    return _missing("No reportable sex selection or applicable refusal is recorded for this party.")


def _observed(values: Mapping, name: str, channel: str = "", absent: bool = False) -> Cell:
    flag = _dictionary(values.get("collected_by_observation_or_surname")).get(name)
    if flag is True and (absent or channel in REMOTE_CHANNELS or channel == "conflict"):
        return _missing(f"The recorded {name} observation conflicts with the collection context.")
    if isinstance(flag, bool):
        return _value("1" if flag else "2")
    return _missing(f"The register has no visual-observation or surname indicator for {name} for this party.")


def role_cells(
    values: Mapping | None,
    *,
    co: bool,
    channel: str = "",
    not_applicable: bool = False,
    no_coapplicant: bool = False,
    missing_role: str = "",
    withheld: bool = False,
) -> dict[int, Cell]:
    """Use only this party's authorized values. A blank with no reason is a permitted blank."""
    eth = 25 if co else 19
    race = 41 if co else 33
    observed_eth, observed_race, sex, observed_sex, age = (32, 50, 52, 54, 56) if co else (31, 49, 51, 53, 55)
    all_fields = (*range(eth, eth + 6), *range(race, race + 8), observed_eth, observed_race, sex, observed_sex, age)
    if withheld:
        return dict.fromkeys(all_fields, _missing(WITHHELD))
    if missing_role:
        # Numeric first selections need identification. There is no basis to infer optional text from another party.
        return dict.fromkeys(all_fields, _missing(missing_role))
    if no_coapplicant or not_applicable:
        result = dict.fromkeys(all_fields, BLANK)
        codes = ("5", "8", "4", "5", "9999") if no_coapplicant else ("4", "7", "3", "4", "8888")
        for i, code in zip((eth, race, observed_eth, sex, age), codes, strict=True):
            result[i] = _value(code)
        result[observed_race] = result[observed_sex] = result[observed_eth]
        return result

    values = values or {}
    raw_context = values.get("collection_context")
    context = _dictionary(raw_context)
    scoped_channel = context.get("channel")
    scoped_present = context.get("present")
    compatible = {
        "in_person": {"in_person"},
        "mail": {"mail"},
        "telephone": {"telephone"},
        "online": {"online_video", "online_no_video"},
    }
    malformed = (
        ("collection_context" in values and not isinstance(raw_context, Mapping))
        or (
            "channel" in context
            and (
                not isinstance(scoped_channel, str)
                or scoped_channel not in {"in_person", "mail", "telephone", "online_video", "online_no_video"}
            )
        )
        or ("present" in context and type(scoped_present) is not bool)
        or bool(set(context) - {"channel", "present"})
    )
    conflict = malformed or bool(scoped_channel and channel and scoped_channel not in compatible.get(channel, set()))
    if scoped_present is False and scoped_channel in ("in_person", "online_video"):
        conflict = True
    if scoped_channel and not conflict:
        channel = "mail" if scoped_channel == "online_no_video" else scoped_channel
    elif conflict:
        channel = "conflict"
    absent = co and scoped_present is False and not conflict
    result = dict(
        zip(
            range(eth, eth + 6),
            _category_cells(values, "ethnicity", ETHNICITY, ("other_hispanic_or_latino",), "3", channel, absent),
            strict=True,
        )
    )
    result.update(
        zip(
            range(race, race + 8),
            _category_cells(
                values,
                "race",
                RACE,
                ("american_indian_or_alaska_native_tribe", "other_asian", "other_pacific_islander"),
                "6",
                channel,
                absent,
            ),
            strict=True,
        )
    )
    result[sex] = _sex(values, channel, absent)
    for number, name in ((observed_eth, "ethnicity"), (observed_race, "race"), (observed_sex, "sex")):
        result[number] = _observed(values, name, channel, absent)
    actual_age = values.get("age")
    result[age] = (
        _value(str(actual_age))
        if isinstance(actual_age, int) and not isinstance(actual_age, bool) and 0 <= actual_age < 8888
        else _missing("Age at application is not recorded for this party.")
    )
    return result
