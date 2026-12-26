# -*- coding: utf-8 -*-
"""`krokai facts` - a bank of facts SLICED from the exhibits, and the check of every draft sentence that cites one.

THE PROBLEM (K046)
------------------
krokai checks the words a draft QUOTES from the law. The facts a petition ASSERTS about its evidence - a date of
employment, a salary, a name, a count - were checked by nothing. The obvious check, «is every number of the sentence
somewhere in the cited exhibit», is blind to the error that costs most: a value swapped between two entities of the
SAME exhibit (two employers on one résumé, two letters in one bundle) is «somewhere in the exhibit» every time.

So a fact is banked the way a quotation is: `krokai facts add` SLICES the passage out of the exhibit between two
anchors - the words are never typed - and the draft sentence carries the entry's id, `[F-012]`. `check` then holds the
sentence to that slice: every date, amount, number and name of the sentence must stand INSIDE the slice, and the
exhibit the sentence cites must be the entry's.

This module is the token layer (what counts as a fact in a sentence, and when a slice holds it) plus the bank file
and the check; `cli.py` wires `facts add` / `facts list`, `run.py` calls `check_drafts` from `check`.
"""
from __future__ import annotations

import bisect
import collections
import hashlib
import io
import os
import re
import time
from decimal import Decimal, InvalidOperation

from .factbank import _ENTRY_RE, _FIELD_RE, fid, read_bank, row_slices  # noqa: F401 - K403: the bank's reader
from .factbank import role_slices, slices_of
from .normalize import normalise, strip_markdown

AMOUNT, DATE, NUMBER, NAME = "amount", "date", "number", "name"

# ----------------------------------------------------------------------------------------------- dates
_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9,
           "oct": 10, "nov": 11, "dec": 12}
_MON = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
        r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
_DAY = r"(?P<d>[0-3]?\d)(?:st|nd|rd|th)?"
_YR = r"(?P<y>(?:19|20)\d{2})"
# Longest shapes first: each match masks its span, so «January 5, 2020» is one date, never a month-year plus a number.
_DATE_RES = (
    re.compile(r"\b(?P<mon>%s)\.?\s+%s,?\s+%s\b" % (_MON, _DAY, _YR), re.I),            # January 5, 2020
    re.compile(r"\b%s\s+(?:day\s+)?(?:of\s+)?(?P<mon>%s)\.?,?\s+%s\b" % (_DAY, _MON, _YR), re.I),  # 5 January 2020
    re.compile(r"(?<![\d.])%s-(?P<m>[01]?\d)-(?P<d>[0-3]?\d)(?![\d])" % _YR),              # 2020-01-05
    re.compile(r"(?<![\d/.])(?P<m>[01]?\d)[/-](?P<d>[0-3]?\d)[/-](?P<y>(?:19|20)?\d{2})(?![\d/])"),  # 01/05/2020 (US)
    re.compile(r"(?<![\d.])(?P<d>[0-3]?\d)\.(?P<m>[01]?\d)\.(?P<y>(?:19|20)\d{2})(?![\d])"),  # 05.01.2020 (day first)
    re.compile(r"\b(?P<mon>%s)\.?,?\s+%s\b" % (_MON, _YR), re.I),                         # January 2020
    re.compile(r"(?<![\d/.])(?P<m>[01]?\d)/%s(?![\d])" % _YR),                             # 01/2020
)
_YEAR_RE = re.compile(r"(?<![\w.,/])(?:19|20)\d{2}(?![\w/]|[.,]\d)")


def _date_of(m):
    """(y, m, d) with None for a part the shape does not carry; None when the match is not a date."""
    g = m.groupdict()
    mon = g.get("mon")
    if mon is not None:
        if not mon[0].isupper():
            return None                    # «may 2020» - the verb, not the month
        mo = _MONTHS[mon[:3].lower()]
    else:
        mo = int(g["m"])
    y = g["y"]
    y = int(y) if len(y) == 4 else (2000 + int(y) if int(y) < 50 else 1900 + int(y))
    d = int(g["d"]) if g.get("d") else None
    if not 1 <= mo <= 12 or (d is not None and not 1 <= d <= 31):
        return None
    return (y, mo, d)


# --------------------------------------------------------------------------------------------- amounts
# 🔴 K382d (the figure probe, measured through `check` on main bf125b6): a figure grouped the Indian way («12,00,000»,
# lakh and crore) gave the sentence NO token - «Rs. 13,00,000 [F-001]» passed against a slice printing «12,00,000»,
# and «Rs. 1,200,000» read red there; a slice grouping thousands with a space («98 765», a Russian table - a no-break
# or narrow space folds to one) held «98» and «765», never «98,765». The same digits in another grouping are one
# value. A sentence reads a space-grouped figure only beside a currency (an amount below); a bare «12 345» stays two
# numbers, as before. 🔴 K443 (D13): lakh and crore ARE multipliers now - «Rs. 12 lakh» read 🟢 against a slice
# printing «Rs. 12 crore» (100 times more, filing code 0), both read as 12; K439x computes million and billion, so the
# «never computed» reason fell. 1 lakh = 1,00,000, 1 crore = 1,00,00,000 (en.wikipedia «Indian numbering system»).
_INDIAN = r"\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?"
_SPACED = r"\d{1,3}(?: \d{3})+(?:[.,]\d+)?"          # a comma after space groups is the decimal mark: 98 765,4
# 🔴 K443 (D5): a decimal COMMA - «€3,5 million» read as «€3» (the «,5 million» dropped) and passed against «€3 per
# ticket»; «3,5 млн руб.» never held «RUB 3.5 million». A comma followed by one or two digits (never a thousands group)
# is a decimal mark beside a currency, a scale word or a percent - the shapes that take `_NUM` or `_DC` below; a bare
# «3,5» is no number and the net (`_LIT_RE`) names it. NIST SP 811 §10.5.3: «the comma is widely used as the decimal
# marker outside the United States» (read 2026-12-26).
_DC = r"\d{1,3},\d{1,2}(?![\d]|,\d)"
_NUM = r"(?P<n>%s|\d{1,3}(?:,\d{3})+(?:\.\d+)?|%s|%s|\d+(?:\.\d+)?)" % (_INDIAN, _SPACED, _DC)
# Case-blind words: «$45 Million» read as 45 dollars before K046's probe found it in a filed exhibit.
# 🔴 K439x (K439w's read of the commercial-success criterion, reproduced through `check` on a copy of its sample matter):
# a COUNT with a scale word was read as its digits alone - «42.3 million streams» stood 42.3 and read NOT_IN_SLICE
# against a slice printing «42,300,000» (and «2,100,000 copies» against «2.1 million copies»), while «2.1 thousand
# copies» passed against «2.1 million» on the bare digits. A count takes its scale like an amount does; a word scale is
# ONE value, a glued letter («42.3M», «5K») holds either reading - it may be a unit (metres, kelvin, molar, a company
# «3M»). A Russian original prints «млн», «млрд», «тыс.». «a $5-million grant»: a hyphen joins a word scale too.
# 🔴 K443: «3,5 Mio. €» was no figure at all (NOTHING_TO_HOLD - «states no number»): German «Mio.» / «Mrd.» (DIN
# 5008, de.wikipedia «Million») are scale words; lakh / lac / crore / LPA (lakh per annum) too (D13, above). Never «cr»
# (course credits) or «L» (litres). A year followed by a scale WORD is a count («1998 million copies», D9).
_SCALE_WORDS = r"(?i:million|billion|thousand|mln|bn|млн|млрд|lakhs?|lacs?|crores?|lpa)\b|(?i:тыс|mio|mrd)\b\.?"
_MULT = r"(?:(?:\s*|-)(?P<mult>%s)|\s*(?P<mlet>[KkMm])(?![A-Za-zА-яЁё]))?" % _SCALE_WORDS
# 🔴 K439x (the same read, on the same copy): an amount was held by its VALUE alone - «$312 million» read 🟢 SUPPORTED
# against a slice printing «RUB 312,000,000», «€7,950,000» against «$7,950,000»: a wrong currency passed in every
# criterion. Each amount keeps its currency marker, read as `salary._CUR` reads it (K439u: «C$» / «A$» are no US
# dollars, «Canadian dollars» neither; «US$» is); `SliceIndex.holds` says when a slice's marker holds a sentence's.
_DOLLAR_PRE = {"US": "USD", "U.S.": "USD", "C": "CAD", "CA": "CAD", "Can": "CAD", "CAN": "CAD", "CDN": "CAD",
               "A": "AUD", "AU": "AUD", "HK": "HKD", "NZ": "NZD", "S": "SGD", "SG": "SGD"}
_CODES = {"USD": "USD", "EUR": "EUR", "GBP": "GBP", "RUB": "RUB", "INR": "INR", "RS": "INR", "RS.": "INR",
          "CAD": "CAD", "AUD": "AUD", "HKD": "HKD", "NZD": "NZD", "SGD": "SGD", "CNY": "CNY", "RMB": "CNY",
          "JPY": "JPY"}
_SYMBOLS = {"€": "EUR", "£": "GBP", "₽": "RUB", "₹": "INR"}
_WORDS = {"euro": "EUR", "ruble": "RUB", "rouble": "RUB", "rupee": "INR", "yen": "JPY", "yuan": "CNY"}
_ADJ = {"us": "USD", "u.s.": "USD", "u.s": "USD", "canadian": "CAD", "australian": "AUD", "hong kong": "HKD",
        "new zealand": "NZD", "singapore": "SGD"}
_DOLLARS = frozenset(("USD", "CAD", "AUD", "HKD", "NZD", "SGD"))
_CODE_RX = r"USD|EUR|GBP|RUB|INR|CAD|AUD|HKD|NZD|SGD|CNY|RMB|JPY"
# 🔴 K443 (D8): «USD 100» read 🟢 against «CHF 100», «EUR 100» against «100 KRW» - a code outside the 13 above left the
# slice's figure BARE, and a bare figure holds every currency. Every other active code of ISO 4217 List One (SIX, the
# maintenance agency, published 2026-09-17, 178 codes, read 2026-12-26) is a currency - except the codes that are
# English words or common capitals (ALL, AMD, BAM, BOB, CUP, CVE, GEL, MAD, MOP, NAD, PEN, SOS, TOP, TRY) and USN, XTS,
# XXX (no currencies). These are read in CAPITALS only, before a figure and after it.
_ISO_MORE = (
    "AED AFN AOA ARS AWG AZN BBD BDT BHD BIF BMD BND BOV BRL BSD BTN BWP BYN BZD CDF CHE CHF CHW CLF CLP COP COU CRC "
    "CZK DJF DKK DOP DZD EGP ERN ETB FJD FKP GHS GIP GMD GNF GTQ GYD HNL HTG HUF IDR ILS IQD IRR ISK JMD JOD KES KGS "
    "KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD MDL MGA MKD MMK MNT MRU MUR MVR MWK MXN MXV MYR MZN NGN NIO "
    "NOK NPR OMR PAB PGK PHP PKR PLN PYG QAR RON RSD RWF SAR SBD SCR SDG SEK SHP SLE SRD SSP STN SVC SYP SZL THB TJS "
    "TMT TND TTD TWD TZS UAH UGX UYI UYU UYW UZS VED VES VND VUV WST XAD XAF XAG XAU XBA XBB XBC XBD XCD XCG XDR XOF "
    "XPD XPF XPT XSU XUA YER ZAR ZMW ZWG").split()
_CODES.update((c, c) for c in _ISO_MORE)
_MORE_RX = "|".join(_ISO_MORE)
_ALL_CODES_RX = "%s|%s" % (_CODE_RX, _MORE_RX)
_AMOUNT_RES = (
    # a «$» glued to letters is that country's dollar («C$100» read as «$100» - US dollars - before K439x).
    # 🔴 K443 (D7): «CAD $700» and «$700 CAD» held a sentence's «US$700» - the code beside a «$» names that dollar.
    re.compile(r"(?<![A-Za-z])(?:(?P<pre3>%s)\s|(?P<pre>US|U\.S\.)\s?|(?P<pre2>[A-Z][A-Za-z]{0,2}))?\$\s?%s%s"
               r"(?:\s?(?P<post>%s)\b)?" % (_ALL_CODES_RX, _NUM, _MULT, _ALL_CODES_RX)),
    re.compile(r"\b(?P<code>%s|Rs\.?)\s?%s%s" % (_ALL_CODES_RX, _NUM, _MULT)),     # K382d: India's «Rs.» and INR
    re.compile("(?P<sym>[€£₽₹])\\s?%s%s" % (_NUM, _MULT)),
    re.compile(r"(?<![\w.,])%s%s\s*(?:(?P<acode>%s|(?-i:%s))\b|(?:(?P<adj>U\.?S\.?|Canadian|Australian|Hong Kong|"
               r"New Zealand|Singapore)\s+)?(?P<dol>dollars?)\b|(?P<aword>euro|ruble|rouble|rupee|yen|yuan)s?\b|"
               r"(?P<rub>руб(?:л[а-яё]*|\.|(?![а-яё])))|(?P<asym>[€£₽₹]))" % (_NUM, _MULT, _CODE_RX, _MORE_RX), re.I),
)
_MULTS = {"thousand": 10 ** 3, "k": 10 ** 3, "million": 10 ** 6, "mln": 10 ** 6, "m": 10 ** 6,
          "billion": 10 ** 9, "bn": 10 ** 9, "тыс": 10 ** 3, "млн": 10 ** 6, "млрд": 10 ** 9,
          "mio": 10 ** 6, "mrd": 10 ** 9, "lakh": 10 ** 5, "lakhs": 10 ** 5, "lac": 10 ** 5, "lacs": 10 ** 5,
          "lpa": 10 ** 5, "crore": 10 ** 7, "crores": 10 ** 7}


