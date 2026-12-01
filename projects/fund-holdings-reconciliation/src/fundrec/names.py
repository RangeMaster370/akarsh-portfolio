"""Similarity between the issuer name in N-PORT and the legal names registered with GLEIF."""
import re
import unicodedata

LEGAL = {"PLC", "SA", "AG", "NV", "INC", "CO", "LTD", "LIMITED", "CORP", "CORPORATION", "SE", "KK", "ASA", "AB", "SPA",
         "S", "A", "THE", "GROUP", "HOLDINGS", "HOLDING", "CO.,", "COMPANY", "BV", "OYJ", "AS", "N", "V", "TBK", "PT", "SAB",
         "DE", "CV", "BHD", "PCL", "PUBLIC", "KGAA", "GMBH", "NPV", "ORD", "SHS", "REG"}


def tokens(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().upper()
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    return {t for t in s.split() if t not in LEGAL and len(t) > 1}


def similarity(a, names):
    """Best token Jaccard between one name and any of several registered names (0..1)."""
    ta = tokens(a)
    best = 0.0
    for n in names:
        tb = tokens(n)
        if ta and tb:
            best = max(best, len(ta & tb) / len(ta | tb))
    return best
