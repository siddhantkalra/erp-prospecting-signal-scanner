# =============================================================================
# ERP Prospecting Signal Scanner — Config
# =============================================================================
# All keywords and settings live here. No credentials needed.
# Edit SIGNAL_KEYWORDS or JOB_QUERIES to add/remove signal keywords.

# --- Reddit Scan Settings ----------------------------------------------------
REDDIT_TIME_FILTER   = "month"   # one of: hour, day, week, month, year, all
REDDIT_POSTS_PER_QUERY = 25      # max per keyword/subreddit combo (max 100)

SUBREDDITS = [
    "NetSuite",
    "ERP",
    "oracle",
    "sap",
    "Accounting",
    "QuickBooks",
    "smallbusiness",
    "msp",
    "BusinessIntelligence",
    "financialindependence",
]

# --- Signal Keywords ---------------------------------------------------------
# Each key maps to a list of search queries. A post matching ANY keyword in a
# category gets tagged with that signal_type in the output CSV.

SIGNAL_KEYWORDS = {

    "evaluating_implementing": [
        "looking at NetSuite",
        "evaluating NetSuite",
        "considering NetSuite",
        "NetSuite demo",
        "evaluating ERP",
        "selecting ERP",
        "need an ERP",
        "first ERP",
        "outgrowing QuickBooks",
        "outgrown QuickBooks",
        "replace QuickBooks",
        "QuickBooks not enough",
        "QuickBooks too slow",
        "switching from QuickBooks",
        "replace Sage",
        "outgrowing Sage",
        "Dynamics 365 Business Central evaluation",
        "Business Central vs NetSuite",
        "NetSuite vs Dynamics",
    ],

    "netsuite_support_rescue": [
        "NetSuite broken",
        "NetSuite implementation failed",
        "frustrated with NetSuite",
        "NetSuite not working",
        "NetSuite issues",
        "NetSuite problems",
        "NetSuite errors",
        "NetSuite help",
        "NetSuite disaster",
        "NetSuite nightmare",
        "NetSuite go-live failed",
        "NetSuite consultant needed",
        "NetSuite customization broken",
        "NetSuite data corruption",
        "NetSuite slow",
        "NetSuite integration broken",
    ],

    "erp_migration": [
        "switching ERP",
        "replacing ERP",
        "unhappy with ERP",
        "ERP replacement",
        "ERP migration",
        "leaving SAP",
        "migrating from SAP",
        "leaving Oracle",
        "replacing Oracle EBS",
        "moving off Oracle",
        "leaving Dynamics",
        "moving to NetSuite",
        "moving to Dynamics",
        "current ERP not working",
        "ERP is failing us",
    ],

    "bad_netsuite_partner": [
        "bad NetSuite consultant",
        "NetSuite partner problems",
        "fire NetSuite consultant",
        "switch NetSuite partner",
        "looking for NetSuite partner",
        "NetSuite implementer problems",
        "NetSuite reseller issues",
        "NetSuite VAR problems",
        "NetSuite implementation partner",
        "unhappy with NetSuite partner",
        "NetSuite partner not responsive",
        "NetSuite support partner",
        "need new NetSuite consultant",
    ],
}

# --- Job Scan Settings -------------------------------------------------------
# Searches DDG for job postings matching these queries.
# Format: { signal_type: [list of search queries] }

JOB_QUERIES = {

    "evaluating_implementing": [
        '"NetSuite implementation" "consultant" jobs',
        '"ERP implementation manager" jobs',
        '"NetSuite functional consultant" jobs',
        '"Dynamics 365 implementation" jobs',
        '"ERP project manager" "NetSuite" jobs',
        '"Business Central implementation" jobs',
    ],

    "netsuite_support_rescue": [
        '"NetSuite Administrator" jobs',
        '"NetSuite Support Analyst" jobs',
        '"NetSuite Developer" jobs',
        '"NetSuite Manager" jobs',
        '"NetSuite Systems Administrator" jobs',
    ],

    "erp_migration": [
        '"ERP migration" jobs',
        '"NetSuite migration" jobs',
        '"Oracle to NetSuite" jobs',
        '"SAP to NetSuite" jobs',
        '"ERP transition" jobs',
    ],
}

# Decision maker titles to look for during job enrichment
DECISION_MAKER_TITLES = [
    "CFO",
    "Chief Financial Officer",
    "CIO",
    "Chief Information Officer",
    "CEO",
    "VP Finance",
    "VP of Finance",
    "Vice President Finance",
    "VP Accounting",
    "Director of Finance",
    "Finance Director",
    "Controller",
    "VP Operations",
    "Director of IT",
    "VP IT",
]