def _value(n, mult=None):
    # K382d: a space-grouped figure takes a comma as its decimal mark («98 765,4»); every other comma groups digits -
    # K443 (D5): except one followed by one or two digits alone («3,5» = 3.5; it was 35)
    if " " in n or re.fullmatch(r"\d{1,3},\d{1,2}", n):
        s = n.replace(" ", "").replace(",", ".")
    else:
        s = n.replace(",", "")
    try:
        v = Decimal(s)
    except InvalidOperation:
        return None
    if mult:
        v *= _MULTS[mult.lower().rstrip(".")]
    return v.normalize()


def _mult(m):
    return m.group("mult") or m.group("mlet")


def _cur(m):
    """The currency marker of an amount match (K439x): an ISO code, «$» for a dollar sign or the word «dollars» standing
    alone, «<letters>$» for a dollar of a prefix krokai does not know («R$», «MX$»)."""
    g = m.groupdict()
    if g.get("post") or g.get("pre3"):              # K443 (D7): «$700 CAD», «CAD $700»
        return _CODES[(g.get("post") or g["pre3"]).upper()]
    if g.get("pre"):
        return "USD"
    if g.get("pre2"):
        return _DOLLAR_PRE.get(g["pre2"]) or _CODES.get(g["pre2"]) or g["pre2"] + "$"     # K443: «CAD$700»
    if "pre" in g:
        return "$"
    if g.get("code"):
        return _CODES[g["code"].upper()]
    if g.get("sym") or g.get("asym"):
        return _SYMBOLS[g.get("sym") or g.get("asym")]
    if g.get("acode"):
        return _CODES[g["acode"].upper()]
    if g.get("dol"):
        return _ADJ.get(re.sub(r"\s+", " ", g["adj"]).lower()) if g.get("adj") else "$"
    if g.get("aword"):
        return _WORDS[g["aword"].lower()]
    return "RUB" if g.get("rub") else None


BARE = ""                               # K439x: a figure the slice prints with no currency beside it


def same_currency(said, printed):
    """K439x: does a slice's marker (`printed`, BARE for none) hold a sentence amount's (`said`)? Bare holds every
    currency (a figure under a currency header: «rubles: 98 765», K382d); the same marker holds; a «$» the slice prints
    alone is ITS country's dollar - «within a country the dollar/peso sign may be used alone» (Wikipedia «Dollar sign»,
    read 2026-12-25) - so it holds any dollar a sentence names; the sentence's own «$» is the US dollar (the petition is
    filed in the United States), held by «USD» / «US$». Anything else - «RUB» against «$», «C$» against «$» - does not."""
    if printed == BARE or said is None or said == printed:
        return True
    if printed == "$":
        return said in _DOLLARS or said.endswith("$")
    return said == "$" and printed == "USD"


# --------------------------------------------------------------------------------------------- numbers
# 🔴 K443 (D2, D3): the look-behind refused EVERY digit after a hyphen - a range's upper end was dropped («$2-3 million»
# held by «$2-4 million», «200-300 units» by «200-400 units») and so was the figure of «-15%». A digit after a hyphen
# is refused only when a LETTER stands before the hyphen («COVID-19», «H-1B»); «2-3», « -15», «(-15» are read.
_LB = r"(?<![\w.,/])(?<![^\W\d_]-)"
_NUMBER_RE = re.compile(r"%s(?P<n>%s|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w/]|[.,]\d)" % (_LB, _INDIAN))
# K439x: a count with its scale - a word («42.3 million», «a 5-million», «312 млн») or a letter glued to the digits
# («42.3M»); a letter after a space stays the bare number it was («5 m» - metres). K443: a decimal comma with a scale
# («3,5 Mio.», D5).
_COUNT_RE = re.compile(r"%s(?P<n>%s|\d{1,3}(?:,\d{3})+(?:\.\d+)?|%s|\d+(?:\.\d+)?)"
                       r"(?:(?:\s*|-)(?P<mult>%s)|(?P<mlet>[KkMm])(?![A-Za-zА-яЁё]))" % (_LB, _INDIAN, _DC, _SCALE_WORDS))
# 🔴 K443 (D4): «15%» read as the bare number 15 and passed against «15 units»; «-15%» was dropped. A percent is held by
# the slice's same value printed as a percent, or by a bare value in a slice that prints «%» / «percent» alone (a
# column header «Market share (%)»). Read before the years and counts; never a currency (never in `SliceIndex.marks`).
_PCT_RE = re.compile(r"%s(?P<n>%s|\d{1,3}(?:,\d{3})+(?:\.\d+)?|%s|\d+(?:\.\d+)?)(?:\s?%%|-?\s*(?i:percent|per\s?cent|"
                     r"pct)\b)" % (_LB, _INDIAN, _DC))
_PCT_HEAD_RE = re.compile(r"%|(?i:\bpercent(?:age)?\b|\bper\s?cent\b)")
# K443: a contracted year pair - «FY 2019-20», «1900-11», «1801-2» (GPO Style Manual 2016, rule 12.9(c)): the second
# part is a year; the new look-behind would otherwise read it as the number 20.
_YEAR_PAIR_RE = re.compile(r"(?<![\w.,/])((?:19|20)\d{2})-(\d{1,2})(?![\w/]|[.,]\d)")
_WORD_SCALE_AFTER = re.compile(r"(?:\s*|-)(?:%s)" % _SCALE_WORDS)        # K443 (D9): «1998 million» is a count
# K443 (D11): «On page 22 *Million Views* appeared» read «22 Million» - a figure after page / pages / p. / pp. takes
# no scale word (codex's K439x6 finding, reproduced).
_PAGE_BEFORE_RE = re.compile(r"(?i)(?:\bpages?|\bpp?\.)\s*$")
# 🔴 K443 (D12, THE NET): «1.234.568 €» fits no number shape - every pass dropped it and the sentence read 🟢 against a
# slice printing «1.234.567 €»; «3,5 Mio. €» read «states no number». A digit group with dots or commas inside that no
# pass reads (German dot grouping, a bare «3,5», «3.11.2») is a figure krokai cannot read: held only by the same
# characters in the slice, else named «a notation krokai does not read» - never dropped. A pointer («Section 2.3.1»,
# «Table 4.2») is no figure, as a page is not.
_LIT_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)+(?![\w]|[.,]\d)")
_POINTER_BEFORE_RE = re.compile(r"(?i)\b(?:sections?|sec|chapters?|ch|parts?|tables?|figures?|figs?|appendix|annex|"
                                r"items?|paragraphs?|paras?|rules?|steps?)\.?\s*$")
# K443 (D2): the gap between a range's two ends - a hyphen (an en dash folds to it), «to», «and» after «between»
_RANGE_GAP_RE = re.compile(r"\s*-\s*|\s+to\s+|\s+and\s+", re.I)
_BETWEEN_RE = re.compile(r"(?i)\bbetween\s+$")
# A lower end takes the upper end's scale only when it is a short figure: GPO 12.24 prints «$10 to $20 million» and
# «$1¼ to $1½ billion», but also «$500,000 to $1 million» - a full figure keeps its own value.
_SHORT_RE = re.compile(r"\d{1,3}(?:\.\d+)?|\d{1,3},\d{1,2}")
# K443 (D10): «2,» + a line break + «500» - `normalise` folds the break, so the bank stores «2, 500»
_SPLIT_GROUP_RE = re.compile(r"(?<![\d.,])\d{1,3}(?:, \d{3})+(?![\d]|[.,]\d)")
_YEARISH = re.compile(r"(?:19|20)\d{2}")
# Every digit run of a SLICE, whatever stands around it: the slice side is forgiving on purpose - a value the slice
# holds in any shape counts as held (a false alarm costs more trust than the rare coincidental hit costs recall).
_ANY_NUM_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
# K382d: a slice's Indian- or space-grouped figure is ALSO held whole («12,00,000» -> 1200000 beside 12 and 0)
_GROUPED_RE = re.compile(r"(?<![\d.,])(?:%s|%s)(?!\d)" % (_INDIAN, _SPACED))

# ----------------------------------------------------------------------------------------------- names
_NAME_RE = re.compile("(?<![\\w'’-])([A-Z][A-Za-z'’-]*[A-Za-z]|[A-Z]{2,})(?![\\w])")
_WORD_RE = re.compile("[A-Za-z][A-Za-z'’-]*")
# Capitalised words that are not names: function words a sentence opens with, the roles and documents of a petition,
# titles. A word missing here costs a false alarm the drafter sees and the measurement counts (K046 probe). K382d:
# India's pay words «Rs», «INR», «LPA», «CTC» (the figure probe read «Rs» and «CTC» as names).
STOP = frozenset("""
rs inr lpa ctc
a an the this that these those there here it its he she his her hers him they them their we our us you your i my me
and or but nor so yet for as at by in into of on onto to from with within without upon over under about after before
during since until while when where which who whom whose what why how if then than though although because once
also further furthermore moreover however therefore thus accordingly additionally similarly finally notably
specifically indeed importantly overall here further first second third fourth fifth next last later prior
not no yes all any each every both either neither some such other another many most more much few several only
mr mrs ms dr prof professor sir madam mx jr sr phd ph md mba ms ma ba bs llc inc corp co ltd plc gmbh llp lp pc
petitioner petitioners beneficiary beneficiaries applicant applicants respondent employer employee alien noncitizen
uscis dhs dol doj eoir aao bia ina cfr usc us u.s fed reg stat pub l no nos vol pp p para
exhibit exhibits exh ex tab tabs appendix annex attachment enclosure form forms section sections part chapter volume
letter letters evidence document documents record records report reports statement statements declaration affidavit
policy manual memo memorandum matter decision opinion brief petition petitions application case
national interest waiver niw eb eb-2 eb-1 eb-1a eb-1b o-1 h-1b f-1 j-1 i-140 i-485 i-129 i-765 i-131 i-20 i-94
united states america american federal state department labor homeland security immigration nationality act
citizenship services service court circuit district board appeals office administrative
january february march april may june july august september october november december
monday tuesday wednesday thursday friday saturday sunday
see id cf eg ie et al etc ibid supra infra accord compare note notes footnote
""".split())


def _mask(s, a, b):
    return s[:a] + " " * (b - a) + s[b:]


def _mask_all(s, spans):
    """`s` with every (a, b) of `spans` blanked, in one copy. K443: `_mask` per match copied the whole string for each -
    fine on a sentence, quadratic on a whole exhibit, which `SliceIndex` reads (`exhibit_figures`, `facts import`)."""
    if not spans:
        return s
    out, last = [], 0
    for a, b in sorted(spans):
        a = max(a, last)
        if b <= a:
            continue
        out.append(s[last:a])
        out.append(" " * (b - a))
        last = b
    out.append(s[last:])
    return "".join(out)


# A period after one of these is not a stop: «Dr. Elena Varga» keeps «Elena» (K046 smoke test: it was dropped).
# K382d: India's «Rs.» - `check` cut «Her CTC was Rs. 13,00,000 per annum [F-001].» at it (the figure probe), so a
# comparison «Rs. X [F-001] ... Rs. Y [F-002]» fell into three sentences and no salary comparison formed.
_ABBR = frozenset("dr mr mrs ms mx prof st jr sr inc co corp ltd no nos vs v ex exh dept univ assoc inst gen gov "
                  "sen rep hon rev capt col lt sgt mt ft ave blvd rd rs".split())
_PREV_WORD_RE = re.compile(r"([A-Za-z][A-Za-z.]*)\.\s*$")


def _after_stop(prefix):
    if re.search(r"[:;!?]\s*$", prefix):
        return True
    m = _PREV_WORD_RE.search(prefix)
    if not m:
        return False
    w = m.group(1).lower()
    return not (w in _ABBR or len(w) == 1 or "." in w)


# Spans that carry digits or capitals and are NOT facts about the evidence: the entry marker itself (its one home is
# `exhibit_check.FACT_MARKER_RE` - K178: the exhibit reader must refuse exactly what is graded here), exhibit ids,
# legal citations, form numbers and visa classes, section signs, URLs, list markers.
_FORM_RE = re.compile(r"\b(?:Forms?\s+)?(?:I|G|N|DS|AR|ETA)\s?-\s?\d{2,5}[A-Z]?\b")
_VISA_RE = re.compile(r"\b(?:EB|H|L|O|E|R|TN|F|J|K|P|B|M|Q)-\d[A-Z]?\b")
_SECTION_RE = re.compile("§+\\s*\\d[\\w.–-]*(?:\\([\\w]+\\))*")
# A provision's subsection chain - «214.2(h)(4)», «203(b)(2)» - outside a citation the packs recognise: K046's probe
# found two such numbers of filed sentences graded as facts.
_SUBSEC_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)*(?:\([A-Za-z0-9]{1,4}\))+")
_CITE_RE = re.compile(r"\d+\s+(?:I&N Dec\.|U\.S\.C\.|C\.F\.R\.|CFR|USC|F\.\s?(?:2d|3d|4th)|F\. Supp\.(?:\s?\dd)?|"
                      r"S\.\s?Ct\.|U\.S\.|Fed\.\s?Reg\.|Stat\.)\s*(?:§+\s*)?[\d.]+(?:\([\w]+\))*")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+|\S+@\S+\.\w+")
