"""Currency codes, signs and words as krokai reads them: one table, and one reader of a printed currency marker.

🔴 K440o2b (K440n D5, ledger E-1772): a Brazilian pay record prints «R$ 30.000,00», and its side's --currency BRL
rested on the drafter's word: `salary.said` read a currency through its own table (`salary._CUR`) and knew no «R$»,
while the fact check's amount reader read «R$» as an unknown dollar. Calling the fact check's reader from `salary`
closed an import cycle (`facts` imports `salary` inside two functions, and pin k194 counts those imports). So the
tables and the reader of a marker live HERE, below both modules: `facts` builds its amount patterns from them («an
amount keeps its currency», K439x), and `salary` reads a declared currency's sign through the same reader
(`signs_in`). This module imports nothing of krokai's.

Where the table came from, each part where it was paid for:
- K439x (K439w's read, reproduced through `check`): an amount was held by its value alone - «$312 million» read 🟢
  SUPPORTED against a slice printing «RUB 312,000,000». Each amount keeps its currency marker, read as `salary._CUR`
  reads it (K439u: «C$» and «A$» are no US dollars, «Canadian dollars» neither; «US$» is).
- K443 (D8): «USD 100» read 🟢 against «CHF 100» - a code outside the first 13 left the slice's figure BARE, and a bare
  figure holds every currency. Every other active code of ISO 4217 List One (SIX, the maintenance agency, published
  2026-09-17, 178 codes, read 2026-12-26) is a currency - except the codes that are English words or common capitals
  (ALL, AMD, BAM, BOB, CUP, CVE, GEL, MAD, MOP, NAD, PEN, SOS, TOP, TRY) and USN, XTS, XXX (no currencies). These are
  read in CAPITALS only, before a figure and after it.
- K440o2b: «R$» is the Brazilian real's own sign - Lei nº 9.069/1995, art. 1º § 1º: «As importâncias em dinheiro serão
  grafadas precedidas do símbolo R$» (planalto.gov.br, read 2026-12-27). The other signs added are every sign that the
  Unicode Standard's chart of Currency Symbols (U+20A0-20CF, version 18.0, read 2026-12-27) names for ONE country's
  currency. Left out on purpose: the won sign (the chart says «Korea» - there are two wons), the colon sign («Costa
  Rica, El Salvador»), the rupee sign («India, unofficial legacy practice»), the cruzeiro sign (Brazil's currency before
  the real), the historical signs, and the yen sign (JPY and CNY). A sign that names several currencies stays unread,
  so its figure reads bare, as before; a «$» alone stays «$» (`facts.same_currency`).
"""
from __future__ import annotations

import re

DOLLAR_PRE = {"US": "USD", "U.S.": "USD", "C": "CAD", "CA": "CAD", "Can": "CAD", "CAN": "CAD", "CDN": "CAD",
              "A": "AUD", "AU": "AUD", "HK": "HKD", "NZ": "NZD", "S": "SGD", "SG": "SGD", "R": "BRL"}
CODES = {"USD": "USD", "EUR": "EUR", "GBP": "GBP", "RUB": "RUB", "INR": "INR", "RS": "INR", "RS.": "INR",
         "CAD": "CAD", "AUD": "AUD", "HKD": "HKD", "NZD": "NZD", "SGD": "SGD", "CNY": "CNY", "RMB": "CNY",
         "JPY": "JPY"}
SYMBOLS = {"€": "EUR", "£": "GBP", "₽": "RUB", "₹": "INR",
           # K440o2b: the Unicode 18.0 chart's signs of one country's currency (the module's docstring)
           "₴": "UAH", "₸": "KZT", "₺": "TRY", "₼": "AZN", "₾": "GEL", "₪": "ILS", "₫": "VND", "₦": "NGN", "₵": "GHS",
           "₲": "PYG", "₭": "LAK", "₮": "MNT", "₱": "PHP",
           "⃀": "KGS", "⃁": "SAR", "⃂": "MVR", "⃃": "AED", "⃄": "OMR"}
WORDS = {"euro": "EUR", "ruble": "RUB", "rouble": "RUB", "rupee": "INR", "yen": "JPY", "yuan": "CNY"}
ADJ = {"us": "USD", "u.s.": "USD", "u.s": "USD", "canadian": "CAD", "australian": "AUD", "hong kong": "HKD",
       "new zealand": "NZD", "singapore": "SGD"}
