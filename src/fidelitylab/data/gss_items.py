"""GSS 2022 items used as the fidelity benchmark.

Option codes are the numeric codes in ``GSS2022.dta``. Option labels match that
file's value labels, with unlabeled interior points of showcard scales written
as the punch the respondent saw. Question stems follow the GSS 2022 codebook.
Where the codebook prints a shared lead-in once and then abbreviates it, the
lead-in is restored so a model sees the question a respondent was asked.

``trust``, ``helpful``, and ``fair`` are omitted. The 2022 codebook says those
legacy variables were replaced in web mode by ``*V`` / ``*NV`` splits and are
sensitive to mode of interview, so the legacy column is not the cross-section.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ItemOption:
    code: int
    label: str


@dataclass(frozen=True)
class GssItem:
    variable: str
    topic: str
    text: str
    options: tuple[ItemOption, ...]


STEM_NOTE = (
    "Stems follow the GSS 2022 codebook variable labels. Shared series lead-ins "
    "that the codebook abbreviates after the first item are restored. Option "
    "codes and labels are the value labels on GSS2022.dta. Interior points of "
    "EQWLTH, HELPPOOR, and HELPNOT that have no value label are the showcard punches."
)

EXCLUDED: dict[str, str] = {
    "trust": (
        "2022 codebook: TRUST is mode-sensitive and is replaced in the web "
        "interview by TRUSTV/TRUSTNV, so the legacy column is not the full cross-section."
    ),
    "helpful": "Same mode split as TRUST (HELPFULV/HELPFULNV).",
    "fair": "Same mode split as TRUST (FAIRV/FAIRNV).",
}

_CONFIDENCE_LEAD = (
    "I am going to name some institutions in this country. As far as the people running "
    "these institutions are concerned, would you say you have a great deal of confidence, "
    "only some confidence, or hardly any confidence at all in them? "
)
_CONFIDENCE_OPTIONS = (
    ItemOption(1, "A great deal"),
    ItemOption(2, "Only some"),
    ItemOption(3, "Hardly any"),
)
_SPENDING_LEAD = (
    "We are faced with many problems in this country, none of which can be solved easily "
    "or inexpensively. I'm going to name some of these problems, and for each one I'd like "
    "you to tell me whether you think we're spending too much money on it, too little money, "
    "or about the right amount. "
)
_SPENDING_OPTIONS = (
    ItemOption(1, "Too little"),
    ItemOption(2, "About right"),
    ItemOption(3, "Too much"),
)
_AGREE4 = (
    ItemOption(1, "Strongly agree"),
    ItemOption(2, "Agree"),
    ItemOption(3, "Disagree"),
    ItemOption(4, "Strongly disagree"),
)


def _confidence(variable: str, institution: str) -> GssItem:
    return GssItem(
        variable=variable,
        topic="confidence",
        text=_CONFIDENCE_LEAD + institution,
        options=_CONFIDENCE_OPTIONS,
    )


def _spending(variable: str, program: str) -> GssItem:
    return GssItem(
        variable=variable,
        topic="spending",
        text=_SPENDING_LEAD + program,
        options=_SPENDING_OPTIONS,
    )


def gss_items() -> tuple[GssItem, ...]:
    return (
        GssItem(
            "happy",
            "wellbeing",
            "Taken all together, how would you say things are these days — would you say "
            "that you are very happy, pretty happy, or not too happy?",
            (
                ItemOption(1, "Very happy"),
                ItemOption(2, "Pretty happy"),
                ItemOption(3, "Not too happy"),
            ),
        ),
        GssItem(
            "life",
            "wellbeing",
            "In general, do you find life exciting, pretty routine, or dull?",
            (
                ItemOption(1, "Exciting"),
                ItemOption(2, "Routine"),
                ItemOption(3, "Dull"),
            ),
        ),
        GssItem(
            "health",
            "wellbeing",
            "Would you say your own health, in general, is excellent, good, fair, or poor?",
            (
                ItemOption(1, "Excellent"),
                ItemOption(2, "Good"),
                ItemOption(3, "Fair"),
                ItemOption(4, "Poor"),
            ),
        ),
        GssItem(
            "satfin",
            "wellbeing",
            "We are interested in how people are getting along financially these days. "
            "So far as you and your family are concerned, would you say that you are pretty "
            "well satisfied with your present financial situation, more or less satisfied, "
            "or not satisfied at all?",
            (
                ItemOption(1, "Pretty well satisfied"),
                ItemOption(2, "More or less satisfied"),
                ItemOption(3, "Not satisfied at all"),
            ),
        ),
        GssItem(
            "satjob",
            "wellbeing",
            "On the whole, how satisfied are you with the work you do — would you say you are "
            "very satisfied, moderately satisfied, a little dissatisfied, or very dissatisfied?",
            (
                ItemOption(1, "Very satisfied"),
                ItemOption(2, "Moderately satisfied"),
                ItemOption(3, "A little dissatisfied"),
                ItemOption(4, "Very dissatisfied"),
            ),
        ),
        _confidence("confinan", "Banks and financial institutions."),
        _confidence("conbus", "Major companies."),
        _confidence("conmedic", "Medicine."),
        _confidence("coneduc", "Education."),
        _confidence("conpress", "The press."),
        _confidence("contv", "TV."),
        _confidence("conlegis", "Congress."),
        _confidence("confed", "The executive branch of the federal government."),
        _spending("natheal", "Improving and protecting the nation's health."),
        _spending("nateduc", "Improving the nation's education system."),
        _spending("natenvir", "Improving and protecting the environment."),
        _spending("natcity", "Solving the problems of big cities."),
        _spending("natcrime", "Halting the rising crime rate."),
        _spending("natfare", "Welfare."),
        GssItem(
            "eqwlth",
            "government",
            "Some people think that the government in Washington ought to reduce the income "
            "differences between the rich and the poor, perhaps by raising the taxes of wealthy "
            "families or by giving income assistance to the poor. Others think that the government "
            "should not concern itself with reducing this income difference between the rich and "
            "the poor. On a scale from 1 to 7 — where 1 means the government ought to reduce the "
            "income differences and 7 means the government should not concern itself with reducing "
            "income differences — what score comes closest to the way you feel?",
            (
                ItemOption(1, "1 — government should reduce income differences"),
                ItemOption(2, "2"),
                ItemOption(3, "3"),
                ItemOption(4, "4"),
                ItemOption(5, "5"),
                ItemOption(6, "6"),
                ItemOption(
                    7, "7 — government should not concern itself with reducing income differences"
                ),
            ),
        ),
        GssItem(
            "helppoor",
            "government",
            "Some people think that the government in Washington should do everything possible to "
            "improve the standard of living of all poor Americans; they are at point 1. Other people "
            "think it is not the government's responsibility, and that each person should take care "
            "of himself; they are at point 5. Where would you place yourself on this scale?",
            (
                ItemOption(1, "1 — government should help"),
                ItemOption(2, "2"),
                ItemOption(3, "3 — agree with both"),
                ItemOption(4, "4"),
                ItemOption(5, "5 — people should care for themselves"),
            ),
        ),
        GssItem(
            "helpnot",
            "government",
            "Some people think that the government in Washington is trying to do too many things "
            "that should be left to individuals and private businesses. Others disagree and think "
            "that the government should do even more to solve our country's problems. Still others "
            "have opinions somewhere in between. Where would you place yourself on this scale, from "
            "1 (government should do more) to 5 (government does too much)?",
            (
                ItemOption(1, "1 — government should do more"),
                ItemOption(2, "2"),
                ItemOption(3, "3 — agree with both"),
                ItemOption(4, "4"),
                ItemOption(5, "5 — government does too much"),
            ),
        ),
        GssItem(
            "tax",
            "government",
            "Do you consider the amount of federal income tax which you have to pay as too high, "
            "about right, or too low?",
            (
                ItemOption(1, "Too high"),
                ItemOption(2, "About right"),
                ItemOption(3, "Too low"),
            ),
        ),
        GssItem(
            "fechld",
            "gender",
            "To what extent do you agree or disagree with the following statement? A working mother "
            "can establish just as warm and secure a relationship with her children as a mother who "
            "does not work.",
            _AGREE4,
        ),
        GssItem(
            "fefam",
            "gender",
            "To what extent do you agree or disagree with the following statement? It is much better "
            "for everyone involved if the man is the achiever outside the home and the woman takes "
            "care of the home and family.",
            _AGREE4,
        ),
        GssItem(
            "fehire",
            "gender",
            "Because of past discrimination, employers should make special efforts to hire and "
            "promote qualified women. Do you strongly agree, agree, neither agree nor disagree, "
            "disagree, or strongly disagree?",
            (
                ItemOption(1, "Strongly agree"),
                ItemOption(2, "Agree"),
                ItemOption(3, "Neither agree nor disagree"),
                ItemOption(4, "Disagree"),
                ItemOption(5, "Strongly disagree"),
            ),
        ),
        GssItem(
            "fear",
            "safety",
            "Is there any area right around here — that is, within a mile — where you would be "
            "afraid to walk alone at night?",
            (ItemOption(1, "Yes"), ItemOption(2, "No")),
        ),
        GssItem(
            "gunlaw",
            "safety",
            "Would you favor or oppose a law which would require a person to obtain a police permit "
            "before he or she could buy a gun?",
            (ItemOption(1, "Favor"), ItemOption(2, "Oppose")),
        ),
        GssItem(
            "cappun",
            "safety",
            "Do you favor or oppose the death penalty for persons convicted of murder?",
            (ItemOption(1, "Favor"), ItemOption(2, "Oppose")),
        ),
    )