_LIST_RE = re.compile(r"^\s*(?:\(?\d{1,2}[.)]|[-*•])\s+|\(\s*(?:\d{1,2}|[ivx]{1,4}|[a-z])\s*\)")
_EXH_WORD_RE = re.compile(r"\b(?:Exhibits?|Exh\.|Ex\.|Tabs?)\s*", re.I)


# Typeset PDFs extract «ﬁ» / «ﬂ» as one ligature character, so «Certiﬁed» never equalled «Certified» (K046 probe:
# an exhibit's text). K046 folded them here for facts alone; since K099 `normalise` folds them for every caller,
# both sides of a fact included - one table, `normalize._LIGATURES`.
def _cleaned(sentence):
    return normalise(strip_markdown(sentence or ""))


_VIEW_DROPS = chr(92) + "*_`"           # what `citations.rendered_view` can render away inside a citation's raw span


def _masked(text, packs=None):
    """`text` with every non-fact span blanked (same length, so offsets stay the sentence's own)."""
    from .exhibit_check import ANCHORED_ID_RE, DEFAULT_SERIES, FACT_MARKER_RE, _K_RE, _build_id_re, id_spans
    s = text
    spans = []
    # K092: an id right after the word Exhibit is blanked whatever its letter («Exhibit Y-3»: the 3 is no fact).
    for rx in (FACT_MARKER_RE, _URL_RE, _CITE_RE, _SECTION_RE, _SUBSEC_RE, _FORM_RE, _build_id_re(DEFAULT_SERIES),
               ANCHORED_ID_RE, _K_RE, _VISA_RE, _EXH_WORD_RE, _LIST_RE):
        spans += [(m.start(), m.end()) for m in rx.finditer(s)]
    # 🔴 K045e: every id the exhibit reader takes, list continuations and ranges included - «see Exhibits Y42, Y43»
    # kept «43» as a fact digit (the patterns above stop one token after the word), and so did «Exhibits Y89–Y99».
    # Measured on a copy of the matter: 108 such continuations in the root documents kept their digits.
    spans += id_spans(s, DEFAULT_SERIES)
    if packs is not None:
        for cite, pos in packs.find_positions(s):
            j, k = pos, 0
            while j < len(s) and k < len(cite):          # walk the original span: the pack collapses whitespace
                if s[j].isspace() and cite[k] == " ":
                    while j < len(s) and s[j].isspace():
                        j += 1
                    k += 1
                elif s[j] == cite[k]:
                    j, k = j + 1, k + 1
                elif s[j] in _VIEW_DROPS:                # K104c: the string is the page's - «98 I\&N Dec. 100»
                    j += 1                               # reads «98 I&N Dec. 100», so step over the escape
                else:
                    break
            spans.append((pos, j))
    return _mask_all(s, spans)


def _scale(m):
    g = m.groupdict()
    return "word" if g.get("mult") else ("letter" if g.get("mlet") else None)


def _signs(text, figs):
    """K443 (D3): a minus glued to a figure or its currency mark («-$52 million», «-15%», «(-15%)»; U+2212 and an en dash
    fold to it) is the figure's sign - never after a letter, a digit, «.» or «,» («COVID-19», «2-3»), and never after
    a figure with only spaces between (a range's dash: «10 -15»). A «+» stays unsigned."""
    ends = {t["end"] for t in figs}
    for t in figs:
        a = t["at"]
        if a < 1 or text[a - 1] != "-" or (a >= 2 and (text[a - 2].isalnum() or text[a - 2] in ".,")):
            continue
        j = a - 2
        while j >= 0 and text[j] == " ":
            j -= 1
        if j >= 0 and j + 1 in ends:
            continue
        t["neg"], t["sign_at"], t["key"], t["raw"] = True, a - 1, -t["key"], "-" + t["raw"]
        if t.get("keys"):
            t["keys"] = tuple(-x for x in t["keys"])


def _glued_minus(text, a):
    """K443 (D3): a digit run at `a` whose «-» is a sign (the slice's forgiving pass, outside every figure token)."""
    return a >= 1 and text[a - 1] == "-" and not (a >= 2 and (text[a - 2].isalnum() or text[a - 2] in ".,"))


def _ranges(text, figs):
    """K443 (D2): a range's two ends are both figures - «A-B», «A - B», «A to B», «between A and B». A scale word or a
    letter the upper end prints belongs to a short lower end that has none («$2-3 million» = $2,000,000 and $3,000,000;
    never «$500,000 to $1 million»); a bare end takes the other end's currency («$200-300») or percent («10-15%»)."""
    for t1, t2 in zip(figs, figs[1:]):
        gap = text[t1["end"]:t2.get("sign_at", t2["at"])]
        if not _RANGE_GAP_RE.fullmatch(gap):
            continue
        lo = t1.get("sign_at", t1["at"])
        if "and" in gap.lower() and not _BETWEEN_RE.search(text, max(0, lo - 12), lo):
            continue
        moved = False
        if (t2.get("scale") and not t1.get("scale") and not t1.get("pct") and not t2.get("pct")
                and _SHORT_RE.fullmatch(t1["n"])
                and (t1["kind"] != AMOUNT or t2["kind"] != AMOUNT or t1["cur"] == t2["cur"])):
            v = _value(t1["n"], t2["mult"])
            if v is not None:
                if t1.get("neg"):
                    v = -v
                if t2["scale"] == "letter" and t1["kind"] == NUMBER:
                    t1["keys"] = (v, t1["key"])
                t1["key"], t1["scale"], t1["mult"], moved = v, t2["scale"], t2["mult"], True
        if t1["kind"] == AMOUNT and t2["kind"] == NUMBER and not t2.get("pct") and not t2.get("lit"):
            t2["kind"], t2["cur"], moved = AMOUNT, t1["cur"], True
        elif t2["kind"] == AMOUNT and t1["kind"] == NUMBER and not t1.get("pct") and not t1.get("lit"):
            t1["kind"], t1["cur"], moved = AMOUNT, t2["cur"], True
        if t1.get("pct") and t2["kind"] == NUMBER and not t2.get("pct") and not t2.get("scale"):
            t2["pct"] = moved = True
        elif t2.get("pct") and t1["kind"] == NUMBER and not t1.get("pct") and not t1.get("scale"):
            t1["pct"] = moved = True
        if moved:
            whole = text[lo:t2["end"]].strip()
            t1["raw"], t2["raw"] = whole + " (lower end)", whole + " (upper end)"


def _figure_tokens(text, s):
    """K443: the figures of `text` - amounts, percents, years, counts, numbers and the notations no pass reads - read in
    masked passes over `s` (`text` with its non-fact spans and dates blanked, same length), then their signs and
    ranges. ONE reader for both sides: `sentence_tokens` and `SliceIndex` call it. Each pass masks its matches once (a
    `finditer` reads the string it was given, so this equals masking per match) - linear on a whole exhibit.
    Returns (tokens, `s` with every figure blanked)."""
    out = []

    def run(rx, make):
        nonlocal s
        spans = []
        for m in rx.finditer(s):
            tok = make(m)
            if tok:
                out.append(tok)
                spans.append((m.start(), m.end()))
        s = _mask_all(s, spans)

    def base(m, kind, v):
        return {"kind": kind, "raw": text[m.start():m.end()].strip(), "key": v, "at": m.start(), "end": m.end(),
                "n": m.group("n")}

    def amount(m):
        v = _value(m.group("n"), _mult(m))
        if v is None:
            return None
        return dict(base(m, AMOUNT, v), cur=_cur(m), scale=_scale(m), mult=_mult(m))

    def pct(m):
        v = _value(m.group("n"))
        return dict(base(m, NUMBER, v), pct=True) if v is not None else None

    def count(m):
        if _PAGE_BEFORE_RE.search(text, max(0, m.start() - 8), m.start()):
            return None                         # D11: the number pass reads it bare
        v = _value(m.group("n"), _mult(m))
        if v is None:
            return None
        tok = dict(base(m, NUMBER, v), scale=_scale(m), mult=_mult(m))
        if m.group("mlet"):
            tok["keys"] = (v, _value(m.group("n")))   # a glued letter may be a unit: either reading holds
        return tok

    def number(m):
        v = _value(m.group("n"))
        return base(m, NUMBER, v) if v is not None else None

    def lit(m):
        if _POINTER_BEFORE_RE.search(text, max(0, m.start() - 14), m.start()):
            return None
        digits = re.sub(r"\D", "", m.group(0))
        return {"kind": NUMBER, "raw": m.group(0), "key": Decimal(digits), "at": m.start(), "end": m.end(),
                "n": m.group(0), "lit": m.group(0)}

    for rx in _AMOUNT_RES:
        run(rx, amount)
    run(_PCT_RE, pct)
    spans = []
    for m in _YEAR_PAIR_RE.finditer(s):
        y1, d = int(m.group(1)), m.group(2)
        y2 = y1 - y1 % 10 ** len(d) + int(d)
        if y2 <= y1 and len(d) == 2:
            y2 += 100                           # «1999-00»
        if not 0 < y2 - y1 <= 50:
            continue                            # «2020-12» (a year and a month), «2019-5»: no year pair
        out.append({"kind": DATE, "raw": m.group(1), "key": (y1, None, None), "at": m.start()})
        out.append({"kind": DATE, "raw": m.group(0), "key": (y2, None, None), "at": m.start(2)})
        spans.append((m.start(), m.end()))
    s = _mask_all(s, spans)
    spans = []
    for m in _YEAR_RE.finditer(s):
        if _WORD_SCALE_AFTER.match(s, m.end()):
            continue                            # D9: «1998 million copies» - the count pass reads it
        out.append({"kind": DATE, "raw": m.group(0), "key": (int(m.group(0)), None, None), "at": m.start()})
        spans.append((m.start(), m.end()))
    s = _mask_all(s, spans)
    run(_COUNT_RE, count)
    run(_NUMBER_RE, number)
    run(_LIT_RE, lit)
    figs = sorted((t for t in out if t["kind"] != DATE and not t.get("lit")), key=lambda t: t["at"])
    _signs(text, figs)
    _ranges(text, figs)
    return out, s


def sentence_tokens(sentence, packs=None):
    """The facts a draft sentence states: dicts {kind, raw, key, at}. `key` is what a slice must hold:
    a date (y, m, d) with None for a missing part, a Decimal for an amount or a number, a lowercase word for a name."""
    text = _cleaned(sentence)
    s = _masked(text, packs)
    out = []
    for rx in _DATE_RES:
        spans = []
        for m in rx.finditer(s):
            key = _date_of(m)
            if key is None:
                continue
            out.append({"kind": DATE, "raw": text[m.start():m.end()], "key": key, "at": m.start()})
            spans.append((m.start(), m.end()))
        s = _mask_all(s, spans)
    toks, s = _figure_tokens(text, s)
    out += toks
    first = re.search(r"[A-Za-z]", s)
    first = first.start() if first else -1
    for m in _NAME_RE.finditer(s):
        w = re.sub("['’]s$", "", m.group(1))
        lw = w.lower()
        if lw in STOP or len(lw) < 2:
            continue
        if m.start() == first:
            continue                        # the sentence's first word: capitalised by position, not by name
        if _after_stop(s[:m.start()]):
            continue                        # after a colon or a stop inside the unit: same reason
        out.append({"kind": NAME, "raw": w, "key": lw, "at": m.start()})
    out.sort(key=lambda t: t["at"])
    return out


def _rel(path, root):
    """`path` relative to the matter, or absolute when it cannot be: on Windows an exhibit folder on another drive
    («exhibits»: ["D:/case/exhibits"] in a matter on C:) made `os.path.relpath` raise - K046's run on a real copy."""
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return os.path.abspath(path)


