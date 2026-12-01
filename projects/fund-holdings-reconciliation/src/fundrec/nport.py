"""N-PORT XML to flat text rows, exactly as filed (typing and checks happen in SQL staging)."""
import xml.etree.ElementTree as ET


def _ln(tag):
    return tag.split("}")[-1]


def _child(el, name):
    for c in el:
        if _ln(c.tag) == name:
            return c
    return None


def _txt(el, name):
    c = _child(el, name)
    return c.text.strip() if c is not None and c.text else None


def parse(xml_text, accession):
    root = ET.fromstring(xml_text.encode("utf-8"))
    gen = next(e for e in root.iter() if _ln(e.tag) == "genInfo")
    info = next(e for e in root.iter() if _ln(e.tag) == "fundInfo")
    fund = dict(accession=accession, series_name=_txt(gen, "seriesName"), series_id=_txt(gen, "seriesId"),
                period=_txt(gen, "repPdDate"), tot_assets=_txt(info, "totAssets"), tot_liabs=_txt(info, "totLiabs"),
                net_assets=_txt(info, "netAssets"))
    rows = []
    for n, h in enumerate((e for e in root.iter() if _ln(e.tag) == "invstOrSec"), start=1):
        ids = _child(h, "identifiers")
        isin = None
        other = None
        if ids is not None:
            for c in ids:
                if _ln(c.tag) == "isin":
                    isin = c.get("value")
                elif _ln(c.tag) == "other":
                    other = c.get("value")
        cc = _child(h, "currencyConditional")
        rows.append(dict(accession=accession, holding_no=n, name=_txt(h, "name"), lei=_txt(h, "lei"), title=_txt(h, "title"),
                         cusip=_txt(h, "cusip"), isin=isin, other_id=other, balance=_txt(h, "balance"), units=_txt(h, "units"),
                         cur_cd=cc.get("curCd") if cc is not None else _txt(h, "curCd"),
                         exchange_rt=cc.get("exchangeRt") if cc is not None else None,
                         val_usd=_txt(h, "valUSD"), pct_val=_txt(h, "pctVal"), asset_cat=_txt(h, "assetCat"),
                         issuer_cat=_txt(h, "issuerCat"), inv_country=_txt(h, "invCountry"), payoff=_txt(h, "payoffProfile")))
    return fund, rows
