"""Reference values from the filer's own XBRL facts (SEC companyfacts), restricted to the same 10-K accession.

These are the numbers the company tagged in the filing. They are used only for scoring, never by the extractor.
"""
from datetime import date

CONCEPTS = {
    "revenue": ["us-gaap:RevenuesNetOfInterestExpense", "us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"],
    "operating_income": ["us-gaap:OperatingIncomeLoss"],
    "net_income": ["us-gaap:NetIncomeLoss"],
    "eps_diluted": ["us-gaap:EarningsPerShareDiluted"],
    "total_assets": ["us-gaap:Assets"],
    "total_liabilities": ["us-gaap:Liabilities"],
    "equity": ["us-gaap:StockholdersEquity"],
    "cash": ["us-gaap:CashAndCashEquivalentsAtCarryingValue"],
    "operating_cash_flow": ["us-gaap:NetCashProvidedByUsedInOperatingActivities"],
    # round 2
    "cost_of_revenue": ["us-gaap:CostOfGoodsAndServicesSold", "us-gaap:CostOfRevenue", "us-gaap:CostOfGoodsSold"],
    "gross_profit": ["us-gaap:GrossProfit"],
    "research_and_development": ["us-gaap:ResearchAndDevelopmentExpense"],
    "sga": ["us-gaap:SellingGeneralAndAdministrativeExpense"],
    "pretax_income": ["us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                      "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "income_tax": ["us-gaap:IncomeTaxExpenseBenefit"],
    "eps_basic": ["us-gaap:EarningsPerShareBasic"],
    "diluted_shares": ["us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"],
    "current_assets": ["us-gaap:AssetsCurrent"],
    "current_liabilities": ["us-gaap:LiabilitiesCurrent"],
    "retained_earnings": ["us-gaap:RetainedEarningsAccumulatedDeficit"],
    "liabilities_and_equity": ["us-gaap:LiabilitiesAndStockholdersEquity"],
    "depreciation_amortization": ["us-gaap:DepreciationDepletionAndAmortization", "us-gaap:DepreciationAmortizationAndAccretionNet", "us-gaap:DepreciationAndAmortization"],
    "capex": ["us-gaap:PaymentsToAcquirePropertyPlantAndEquipment", "us-gaap:PaymentsToAcquireProductiveAssets"],
    "investing_cash_flow": ["us-gaap:NetCashProvidedByUsedInInvestingActivities"],
    "financing_cash_flow": ["us-gaap:NetCashProvidedByUsedInFinancingActivities"],
    "dividends_paid": ["us-gaap:PaymentsOfDividends", "us-gaap:PaymentsOfDividendsCommonStock"],
    "share_repurchases": ["us-gaap:PaymentsForRepurchaseOfCommonStock"],
}
ROUND1 = ["revenue", "operating_income", "net_income", "eps_diluted", "total_assets", "total_liabilities", "equity", "cash", "operating_cash_flow"]


def _days(f):
    if "start" not in f:
        return None
    return (date.fromisoformat(f["end"]) - date.fromisoformat(f["start"])).days


def reference(facts):
    """{(field, fiscal_year_end_year): (value, concept)} for annual durations and year-end instants."""
    out = {}
    for field, concepts in CONCEPTS.items():
        for c in concepts:
            if c not in facts:
                continue
            for unit, arr in facts[c]["units"].items():
                for f in arr:
                    d = _days(f)
                    if d is not None and not 330 <= d <= 380:
                        continue          # quarterly or other partial periods
                    key = (field, int(f["end"][:4]))
                    out.setdefault(key, (float(f["val"]), c))
            break                          # first concept the filer used wins
    return out


INSTANT = {"total_assets", "total_liabilities", "equity", "cash", "current_assets", "current_liabilities",
           "retained_earnings", "liabilities_and_equity"}


def evaluation_set(ref):
    """The reference values a reader would find in the primary statements, chosen without looking at the extractor:
    duration fields for the fiscal years the filing reports net income for (normally three),
    balance-sheet fields for the two latest year-ends the filing reports total assets for."""
    flow_years = sorted({y for (f, y) in ref if f == "net_income"})
    bs_years = sorted({y for (f, y) in ref if f == "total_assets"})[-2:]
    keep = {}
    for (f, y), v in ref.items():
        if (f in INSTANT and y in bs_years) or (f not in INSTANT and y in flow_years):
            keep[(f, y)] = v
    return keep