class SliceIndex(object):
    """What a slice (or several) holds, in the comparable forms `sentence_tokens` produces."""

    def __init__(self, texts):
        self.full, self.ym, self.years, self.values, self.words = set(), set(), set(), set(), set()
        self.marks = {}                 # K439x: value -> {currency marker (BARE: none): the slice's own words}
        self.pcts = set()               # K443 (D4): the values the slice prints as a percent (signed)
        self.pct_header = False         # K443 (D4): a «%» / «percent» standing alone - a column header
        self.scaled = {}                # K443 (D1): a word-scaled figure's digits as printed -> the slice's words
        self.texts = []                 # K443 (D12): the cleaned texts - a notation krokai does not read is held here
        for t in texts:
            t = _cleaned(t)
            self.texts.append(t)
            dspans = []
            for rx in _DATE_RES:
                for m in rx.finditer(t):
                    key = _date_of(m)
                    if key is None:
                        continue
                    y, mo, d = key
                    self.years.add(y)
                    self.ym.add((y, mo))
                    if d is not None:
                        self.full.add(key)
                    dspans.append((m.start(), m.end()))
            # K443: the SAME reader as the sentence's (ranges, signs, scales, percents), then the forgiving passes
            toks, _s = _figure_tokens(t, _mask_all(t, dspans))
            wide, amts, sign_at = [], [], {}
            for tok in toks:
                if tok["kind"] == DATE:
                    self.years.add(tok["key"][0])
                    continue
                if tok.get("lit"):
                    continue
                if tok.get("pct"):
                    self.pcts.add(tok["key"])
                cur = tok.get("cur") if tok["kind"] == AMOUNT else BARE
                for v in tok.get("keys") or (tok["key"],):
                    self._mark(v, cur, tok["raw"])
                if tok["kind"] == AMOUNT:
                    amts.append((tok["at"], tok["end"], cur, tok["raw"], tok.get("neg")))
                if tok.get("scale") == "word":          # D1: «$312 million» is 312,000,000 only - never «$312»
                    wide.append((tok["at"], tok["end"]))
                    self.scaled.setdefault(abs(_value(tok["n"]) or 0), tok["raw"])
                sign_at[tok["at"]] = bool(tok.get("neg"))
            amts.sort()
            wide.sort()
            a_starts, w_starts = [x[0] for x in amts], [x[0] for x in wide]

            def inside(spans, starts, a, b):
                i = bisect.bisect_right(starts, a) - 1
                while i >= 0 and starts[i] >= a - 120:
                    if spans[i][0] <= a and b <= spans[i][1]:
                        return spans[i]
                    i -= 1
                return None

            def forgive(m, v):
                """The digits as printed: the marker and sign of the amount around them, else bare, own sign."""
                if inside(wide, w_starts, m.start(), m.end()):
                    return
                sp = inside(amts, a_starts, m.start(), m.end())
                if sp:
                    self._mark(-v if sp[4] else v, sp[2], sp[3])
                    return
                neg = sign_at.get(m.start())
                if neg is None:
                    neg = _glued_minus(t, m.start())
                self._mark(-v if neg else v, BARE, m.group(0))
                if not neg and v == v.to_integral_value() and 1900 <= v <= 2099:
                    self.years.add(int(v))
            for m in _YEAR_RE.finditer(t):
                if not inside(wide, w_starts, m.start(), m.end()):
                    self.years.add(int(m.group(0)))
            for rx in (_ANY_NUM_RE, _GROUPED_RE):
                for m in rx.finditer(t):
                    v = _value(m.group(0))
                    if v is not None:
                        forgive(m, v)
            for m in _SPLIT_GROUP_RE.finditer(t):          # D10: «2, 500» is 2,500 too
                forgive(m, Decimal(m.group(0).replace(", ", "")))
            if not self.pct_header:
                for m in _PCT_HEAD_RE.finditer(t):
                    j = m.start() - 1
                    while j >= 0 and t[j] in " -":
                        j -= 1
                    if j < 0 or not t[j].isdigit():
                        self.pct_header = True
                        break
            for m in _WORD_RE.finditer(t):
                w = re.sub("['’]s$", "", m.group(0)).lower()
                self.words.add(w)
                self.words.update(p for p in w.split("-") if p)

    def _mark(self, v, cur, raw):
        self.values.add(v)
        self.marks.setdefault(v, {}).setdefault(cur, raw)

    @staticmethod
    def _signed(tok, k):
        """K443 (D3): a negative figure is held only by a printed negative; an unsigned one by either sign (the
        sentence's words carry the direction - «fell», «a loss of» - and krokai reads no direction words)."""
        return (k,) if tok.get("neg") else (k, -k)

    def holds(self, tok):
        k = tok["key"]
        if tok["kind"] == DATE:
            y, mo, d = k
            if d is not None:
                return k in self.full
            if mo is not None:
                return (y, mo) in self.ym
            return y in self.years
        if tok.get("lit"):              # K443 (D12): only the same characters hold a notation krokai does not read
            rx = re.compile(r"(?<![\d.,])%s(?![\d]|[.,]\d)" % re.escape(tok["lit"]))
            return any(rx.search(t) for t in self.texts)
        if tok["kind"] == AMOUNT:       # K439x: the value with a marker that holds the sentence's currency
            return any(same_currency(tok.get("cur"), c) for x in self._signed(tok, k) for c in self.marks.get(x, ()))
        if tok["kind"] == NUMBER:
            xs = [x for y in tok.get("keys") or (k,) for x in self._signed(tok, y)]
            if tok.get("pct"):          # K443 (D4)
                return any(x in self.pcts or (self.pct_header and x in self.values) for x in xs)
            return any(x in self.values for x in xs)
        parts = [p for p in k.split("-") if p]
        return k in self.words or (len(parts) > 1 and all(p in self.words for p in parts))

    def other_currency(self, tok):
        """K439x: the slice's own words for an amount's value it prints only beside ANOTHER currency (sorted), or []
        when it does not print the value at all or holds it. K443: either sign - the sign has its own note."""
        if tok["kind"] != AMOUNT or self.holds(tok):
            return []
        k = tok["key"]
        return sorted({raw for x in (k, -k) for c, raw in (self.marks.get(x) or {}).items()
                       if not same_currency(tok.get("cur"), c)})

    def note(self, tok):
        """K443: why a figure the slice does not hold may still look printed there - a reading line, never a verdict:
        the slice prints it with a scale word (one value), as a plain number (not a percent), without a minus, or the
        figure is a notation krokai does not read. «» when none applies."""
        if tok["kind"] not in (AMOUNT, NUMBER) or self.holds(tok):
            return ""
        if tok.get("lit"):
            return " (a notation krokai does not read - held only by the same characters in the slice)"
        k = abs(tok["key"])
        if tok.get("neg") and self.holds(dict(tok, key=k, keys=None, neg=False)):
            return " (the slice prints it without a minus)"
        if tok.get("pct") and (k in self.values or -k in self.values):
            return " (the slice prints it as a plain number, not a percent)"
        if not tok.get("pct") and not tok.get("scale") and k in self.scaled:
            return " (the slice prints it as %s - a scale word makes one value)" % self.scaled[k]
        return ""


def missing(sentence, slice_texts, packs=None):
    """The tokens of `sentence` that none of `slice_texts` holds."""
    idx = SliceIndex(slice_texts)
    return [t for t in sentence_tokens(sentence, packs) if not idx.holds(t)]


# ================================================================================================== verdicts
# 🔴 WHY NAMES ARE ADVISORY (K046, measured on a copy of a filed petition: 312 sentences citing exactly one exhibit,
# their best slice simulated). Dates, amounts and numbers: 17 of 229 sentences hold one their exhibit lacks, and a value
# swapped in from elsewhere in the same exhibit passed «anywhere in the exhibit» 64 of 64 times while the slice caught
# 64 of 64. Capitalised words: 102 of 229 sentences carried one the whole exhibit lacks (the drafter's own terms), and
# with a natural slice (the exhibit's sentences around the hard facts) 20 of 41 clean sentences had a name outside it.
# A red verdict on names would be wrong about half the time - so names are listed for reading, never in the exit code.
SUPPORTED, NOT_IN_SLICE, WRONG_EXHIBIT = "SUPPORTED", "NOT_IN_SLICE", "WRONG_EXHIBIT"
SLICE_GONE, UNKNOWN_ENTRY, NOTHING = "SLICE_GONE", "UNKNOWN_ENTRY", "NOTHING_TO_HOLD"
RED = (UNKNOWN_ENTRY, SLICE_GONE, WRONG_EXHIBIT, NOT_IN_SLICE)
MARK = {SUPPORTED: "🟢", NOTHING: "⚪", NOT_IN_SLICE: "🔴", WRONG_EXHIBIT: "🔴", SLICE_GONE: "🔴", UNKNOWN_ENTRY: "🔴"}
MEANING = {
    SUPPORTED: "every date, amount and number of the sentence stands in the banked slice",
    NOT_IN_SLICE: "the sentence states a date, amount or number its slice does not hold",
    WRONG_EXHIBIT: "the sentence cites another exhibit than the banked entry's",
    SLICE_GONE: "the banked slice is no longer in its exhibit file - re-slice it",
    UNKNOWN_ENTRY: "the sentence cites a fact id the bank does not hold",
    NOTHING: "the sentence states no date, amount or number - nothing was held to the slice",
}

# ================================================================================================= the bank file
FACT_HEADER = (
    "# FACT BANK - facts sliced from the exhibits\n\n"
    "Every entry is written by `krokai facts add`: the passage is SLICED from the exhibit between two anchors, never "
    "typed. A draft sentence cites an entry as [F-012]; `krokai check` holds the sentence's dates, amounts and numbers "
    "to the slice, lists its names the slice does not hold, and says when the sentence cites another exhibit than "
    "the entry's. This file holds evidence text: keep it in the matter.\n\n"
    "Fact bank revision: - entries: 0\n")
_REV_RE = re.compile(r"(?m)^Fact bank revision: .*$")
# K403: `_ENTRY_RE`, `_FIELD_RE`, `fid` and `read_bank` live in `factbank` (imported at the top) - `evidence` reads the
# bank there, so `facts` may read the evidence record's exhibit ids without an import cycle


def exhibit_id(s):
    """The exhibit id in `s` («K-4», «Exhibit D-19a», «K12») in `exhibit_check`'s canonical form, or None."""
    # K092: any series letter - the user named an exhibit («Y-3» of the I-140 package), and a look-alike letter folds.
    from .exhibit_check import id_of
    return id_of(s)


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _pages_set(spec):
    """«2-3, 5» -> {2, 3, 5}."""
    out = set()
    for part in str(spec or "").split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            if a.strip().isdigit() and b.strip().isdigit():
                out.update(range(int(a), int(b) + 1))
        elif part.isdigit():
            out.add(int(part))
    return out


# K119b: the pieces of an entry, one home for `facts add` (one fact typed by hand) and `facts import` (an outside
# extractor's table, `facts_import.py`) - an entry imported from a table is the entry `facts add` would have written.
OCR_LABEL = ("OCR layer - its digits are what an OCR engine read from a scanned image: confirm them against the page "
             "image")


def layer_of(corpus, path, pages):
    """The entry's «Text layer»: OCR_LABEL when the slice's PDF pages (or, with no page known, the file) are an OCR
    layer, else «typeset»."""
    lay = corpus.ocr_layer(path)
    if lay:
        ocr_pages = (set(range(1, (lay.get("pages") or 0) + 1)) if lay.get("class") == "ocr"
                     else _pages_set(lay.get("ocr_pages")))
        if not pages or pages & ocr_pages:
            return OCR_LABEL
    return "typeset"


def add_command(eid, nfrom, nto, to_nth=None, file_rel=None):
    """The `facts add` command an entry records - the one that slices it again."""
    cmd = 'krokai facts add --exhibit %s --from "%s" --to "%s"' % (eid, nfrom[:60], nto[-60:])
    if to_nth:
        cmd += " --to-nth %d" % to_nth
    if file_rel:
        cmd += ' --file "%s"' % file_rel
    return cmd


def entry_block(new, eid, rel, sha, page_label, layer, cmd, sl, extra=()):
    """One entry of the bank file, as `read_bank` reads it back."""
    return ("### %s\n- Exhibit: %s\n- File: %s\n- sha256: %s\n- Page: %s\n- Text layer: %s\n- Sliced: %s - `%s`\n%s\n"
            "> %s\n\n" % (new, eid, rel.replace("\\", "/"), sha, page_label, layer, time.strftime("%Y-%m-%d"),
                          cmd.replace("`", "'"), "".join(ln + "\n" for ln in extra), sl))


def bank_body(bank_text, entries):
    """The bank file with `entries` appended and its revision line updated."""
    body = bank_text.rstrip("\n") + "\n\n" + "".join(entries)
    n = len(_ENTRY_RE.findall(body))
    rev = "Fact bank revision: %s - entries: %d" % (time.strftime("%Y-%m-%d"), n)
    return _REV_RE.sub(rev, body, count=1) if _REV_RE.search(body) else body


# 🔴 K378g (2026-12-22, K378b D13 - HY9, LG U5): `facts add` took a translator's certificate and krokai's own text copy
# (`.krokai/twins`, `krokai evidence text --build`) as a fact's source - measured on the K378 probe matter at b2eca14:
# both dry runs read «would write». A certificate holds the translator's words ABOUT a translation, never a fact of the
# case; a text copy is krokai's file, never evidence (its own header says so). Each refusal names what to slice instead.
# A certificate recorded INSIDE its translation's PDF (`--certificate-pages`) refuses only a slice on those pages.
def _source_refused(cfg, path, rel, printer):
    """(exit code, []) after a refusal line; else (0, [the derive lines whose certificate stands inside this file])."""
    from . import translations as T
    from .evidence import fold, read
    from .exhibit_check import _is_tool_output
    from .twins import SUFFIX, TWINS
    ap = os.path.normcase(os.path.normpath(os.path.abspath(path)))
    tw = os.path.normcase(os.path.normpath(os.path.join(cfg.root, TWINS)))
    if ap.startswith(tw + os.sep) or _is_tool_output(path):
        orig = ""
        if ap.startswith(tw + os.sep):
            orig = os.path.relpath(os.path.abspath(path), os.path.join(cfg.root, TWINS)).replace(os.sep, "/")
            orig = orig[:-len(SUFFIX)] if orig.endswith(SUFFIX) else orig
        there = orig and os.path.isfile(os.path.join(cfg.root, orig))
        printer("🔴 %s is a text copy krokai wrote%s - krokai's own file, never evidence and never a fact's source: "
                "slice the document itself%s." % (
                    rel, (" (`krokai evidence text --build`) of %s" % orig) if orig else
                    " (its first lines carry krokai's mark)",
                    (" (--file %s)" % orig) if there else (" - %s is not on disk" % orig) if orig else ""))
        return 2, []
    events, _bad = read(cfg.root)
    live = fold(events, cfg.root)[0] if events else {}
    lines = T.certificates(live, cfg.root).get(ap) or []
    own = [e for e in lines if os.path.normcase(T._abs(e["path"], cfg.root)) == ap]
    apart = [e for e in lines if not any(e is o for o in own)]
    if apart:
        printer("🔴 %s is the translator's certificate of %s (its derive line names it) - a certificate holds the "
                "translator's words about a translation, never a fact of the case: slice the translation itself (%s)."
                % (rel, ", ".join(e["path"] for e in apart), "; ".join("--file %s" % e["path"] for e in apart)))
        return 2, []
    return 0, own