DOLLARS = frozenset(("USD", "CAD", "AUD", "HKD", "NZD", "SGD"))
CODE_RX = r"USD|EUR|GBP|RUB|INR|CAD|AUD|HKD|NZD|SGD|CNY|RMB|JPY"
ISO_MORE = (
    "AED AFN AOA ARS AWG AZN BBD BDT BHD BIF BMD BND BOV BRL BSD BTN BWP BYN BZD CDF CHE CHF CHW CLF CLP COP COU CRC "
    "CZK DJF DKK DOP DZD EGP ERN ETB FJD FKP GHS GIP GMD GNF GTQ GYD HNL HTG HUF IDR ILS IQD IRR ISK JMD JOD KES KGS "
    "KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD MDL MGA MKD MMK MNT MRU MUR MVR MWK MXN MXV MYR MZN NGN NIO "
    "NOK NPR OMR PAB PGK PHP PKR PLN PYG QAR RON RSD RWF SAR SBD SCR SDG SEK SHP SLE SRD SSP STN SVC SYP SZL THB TJS "
    "TMT TND TTD TWD TZS UAH UGX UYI UYU UYW UZS VED VES VND VUV WST XAD XAF XAG XAU XBA XBB XBC XBD XCD XCG XDR XOF "
    "XPD XPF XPT XSU XUA YER ZAR ZMW ZWG").split()
CODES.update((c, c) for c in ISO_MORE)
MORE_RX = "|".join(ISO_MORE)
ALL_CODES_RX = "%s|%s" % (CODE_RX, MORE_RX)
# The sign part of an amount (`facts._AMOUNT_RES` puts the figure after it): a «$» glued to letters is that country's
# dollar («C$100» read as «$100» - US dollars - before K439x); K443 (D7): «CAD $700» - the code beside a «$» names it
DOLLAR_RX = r"(?<![A-Za-z])(?:(?P<pre3>%s)\s|(?P<pre>US|U\.S\.)\s?|(?P<pre2>[A-Z][A-Za-z]{0,2}))?\$" % ALL_CODES_RX
SYM_RX = "[%s]" % "".join(SYMBOLS)
_SIGN_RES = (re.compile(DOLLAR_RX), re.compile("(?P<sym>%s)" % SYM_RX))


def marker(g):
    """The currency marker of an amount match's groups (`m.groupdict()`, K439x): an ISO code, «$» for a dollar sign or
    the word «dollars» standing alone, «<letters>$» for a dollar of a prefix krokai does not know («MX$»)."""
    if g.get("post") or g.get("pre3"):              # K443 (D7): «$700 CAD», «CAD $700»
        return CODES[(g.get("post") or g["pre3"]).upper()]
    if g.get("pre"):
        return "USD"
    if g.get("pre2"):
        return DOLLAR_PRE.get(g["pre2"]) or CODES.get(g["pre2"]) or g["pre2"] + "$"     # K443: «CAD$700»
    if "pre" in g:
        return "$"
    if g.get("code"):
        return CODES[g["code"].upper()]
    if g.get("sym") or g.get("asym"):
        return SYMBOLS[g.get("sym") or g.get("asym")]
    if g.get("acode"):
        return CODES[g["acode"].upper()]
    if g.get("dol"):
        return ADJ.get(re.sub(r"\s+", " ", g["adj"]).lower()) if g.get("adj") else "$"
    if g.get("aword"):
        return WORDS[g["aword"].lower()]
    return "RUB" if g.get("rub") else None


def signs_in(text):
    """{ISO code} of every currency sign `text` prints that names ONE currency, read by `marker` - the reader of an
    amount's own sign: «R$» BRL, «C$» CAD, «US$» USD, «₴» UAH, with or without a figure beside it. A «$» alone, a
    «<letters>$» of a prefix krokai does not know («CR$», the cruzeiro real), a code or a word name none here."""
    out = set()
    for rx in _SIGN_RES:
        for m in rx.finditer(text or ""):
            c = marker(m.groupdict())
            if c and c != "$" and not c.endswith("$"):
                out.add(c)
    return out