def _on_certificate(path, rel, pages, inside, printer):
    """True (after a refusal line) when the slice stands on the pages its derive line records as the certificate - or
    krokai cannot place it on a page of a file whose certificate stands inside it."""
    from . import translations as T
    try:
        n = T.pdf_page_count(path) if path.lower().endswith(".pdf") else 0
    except Exception:                                           # noqa: BLE001 - an unread count places nothing
        n = 0
    for e in inside:
        spec = e.get("certificate_pages") or ""
        cert = set(T.page_numbers(spec, n) or ())
        if not pages or not cert:
            printer("🔴 krokai cannot place this slice on a page of %s outside the translator's certificate its derive "
                    "line records inside it (pages %s) - a certificate's words are never a fact of the case: slice a "
                    "passage of the translation krokai places on another page." % (rel, spec or "not given"))
            return True
        if pages & cert:
            printer("🔴 the slice stands on page(s) %s of %s - its derive line records the translator's certificate on "
                    "page(s) %s of the same file; a certificate's words are never a fact of the case: slice the "
                    "translation's own pages." % (", ".join(str(x) for x in sorted(pages)), rel,
                                                    ", ".join(str(x) for x in sorted(cert))))
            return True
    return False


def cell_command(eid, a, file_rel=None):
    """K382e: the `facts add` command a cell entry records - the one that reads its cells again."""
    cmd = 'krokai facts add --exhibit %s --cell "%s"' % (eid, a.cell.strip())
    for spec in getattr(a, "row_cell", None) or ():
        cmd += ' --row-cell "%s"' % spec.strip()
    for r in ("title", "header", "note"):
        if getattr(a, "%s_cell" % r, None):
            cmd += ' --%s-cell "%s"' % (r, getattr(a, "%s_cell" % r).strip())
    if file_rel:
        cmd += ' --file "%s"' % file_rel
    return cmd


def _cell_slices(a, path, rel, eid, printer, root=None):
    """K382e (design K382b D4): (the --cell slice, {role: slice}, [other row cells' slices], [bank lines]) read from a
    workbook's own cells - or an exit code after a refusal line. Each slice is ONE cell's stored characters. K382e2: a
    workbook the evidence record holds as unpacked from an archive is named with it (`evidence.unpacked_note`)."""
    from . import salary
    from . import workbook as W
    if W.is_legacy(path):
        printer("🔴 %s is a legacy Excel 97-2003 workbook (.xls): not read - krokai reads the cells of an .xlsx only. "
                "Save the publisher's .xlsx when it offers one; a copy someone converted is not the publisher's file."
                % rel)
        return 3
    if not W.is_workbook(path):
        printer("🔴 --cell reads a workbook (.xlsx, .xlsm); %s is not one - slice it with --from / --to." % rel)
        return 2
    try:
        book = W.Book(path)
    except W.WorkbookError as exc:
        printer("🔴 %s" % exc)
        return 3
    try:
        if not getattr(a, "cell", None):
            # measured on main 7e8519f: a workbook exhibit read «no text a fact can be sliced from (unreadable)» and
            # the OCR advice - a spreadsheet is no scan
            printer('🔴 %s is a workbook: krokai reads its CELLS, never a text made of them - name the cell the fact '
                    'stands in: --cell "<sheet>!<column><row>" (its sheets: %s).' % (rel, ", ".join(book.names)))
            return 3
        try:
            k, col, row, cl = W.read_cell(book, a.cell, "--cell")
        except W.WorkbookError as exc:
            printer("🔴 %s" % exc)
            return 3
        sheet = book.names[k]
        mg = book.merge_of(k, col, row)
        if mg and (mg[2] > 1 or mg[3] > 1):
            printer("🔴 --cell %s!%s is the first cell of the merged range %s - a value spread over %d column(s) and "
                    "%d row(s): krokai cannot tell which row or column it belongs to." % (sheet, cl.ref, mg[0], mg[2],
                                                                                         mg[3]))
            return 3
        sl = W.fold(cl.text)
        if not re.search(r"[^\W_]", sl) and not (getattr(a, "bound", None) and getattr(a, "note_cell", None)):
            # OEWS prints «#» for a top-coded wage; the figure stands in the footnote, not in the cell
            printer("🔴 --cell %s!%s stores «%s» - a mark, not a figure: the publisher's footnote says what it stands "
                    "for. Bank the mark with --bound at-least and the footnote's cell with --note-cell, or name a cell "
                    "that holds the figure." % (sheet, cl.ref, sl))
            return 3
        printer("cell    : %s!%s - the characters it stores (%s)" % (
            sheet, cl.ref, {"n": "a number as stored, never as displayed", "s": "a shared string",
                            "inline": "an inline string", "str": "a text"}.get(cl.kind, cl.kind)))
        if root:
            from .evidence import unpacked_note
            note = unpacked_note(root, path)
            if note:                            # K382e2 (D4): the publisher's archive these cells came out of
                printer("from    : %s" % note)
        lines, rows, seen = ["- Cell: %s!%s" % (sheet, cl.ref)], [], {(k, col, row)}
        for n, spec in enumerate(getattr(a, "row_cell", None) or (), 1):
            try:
                k2, c2, r2, cl2 = W.read_cell(book, spec, "--row-cell")
            except W.WorkbookError as exc:
                printer("🔴 %s" % exc)
                return 3
            if (k2, r2) != (k, row) or (k2, c2, r2) in seen:
                printer("🔴 --row-cell %s is %s: the other cells of a row share its sheet and its row number (%s!row "
                        "%d)." % (spec.strip(), "a cell already named" if (k2, c2, r2) in seen else
                                  "not in the row of --cell %s!%s" % (sheet, cl.ref), sheet, row))
                return 3
            mg2 = book.merge_of(k2, c2, r2)
            if mg2 and mg2[3] > 1:
                printer("🔴 --row-cell %s is the first cell of the merged range %s, which spans %d rows - it belongs to "
                        "no one row." % (spec.strip(), mg2[0], mg2[3]))
                return 3
            seen.add((k2, c2, r2))
            rows.append(W.fold(cl2.text))
            lines += ["- Row cell %d: %s!%s" % (n, sheet, cl2.ref), "- Row slice %d: %s" % (n, rows[-1])]
            printer("row     : %s!%s «%s»" % (sheet, cl2.ref, rows[-1][:120]))
        roles = {}
        for r in salary.ROLES:
            spec = getattr(a, "%s_cell" % r, None)
            if not spec:
                continue
            try:
                k3, c3, r3, cl3 = W.read_cell(book, spec, "--%s-cell" % r)
            except W.WorkbookError as exc:
                printer("🔴 %s" % exc)
                return 3
            if (k3, c3, r3) in seen:
                printer("🔴 --%s-cell %s is a cell already named - each role is its own cell." % (r, spec.strip()))
                return 3
            if r == "header":
                mg3 = book.merge_of(k3, c3, r3)
                if (k3, c3) != (k, col):
                    printer("🔴 --header-cell %s is not in the column of --cell %s!%s: the header a figure stands under "
                            "is in its column (%s!%s)." % (spec.strip(), sheet, cl.ref, sheet, W.col_letters(col)))
                    return 3
                if mg3 and mg3[2] > 1:
                    printer("🔴 --header-cell %s heads the merged range %s, %d columns wide - it names no one "
                            "column the figure stands under: name the header cell of that column alone."
                            % (spec.strip(), mg3[0], mg3[2]))
                    return 3
            seen.add((k3, c3, r3))
            roles[r] = W.fold(cl3.text)
            lines.append("- %s cell: %s!%s" % (r.capitalize(), book.names[k3], cl3.ref))
            printer("%-8s: %s!%s «%s»" % (r, book.names[k3], cl3.ref, roles[r][:120]))
        return sl, roles, rows, lines
    finally:
        book.close()


def run_add(a, printer=print, cat=None):
    """`krokai facts add` - slice ONE fact from an exhibit. Dry-run unless --apply. The slicing, the anchor
    normalisation and the atomic write are `bank add`'s own (`bank_add._slice`): the same refusals, the same reasons.
    `cat`: the matter's loaded category for `--slot` (K377) - the command layer loads it (`slots` never imports
    `petitions`, K194)."""
    from .bank_add import LONG_SLICE_WARN, _norm_anchor, _slice, _write_atomic
    from .config import load
    from .corpus import Corpus
    from .evidence import recorded_ids
    from .exhibit_check import DEFAULT_SERIES, name_id, scan_exhibit_dir, with_recorded
    from .verify import page_of

    cfg = load(a.dir)
    eid = exhibit_id(a.exhibit)
    if not eid:
        printer("🔴 --exhibit «%s» is not an exhibit id krokai reads (a series letter and a number: K-4, D-19a)."
                % a.exhibit)
        return 2
    cellmode = bool(getattr(a, "cell", None))                       # K382e: a workbook's cell instead of anchors
    cells_given = [k for k in ("row_cell", "title_cell", "header_cell", "note_cell") if getattr(a, k, None)]
    if cellmode and (a.from_ or a.to or a.to_nth):
        printer("🔴 --cell or --from / --to: a workbook's cell, or a passage of a text - not both.")
        return 2
    if cells_given and not cellmode:
        printer("🔴 --%s goes with --cell (the cells of one workbook)." % cells_given[0].replace("_", "-"))
        return 2
    if cellmode:
        from .factbank import ROLES as _ROLES
        texts = [r for r in _ROLES if getattr(a, "%s_from" % r, None) or getattr(a, "%s_to" % r, None)]
        if texts:
            printer("🔴 --%s-from / --%s-to slice a text; with --cell, slice the %s's own cell: --%s-cell."
                    % (texts[0], texts[0], texts[0], texts[0]))
            return 2
        nfrom = nto = ""
    else:
        nfrom, nto = _norm_anchor(a.from_ or ""), _norm_anchor(a.to or "")
        if not nfrom or not nto:
            printer("🔴 --from and --to must both carry words of the exhibit.")
            if not a.from_ and not a.to:
                printer('   A workbook (.xlsx) is sliced by its cell: --cell "<sheet>!<column><row>".')
            return 2
    card = (getattr(a, "card", None) or "").strip().lower()
    if card or any(getattr(a, k, None) for k in ("card_from", "card_to", "card_to_nth", "card_zone")):
        # K391c: the passage also gives a client data card field its value - a span INSIDE the slice, by its own
        # anchors (cardfields.py says why the field list is closed and the value never typed)
        from . import cardfields as CF
        if not card:
            printer("🔴 --card-from, --card-to, --card-to-nth and --card-zone go with --card <field>.")
            return 2
        if not CF.parse_id(card):
            printer("🔴 --card «%s» is no field of the client data card. The fields:" % card)
            for ln in CF.listing():
                printer("     %s" % ln)
            return 2
        if not _norm_anchor(getattr(a, "card_from", None)):
            printer("🔴 --card needs --card-from: the value's own words inside the slice - one word, or the first "
                    "and (--card-to) the last.")
            return 2
    cperson = getattr(a, "card_person", None)
    if cperson is not None:                     # K396c (design K396b D3): whose value the span is - no line = client
        from . import cardfields as CF
        if not card:
            printer("🔴 --card-person goes with --card <field>: it names whose value the span is.")
            return 2
        if not CF.parse_person(cperson):
            printer("🔴 --card-person «%s» is none of the card's persons: client, spouse, child-<n> (n = the "
                    "questionnaire's child entry, 1-99)." % cperson)
            return 2
        cperson = CF.parse_person(cperson)
    from . import salary                                           # K271b: a side of a salary comparison
    from . import slots                                             # K376: an item / context side of a criterion slot
    slot_side = getattr(a, "side", None) in slots.SIDES
    plan = None
    # K439u2-b (K439u2 P4): a salary criterion's anchor is the own side's record - one fact holds the side's lines and
    # the slot's; the side's flags are checked as they are without a slot (an own side before it took none)
    own_slot = slots.own_slot(cat, getattr(a, "slot", None))
    if getattr(a, "slot", None):                                    # K377: --slot <criterion>/<slot> --set k=v
        plan, bad = slots.plan(a, cat, read_bank(cfg.abs(cfg["fact_bank"])) or {})
        if own_slot:
            bad = bad + salary.problems(a)
    else:
        bad = slots.problems(a) if slot_side else salary.problems(a)
    if not slot_side and plan is None and not getattr(a, "slot", None):
        given = [k for k in slots.ITEM_FLAGS + slots.CONTEXT_FLAGS if k not in ("period", "source_kind")
                 and getattr(a, k, None)]
        if given:
            bad.append("--%s describes a side of a criterion slot: give --side item or --side context"
                       % given[0].replace("_", "-"))
    if (slot_side or (getattr(a, "slot", None) and not own_slot)) and salary.role_flags(a):
        bad.append("--%s describes a side of a salary comparison (--side own or --side benchmark), not a criterion "
                   "slot" % salary.role_flags(a)[0].replace("_", "-"))
    if bad:
        for line in bad:
            printer("🔴 %s" % line)
        return 2
    if a.file:
        path = cfg.abs(a.file)
        if not os.path.isfile(path):
            printer("🔴 --file %s does not exist." % a.file)
            return 3
        got = name_id(os.path.basename(path), None)
        rec = {os.path.normcase(os.path.abspath(p)): e for p, e in recorded_ids(cfg).items()}.get(
            os.path.normcase(os.path.abspath(path)))                                   # K403: the record's id
        if rec and rec != eid:
            printer("🟡 the evidence record gives this file exhibit %s, not %s - the entry keeps the id you gave."
                    % (rec, eid))
        elif not rec and (not got or got[0] != eid):
            printer("🟡 the file name does not carry %s as krokai reads exhibit ids - the entry keeps the id you gave."
                    % eid)
    else:
        found = []
        recorded = recorded_ids(cfg)                      # K403: a file the record gives the id, whatever its name
        for d in cfg["exhibits"]:
            # K092: the requested id's own series is read even where no other file declares it.
            files, _probs = scan_exhibit_dir(cfg.abs(d), series=list(DEFAULT_SERIES) + [eid.split("-")[0]])
            files, _probs, _clash = with_recorded(files, _probs, recorded, cfg.abs(d))
            found += files.get(eid, [])
        if not found:
            printer("🔴 no file carries exhibit %s in its name or in the evidence record under %s."
                    % (eid, ", ".join(cfg["exhibits"])))
            printer("   Name the file with --file <path> (an id krokai cannot read from a name, a folder not listed in "
                    "casefile.json «exhibits»), or give it its id once: `krokai evidence add <file> --exhibit %s "
                    "--apply`." % eid)
            return 3
        groups = collections.OrderedDict()
        for p in found:
            groups.setdefault(_sha(p), []).append(p)
        if len(groups) > 1:
            # K038: 23 cited ids of a filed package had 2+ files that differ - a repaired copy beside the broken one,
            # a summary beside the PDF. Picking one silently is how a fact gets banked from the wrong document.
            printer("🔴 exhibit %s has %d different files - refusing to pick one:" % (eid, len(groups)))
            for h, ps in groups.items():
                printer("     --file \"%s\"   (sha256 %s%s)" % (_rel(ps[0], cfg.root), h[:12],
                                                             ", %d identical copies" % len(ps) if len(ps) > 1 else ""))
            return 3
        path = found[0]
    rel = _rel(path, cfg.root)
    rc_src, inside = _source_refused(cfg, path, rel, printer)          # K378g: a certificate, krokai's own copy
    if rc_src:
        return rc_src
    from . import workbook as W
    rows, cell_lines = [], []
    if cellmode or W.is_workbook(path) or W.is_legacy(path):
        got = _cell_slices(a, path, rel, eid, printer, root=cfg.root)
        if isinstance(got, int):
            return got
        sl, roles, rows, cell_lines = got
        page_label, layer = "-", "typeset"
    else:
        corpus = Corpus([], files=[path], derived_re=None, cache_dir=cfg.cache, quiet=True)
        if path not in corpus.paths:
            why = corpus.stub_why.get(path) or ("unreadable" if corpus.unreadable else "no text")
            printer("🔴 %s has no text a fact can be sliced from (%s)." % (rel, why))
            from .readers import OCR_HOW                               # K098c: the language and the mode
            printer("   A picture or a scan without a text layer: %s." % OCR_HOW)
            return 3
        text = corpus.text_of(path)
        printer("exhibit : %s -> %s" % (eid, rel))
        span, rc = _slice(text, nfrom, nto, a.to_nth, printer)
        if not span:
            return rc
        i, j = span
        sl = text[i:j]
        printer("slice   : %d characters" % len(sl))
        if len(sl) > LONG_SLICE_WARN:
            printer("   🟡 unusually long - a fact is held to the WHOLE slice, so a long one holds values of other "
                    "entities too; slice the sentence the fact stands in.")
        printer("  «%s%s»" % (sl[:300], "…" if len(sl) > 300 else ""))
        roles = {}
        if getattr(a, "side", None) in salary.SIDES:
            # 🔴 K382c (design K382b D3; the row probe on one synthetic table): krokai's text keeps no line or row break -
            # an HTML table, a DOCX table and a PDF written row by row each read as ONE run, every row's cells in order;
            # a PDF written column by column reads as columns. The one row boundary krokai can see is the next row's
            # code: a benchmark's row slice holding two occupation codes runs across rows, and another row's code and
            # figures would hold the sentence (the K382b2 probe: «$90.15» of a 10th-percentile row held percentile-90).
            codes = sorted(set(salary.SOC_IN_TEXT.findall(sl)))
            if a.side == "benchmark" and len(codes) > 1:
                printer("🔴 the row slice holds %d occupation codes (%s): it runs across table rows, so another row's code "
                        "and figures would hold the sentence. End it before the next row's code; slice the column header "
                        "with --header-from / --header-to, the title with --title-..., the footnote with --note-..."
                        % (len(codes), ", ".join(codes)))
                return 3
            # K382d: the same rule for a code of another system, counted in the declared code's own shape. NCO-2015's
            # «2512.0204» is a code's shape alone - refused as SOC's is; four digits are a figure's shape too - named
            # (yellow), never refused; a 1-3 digit group code has no shape krokai can tell from a figure - not counted.
            oc = salary.occ_code_of(getattr(a, "occ_code", None))
            many = salary.codes_in_row(oc, sl) if oc and a.side == "benchmark" else []
            if len(many) > 1 and "." in oc[1]:
                printer("🔴 the row slice holds %d %s occupation codes (%s): it runs across table rows, so another row's "
                        "code and figures would hold the sentence. End it before the next row's code." % (
                            len(many), oc[0], ", ".join(many)))
                return 3
            if len(many) > 1:
                printer("   🟡 the row slice holds %d four-digit numbers of a %s code's shape (%s): if one is another row's "
                        "code, the slice runs across rows and that row's figures would hold the sentence - end it before "
                        "the next row's code" % (len(many), oc[0], ", ".join(many)))
            for r in salary.ROLES:
                rf = _norm_anchor(getattr(a, "%s_from" % r, None) or "")
                rt = _norm_anchor(getattr(a, "%s_to" % r, None) or "")
                if not (rf and rt):
                    continue
                printer("%-8s: --%s-from / --%s-to, the same file" % (r, r, r))
                rspan, rc = _slice(text, rf, rt, getattr(a, "%s_to_nth" % r, None), printer)
                if not rspan:
                    return rc
                roles[r] = text[rspan[0]:rspan[1]]
                printer("  «%s%s» (%d characters)" % (roles[r][:300], "…" if len(roles[r]) > 300 else "", len(roles[r])))
            many = salary.header_columns(roles.get("header"))
            if many:
                printer("🔴 the header slice names %s: it spans several columns, so it would hold a statistic the figure "
                        "is not. Slice the one column header the figure stands under." % many)
                return 3
        pg = page_of(sl, path, corpus)
        pages = {n for a_, b_ in (pg or {}).get("pdf_pages") or () for n in range(a_, b_ + 1)}
        page_label = pg["label"] if pg else "-"
        printer("page    : %s" % page_label)
        if inside and _on_certificate(path, rel, pages, inside, printer):
            return 2
        layer = layer_of(corpus, path, pages)
        if layer != "typeset":
            printer("   🟡 %s" % layer)
        pic = corpus.picture_pages(path)
        if pic and pages & {n for n, _w in pic.get("flagged") or ()}:
            printer("   🟡 the slice stands on a page whose words are in a PICTURE: the text layer holds only a label "
                    "there - the facts in the picture are not in this slice.")
    held = SliceIndex([sl])
    if not (held.ym or held.years or held.values):
        printer("   🟡 the slice holds no date, amount or number - a sentence citing it is held to its names only.")
    else:
        printer("holds   : %d month(s) or year(s) of a date, %d number value(s)"
                % (len(held.ym) or len(held.years), len(held.values)))
    sal_lines = salary.entry_lines(a) if not slot_side and (not plan or own_slot) else []
    side_lines = (sal_lines + slots.plan_lines(plan) if plan and own_slot else slots.plan_lines(plan) if plan
                  else slots.entry_lines(a) if slot_side else sal_lines)
    if plan and not own_slot:
        for line in slots.plan_said(plan, cat, sl):
            printer(line)
    elif slot_side:
        for line in slots.add_lines(a, sl):
            printer(line)
    elif sal_lines:
        d = salary.side_of({"side": a.side, **{ln[2:].split(": ", 1)[0].lower(): ln.split(": ", 1)[1]
                                               for ln in sal_lines[1:]}})
        ent = dict({"slice": sl}, **{"%s slice" % r: v for r, v in roles.items()},
                   **{"row slice %d" % n: v for n, v in enumerate(rows, 1)})
        miss = dict(salary.unsaid(ent, d))
        printer("side    : %s of a salary comparison - `check` sets it beside the other side when one sentence "
                "cites both, each marker right after its figure: «$X [F-001] ... $Y [F-002]»" % a.side)
        for k in salary.ATTRS:
            if d.get(k):
                printer("   %-12s %s%s" % (k, d[k], "   🟡 the slice does not say it - the comparison rests on your "
                                                    "word there" if k in miss else ""))
        if "period" in miss and any(salary.assessed_only(d["period"], s) for s in salary.held_in("period", ent)):
            printer("   🟡 «%s» stands in the slice only as an assessment year: krokai does not hold the pay's period "
                    "by an assessment year's label" % d["period"])
    if plan and own_slot:                   # K439u2-b (K439u2 P4): the record's values, after the side's
        for line in slots.plan_said(plan, cat, sl):
            printer(line)
    card_lines, cspan, card_words = [], None, None
    if card:
        from . import cardfields as CF
        cfrom, cto = _norm_anchor(a.card_from), _norm_anchor(getattr(a, "card_to", None))
        cspan, why = CF.locate(sl, cfrom, cto, getattr(a, "card_to_nth", None))
        if not cspan:
            printer("🔴 %s" % why)
            return 3
        card_words = sl[cspan[0]:cspan[1]]
        zone = getattr(a, "card_zone", None)
        card_lines = (["- Card: %s" % card] + (["- Card person: %s" % cperson] if cperson else [])
                      + ["- Card span: %d-%d" % cspan] + (["- Card zone: %s" % zone] if zone else []))
        printer("card    : %s%s = «%s» (characters %d-%d of the slice%s) - `krokai card` re-reads these words from the "
                "slice and sets them beside the %s answer; krokai chose no value"
                % (card, " of %s" % cperson if cperson else "", card_words, cspan[0], cspan[1],
                   ", zone %s" % zone if zone else "", "%s's" % cperson if cperson else "client's"))
    bank_path = cfg.abs(cfg["fact_bank"])
    try:
        with io.open(bank_path, encoding="utf-8") as fh:
            bank_text = fh.read()
    except OSError:
        bank_text = FACT_HEADER
    taken = {fid(m.group(1)) for m in _ENTRY_RE.finditer(bank_text)}
    if a.entry_id:
        new = fid(a.entry_id if a.entry_id.upper().startswith("F-") else "F-" + a.entry_id)
        if new in taken:
            printer("🔴 %s is already in the fact bank - ids are never reused: a reused id silently redirects every "
                    "sentence that cites it." % new)
            return 3
    else:
        new = "F-%03d" % (max([int(x[2:]) for x in taken] or [0]) + 1)
    cmd = (cell_command(eid, a, rel if a.file else None) if cell_lines
           else add_command(eid, nfrom, nto, a.to_nth, rel if a.file else None))
    for r in salary.ROLES:                                          # K382c: the role anchors slice them again
        if r in roles and not cell_lines:
            cmd += ' --%s-from "%s" --%s-to "%s"' % (r, _norm_anchor(getattr(a, "%s_from" % r))[:60], r,
                                                     _norm_anchor(getattr(a, "%s_to" % r))[-60:])
            if getattr(a, "%s_to_nth" % r, None):
                cmd += " --%s-to-nth %d" % (r, getattr(a, "%s_to_nth" % r))
    role_lines = ["- %s slice: %s" % (r.capitalize(), roles[r]) for r in salary.ROLES if r in roles]
    if card:                                                        # K391c: the command that binds it again
        cmd += ' --card %s --card-from "%s"' % (card, cfrom[:60])
        if cto and cto != cfrom:
            cmd += ' --card-to "%s"' % cto[-60:]
        if getattr(a, "card_to_nth", None):
            cmd += " --card-to-nth %d" % a.card_to_nth
        if getattr(a, "card_zone", None):
            cmd += " --card-zone %s" % a.card_zone
        if cperson:
            cmd += " --card-person %s" % cperson
    body = bank_body(bank_text, [entry_block(new, eid, rel, _sha(path), page_label, layer, cmd, sl,
                                             list(side_lines or ()) + cell_lines + role_lines + card_lines)])
    printer("entry   : %s -> %s" % (new, _rel(bank_path, cfg.root)))
    if not a.apply:
        printer("\nDRY RUN - nothing was written. Re-run with --apply to write.")
        return 0
    _write_atomic(bank_path, body)
    back = read_bank(bank_path) or {}
    if back.get(new, {}).get("slice") != sl or role_slices(back.get(new, {})) != roles \
            or row_slices(back.get(new, {})) != rows:
        printer("🔴 post-write re-read FAILED: %s is not in %s as written - inspect the file before writing again."
                % (new, bank_path))
        return 1
    if card:
        from . import cardfields as CF
        got = back.get(new, {})
        if got.get("card") != card or CF.span_of(got) != cspan or got["slice"][cspan[0]:cspan[1]] != card_words \
                or got.get("card person") != cperson:
            printer("🔴 post-write re-read FAILED: %s's card binding does not read back as written - inspect %s."
                    % (new, bank_path))
            return 1
    printer("\nwritten : %s (re-read from disk: %s holds the slice as sliced)" % (bank_path, new))
    if side_lines and not slot_side and (not plan or own_slot):    # K271c: a comparison cites each side after its figure
        printer("cite it : put [%s] right after the figure it holds; `krokai check` holds the part of the sentence "
                "the marker closes to this slice." % new)
    else:
        printer("cite it : end the draft sentence with [%s]; `krokai check` holds the sentence to this slice." % new)
    return 0


# ===================================================================================================== the check
_SENT_END = re.compile("(?<=[.!?])[\"'”’)\\]]*\\s+(?=[\"'“(\\[]*[A-Z0-9\\[])")
_STOP_WORD_RE = re.compile(r"([A-Za-z][A-Za-z.]*)[.!?]$")


def _abbreviation_stop(text, i):
    """True when the stop that ends at `i` closes an abbreviation - a word of `_ABBR`, a single letter or a dotted
    word («Dr.», «Inc.», «U.S.», «e.g.») - and so ends no sentence. A window of 60 characters: the word, never the
    whole text before it (a 40 000-character exhibit has no paragraph break to bound the search)."""
    w = _STOP_WORD_RE.search(text, max(0, i - 60), i)
    return bool(w) and (w.group(1).lower() in _ABBR or len(w.group(1)) == 1 or "." in w.group(1))


def sentence_ends(text):
    """The `_SENT_END` matches of `text` that end a sentence - a stop that closes an abbreviation does not."""
    return [m for m in _SENT_END.finditer(text) if not _abbreviation_stop(text, m.start())]


def split_sentences(text):
    """[(start, end)] of the sentences of `text`, empty pieces dropped. THE splitter of this module and of
    `facts import`'s omission lists (K297b, 2026-12-11): `facts import` (K119b) cut on `_SENT_END` alone and printed
    «In my opinion, Dr.» and «Example's method is among the most significant advances ...» as two sentences - an
    opinion apart from its holder; K297 part 1 found the cut in about half of a real petition's exhibit files. The
    cost of the guard, kept: a sentence that truly ends on «Inc.» or «U.S.» runs on into the next one."""
    out, a = [], 0
    for m in sentence_ends(text):
        out.append((a, m.start()))
        a = m.end()
    out.append((a, len(text)))
    return [(x, y) for x, y in out if text[x:y].strip()]


def _sentence_at(body, a, b):
    """The sentence of `body` that the marker at [a, b) closes - a marker standing right after a full stop («… 2020.
    [F-3]») belongs to the sentence before it."""
    lo, hi = _sentence_span(body, a, b)
    return body[lo:hi].strip()


def _segments(body, marks):
    """K271c: in a sentence with two or more markers, each marker is held to the part of the sentence it closes - from
    the marker before it (or the sentence start) to its own end; the text after the last marker goes to the last one.
    `marks` = [(sentence start, sentence end, marker start, marker end, ref)] of one file; sets ref["segment"] and
    ref["peers"] (the other markers' ids) on a sentence with several markers, nothing on a single-marker sentence.
    WHY (K271b, measured on the salary comparison «$X [F-1] tops the mean of $Y [F-2].»): each marker held to the
    WHOLE sentence read both figures against both slices - two 🔴 for two banked figures, and the same two 🔴 when the
    figures were SWAPPED, so the red told nothing; one marker [F-1, F-2] holds the sentence to the union of the slices
    and reads a swapped pair green. A citation inside a sentence supports the part it follows (law library guides to
    Bluebook Rule 1.1: «Citation clauses support only part of the sentence ... immediately following the proposition
    that they support», libguides.nova.edu, read 2026-12-11). Never stricter than the whole sentence: each part lies
    inside it, so no figure turns red that was not red before."""
    by = collections.OrderedDict()
    for lo, hi, a, b, r in marks:
        by.setdefault(lo, []).append((a, b, hi, r))
    for lo, ms in by.items():
        if len(ms) < 2:
            continue
        ms.sort(key=lambda x: x[0])
        end = max(x[2] for x in ms)
        for k, (_a, b, _hi, r) in enumerate(ms):
            r["segment"] = body[ms[k - 1][1] if k else lo:b if k < len(ms) - 1 else end].strip()
            r["peers"] = [x[3]["ids"] for x in ms if x[3] is not r]


def _sentence_span(body, a, b):
    """(start, end) in `body` of the sentence the marker at [a, b) closes (`_sentence_at`)."""
    ps = body.rfind("\n\n", 0, a)
    ps = 0 if ps < 0 else ps + 2
    pe = body.find("\n\n", b)
    pe = len(body) if pe < 0 else pe
    par = body[ps:pe]
    ka, kb = a - ps, b - ps
    cuts = [0] + [m.end() for m in sentence_ends(par)] + [len(par)]   # «Dr.», «U.S.», «Ex.» end no sentence
    k = bisect.bisect_right(cuts, ka) - 1
    lo, hi = cuts[k], cuts[min(k + 1, len(cuts) - 1)]
    if k > 0 and not re.search(r"[A-Za-z0-9]", par[lo:ka]):
        lo, hi = cuts[k - 1], kb
    return ps + lo, ps + max(hi, kb)


def _slice_state(cfg, e):
    """(still there, note) - is the entry's slice still in its exhibit file, read as `facts add` read it."""
    from .readers import corpus_text
    rel = e.get("file") or ""
    p = cfg.abs(rel) if rel else None
    if not p or not os.path.isfile(p):
        return False, "its exhibit file is gone: %s" % (rel or "(no File line)")
    if e.get("cell"):                                               # K382e: a workbook's cells, read again
        return _cell_state(p, rel, e)
    try:
        text = corpus_text(p, cfg.cache)
    except Exception as exc:                                       # noqa: BLE001 - reported, never swallowed
        return False, "%s while reading %s" % (type(exc).__name__, rel)
    if not e.get("slice") or e["slice"] not in text:
        return False, "the slice is no longer in %s - the file changed or the entry was edited by hand" % rel
    for role, s in role_slices(e).items():                         # K382c: a role slice gone reads as the row
        if s not in text:
            return False, ("the %s slice is no longer in %s - the file changed or the entry was edited by hand"
                           % (role, rel))
    if e.get("sha256") and _sha(p) != e["sha256"]:
        return True, "the file changed since banking (sha256), the slice is still in it"
    return True, ""


def _cell_state(p, rel, e):
    """(still there, note) of a cell entry: each banked cell must still store its slice (`facts add --cell`)."""
    from . import workbook as W
    pairs = [(e["cell"], e.get("slice") or "", "")]
    n = 1
    while e.get("row cell %d" % n):
        pairs.append((e["row cell %d" % n], e.get("row slice %d" % n) or "", "row "))
        n += 1
    pairs += [(e["%s cell" % r], e.get("%s slice" % r) or "", "%s " % r) for r in ("title", "header", "note")
              if e.get("%s cell" % r)]
    try:
        book = W.Book(p)
    except W.WorkbookError as exc:
        return False, str(exc)
    try:
        for ref, want, what in pairs:
            try:
                _k, _c, _r, cl = W.read_cell(book, ref, "the %scell" % what)
            except W.WorkbookError as exc:
                return False, "%s - the file changed or the entry was edited by hand" % exc
            if W.fold(cl.text) != want:
                return False, ("the %scell %s no longer stores the slice in %s - the file changed or the entry was "
                               "edited by hand" % (what, ref, rel))
    finally:
        book.close()
    if e.get("sha256") and _sha(p) != e["sha256"]:
        return True, "the file changed since banking (sha256), each cell still stores its slice"
    return True, ""


def currency_note(t, idx):
    """K439x: « (the slice prints this figure as RUB 312,000,000 - another currency)» for an amount whose value the slice
    prints only beside another currency, else «»."""
    o = idx.other_currency(t)
    return " (the slice prints this figure as %s - another currency)" % "; ".join(o) if o else ""


def _fmt(t, idx):
    if t["kind"] == DATE and t["key"][2] is not None and (t["key"][0], t["key"][1]) in idx.ym:
        return "%s (the slice holds the month, not the day)" % t["raw"]
    return t["raw"] + (currency_note(t, idx) or idx.note(t))       # K443: the reading notes (`SliceIndex.note`)


# K439x2b (K439w D8, K439x2 E13): the words of a place wider than a record's territory. Code, never slot data
# (`slots.STOP_WORDS` holds «international»: the data never characterizes). Measured on the K439w sample: a
# «worldwide» sentence citing a domestic box office record read 🟢 with no line
_WIDER_RX = re.compile(r"(?i)\b(?:world[\s-]?wide|globally|global|internationally|international|around\s+the\s+world)\b")


def _wider(r, entries, wide):
    """K439x2b (K439x2 E13): the lines of one reference whose part of the sentence says «worldwide», «global(ly)»,
    «international(ly)» or «around the world» while a cited fact banked in a slot with a territory (`wide`: the
    «criterion/slot» names, read by the caller from the category data) holds none of those words in its territory or
    its slice - a reading line, never a verdict and never the exit code. [] when none."""
    part = r.get("segment") or r["sentence"]
    said = []
    for m in _WIDER_RX.finditer(part):
        if m.group(0).lower() not in said:
            said.append(m.group(0).lower())
    out = []
    for i, e in entries if said else ():
        if not {x.strip().lower() for x in (e.get("slot") or "").split(",") if "/" in x} & wide:
            continue
        terr = (e.get("territory") or "").strip()
        if _WIDER_RX.search(terr) or any(_WIDER_RX.search(s) for s in slices_of(e)):
            continue
        out.append("%s: the part citing it says %s - the territory banked is %s and its slice prints none of those "
                   "words; which place the figure covers is the attorney's reading" % (
                       i, ", ".join("«%s»" % w for w in said), "«%s»" % terr if terr else "not stated"))
    return out


def check_docs(cfg, docs, packs=None, wide=None):
    """Every [F-nnn] reference in the drafts, graded against the fact bank. `docs` = run.scan_matter's
    (tier, rel, body, mtime) list. Returns {"refs": [...], "bank": rel path, "entries": n}. K439x2b: `wide` - the
    «criterion/slot» names whose facts carry a territory (`slots.territory_slots`, read by the caller): a row whose part
    says «worldwide» beside such a fact that holds none of it gets «wider» (its lines)."""
    from .exhibit_check import FACT_MARKER_RE, ids_in_text
    refs = []
    after = set()                       # K379c: id() of a ref whose marker stands right after another of its sentence
    for tier, rel, body, _mt in docs:
        marks = []
        for m in FACT_MARKER_RE.finditer(body or ""):
            lo, hi = _sentence_span(body, m.start(), m.end())
            refs.append({"tier": tier, "file": rel, "line": body.count("\n", 0, m.start()) + 1,
                         "ids": [fid(x) for x in re.findall(r"F-\d{1,4}", m.group(1))],
                         "sentence": body[lo:hi].strip()})
            marks.append((lo, hi, m.start(), m.end(), refs[-1]))
        _segments(body, marks)
        after.update(id(r2) for (lo, _h, _a, b, _r), (lo2, _h2, a2, _b2, r2) in zip(marks, marks[1:])
                     if lo == lo2 and not re.search(r"[A-Za-z0-9]", body[b:a2]))
    bank_path = cfg.abs(cfg["fact_bank"])
    if not refs:
        return {"refs": [], "bank": _rel(bank_path, cfg.root), "entries": 0}
    bank = read_bank(bank_path)
    state, hard_of = {}, {}
    for r in refs:
        entries = [(i, (bank or {}).get(i)) for i in r["ids"]]
        r.update(missing=[], names=[], ocr=[], notes=[], detail="")
        unknown = [i for i, e in entries if not e]
        if unknown:
            r["verdict"] = UNKNOWN_ENTRY
            r["detail"] = "%s not in the fact bank (%s)" % (", ".join(unknown), _rel(bank_path, cfg.root)
                                                           if bank is not None else "no fact bank file yet")
            continue
        for i, e in entries:
            if i not in state:
                state[i] = _slice_state(cfg, e)
        gone = [(i, state[i][1]) for i, _e in entries if not state[i][0]]
        if gone:
            r["verdict"] = SLICE_GONE
            r["detail"] = "; ".join("%s: %s" % g for g in gone)
            continue
        r["notes"] = ["%s: %s" % (i, state[i][1]) for i, _e in entries if state[i][1]]
        idx = SliceIndex([s for _i, e in entries for s in slices_of(e)])     # K382c: the row and its role slices
        toks = sentence_tokens(r.get("segment") or r["sentence"], packs)
        hard = hard_of[id(r)] = [t for t in toks if t["kind"] != NAME]
        r["missing"] = [_fmt(t, idx) for t in hard if not idx.holds(t)]
        elsewhere = []                                          # K271c: a figure another marker of the sentence holds
        for pid in r.get("peers") or ():
            pe = [(bank or {}).get(i) for i in pid]
            if all(pe):
                pix = SliceIndex([s for e in pe for s in slices_of(e)])
                there = [t["raw"] for t in hard if not idx.holds(t) and pix.holds(t)]
                if there:
                    elsewhere.append("%s stand(s) in the slice of %s - in a sentence with several markers each "
                                     "marker holds the part it closes; a swapped pair reads so"
                                     % (", ".join(there), ", ".join(pid)))
        r["names"] = [t["raw"] for t in toks if t["kind"] == NAME and not idx.holds(t)]
        r["ocr"] = [i for i, e in entries if (e.get("text layer") or "").lower().startswith("ocr")]
        cited = ids_in_text(r["sentence"])
        wrong = [(i, e.get("exhibit")) for i, e in entries if cited and e.get("exhibit") not in cited]
        if wrong:
            r["verdict"] = WRONG_EXHIBIT
            r["detail"] = "; ".join("%s is a slice of %s, the sentence cites %s" % (i, x, ", ".join(sorted(cited)))
                                    for i, x in wrong)
        elif r["missing"]:
            r["verdict"] = NOT_IN_SLICE
        elif not hard:
            r["verdict"] = NOTHING
        else:
            r["verdict"] = SUPPORTED
        if r["missing"]:
            miss = "; ".join(["not in the slice: %s" % ", ".join(r["missing"])] + elsewhere)
            r["detail"] = "%s; %s" % (r["detail"], miss) if r["detail"] else miss
        far = _wider(r, entries, wide) if wide else []
        if far:                                 # K439x2b (E13): only on such a row - every other row keeps its keys
            r["wider"] = far
    via, no_layer = _client_words(cfg, refs, bank or {}, after, hard_of)
    return {"refs": refs, "bank": _rel(bank_path, cfg.root), "entries": len(bank or {}), "via": via,
            "no_layer": no_layer}


# 🔴 K379c (2026-12-17, design `K379b`): a sentence part whose every cited slice is the CLIENT'S OWN WORDS (a statement
# in exhibits/client-statements/, layer L1) read 🟢 SUPPORTED exactly like one held by a certificate others issued
# (measured by K379 part 1 on REPORT.md), and the attorney could not see which claims rest on the client's word alone.
# Some claims are properly shown by the client's words (a beneficiary's own statement of plans, 8 C.F.R. 204.5(h)(5) -
# EB-1A only), so the part is NAMED, never graded: a reading list - never a verdict, a red or the exit code (10 of 10
# reviewers), never the words corroborated / insufficient / independent (an agent drafting the petition acts on the
# words krokai uses). Whose words a slice is = the layer FOLDER of the path the bank entry names (`evidence.fact_layers`;
# a derived file its original's) - never the `--origin` (who handed the file in, K418): a certificate the client sent
# stays an official document. A file in no layer folder reads None: never named, never cleared (one line counts them).
L1 = "client-statements"
CLIENT_WORDS_HEAD = "Cited only to the client's own words"
_VIA = {"translation": "a translation", "ocr": "an OCR layer", "label": "a labelled copy", "redaction": "a redacted copy",
        "excerpt": "an excerpt"}


def _client_words(cfg, refs, bank, after, hard_of):
    """K379c: set `layers` ({id: the layer folder of its bank entry's file, or None}) and `client_words_only` on EVERY
    row; returns ({fact id: (derived kind, original path)} for the ids sliced from a derived file, the number of tiers
    A+B rows a file in no layer folder kept from being named). A row is the client's words only when (a) its verdict
    is SUPPORTED or NOTHING - never beside a red; (b) every id it cites is a slice of a file in client-statements/ (one statement never
    backs another: two statements for one figure are still the client's words); (c) no OTHER marker of its sentence
    cites a slice from anywhere else - a document others issued or wrote, or a file in no layer folder - that holds every
    date, amount and number of its part (K271c's parts: «2021 [F-001] [F-003].» gives [F-003] only «[F-003].», so the
    certificate behind it holds the year of [F-001]'s part); (d) its marker does not stand right after another marker
    of the sentence: «2021 [F-003] [F-001].» - the second cites the part the first closes and holds none of its own."""
    files = sorted({bank[i]["file"] for r in refs for i in r["ids"] if bank.get(i) and bank[i].get("file")})
    if files:
        from .evidence import fact_sources                      # the folders and the record, read once (D6)
        lay = fact_sources(cfg, files)
    else:
        lay = {}

    def layer(i):
        f = bank[i].get("file") if bank.get(i) else None
        return lay.get(f, (None, None))[0] if f else None

    def only(r, none_is_l1=False):
        if r.get("verdict") not in (SUPPORTED, NOTHING) or id(r) in after:
            return False
        if not all(x == L1 or (none_is_l1 and x is None) for x in r["layers"].values()):
            return False
        hard = hard_of.get(id(r)) or ()
        others = [bank[i]["slice"] for pid in r.get("peers") or () for i in pid
                  if bank.get(i) and bank[i].get("slice") and layer(i) != L1]
        return not (hard and others and all(SliceIndex(others).holds(t) for t in hard))

    no_layer = 0
    for r in refs:
        r["layers"] = {i: layer(i) for i in r["ids"]}
        r["client_words_only"] = only(r)
        if (not r["client_words_only"] and r["tier"] in ("A", "B") and None in r["layers"].values()
                and only(r, none_is_l1=True)):
            no_layer += 1
    via = {}
    for r in refs:
        for i in r["ids"]:
            f = bank[i].get("file") if bank.get(i) else None
            if f and lay.get(f, (None, None))[1]:
                via[i] = lay[f][1]
            if f and lay.get(f, (None, None, None))[2]:         # K378g (D13): the translation's words, any layer
                r.setdefault("translation", {})[i] = lay[f][2]
    return via, no_layer


def red_count(fres, tiers="AB"):
    return sum(1 for r in (fres or {}).get("refs") or () if r["verdict"] in RED and r["tier"] in tiers)


def console_lines(fres):
    """What `check` prints about the fact references (empty when the drafts cite none)."""
    refs = (fres or {}).get("refs") or []
    if not refs:
        return []
    c = collections.Counter(r["verdict"] for r in refs)
    red = sum(c[v] for v in RED)
    out = ["%s FACTS: %d sentence(s) cite the fact bank (%s, %d entries) - %d held by their slice, %d 🔴 %s"
           % ("🔴" if red else "✅", len(refs), fres["bank"], fres["entries"], c[SUPPORTED], red,
              " · ".join("%s %d" % (v, c[v]) for v in RED if c[v]) or "none")]
    out += client_words_lines(fres)                     # K379c: right under the FACTS line, never in its counts
    if c[NOTHING]:
        out.append("   ⚪ %d state no date, amount or number - nothing was held to their slice." % c[NOTHING])
    nn = sum(1 for r in refs if r["names"])
    if nn:
        out.append("   🟡 %d name a word their slice does not hold - read them: names are listed, never counted "
                   "(REPORT.md)." % nn)
    no = sum(1 for r in refs if r["ocr"] and r["verdict"] == SUPPORTED)
    if no:
        out.append("   🟡 %d held by a slice read from an OCR layer - confirm its digits against the page image." % no)
    nw = sum(1 for r in refs if r.get("wider"))
    if nw:                                      # K439x2b (K439x2 E13): never in the counts above or the exit code
        # the capitals name the line in the advisory index at the output's head (`run._advice_head`)
        out.append("   🟡 WIDER THAN ITS RECORD: %d sentence part(s) say «worldwide», «global», «international» or "
                   "«around the world» beside a record banked for a territory that holds none of those words - read "
                   "them (REPORT.md); never a verdict or the exit code." % nw)
    if red:
        out.append("   Tiers A+B red facts count in the exit code; REPORT.md «Facts held to their slices» lists "
                   "every reference.")
    return out


def report_md(fres, cap=200):
    refs = (fres or {}).get("refs") or []
    if not refs:
        return []
    md = ["## Facts held to their slices", "",
          "Each sentence carrying `[F-nnn]` is held to the banked slice(s): every date, amount and number of the "
          "sentence must stand in it (in a sentence with several markers, each marker holds the part of the sentence "
          "it closes), and the exhibit the sentence cites must be the entry's. Names are listed when "
          "the slice does not hold them - for reading, never counted (measured: a red on names would be wrong about "
          "half the time). Bank: `%s`." % fres["bank"], ""]
    order = {v: k for k, v in enumerate(RED + (NOTHING, SUPPORTED))}
    for r in sorted(refs, key=lambda r: (order.get(r["verdict"], 99), r["file"], r["line"]))[:cap]:
        extra = []
        if r.get("detail"):
            extra.append(r["detail"])
        if r.get("names"):
            extra.append("🟡 names the slice does not hold: %s" % ", ".join(r["names"]))
        if r.get("ocr"):
            extra.append("🟡 %s rest(s) on an OCR layer" % ", ".join(r["ocr"]))
        extra += ["%s sliced from %s" % (i, t["words"]) for i, t in sorted((r.get("translation") or {}).items())]
        extra += r.get("notes") or []
        extra += ["🟡 %s" % x for x in r.get("wider") or ()]                   # K439x2b (E13)
        md.append("* %s **%s** · `%s:%d` · %s%s" % (MARK.get(r["verdict"], ""), r["verdict"], r["file"], r["line"],
                                                    ", ".join(r["ids"]), (" - " + "; ".join(extra)) if extra else ""))
    if len(refs) > cap:
        md.append("* … and %d more (`result.json` `facts`)" % (len(refs) - cap))
    return md + [""] + client_words_md(fres)


def _client_rows(fres):
    return [r for r in (fres or {}).get("refs") or () if r.get("client_words_only") and r["tier"] in ("A", "B")]


def client_words_lines(fres):
    """K379c: the console's count of tiers A+B sentence parts cited only to the client's own words, and of those a file
    in no layer folder kept from being read - each line only when its count is not 0."""
    n, k = len(_client_rows(fres)), int((fres or {}).get("no_layer") or 0)
    out = []
    if n:                       # the capitals name the line in the advisory index at the output's head (E-1574)
        out.append("   ℹ️ CLIENT'S OWN WORDS, tiers A+B: %d sentence part(s) cite only the client's own words (every "
                   "slice cited for them stands in client-statements/) - a record of what the client said, never a "
                   "verdict or the exit code; REPORT.md «%s»." % (n, CLIENT_WORDS_HEAD))
    if k:
        out.append("   ℹ️ " + _no_layer_text(k))
    return out


def _no_layer_text(k):
    return ("NO LAYER FOLDER, tiers A+B: %d sentence part(s) cite a file in no layer folder, or a translation with no "
            "recorded original - whose words it holds is not read from a folder, so such parts are neither named as "
            "the client's own words nor cleared (result.json «facts» «layers»: null)." % k)


def client_words_md(fres, cap=200):
    """K379c: REPORT.md's section after «Facts held to their slices» - every tiers A+B sentence part cited only to the
    client's own words, by file and line; its own cap."""
    rows, k = _client_rows(fres), int((fres or {}).get("no_layer") or 0)
    if not rows and not k:
        return []
    md = ["## " + CLIENT_WORDS_HEAD, "",
          "Each line is a sentence part (tiers A+B) whose every cited slice stands in exhibits/client-statements/ - "
          "the client's own words, a record of what the client said - and no other marker of its sentence cites a "
          "document others issued or wrote that holds its dates, amounts and numbers. krokai held the part to the "
          "client's words, not to the facts behind them. What the client's words can show is the attorney's call: "
          "this is a reading list - never a verdict, never the exit code, and not a sentence for the petition.", ""]
    if k:
        md += ["ℹ️ " + _no_layer_text(k), ""]
    via = (fres or {}).get("via") or {}
    for r in rows[:cap]:
        tr = r.get("translation") or {}                 # K378g (D13): a translation's words name its certificate too
        notes = ["%s via %s" % (i, tr[i]["words"]) if i in tr else
                 "%s via %s of `%s`" % (i, _VIA.get(via[i][0], "a file made from"), via[i][1])
                 for i in r["ids"] if via.get(i) or i in tr]
        md.append("* `%s:%d` · %s · tier %s%s" % (r["file"], r["line"], ", ".join(r["ids"]), r["tier"],
                                                  (" - " + "; ".join(notes)) if notes else ""))
    if len(rows) > cap:
        md.append("* … and %d more (`result.json` `facts`, «client_words_only»)" % (len(rows) - cap))
    return md + [""]
